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
 * HITL - the two paused-call surfaces and the answers that release them.
 *
 * A run pauses on exactly two kinds of tool call: one that wants an
 * approval decision, and one that wants an answer (ask_user_question).
 * Both render as cards, both are answered one item at a time, and both
 * release the run only once EVERY pending call in the paused message is
 * answered - a partial answer set is what the backend rejects.
 *
 * The pair belongs in one module because their rules are the same rules
 * read twice: exclude the other kind, read the last assistant message,
 * treat a reload's dump as "everything still requested", and never hand
 * the SDK an id it cannot resolve (addToolApprovalResponse and
 * addToolOutput both throw on an unknown id and wedge the run).
 *
 * Three parts here:
 * - the derivations (what is pending right now) - pure, so the shapes
 *   can be checked without a browser;
 * - the resolvability predicates (may this id still be answered);
 * - the responders, built per render so they read the messages the user
 *   is looking at, exactly as the hook's own closures used to.
 */

import type { UIMessage } from "ai";
import type { PendingQuestion, PendingQuestionAnswer } from "./askUser";

import {
  ASK_USER_TOOL_NAME,
  isQuestionAnswerPayload,
  parseQuestionCall} from "./askUser";
import { partToolName } from "./messageParts";

/** One approval card: a tool call the user decides on. */
export interface PendingApproval {
  /** Approval id - pass back to respondToApproval */
  id: string;
  /** Tool the model wants to run (e.g. "write_file") */
  toolName: string;
  /** Human-readable argument summary */
  args: string;
  /** True once the user decided this item (decided items stay in the
        batch list so they can be retracted before the resume fires). */
  decided?: boolean;
  /** User's denial reason, when rejected with one. */
  reason?: string;
}

/**
 * Rebuild approval-requested parts the client lost, from the server's
 * authoritative `pending`.
 *
 * The cards were derived from the client's message list alone, so a card
 * removed client-side - an approval clicked while the resume did not
 * fire, a tab reloaded mid-park - was gone for good while the run stayed
 * parked on it: the run waits on `/api/chat/status`'s `pending`, and
 * nothing ever put that back on screen. The user saw no card and no way
 * to answer, on a decision that was still theirs to make.
 *
 * The server's list wins: for every pending call that the messages do
 * not already carry as `approval-requested`, one part is appended to the
 * last assistant message. A run with nothing pending is untouched.
 *
 * @param messages - The restored transcript.
 * @param pending - `/api/chat/status`'s `pending`, one entry per parked
 *   call with `tool_call_id`, `tool_name`, `args` and `kind`.
 * @returns The messages, with the parked calls answerable again.
 */
export function withPendingApprovals(
  messages: readonly UIMessage[],
  pending: readonly Record<string, unknown>[] | null | undefined,
): UIMessage[] {
  if (!Array.isArray(pending) || pending.length === 0) {
    return messages as UIMessage[];
  }
  // The last assistant message, whether or not it still has parts. Two
  // derivations disagree about scope: `pendingApprovalsFrom` scans every
  // message, `approvalBatchFrom` reads only the LAST assistant message
  // and breaks there - even when that one is empty. So a card rebuilt
  // onto the message that holds the tool call is invisible to the
  // banner, which is exactly what a journal replay produces: the call
  // sits in an earlier assistant message behind a trailing empty one.
  // Rebuild onto the message the banner reads.
  const target = [...messages]
    .reverse()
    .find((m) => m.role === "assistant" && Array.isArray(m.parts));
  if (!target) return messages as UIMessage[];

  const added: Record<string, unknown>[] = [];
  // Parent delegation parts a pending peer call replaces: the peer's own
  // card is the answerable surface, so the parent part leaves with it.
  const replaced = new Set<string>();
  // Replacements, keyed by call id, applied immutably when the messages
  // are rebuilt below.
  const rewrites = new Map<string, Record<string, unknown>>();
  for (const call of pending) {
    if (
      call.kind === "approval" &&
      typeof call.parent_tool_call_id === "string" &&
      call.parent_tool_call_id
    ) {
      replaced.add(call.parent_tool_call_id);
    }
    const id = typeof call.tool_call_id === "string" ? call.tool_call_id : "";
    // Only an approval is a card. A question is answered with its
    // rendered result, and re-presenting it as an approval card would
    // put an Approve button on something that needs an answer.
    if (!id || call.kind !== "approval") continue;

    let args: unknown = call.args;
    // The server sends the arguments as a JSON string; a card reads an
    // object, and a string leaves it showing a quoted blob.
    if (typeof args === "string") {
      try {
        args = JSON.parse(args);
      } catch {
        args = undefined;
      }
    }

    // Dedupe by id alone is not enough, and was the bug: the part is
    // usually ALREADY there, in the state the server last streamed -
    // `input-available`, a call that has not parked yet. Skipping it by
    // id left the call exactly as invisible as a missing part, which is
    // the failure this exists to end. Such a part is PROMOTED to
    // `approval-requested`, the state a card reads.
    const existing = target.parts.find(
      (p) =>
        typeof p === "object" &&
        p !== null &&
        (p as { toolCallId?: unknown }).toolCallId === id,
    ) as Record<string, unknown> | undefined;

    if (existing) {
      const state = existing.state;
      // A decided or completed call is not re-opened: the server would
      // not list it as pending, so this guards a stale payload rather
      // than a real case.
      if (state === "approval-responded") continue;
      if (String(state).startsWith("output-")) continue;
      // The state is only half of what a card reads. A journal replay
      // yields the call in the right state with NO `approval` object,
      // because the approval identity is the client's, not the journal's
      // - and both derivations skip a part without `approval.id`. So the
      // id is backfilled whether or not the state needed promoting.
      const needsState = state !== "approval-requested";
      const hasId =
        typeof (existing.approval as { id?: unknown } | undefined)?.id ===
        "string";
      const needsInput = existing.input == null && args != null;
      if (!needsState && hasId && !needsInput) continue;
      // REPLACED, never mutated: the SDK freezes the messages it hands
      // out, and writing to a frozen part throws in strict mode - which
      // the caller's catch then swallows, leaving the card exactly as
      // missing as it was before.
      rewrites.set(id, {
        ...existing,
        ...(needsState ? { state: "approval-requested" } : {}),
        ...(hasId ? {} : { approval: { id } }),
        ...(needsInput ? { input: args } : {})});
      continue;
    }

    const name =
      typeof call.tool_name === "string" && call.tool_name
        ? call.tool_name
        : "tool";
    // No toolName field: the name rides in the type, and the server's
    // part models forbid it beside the type - carrying it made the
    // resume body unparseable and the answer was dropped.
    added.push({
      type: `tool-${name}`,
      toolCallId: id,
      state: "approval-requested",
      approval: { id },
      input: args});
  }

  const replacedPresent = messages.some((m) =>
    (m.parts ?? []).some(
      (p) =>
        typeof p === "object" &&
        p !== null &&
        replaced.has(String((p as { toolCallId?: unknown }).toolCallId ?? "")),
    ),
  );
  const parts = (
    rewrites.size > 0
      ? target.parts.map((p) => {
          const callId = (p as { toolCallId?: unknown }).toolCallId;
          const rewrite =
            typeof callId === "string" ? rewrites.get(callId) : undefined;
          return (rewrite ?? p) as unknown as UIMessage["parts"][number];
        })
      : [...target.parts, ...added]
  ).filter(
    (p) =>
      !replaced.has(String((p as { toolCallId?: unknown }).toolCallId ?? "")),
  );
  if (rewrites.size === 0 && added.length === 0 && !replacedPresent) {
    return messages as UIMessage[];
  }

  // The same call MOVES here; it is not copied. A journal replay leaves
  // the tool part in an earlier assistant message behind a trailing one,
  // and `approvalBatchFrom` reads only the last - so the card has to be
  // on that one. Leaving the original in place as well produced two parts
  // for one call: the answer marked the one the card rendered from, the
  // other stayed `approval-requested`, `waiting` never reached zero, and
  // the resume never fired. The user's approve was silently dropped.
  const moved = new Set([
    ...[...rewrites.keys()],
    ...added.map((p) => String(p.toolCallId)),
    ...replaced]);
  return messages.map((m) => {
    if (m === target) return { ...m, parts };
    if (!Array.isArray(m.parts)) return m;
    const kept = m.parts.filter(
      (p) => !moved.has(String((p as { toolCallId?: unknown }).toolCallId)),
    );
    return kept.length === m.parts.length ? m : { ...m, parts: kept };
  }) as UIMessage[];
}

export function pendingApprovalsFrom(
  messages: readonly UIMessage[],
): PendingApproval[] {
  const pendingApprovals: PendingApproval[] = [];
  for (const msg of messages) {
    for (const part of msg.parts) {
      const p = part as unknown as Record<string, unknown>;
      if (
        typeof p !== "object" ||
        p === null ||
        (p as { state?: unknown }).state !== "approval-requested"
      ) {
        continue;
      }
      const approval = (p as { approval?: unknown }).approval as
        { id?: unknown } | undefined;
      const approvalId = typeof approval?.id === "string" ? approval.id : null;
      if (!approvalId) continue;
      const toolName = partToolName(p);
      if (toolName === ASK_USER_TOOL_NAME) continue;
      let args = "";
      if (p.input != null && typeof p.input === "object") {
        try {
          args = JSON.stringify(p.input);
        } catch {
          args = "";
        }
      }
      if (!pendingApprovals.some((a) => a?.id === approvalId)) {
        pendingApprovals.push({
          id: approvalId,
          toolName,
          args});
      }
    }
  }
  return pendingApprovals;
}

/**
 * Full active batch for the per-item approval card.
 *
 * Derived from the LAST assistant message only, including both pending
 * ("approval-requested") and already-decided ("approval-responded")
 * parts. Decided items stay visible with badges + undo until the resume
 * fires and parts transition to output state (at which point the batch
 * empties and the card disappears).
 *
 * @param messages - The raw UI messages.
 * @returns The batch, de-duplicated by id.
 */
export function approvalBatchFrom(
  messages: readonly UIMessage[],
): PendingApproval[] {
  const approvalBatch: PendingApproval[] = [];
  for (let i = messages.length - 1; i >= 0; i--) {
    const msg = messages[i];
    if (msg.role !== "assistant" || !Array.isArray(msg.parts)) continue;
    for (const part of msg.parts) {
      // A part can be a hole (undefined) after the SDK rewrites
      // the array mid-stream; every field read below is guarded so a
      // sparse entry can never throw inside the render pass.
      const p = part as unknown as Record<string, unknown>;
      if (typeof p !== "object" || p === null) continue;
      if (
        p.state !== "approval-requested" &&
        p.state !== "approval-responded"
      ) {
        continue;
      }
      const approval = p.approval as
        { id?: unknown; approved?: unknown; reason?: unknown } | undefined;
      const approvalId = typeof approval?.id === "string" ? approval.id : null;
      if (!approvalId) continue;
      const toolName = partToolName(p);
      // Same exclusion as pendingApprovalsFrom: a question answered
      // before a reload comes back as approval-requested and would
      // otherwise masquerade as an approval in this batch.
      if (toolName === ASK_USER_TOOL_NAME) continue;
      let args = "";
      if (p.input != null && typeof p.input === "object") {
        try {
          args = JSON.stringify(p.input);
        } catch {
          args = "";
        }
      }
      const decided = p.state === "approval-responded";
      const reason =
        typeof approval?.reason === "string" ? approval.reason : undefined;
      if (!approvalBatch.some((a) => a?.id === approvalId)) {
        approvalBatch.push({ id: approvalId, toolName, args, decided, reason });
      }
    }
    // Only the last assistant message carries the live batch.
    break;
  }
  return approvalBatch;
}

/**
 * Full active question batch, mirroring the approval batch.
 *
 * The LAST assistant message's ask_user_question calls, both pending
 * ("input-available" on the live wire, "approval-requested" after a
 * reload - the dump marks every deferred call that way) and answered
 * (their output holds the canonical payload until the resume fires and
 * the server overwrites it with the rendered result).
 *
 * @param messages - The raw UI messages.
 * @returns The batch, de-duplicated by tool call id.
 */
export function questionBatchFrom(
  messages: readonly UIMessage[],
): PendingQuestion[] {
  const questionBatch: PendingQuestion[] = [];
  for (let i = messages.length - 1; i >= 0; i--) {
    const msg = messages[i];
    if (msg.role !== "assistant" || !Array.isArray(msg.parts)) continue;
    for (const part of msg.parts) {
      const p = part as unknown as Record<string, unknown>;
      if (typeof p !== "object" || p === null) continue;
      if (partToolName(p) !== ASK_USER_TOOL_NAME) continue;
      const id = typeof p.toolCallId === "string" ? p.toolCallId : null;
      if (!id) continue;
      const answered =
        p.state === "output-available" && isQuestionAnswerPayload(p.output);
      if (
        !answered &&
        p.state !== "input-available" &&
        p.state !== "approval-requested"
      ) {
        // Completed turns hold rendered results (no payload shape)
        // and dead-run ghosts were expired by sanitizeHistory;
        // neither is answerable, so neither belongs in the batch.
        continue;
      }
      const declined =
        answered && (p.output as { cancelled?: unknown }).cancelled === true;
      if (!questionBatch.some((q) => q.id === id)) {
        questionBatch.push({
          id,
          questions: parseQuestionCall(p.input),
          answered,
          declined});
      }
    }
    // Only the last assistant message carries the live batch.
    break;
  }
  return questionBatch;
}

/**
 * Whether the SDK can still resolve an approval id.
 *
 * addToolApprovalResponse matches on a part in state
 * "approval-requested" whose `approval.id` equals the id, and it does not
 * guard `approval` - an id with no such part throws inside the SDK and
 * wedges the run. Every approve path goes through this so the client
 * never asks the SDK to resolve a ghost.
 *
 * @param messages - The raw UI messages.
 * @param id - Approval id a click wants to answer.
 * @returns True when a part in this message state still carries it.
 */
export function approvalResolvableIn(
  messages: readonly UIMessage[],
  id: string,
): boolean {
  return messages.some((msg) =>
    msg.parts?.some(
      (part) =>
        typeof part === "object" &&
        part !== null &&
        (part as { state?: unknown }).state === "approval-requested" &&
        (part as { approval?: { id?: unknown } }).approval?.id === id,
    ),
  );
}

/**
 * Whether the SDK can still resolve a question's tool call id.
 *
 * addToolOutput throws on an unknown id and wedges the run, so the same
 * guard as approvals applies: the part must still be there and must not
 * already carry a canonical answer payload.
 *
 * @param messages - The raw UI messages.
 * @param id - Tool call id a click wants to answer.
 * @returns True when a part in this message state is still answerable.
 */
export function questionResolvableIn(
  messages: readonly UIMessage[],
  id: string,
): boolean {
  return messages.some((msg) =>
    (msg.parts ?? []).some(
      (part) =>
        typeof part === "object" &&
        part !== null &&
        partToolName(part as unknown as Record<string, unknown>) ===
          ASK_USER_TOOL_NAME &&
        (part as unknown as { toolCallId?: unknown }).toolCallId === id &&
        !(
          (part as unknown as { state?: unknown }).state ===
            "output-available" &&
          isQuestionAnswerPayload(
            (part as unknown as { output?: unknown }).output,
          )
        ),
    ),
  );
}

/** What the responders need from the chat hook's current render. */
export interface HitlResponderDeps {
  /** The messages as the user currently sees them. */
  messages: readonly UIMessage[];
  /** Mark one approval decided (AI SDK). */
  addToolApprovalResponse: (response: {
    id: string;
    approved: boolean;
    reason?: string;
  }) => Promise<unknown> | unknown;
  /** Write a tool's output (AI SDK) - the answer channel. */
  addToolOutput: (output: {
    tool: string;
    toolCallId: string;
    output: unknown;
  }) => Promise<unknown> | unknown;
  /** Replace the messages in place (AI SDK) - the edit/revert channel. */
  setMessages: (updater: (prev: UIMessage[]) => UIMessage[]) => void;
  /** Deliver an answer when the SDK's in-stream channel cannot.

        ``addToolApprovalResponse`` writes the decision into the NEXT
        request, so it only survives while a stream is open. After a
        connection drop the card is still rendered - its parts are still
        ``approval-requested``, so the click is accepted - but the answer
        has nowhere to go and the run stays parked forever. This posts
        the same request body directly; a no-op while a stream is live,
        where the SDK delivers it for free. */
  answerDirectly?: () => Promise<void> | void;
}

/** The six answer actions the UI drives. */
export interface HitlResponders {
  respondToApproval: (id: string, approved: boolean, reason?: string) => void;
  respondToAllApprovals: (approved: boolean, reason?: string) => Promise<void>;
  editApprovalArgs: (id: string, args: unknown) => void;
  revertApproval: (id: string) => void;
  respondToQuestion: (
    id: string,
    answers: PendingQuestionAnswer[],
    declined: boolean,
  ) => void;
  declineAllQuestions: () => void;
}

/**
 * Build the six HITL responders against one render's messages.
 *
 * Called on every render so the closures read exactly the messages the
 * user is looking at - the same capture the hook's own inline functions
 * had when they read `uiMessages` directly.
 *
 * @param deps - The hook's current messages and its three SDK channels.
 * @returns The six responders.
 */
export function createHitlResponders(deps: HitlResponderDeps): HitlResponders {
  const {
    messages,
    addToolApprovalResponse,
    addToolOutput,
    setMessages,
    answerDirectly} = deps;

  // Answer ONE approval (per-item stepwise decision). The SDK marks
  // that single part as responded; the resume only fires once EVERY
  // pending part in the paused message is answered (see
  // sendAutomaticallyWhen), so partial decisions never trigger a
  // partial resume — the backend requires a complete answer set.
  const respondToApproval = async (
    id: string,
    approved: boolean,
    reason?: string,
  ) => {
    if (!approvalResolvableIn(messages, id)) {
      console.warn(
        `[useAISDKChat] Approval ${id} is not answerable in this message ` +
          `state (stale or restored run) - ignoring the click.`,
      );
      return;
    }
    try {
      await addToolApprovalResponse({ id, approved, reason });
    } catch (err) {
      // Orphaned id after a drop (see respondToAllApprovals): the direct
      // POST below is the only door left.
      console.warn(
        "[useAISDKChat] SDK approval channel unavailable; answering directly",
        err,
      );
    }
    // Awaiting the SDK's write above matters: the direct body is built
    // from the live messages, and a read taken before the answer landed
    // posts the previous render's set. The send itself is unconditional
    // - the backend keeps a partial batch parked (it waits for the LAST
    // card), so an extra send costs nothing, while a skipped one can
    // leave the run parked when the SDK's own resume never fires. The
    // old `length <= 1` guard did exactly that: it read the message set
    // bound to the click, so on a batch the final card still saw two
    // pending parts and sent nothing.
    await answerDirectly?.();
  };

  // Answer EVERY pending approval at once (batch convenience).
  const respondToAllApprovals = async (approved: boolean, reason?: string) => {
    const ids = pendingApprovalsFrom(messages)
      .map((a) => a?.id)
      .filter(
        (id): id is string => Boolean(id) && approvalResolvableIn(messages, id),
      );
    try {
      for (const id of ids) {
        await addToolApprovalResponse({ id, approved, reason });
      }
    } catch (err) {
      // The SDK no longer holds these ids - a connection drop orphans
      // them, and it throws on an id it cannot resolve. The in-stream
      // channel is then dead, so the direct POST below is not a fallback
      // but the ONLY door left: the run must not stay parked on a card
      // the user already answered.
      console.warn(
        "[useAISDKChat] SDK approval channel unavailable; answering directly",
        err,
      );
    }
    // Every part of the batch is answered, so the resume may fire. The SDK
    // fires it only through a live stream; with none open the answer goes
    // out directly, rather than leaving the run parked on a card the user
    // already answered.
    await answerDirectly?.();
  };

  // Replace a paused call's args before approving (edit). Updates the
  // part's input in place; the backend adapter maps an approved call's
  // part input to ToolApproved(override_args=...), so the edited args
  // reach the actual tool execution. Allowed in both states: the
  // resume only fires once EVERY pending part is answered, so editing
  // still lands in time until the last decision is made.
  const editApprovalArgs = (id: string, args: unknown) => {
    setMessages(
      (prev) =>
        prev.map((msg) => {
          const parts = msg.parts as unknown as Array<Record<string, unknown>>;
          if (!Array.isArray(parts)) return msg;
          let changed = false;
          const nextParts = parts.map((p) => {
            if (
              typeof p !== "object" ||
              p === null ||
              (p.state !== "approval-requested" &&
                p.state !== "approval-responded")
            ) {
              return p;
            }
            const approval = p.approval as { id?: unknown } | undefined;
            if (approval?.id !== id) return p;
            changed = true;
            return { ...p, input: args };
          });
          return changed ? { ...msg, parts: nextParts } : msg;
        }) as unknown as UIMessage[],
    );
  };

  // Withdraw a per-item decision before the batch resumes: flip the
  // part back to approval-requested so the user can reconsider. The
  // part reappears in the approval card and no longer counts as
  // answered, so the resume is held back again.
  const revertApproval = (id: string) => {
    setMessages(
      (prev) =>
        prev.map((msg) => {
          const parts = msg.parts as unknown as Array<Record<string, unknown>>;
          if (!Array.isArray(parts)) return msg;
          let changed = false;
          const nextParts = parts.map((p) => {
            if (
              typeof p !== "object" ||
              p === null ||
              p.state !== "approval-responded"
            ) {
              return p;
            }
            const approval = p.approval as { id?: unknown } | undefined;
            if (approval?.id !== id) return p;
            changed = true;
            return {
              ...p,
              state: "approval-requested",
              // Drop the answer so the wire payload carries a clean
              // requested-state approval again.
              approval: { ...approval, approved: undefined, reason: undefined }};
          });
          return changed ? { ...msg, parts: nextParts } : msg;
        }) as unknown as UIMessage[],
    );
  };

  // Answer ONE ask_user_question call. The payload written into the
  // part's output is the canonical wire shape the server's adapter
  // validates against the question that was asked (the harness's
  // check_response): every question answered with labels it offered
  // or a nonblank custom answer, or a bare decline. addToolOutput
  // rewrites the part to output-available and re-evaluates
  // sendAutomaticallyWhen, which resumes the run once every pending
  // part in the paused message is answered.
  const respondToQuestion = (
    id: string,
    answers: PendingQuestionAnswer[],
    declined: boolean,
  ) => {
    if (!questionResolvableIn(messages, id)) {
      console.warn(
        `[useAISDKChat] Question ${id} is not answerable in this ` +
          `message state (stale or restored run) - ignoring the click.`,
      );
      return;
    }
    // Canonical payload: wire keys are the harness's (snake_case), and
    // a decline carries no answers - exactly what check_response
    // demands. Whether the SDK can still resolve a toolCallId is
    // guarded above for the same reason as approvals: addToolOutput
    // throws on an unknown id and wedges the run.
    const payload = {
      answers: declined
        ? []
        : answers.map((a) => ({
            header: a.header,
            selected: a.selected,
            custom_answer: a.customAnswer ?? null})),
      cancelled: declined};
    void addToolOutput({
      tool: "dynamic-tool",
      toolCallId: id,
      output: payload});
  };

  // Decline every pending question in the batch (batch convenience).
  const declineAllQuestions = () => {
    for (const q of questionBatchFrom(messages)) {
      if (!q.answered) respondToQuestion(q.id, [], true);
    }
  };

  return {
    respondToApproval,
    respondToAllApprovals,
    editApprovalArgs,
    revertApproval,
    respondToQuestion,
    declineAllQuestions};
}

/** Expire approvals the server no longer holds.
 *
 * Rewriting an outstanding approval to a terminal state is what keeps a
 * dead park from masquerading as a live card. Used when the session
 * demonstrably holds nothing waiting (restored page, stopped turn, 409
 * from the answer route): the user is done deciding, so every
 * unanswered approval part becomes an inert ``output-denied`` record,
 * the same shape a restore produces for a dead run. Answers already
 * given are left alone.
 *
 * @param messages - The messages to rewrite, in place-by-reference.
 * @returns The input unchanged (same reference) when nothing expired.
 */
export function expireStaleApprovals(
  messages: readonly UIMessage[],
): UIMessage[] {
  let changed = false;
  const next = messages.map((m) => {
    if (m.role !== "assistant" || !Array.isArray(m.parts)) return m;
    let touched = false;
    const parts = (m.parts as unknown as Array<Record<string, unknown>>).map(
      (p) => {
        if (typeof p !== "object" || p === null) return p;
        const state = p.state as string | undefined;
        if (
          state !== "approval-requested" &&
          !(state === "approval-responded" && p.output === undefined)
        ) {
          return p;
        }
        const { approval: _dropped, ...rest } = p as Record<string, unknown>;
        touched = true;
        // An unanswered call on a dead run was never denied - the run
        // ended first (a timeout, a stop, a crash). A state of its own
        // keeps the row honest instead of claiming a refusal nobody made.
        return {
          ...rest,
          state: "expired",
          output: "The run ended before this call was answered."};
      },
    );
    if (!touched) return m;
    changed = true;
    return { ...m, parts } as unknown as UIMessage;
  });
  return changed ? next : (messages as UIMessage[]);
}

/**
 * Expire the undecided cards the server no longer holds.
 *
 * The server's pending list is the authority on what is still parked: a
 * part still awaiting a decision whose id is not on it can never be
 * answered - the answer would only come back as a stale 409 - whatever
 * the run is doing. Only undecided parts are expired: an answered part
 * that is about to execute keeps its place while the pass runs, and an
 * answer in flight is already marked responded before this runs.
 *
 * @param messages - The messages to rewrite, in place-by-reference.
 * @param heldIds - The call ids the server still holds.
 * @returns The input unchanged (same reference) when nothing expired.
 */
export function expireUnheldApprovals(
  messages: readonly UIMessage[],
  heldIds: ReadonlySet<string>,
): UIMessage[] {
  let changed = false;
  const next = messages.map((m) => {
    if (m.role !== "assistant" || !Array.isArray(m.parts)) return m;
    let touched = false;
    const parts = (m.parts as unknown as Array<Record<string, unknown>>).map(
      (p) => {
        if (typeof p !== "object" || p === null) return p;
        if (p.state !== "approval-requested") return p;
        const approval = p.approval as { id?: unknown } | undefined;
        const id = typeof approval?.id === "string" ? approval.id : "";
        if (!id || heldIds.has(id)) return p;
        const { approval: _dropped, ...rest } = p as Record<string, unknown>;
        touched = true;
        return { ...rest, state: "output-denied" };
      },
    );
    if (!touched) return m;
    changed = true;
    return { ...m, parts } as unknown as UIMessage;
  });
  return changed ? next : (messages as UIMessage[]);
}

/**
 * Put decisions back on the wire after an answer POST failed.
 *
 * A failed resume leaves the run parked on the whole batch: one POST
 * carries every decision, so a refused POST delivered none of them. The
 * parts that look decided are not - flipping them back to
 * "approval-requested" (dropping the recorded answer, the shape
 * `revertApproval` uses) keeps the card honest and answerable, so the
 * retry is one click instead of an undo per item. Parts that already
 * executed (an output present) are left alone: those decisions landed
 * before the failure.
 *
 * @param messages - The messages to rewrite.
 * @returns The messages, with undelivered decisions reopened.
 */
export function reopenUndeliveredApprovals(
  messages: readonly UIMessage[],
): UIMessage[] {
  let changed = false;
  const next = messages.map((m) => {
    if (m.role !== "assistant" || !Array.isArray(m.parts)) return m;
    let touched = false;
    const parts = (m.parts as unknown as Array<Record<string, unknown>>).map(
      (p) => {
        if (typeof p !== "object" || p === null) return p;
        if (p.state !== "approval-responded" || p.output !== undefined) {
          return p;
        }
        const approval = p.approval as
          { id?: unknown; approved?: unknown; reason?: unknown } | undefined;
        if (!approval || typeof approval.id !== "string") return p;
        touched = true;
        return {
          ...p,
          state: "approval-requested",
          approval: { ...approval, approved: undefined, reason: undefined }};
      },
    );
    if (!touched) return m;
    changed = true;
    return { ...m, parts } as unknown as UIMessage;
  });
  return changed ? next : (messages as UIMessage[]);
}
