/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Affero General Public License as
 * published by the Free Software Foundation, either version 3 of the
 * License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.
 */

/*
 * Chat hook - wraps AI SDK v7's useChat to talk to the streaming backend.
 *
 * The backend (/api/chat/stream) uses pydantic_ai's VercelAIAdapter to emit
 * native Vercel AI protocol SSE. This hook provides a clean interface for
 * the App component.
 *
 * Simple messages ("hello") get a direct LLM reply. Complex messages trigger
 * tool calls (file operations), which run through the agent's toolset.
 */

import type { UIMessage } from "ai";
import type { SetStateAction } from "react";
import type { PendingQuestion, PendingQuestionAnswer } from "./askUser";
import type { ChatMessage } from "./messageParts";
import type { PendingApproval } from "./hitl";
import type { FailureNotice } from "./recovery";
import type { WorkingHistoryInfo } from "./sessions";

import { DefaultChatTransport } from "ai";
import React, { useCallback, useEffect, useRef, useState } from "react";
import { useChat } from "@ai-sdk/react";

import { ASK_USER_TOOL_NAME, isQuestionAnswerPayload } from "./askUser";
import { partToolName, toChatMessage } from "./messageParts";
import { sanitizeHistory } from "./history";
import { useSendRecovery } from "./recovery";
import { useRunWatch } from "./runWatch";
import { useServerSessions } from "./sessions";
import { usePendingSteering } from "./steering";
import {
  approvalBatchFrom,
  withPendingApprovals,
  createHitlResponders,
  expireStaleApprovals,
  expireUnheldApprovals,
  pendingApprovalsFrom,
  questionBatchFrom,
  reopenUndeliveredApprovals} from "./hitl";
import { storeSessionId } from "./sessionIdentity";

import { API_BASE } from "@/envConfig";

export type { ChatMessage } from "./messageParts";

/* The active session id and its storage live in ./sessionIdentity. */

export interface UseAISDKChatReturn {
  messages: ChatMessage[];
  input: string;
  /** Direct state setter - compatible with InputBar's setInput prop. */
  setInput: (value: SetStateAction<string>) => void;
  /** Change handler - also compatible with InputBar. */
  handleInputChange: (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => void;
  /** Send the current input message. */
  handleSend: () => void;
  isStreaming: boolean;
  error: string | null;
  isConnected: boolean;
  setMessages: (msgs: ChatMessage[]) => void;
  clearMessages: () => void;
  stop: () => void;
  sendMessage: (content: string) => Promise<void>;
  /** Stop the current response, then send (mid-stream steering). */
  steer: (content: string) => Promise<void>;
  /** Messages the agent has not read yet (the steering strip above the
   * input). An entry here is queued on the server's run; once the model
   * receives it, it moves into the transcript and leaves this list. */
  pendingSteering: string[];
  /** Replace the live conversation (history restore). */
  restoreMessages: (msgs: unknown[]) => void;
  /** The derived model view for the open session, when one is stored. */
  workingHistory: WorkingHistoryInfo | null;
  /** Tool calls currently awaiting user approval. */
  pendingApprovals: PendingApproval[];
  /** Full active approval batch from the last assistant message: pending
     plus already-decided items (decided items stay visible with badges
     + undo until the resume fires and parts transition to output). */
  approvalBatch: PendingApproval[];
  /** Answer one approval (per-item stepwise decisions). */
  respondToApproval: (id: string, approved: boolean, reason?: string) => void;
  /** Answer every pending approval at once (batch convenience). */
  respondToAllApprovals: (approved: boolean, reason?: string) => Promise<void>;
  /** Notice shown near the approval card after an answer POST failed or
      the park went stale; null while there is nothing to show. Scoped to
      the session whose card produced it. */
  approvalNotice: { detail: string } | null;
  /** Dismiss the approval notice. */
  dismissApprovalNotice: () => void;
  /** Replace a paused call's args (edit before approving). */
  editApprovalArgs: (id: string, args: unknown) => void;
  /** Withdraw a per-item decision before the batch resumes. */
  revertApproval: (id: string) => void;
  /** Full active question batch from the last assistant message:
     pending calls plus already-answered ones (answered calls show a
     badge until the resume fires and the server overwrites their
     outputs with the rendered results). */
  questionBatch: PendingQuestion[];
  /** Answer one ask_user_question call: its answers, or a decline. */
  respondToQuestion: (
    id: string,
    answers: PendingQuestionAnswer[],
    declined: boolean,
  ) => void;
  /** Decline every pending question in the batch at once. */
  declineAllQuestions: () => void;
  /** The active failure notice, or null: the one input to the
   * failure dialog. Replaces the old systemNotice alert - its
   * recovery content is now the "recovery" kind here. */
  failureNotice: FailureNotice | null;
  /** Dismiss the failure dialog (read and acknowledged). */
  dismissFailureNotice: () => void;
  /** Retry the last failed user send (send-kind failures only). */
  retryLast: () => void;
  /** Active server-side session id (source of truth across browsers). */
  sessionId: string | null;
  /** Active session title for the chrome row. */
  sessionTitle: string | null;
  /** Start a new server-side session (clears the live chat). */
  newServerChat: () => Promise<void>;
  /** Open a server-side session by id (loads its transcript). */
  openSession: (id: string) => Promise<void>;
}

/* History hygiene (what a restore or a send may echo back)
 * lives in ./history - see sanitizeHistory. */

/**
 * Main chat hook - wraps AI SDK v7's useChat to talk to /api/chat/stream.
 *
 * Simple messages ("hello") get a direct LLM reply. Complex messages
 * trigger tool calls (file operations) through the agent's toolset.
 * HITL approval requests surface as tool approval
 * parts in the AI SDK message stream.
 */
export function useAISDKChat(): UseAISDKChatReturn {
  // useChat v7 returns: messages, sendMessage, status, error, setMessages, stop
  // It does NOT return input/handleInputChange/handleSubmit - we manage input
  // state separately and call sendMessage directly.
  const [input, setInput] = useState("");

  // The transport's callbacks fire outside React's render - a minted
  // session id arrives on a fetch, a reconnect happens later - so they
  // reach the session handle through refs refreshed each render instead
  // of capturing one render's closures. The handle itself lives in
  // ./sessions and is created after useChat, because it needs the SDK's
  // message setter.
  const adoptSessionRef = useRef<(id: string | null) => void>(() => {});
  const sessionIdHolderRef = useRef<{ current: string | null }>({
    current: null});
  // The live protocol messages, readable outside render. `answerDirectly`
  // posts them when the SDK's own channel cannot (a connection drop), and
  // it must read the CURRENT set: approving a card awaits the SDK's state
  // update first, so the render whose closure held the click no longer
  // has it. It also cannot read this module's `messages` further down,
  // which is transcript-shaped ({id, role, content, toolCalls} - no
  // `parts`), and `sanitizeHistory` drops every part-less message: a
  // closure over that one posted `messages: []` and the run stayed parked.
  const liveMessagesRef = useRef<UIMessage[]>([]);

  const {
    messages: uiMessages,
    sendMessage: sdkSendMessage,
    status,
    error,
    setMessages: setUIMessages,
    stop,
    addToolApprovalResponse,
    // Writes a question answer into a tool part's output (matches by
    // toolCallId in any state, rewrites to output-available, then
    // re-evaluates sendAutomaticallyWhen - which resumes the run once
    // every pending part is answered).
    addToolOutput,
    // Follow a run that is still going without sending anything: the GET
    // stream replays the run's journal, so a reload or a second tab
    // rebuilds the same turn.
    resumeStream: sdkResumeStream} = useChat({
    // Recovering a run is this hook's job below, gated on the server's
    // status. The SDK's built-in `resume` recovers only after a network
    // disconnect and would otherwise resume on every mount.
    resume: false,
    // The transport's callbacks can only be attached at construction
    // (the SDK's fields are protected), and they read the session
    // through the refs above because they fire on network events - a
    // send, a reconnect, a minted id - never during render, so the
    // rule's "access refs outside of render" concern does not apply.
    // eslint-disable-next-line react-hooks/refs
    transport: new DefaultChatTransport({
      api: `${API_BASE}/api/chat/stream`,
      // Strip stale approval answers before every send. Anything
      // answered in an EARLIER message belongs to a dead run; only
      // the live last message may carry answers to the backend.
      // sessionId tells the backend which server-side session this
      // turn belongs to (any browser, any profile).
      prepareSendMessagesRequest: ({ id, messages, trigger, messageId }) => ({
        body: {
          id,
          // Latest message goes out exactly as the client has it -
          // steering above all. The old "the newest user message is
          // what we're sending" reading was wrong once the client
          // echoed its whole list back: a message typed mid-run
          // arrives as the SECOND-to-last user message, behind the
          // assistant turn that is still growing.
          messages: sanitizeHistory(messages as unknown as unknown[], true),
          trigger,
          messageId,
          sessionId}}),
      // Where a follow request goes. The run lives on the server, so
      // following is a plain GET at that session's stream - never a
      // re-send of the last message.
      prepareReconnectToStreamRequest: () => ({
        api: `${API_BASE}/api/chat/stream?session=${encodeURIComponent(
          sessionIdHolderRef.current.current ?? "",
        )}`}),
      // A fresh chat sends no id and the server mints one; the id comes
      // back as a response header, and this is where the client adopts
      // it. Without this the page would keep sending empty ids - each
      // would mint a brand-new session - and Stop/follow would address
      // nothing until a reload. Storing here (not in an effect) keeps
      // the very next send on the same session.
      fetch: async (input, init) => {
        const resp = await fetch(input, init);
        const minted = resp.headers.get("x-berg-session-id");
        if (minted && minted !== sessionIdHolderRef.current.current) {
          adoptSessionRef.current(minted);
          storeSessionId(minted);
        }
        return resp;
      }}),
    // Resume a paused run after approvals or question answers. Both
    // kinds mark their parts one at a time; the resend fires once
    // every pending part in the paused message is answered (stepwise
    // decisions never fire a partial resume, which the backend
    // rejects). Normal finished turns never match:
    // - approvals count as answered in "approval-responded";
    // - a question counts as answered in "output-available" with the
    //   canonical answer payload in its output (see
    //   isQuestionAnswerPayload) - after the resume the server
    //   overwrites that output with the rendered result, which the
    //   shape check rejects, so a completed turn cannot re-fire;
    // - a question counts as waiting in "input-available" (live
    //   wire) and "approval-requested" (a reload's dump marks every
    //   deferred call that way).
    sendAutomaticallyWhen: ({ messages }) => {
      // The answered parts sit in the last ASSISTANT message. A steering
      // message typed while a card is parked comes after it, so reading
      // only the final message never sees the answers and auto-send
      // stays false — the same trap the send filter had.
      const last = [...messages]
        .reverse()
        .find(
          (m) =>
            (m as { role?: unknown }).role === "assistant" &&
            Array.isArray((m as { parts?: unknown }).parts),
        ) as { role?: unknown; parts?: unknown } | undefined;
      if (!last || !Array.isArray(last.parts)) {
        return false;
      }
      let answered = 0;
      let waiting = 0;
      for (const part of last.parts) {
        if (typeof part !== "object" || part === null) continue;
        const p = part as unknown as Record<string, unknown>;
        const t = typeof p.type === "string" ? p.type : "";
        if (t !== "dynamic-tool" && !t.startsWith("tool-")) continue;
        if (partToolName(p) === ASK_USER_TOOL_NAME) {
          if (
            p.state === "output-available" &&
            isQuestionAnswerPayload(p.output)
          ) {
            answered += 1;
          } else if (
            p.state === "input-available" ||
            p.state === "approval-requested"
          ) {
            waiting += 1;
          }
        } else {
          if (p.state === "approval-responded") answered += 1;
          else if (p.state === "approval-requested") waiting += 1;
        }
      }
      return answered > 0 && waiting === 0;
    }});

  // The session this chat belongs to - its identity and the four ways it
  // changes. Created here because it needs the SDK's message setter;
  // the transport above reaches it through the refs it was given.
  const {
    workingHistory,
    sessionId,
    sessionTitle,
    setSessionTitle,
    sessionIdRef,
    adoptSession,
    restoreMessages,
    reloadSession,
    openSession,
    newServerChat} = useServerSessions({
    apiBase: API_BASE,
    setUIMessages});
  // A session opened by URL — the standalone door. Every agent's session
  // is addressable by its id (the durable run's task id), so a link, a
  // fork or another surface hands the browser straight into one
  // conversation, and the run watcher below follows a live one.
  //
  // The MOUNT case is handled by the restore effect, which reads the param
  // FIRST and returns — a named session in the address bar is an explicit
  // request and beats whatever localStorage holds. This effect covers
  // what changes afterwards: the URL's session CHANGES, tracked in a ref,
  // so a session switched in-app must not be snapped back to the param
  // the browser still carries.
  const sessionParamRef = useRef<string | null | undefined>(undefined);
  useEffect(() => {
    const opened = new URLSearchParams(window.location.search).get("session");
    if (opened === sessionParamRef.current) return;
    sessionParamRef.current = opened;
    if (opened && opened !== sessionId) {
      void openSession(opened);
    }
  }, [openSession, sessionId]);
  // The transport's callbacks reach the session handle through these
  // refs. Written after commit rather than during render (which
  // react-hooks/refs forbids): both values are stable for the hook's
  // lifetime, and every reader - the send body, the reconnect URL, the
  // minted-id adoption - runs after mount, so the timing is unchanged.
  useEffect(() => {
    adoptSessionRef.current = adoptSession;
    sessionIdHolderRef.current = sessionIdRef;
  }, [adoptSession, sessionIdRef]);
  // Mirror the SDK's messages for the readers above. Written after commit,
  // so an answer read after an `await` inside a responder sees the state
  // that await produced.
  useEffect(() => {
    liveMessagesRef.current = uiMessages;
  }, [uiMessages]);

  // The approval answer's failure notice, scoped to the session whose
  // card produced it: switching sessions retires the notice without an
  // effect racing the switch.
  const [approvalNotice, setApprovalNotice] = useState<{
    detail: string;
    session: string | null;
  } | null>(null);

  // The approval answer posted directly, when the SDK's own channel cannot
  // carry it. It reads both refs inside the callback body — never during
  // render, because a click runs it long after — which is what
  // react-hooks/refs asks for; hoisting it out of the responders' object
  // literal keeps that visible.
  const answerDirectly = useCallback(async () => {
    // No isStreaming guard: after a drop the SDK still reports streaming
    // until its error surfaces, which is exactly when the answer is
    // needed. Sending twice is safe - the server answers an already
    // applied batch with 409, which the client now recognises as the
    // card-expiry path rather than a failure.
    const id = sessionIdHolderRef.current.current;
    if (!id) return;
    // Strip stale answers the same way the transport does before a send:
    // only the live last message may carry them. These are the SDK's
    // protocol messages - the same array `prepareSendMessagesRequest`
    // sends - because the parts carrying the approval answer live in
    // them and nowhere else.
    const body = {
      id,
      messages: sanitizeHistory(
        liveMessagesRef.current as unknown as unknown[],
        true,
      ),
      trigger: "submit-message" as const,
      sessionId: id};
    let resp: Response;
    try {
      resp = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body)});
    } catch (err) {
      // The POST never landed. The SDK's own channel may still carry the
      // answer (a live stream delivers it for free), so nothing is
      // claimed here: the card stays as it is and the next answer
      // retries.
      console.warn("[useAISDKChat] direct approval answer failed", err);
      return;
    }
    if (resp.ok) {
      setApprovalNotice(null);
      return;
    }
    // The server refused the answer. Read its reason: error bodies carry
    // a `detail` string, and a park the server no longer holds is marked
    // `stale` (the busy-peer refusal and StaleAnswerError both answer
    // 409 with the marker).
    let detail = "";
    let stale = false;
    try {
      const data = (await resp.json()) as {
        detail?: unknown;
        stale?: unknown;
      };
      if (typeof data?.detail === "string" && data.detail) {
        detail = data.detail;
      }
      stale = data?.stale === true;
    } catch {
      // A non-JSON error body (a proxy's 502 page): no detail to show.
    }
    if (
      stale ||
      resp.status === 404 ||
      resp.status === 409 ||
      resp.status === 410
    ) {
      // The server no longer holds this park (a stop, the run ended
      // elsewhere, or this is the duplicate half of the every-approve
      // double-post): an undecided card can never be answered, so it
      // stops offering the buttons instead of looking actionable. A card
      // that already carries a decision is left as decided - on the
      // healthy double-post the first POST applied it, and repainting it
      // as denied would show the opposite of what the user chose.
      // Deliberately no notice: the double-post answers 409 on every
      // healthy approval, so one would fire constantly.
      console.warn("[useAISDKChat] approval no longer held by the run");
      setUIMessages((prev) => expireUnheldApprovals(prev, new Set()));
      return;
    }
    // A real failure: the answer did not land and the run is still
    // parked. Reopen the decisions so the card is answerable again - the
    // retry is one click, not an undo per item - and show the server's
    // reason (or the generic one) beside the card.
    setUIMessages((prev) => reopenUndeliveredApprovals(prev));
    setApprovalNotice({
      detail: detail || "Approval failed — try again",
      session: id});
  }, [setUIMessages]);

  const isStreaming = status === "streaming" || status === "submitted";

  // Steering the agent has not read yet - the queue the transcript
  // cannot show. Sampled from the server, because the server owns the
  // answer (see ./steering).
  const { pendingSteering, setPendingSteering } = usePendingSteering({
    sessionId,
    isStreaming,
    apiBase: API_BASE});

  // Tool calls paused for human approval (HITL), and the answers that
  // release them. The derivations and responders live in ./hitl; the
  // factory is rebuilt per render so the responders read the messages
  // the user is looking at.
  const pendingApprovals = pendingApprovalsFrom(uiMessages);
  const approvalBatch = approvalBatchFrom(uiMessages);
  const questionBatch = questionBatchFrom(uiMessages);
  // Converge on the server's truth about what is still parked.
  //
  // Every path that rebuilds the message set can drop the
  // approval-requested part on the floor: the stream replay above all,
  // which re-reads the journal and yields the call in a pre-park state.
  // The card the user saw is gone, the run is still waiting on it, and
  // nothing on screen can answer it - a decision that is still theirs,
  // invisible. The server's `pending` is the authority, so after any
  // rebuild the parts are rebuilt from it until they agree.
  //
  // Guarded by the derived batch rather than a fetch flag, so a message
  // set that already carries its cards is never re-set (which would
  // loop): only a difference from the server's list rewrites it.
  // The messages are read through a ref, NOT a dependency: depending on
  // `uiMessages` made the effect re-run - and its cleanup set
  // `cancelled` - on every render, so the fetch in flight was abandoned
  // before it could apply anything and the card never came back. A
  // ref keeps the effect's identity stable while it still reads the
  // messages the user is looking at.
  const convergeMessagesRef = useRef<UIMessage[]>(uiMessages);
  // Written after commit, the way `liveMessagesRef` above is: a ref
  // assigned during render is what `react-hooks/refs` refuses.
  useEffect(() => {
    convergeMessagesRef.current = uiMessages;
  }, [uiMessages]);
  const [tabVisible, setTabVisible] = useState(
    () =>
      typeof document === "undefined" || document.visibilityState === "visible",
  );
  useEffect(() => {
    const onVisibility = () =>
      setTabVisible(
        typeof document === "undefined" ||
          document.visibilityState === "visible",
      );
    document.addEventListener("visibilitychange", onVisibility);
    return () => document.removeEventListener("visibilitychange", onVisibility);
  }, []);
  // A parked card is the one thing worth re-checking without a user
  // event: the user may answer it in another tab or stop the run, and
  // this tab would otherwise hold a stale card forever. Only while a
  // card is actually on screen, and only while the tab is visible;
  // otherwise nothing polls at all.
  const hasApprovalCards = approvalBatchFrom(uiMessages).length > 0;
  useEffect(() => {
    if (!tabVisible || (!hasApprovalCards && !isStreaming)) return;
    let cancelled = false;
    let timer: ReturnType<typeof setInterval> | undefined;
    const check = async () => {
      const id = sessionIdRef.current;
      if (!id || cancelled) return;
      try {
        const resp = await fetch(
          `${API_BASE}/api/chat/status?session=${encodeURIComponent(id)}`,
        );
        if (resp.ok && !cancelled) {
          const state = (await resp.json()) as {
            pending?: unknown;
            state?: unknown;
          };
          const pending = Array.isArray(state.pending) ? state.pending : [];
          // Nothing is parked or executing server-side: any approval card
          // still in the transcript is a dead decision. Expiring it is the
          // stopped case users actually hit; a running pass keeps its
          // answered parts (they are about to execute).
          if (state.state !== "waiting" && state.state !== "running") {
            setUIMessages((prev) => expireStaleApprovals(prev));
          }
          const messages = convergeMessagesRef.current;
          // Rebuild on an id mismatch, not a length one: a parked peer's
          // call replaces its parent's card at the same batch length.
          const batchIds = new Set(
            approvalBatchFrom(messages).map((a) => a.id),
          );
          const entries = pending as readonly Record<string, unknown>[];
          // A card the server no longer holds is dead whatever the run is
          // doing: expire it, so an answered call cannot come back as an
          // answerable card (the re-ask users hit after every decision).
          // The ids cover both keyings - a card may answer by the peer's
          // own call id or by the parent's delegation id.
          const heldIds = new Set<string>();
          for (const call of entries) {
            for (const key of ["tool_call_id", "parent_tool_call_id"]) {
              const value = call[key];
              if (typeof value === "string" && value) heldIds.add(value);
            }
          }
          setUIMessages((prev) => expireUnheldApprovals(prev, heldIds));
          const needsRebuild = entries.some((call) => {
            if (call.kind !== "approval") return false;
            const parentId = call.parent_tool_call_id;
            if (typeof parentId === "string" && batchIds.has(parentId)) {
              return true;
            }
            const id = call.tool_call_id;
            return typeof id === "string" && !batchIds.has(id);
          });
          if (pending.length > 0 && needsRebuild) {
            setUIMessages(
              withPendingApprovals(
                messages,
                pending as Parameters<typeof withPendingApprovals>[1],
              ),
            );
          }
        }
      } catch {
        // Unreachable: the next check tries again rather than leaving
        // the card missing.
      }
    };
    void check();
    if (isStreaming) {
      // 2s while the turn is live: matches how fast the SDK's own
      // stream advances; cheap and the interesting transitions happen
      // inside the stream anyway.
      timer = setInterval(() => void check(), 2000);
    } else if (hasApprovalCards) {
      // 5s while parked and idle: cards can go stale from another tab
      // or the Stop button, but nothing here needs faster.
      timer = setInterval(() => void check(), 5000);
    }
    return () => {
      cancelled = true;
      if (timer) clearInterval(timer);
    };
  }, [sessionIdRef, setUIMessages, hasApprovalCards, isStreaming, tabVisible]);
  const {
    respondToApproval,
    respondToAllApprovals,
    editApprovalArgs,
    revertApproval,
    respondToQuestion,
    declineAllQuestions,
    // react-hooks/refs: the responders are built per render so they read the
    // messages the user is looking at, and they are invoked from event
    // handlers - a click on an approval card - never during render. The
    // callback that reads refs (answerDirectly) runs then too, long after
    // render, so the rule's concern does not apply; the transport below is
    // the same shape for the same reason.
    // eslint-disable-next-line react-hooks/refs
  } = createHitlResponders({
    messages: uiMessages,
    addToolApprovalResponse,
    addToolOutput,
    setMessages: setUIMessages,
    // The SDK delivers an approval answer only while a stream is open:
    // it writes the decision into the NEXT request. After a connection
    // drop the card is still on screen - its parts are still
    // approval-requested, so the click is accepted - and the answer would
    // have nowhere to go, leaving the run parked forever. The stable
    // callback above posts the same body directly, and does nothing
    // while a stream is live, where the SDK handles it.
    answerDirectly});

  // Convert AI SDK UIMessage[] to the simpler ChatMessage[] our UI expects.
  // One walk per message fills all three renderings (text, reasoning,
  // tool calls) - the parts shapes live in ./messageParts.
  const messages: ChatMessage[] = uiMessages.map(toChatMessage);

  const setMessages = (msgs: ChatMessage[]) => {
    setUIMessages(msgs as unknown as UIMessage[]);
  };

  const clearMessages = () => {
    setUIMessages([]);
  };

  // Failed-send recovery and the one failure surface - both live in
  // ./recovery. resetRecovery is what a new send calls: the user is
  // Nothing is auto-rejected on the user's behalf: a parked approval waits
  // for the user's answer, so a failed send only reports - it never decides.
  const { failureNotice, setFailureNotice, resetRecovery } = useSendRecovery({
    error,
    uiMessages});

  // The backend refines a generated title once the first real user
  // message arrives (a greeting leaves it as "#N · date"), so the
  // header must re-read it after a settled turn. Without this the
  // title stays whatever it was at create time.
  useEffect(() => {
    if (!sessionId) return;
    if (isStreaming) return;
    let cancelled = false;
    const reverifyTitle = async () => {
      try {
        const resp = await fetch(
          `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}`,
        );
        if (!resp.ok || cancelled) return;
        const data = await resp.json();
        if (
          !cancelled &&
          data.session &&
          typeof data.session.title === "string" &&
          data.session.title !== sessionTitle
        ) {
          setSessionTitle(data.session.title);
        }
      } catch {
        // Backend unreachable - the existing title stands.
      }
    };
    void reverifyTitle();
    return () => {
      cancelled = true;
    };
  }, [sessionId, sessionTitle, isStreaming, setSessionTitle]);

  // Follow and account for this session's runs from any tab, and check
  // how a run this client SENT ended - both in ./runWatch. stopFollowing
  // is what an explicit Stop calls: the run ended for good.
  const { stopFollowing } = useRunWatch({
    sessionId,
    isStreaming,
    apiBase: API_BASE,
    resumeStream: sdkResumeStream,
    reloadSession,
    setFailureNotice,
    setPendingSteering});

  // The last user text that was sent, for "Retry last" on a failed
  // send. Updated on every manual send; the retry re-sends it verbatim.
  // It belongs to the send paths here, not to ./recovery: the recovery
  // effect only ever rejects approvals, it never re-sends.
  const lastSentTextRef = useRef<string | null>(null);

  // A stale-answer 409 means the server no longer holds the card (answered
  // elsewhere, stopped, or a duplicate half of the every-approve double-post).
  // The card expiry is the signal; showing the raw JSON as an app error
  // sends the user to a dead button.
  const STALE_ANSWER_DETAIL =
    "the card this answer belongs to is no longer waiting";
  const isStaleAnswerError = (text: string): boolean =>
    text.includes(STALE_ANSWER_DETAIL) || text.includes('"stale":true');

  useEffect(() => {
    if (!error) return;
    if (!isStaleAnswerError(String(error))) return;
    setUIMessages((prev) => expireUnheldApprovals(prev, new Set()));
  }, [error, setUIMessages]);

  // A send that never went out loses its words twice over: the box was
  // cleared when the send was issued, and if the turn fails before the
  // message enters the conversation the text is nowhere - not in the
  // transcript, not in the box. The user then retypes a message they
  // already wrote, which reads as the app eating their input. Hand the
  // message carrying it, and an EMPTY box. When the message reached the
  // transcript, restoring would duplicate it; and when the user has
  // already started typing something else, restoring would overwrite
  // their next message with the one that failed. Both are excluded
  // rather than assumed.
  //
  // Reading the SDK's error here is an adjustment from an external
  // system, the documented use of an effect - not a render sync.
  useEffect(() => {
    const lost = lastSentTextRef.current;
    if (!lost || !error) return;
    if (input.trim()) return; // the user has typed on; leave them alone
    const stillThere = uiMessages.some(
      (m) =>
        m.role === "user" &&
        (m.parts ?? []).some((p) => p.type === "text" && p.text === lost),
    );
    if (stillThere) return;
    // Handed back once: a second appearance of the same error would
    // otherwise re-fill the box after the user had cleared it.
    lastSentTextRef.current = null;
    setInput(lost);
  }, [error, uiMessages, input, setInput]);

  // handleInputChange for a textarea/input - reads e.target.value.
  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => {
    setInput(e.target.value);
  };

  // handleSend sends the current input via AI SDK's sendMessage.
  // Clears the box immediately so the sent text doesn't linger.
  // A manual send resets recovery state: the user is driving again.
  const handleSend = () => {
    if (!input.trim() || isStreaming) return;
    const text = input;
    setInput("");
    setFailureNotice(null);
    setApprovalNotice(null);
    lastSentTextRef.current = text;
    resetRecovery();
    void sdkSendMessage({ text });
  };

  // Programmatic send (used by App's slash-command handler).
  // Also clears the input box when the sent content matches it.
  const sendMessage = async (content: string) => {
    if (!content.trim() || isStreaming) return;
    setInput((prev) => (prev.trim() === content.trim() ? "" : prev));
    setFailureNotice(null);
    setApprovalNotice(null);
    lastSentTextRef.current = content;
    resetRecovery();
    await sdkSendMessage({ text: content });
  };

  // Retry the last user text after a failed send: the words are what
  // the user last chose to say, so "Retry last" must not re-type them
  // by hand. No new failure clears (the next failure replaces), and a
  // retry resets recovery so the auto-reject round is available again.
  const retryLast = () => {
    const text = lastSentTextRef.current;
    if (!text || isStreaming) return;
    setFailureNotice(null);
    setApprovalNotice(null);
    resetRecovery();
    // An ended turn kept the user's message on screen; resending it as a
    // fresh message would show it twice. When the message is still in
    // the tail of the list, the resend replaces it (the SDK's
    // edit-the-message flow); otherwise it goes out as a new send, as
    // before.
    const trailing = uiMessages
      .slice(-2)
      .find(
        (m) =>
          m.role === "user" &&
          (m.parts ?? []).some((p) => p.type === "text" && p.text === text),
      );
    if (trailing) {
      void sdkSendMessage({ text, messageId: trailing.id }).catch(() => {
        // The replace failed (the message left the list in between):
        // send it as a fresh message instead.
        void sdkSendMessage({ text });
      });
      return;
    }
    void sdkSendMessage({ text });
  };

  // Steer, never interrupt. A message sent while the agent is working joins
  // the run and reaches the model at its NEXT request; the in-flight tool is
  // never aborted. The server decides whether the run is live (it owns the
  // run), so one send path covers both the steer and the fresh turn.
  const steer = async (content: string) => {
    if (!content.trim()) return;
    setInput("");
    setFailureNotice(null);
    setApprovalNotice(null);
    await sdkSendMessage({ text: content });
  };

  // Stop is an explicit act, and the run no longer belongs to this fetch:
  // aborting the request would only stop *reading* it. So stop tells the
  // server to end the run, then drops the local stream. Everything the run
  // completed is kept (the server persists the turn either way).
  const stopRun = useCallback(() => {
    // Read through the ref: this callback must stop the session that is
    // current NOW, not the one that existed when it was created.
    const id = sessionIdRef.current;
    // An explicit Stop ends the run for good: nothing left to follow.
    stopFollowing();
    // And nothing will be read in this turn, so the strip goes with the
    // run. The steer itself is not lost: the server persists it into the
    // turn's record, where the reloaded transcript shows it.
    setPendingSteering([]);
    // Keep the turn up to here - it may hold a steer the model has not
    // read, the approval card, or text already streamed - but mark it
    // closed so it stops looking like it is still being written.
    setUIMessages(
      (msgs) =>
        expireStaleApprovals(
          msgs.map((m) => {
            if (m.role !== "assistant") return m;
            // Not every part kind carries a state; only the ones that
            // stream text, reasoning or tool input do.
            const parts = m.parts.map((p) => {
              const state = (p as { state?: unknown }).state;
              return state === "streaming"
                ? ({ ...p, state: "done" } as typeof p)
                : p;
            });
            const changed = parts.some((p, i) => p !== m.parts[i]);
            return changed ? { ...m, parts } : m;
          }),
        ) as unknown as UIMessage[],
    );
    if (id) {
      void fetch(
        `${API_BASE}/api/chat/stop?session=${encodeURIComponent(id)}`,
        { method: "POST" },
      ).catch(() => {
        // Backend unreachable: the local stop still applies.
      });
    }
    // Fire-and-forget: stopping the stream is the local half; the
    // request above is the server's, and a rejection there has nothing
    // further to do.
    void stop();
    // `sessionIdRef` is a ref (stable identity, and read through `.current`
    // precisely so a Stop addresses the CURRENT session), the setters are
    // state setters, and `stopFollowing` only flips a ref — listing them
    // satisfies the dependency check without changing when this runs.
  }, [stop, sessionIdRef, setPendingSteering, setUIMessages, stopFollowing]);

  return {
    messages,
    input,
    setInput,
    handleInputChange,
    handleSend,
    isStreaming,
    error: error && !isStaleAnswerError(String(error)) ? String(error) : null,
    isConnected: true,
    setMessages,
    clearMessages,
    stop: stopRun,
    sendMessage,
    steer,
    pendingSteering,
    restoreMessages,
    workingHistory,
    pendingApprovals,
    approvalBatch,
    respondToApproval,
    respondToAllApprovals,
    // Scoped to the session whose card produced it: a notice from an
    // earlier session retires with the switch, not with a dismissal.
    approvalNotice:
      approvalNotice && approvalNotice.session === sessionId
        ? { detail: approvalNotice.detail }
        : null,
    dismissApprovalNotice: () => setApprovalNotice(null),
    editApprovalArgs,
    revertApproval,
    questionBatch,
    respondToQuestion,
    declineAllQuestions,
    failureNotice,
    dismissFailureNotice: () => setFailureNotice(null),
    retryLast,
    sessionId,
    sessionTitle,
    newServerChat,
    openSession};
}
