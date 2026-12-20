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
 * The session this chat belongs to - its identity, and every way it changes.
 *
 * The server owns the conversation; this hook owns the client's handle on
 * it: which session is open, its title, and the four ways that handle
 * moves (mount restore, open by id, reload from the server, start a new
 * one). All four converge on restoreMessages, the one function that puts
 * server messages into the live chat, so there is one place where a
 * stored snapshot becomes UI state.
 *
 * It is called BEFORE the chat hook's `useChat`, because the transport
 * inside it reads the session ref and adopts the id the server mints on
 * the first send. That is also why the title re-read effect (which needs
 * to know whether a run is streaming) stays in the chat hook: its
 * dependency does not exist yet at this point in the render.
 */

import type { UIMessage } from "ai";
import type { MutableRefObject } from "react";

import { useCallback, useEffect, useRef, useState } from "react";

import { sanitizeHistory } from "./history";
import { withPendingApprovals } from "./hitl";
import {
  forgetStoredSessionId,
  readStoredSessionId,
  storeSessionId} from "./sessionIdentity";

/** What the hook needs from the chat hook's own render. */
export interface UseServerSessionsDeps {
  /** Base URL of the Berg Agents API. */
  apiBase: string;
  /** The SDK's message setter - how restored messages enter the chat.
        The updater form reads the live list at apply time, which is how
        a reload keeps what the record never confirmed. */
  setUIMessages: (
    messages: UIMessage[] | ((prev: UIMessage[]) => UIMessage[]),
  ) => void;
}

/** The session handle and the four ways it changes. */
export interface WorkingHistoryInfo {
  /** A derived model view is stored for this session. */
  present: boolean;
  /** Messages the model sees on its next request. */
  working_messages: number;
  /** Authoritative recorded messages, never shortened by compaction. */
  authoritative_messages: number;
  /** The stored view is shorter than the recorded history. */
  compacted: boolean;
}

export interface ServerSessions {
  /** The derived model view for the open session, when one is stored. */
  workingHistory: WorkingHistoryInfo | null;
  /** Active server-side session id, or null before one is adopted. */
  sessionId: string | null;
  /** Active session title for the chrome row. */
  sessionTitle: string | null;
  /** Set the title (the chat hook re-reads it after a settled turn). */
  setSessionTitle: (title: string | null) => void;
  /** Read the current id without re-subscribing (Stop, transport). */
  sessionIdRef: MutableRefObject<string | null>;
  /** Set the id and its ref together - never one without the other. */
  adoptSession: (id: string | null) => void;
  /** Put server messages into the live chat (dedupes ids). */
  restoreMessages: (
    msgs: unknown[],
    sessionId?: string | null,
    workingHistory?: WorkingHistoryInfo | null,
  ) => Promise<void>;
  /** Replace the transcript with the server's saved copy.
        (The data is returned for callers that need the session record;
        none of them read it today, so it stays untyped on purpose.) */
  reloadSession: (id: string) => Promise<unknown>;
  /** Open a session by id: load it, adopt it, remember it. */
  openSession: (id: string) => Promise<void>;
  /** Start a new server-side session (numbered title from the backend). */
  newServerChat: () => Promise<void>;
}

/** The text of a message's text parts, concatenated. */
function messageText(msg: UIMessage): string {
  let text = "";
  for (const part of msg.parts ?? []) {
    if (
      typeof part === "object" &&
      part !== null &&
      (part as { type?: unknown }).type === "text"
    ) {
      text += String((part as { text?: unknown }).text ?? "");
    }
  }
  return text;
}

/** Count of user messages carrying exactly this text. */
function countUserText(msgs: readonly UIMessage[], text: string): number {
  let count = 0;
  for (const m of msgs) {
    if (m.role === "user" && messageText(m) === text) count += 1;
  }
  return count;
}

/** Suffix duplicate message ids in place so React keys stay unique. */
function dedupeMessageIds(msgs: Array<{ id?: unknown }>): void {
  const seen = new Set<string>();
  for (const m of msgs) {
    if (typeof m !== "object" || m === null || typeof m.id !== "string") {
      continue;
    }
    let id: string = m.id;
    if (seen.has(id)) {
      let n = 2;
      while (seen.has(`${id}-dup${n}`)) n += 1;
      id = `${id}-dup${n}`;
      m.id = id;
    }
    seen.add(id);
  }
}

/**
 * Keep the live tail the server's record never confirmed.
 *
 * A record replaces the transcript only once it holds what streamed
 * live: the last user message in the live list, when the record does not
 * carry it, means the turn died before the server could confirm it (a
 * mid-stream death writes nothing - the record never got the words).
 * Carrying is counted, not just matched: the record must hold the text
 * at least as many times as the live list does up to and including the
 * tail, so an earlier repeated message does not stand in for a dead
 * turn's message. Everything from that message on - the user's message
 * and any partial output streamed under it - is appended after the
 * record, so a reload can never erase the user's words. When the record
 * does carry the message, the record wins as it stands.
 *
 * The live tail is copied before it joins: the SDK freezes the messages
 * it hands out, and the id dedupe writes to them.
 */
function preserveUnconfirmedTail(
  live: readonly UIMessage[],
  record: UIMessage[],
): UIMessage[] {
  for (let i = live.length - 1; i >= 0; i--) {
    const msg = live[i];
    if (msg.role !== "user") continue;
    const text = messageText(msg);
    // Count-aware: an earlier repeated message does not stand in for the
    // tail; the record must hold the text at least as often as the live
    // list does up to and including it.
    const confirmed =
      countUserText(record, text) >= countUserText(live.slice(0, i + 1), text);
    return confirmed
      ? record
      : [...record, ...live.slice(i).map((m) => ({ ...m }))];
  }
  return record;
}

/**
 * Own the session this chat belongs to.
 *
 * @param deps - The API base and the SDK's message setter.
 * @returns The session handle and its four transitions.
 */
export function useServerSessions(deps: UseServerSessionsDeps): ServerSessions {
  const { apiBase, setUIMessages } = deps;

  // Server-side session: the authoritative conversation record shared
  // by every browser. Declared before useChat so the transport body
  // below always carries the current id.
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionTitle, setSessionTitle] = useState<string | null>(null);
  const [workingHistory, setWorkingHistory] =
    useState<WorkingHistoryInfo | null>(null);

  // Callbacks that fire outside React's render (Stop, follow, reconnect)
  // need the current session id without re-subscribing on every session
  // switch. It is written by `adoptSession` at the same moment as the
  // state, never by a later effect: a Stop clicked right after a session
  // switch would otherwise address the previous session's run.
  const sessionIdRef = useRef<string | null>(null);
  const adoptSession = useCallback((id: string | null) => {
    sessionIdRef.current = id;
    setSessionId(id);
    setWorkingHistory(null);
  }, []);

  // Restore server-session messages into the live chat.
  // A stored snapshot does NOT imply no live run: a reload while the run
  // is paused on an approval restores exactly that. Expiring the pending
  // approval then leaves a paused run the browser can never answer - the
  // card has no Approve button and the turn is wedged. So the server is
  // asked first, and a live pause preserves the approval.
  // Duplicate message ids (e.g. one request dumped to two UI messages)
  // are suffixed — React keys must be unique and ids are otherwise opaque.
  const restoreMessages = useCallback(
    async (
      msgs: unknown[],
      sessionId?: string | null,
      workingHistory?: WorkingHistoryInfo | null,
    ) => {
      if (!Array.isArray(msgs)) return;
      setWorkingHistory(workingHistory ?? null);
      let paused = false;
      // The server's authoritative list of parked calls, when the run is
      // live on one. Cards are rebuilt from it: a card the client dropped
      // - an approval clicked while the resume did not fire - would
      // otherwise leave the run parked with nothing answerable on screen.
      let parkedCalls: unknown = null;
      if (sessionId) {
        try {
          const resp = await fetch(
            `${apiBase}/api/chat/status?session=${encodeURIComponent(sessionId)}`,
          );
          if (resp.ok) {
            const state = await resp.json();
            // The server answers `live`, `state`, `detail` and a
            // structured `outcome` — never the string "paused".
            // Reading `outcome === "paused"` therefore fell through
            // on EVERY payload, which made `paused` always false,
            // which made every restore run sanitizeHistory with
            // preserveLatest=false — and that rewrites a LIVE
            // approval-requested part into `output-denied`. A turn
            // parked on the user's approval was being restored
            // looking DENIED: no card, no way to answer it, and a
            // decision the user never made shown on screen.
            // A park is `state: "waiting"` with `live: true`.
            paused =
              state?.live === true &&
              (state?.state === "waiting" || state?.state === "running");
            // The parked calls themselves, re-presented as cards. The
            // client derived cards from its own message list alone, so
            // one removed client-side - an approval clicked while the
            // resume did not fire - left the run parked with no card
            // and no way to answer. The server's list is the authority
            // on what is still waiting.
            parkedCalls = state?.pending;
          }
        } catch {
          // Status unreachable: fall back to the conservative
          // "no live run" assumption rather than blocking restore.
        }
      }
      // The parked calls are rebuilt BEFORE the sanitizer, not after: with
      // `paused` false the sanitizer rewrites an approval-requested part
      // to `output-denied`, which is a terminal state nothing downstream
      // reopens - so a rebuild applied afterwards can only ever see a
      // call that already looks decided. Rebuilding first means the
      // server's authoritative `pending` is what the sanitizer is asked
      // to preserve.
      const restored = withPendingApprovals(
        msgs as UIMessage[],
        parkedCalls as Parameters<typeof withPendingApprovals>[1],
      );
      const clean = sanitizeHistory(restored, paused) as unknown as UIMessage[];
      dedupeMessageIds(clean);
      // An in-place reload of the open session (the run watch's failure
      // path above all): the record replaces what it holds, but a turn
      // streamed live and never confirmed by the record survives the
      // replacement - the user's words never disappear without a
      // server-confirmed replacement. A restore into a DIFFERENT session
      // replaces wholesale: the live list belongs to a conversation that
      // is not being reloaded.
      const sameSession =
        sessionId != null && sessionId === sessionIdRef.current;
      if (!sameSession) {
        setUIMessages(clean);
        return;
      }
      setUIMessages((prev) => {
        const merged = preserveUnconfirmedTail(prev, clean);
        dedupeMessageIds(merged);
        return merged;
      });
    },
    [apiBase, setUIMessages],
  );

  /**
   * Whether an error is the backend saying a session does not exist.
   *
   * Both places that answer — `/api/sessions/{id}` and the reload
   * `restoreMessages` does — are 404s carrying an "Unknown session"
   * detail. A door that leads nowhere is not an exceptional condition:
   * the id simply names a session that has not been created yet.
   *
   * @param error Whatever the fetch rejected with.
   * @returns True when the session is absent rather than unreachable.
   */
  function isMissingSessionError(error: unknown): boolean {
    const message = error instanceof Error ? error.message : String(error);
    return /HTTP 404/.test(message) || /Unknown session/i.test(message);
  }

  // Replace the transcript with the server's saved copy of a session.
  // The server owns the conversation, so this is what any client shows
  // once it has stopped following a run: the turn exactly as saved.
  const reloadSession = useCallback(
    async (id: string) => {
      const resp = await fetch(
        `${apiBase}/api/sessions/${encodeURIComponent(id)}`,
      );
      if (!resp.ok) throw new Error(`Session ${id}: HTTP ${resp.status}`);
      const data = await resp.json();
      await restoreMessages(
        Array.isArray(data.messages) ? data.messages : [],
        id,
        (data as { working_history?: WorkingHistoryInfo | null })
          .working_history ?? null,
      );
      return data;
    },
    [apiBase, restoreMessages],
  );

  // Open a server-side session: load its transcript, adopt its id.
  // `useCallback` so the mount-restore effect below can list it as a
  // dependency without re-running: every input it reads (`reloadSession`,
  // `adoptSession`, the title setter) is itself stable, so the identity
  // holds for the life of the hook and the restore still happens once.
  const openSession = useCallback(
    async (id: string) => {
      let data: unknown;
      try {
        data = await reloadSession(id);
      } catch (exc) {
        // A 404 is not a failure - it is a session that does not exist
        // YET. `?session=<id>` is a door you can open once, so an
        // unknown id starts that session rather than throwing: the
        // throw became an unhandled promise rejection that re-fired on
        // every reload, with the app silently showing some other
        // session's transcript underneath.
        if (!isMissingSessionError(exc)) throw exc;
        setUIMessages([]);
        adoptSession(id);
        setSessionTitle(null);
        storeSessionId(id);
        return;
      }
      adoptSession(id);
      const record = (data as { session?: { title?: unknown } }).session;
      if (record && typeof record.title === "string") {
        setSessionTitle(record.title);
      }
      storeSessionId(id);
    },
    [reloadSession, adoptSession, setSessionTitle, setUIMessages],
  );

  // Start a new server-side session (numbered title from the backend).
  const newServerChat = useCallback(async () => {
    const resp = await fetch(`${apiBase}/api/sessions`, { method: "POST" });
    if (!resp.ok) throw new Error(`New session: HTTP ${resp.status}`);
    const data = await resp.json();
    setUIMessages([]);
    adoptSession(typeof data.id === "string" ? data.id : null);
    setSessionTitle(typeof data.title === "string" ? data.title : null);
    if (typeof data.id === "string") {
      storeSessionId(data.id);
    } else {
      // No session exists until the first message mints one: drop the
      // stored id, or a reload reopens the conversation this chat
      // replaced.
      forgetStoredSessionId();
    }
  }, [apiBase, setUIMessages, adoptSession, setSessionTitle]);

  // Restore the persisted conversation once, after mount. Server
  // first (shared across browsers), localStorage as offline fallback.
  // With no stored session id, adopt the project's active session when
  // one exists, so every window converges on the same conversation.
  // With none, the page holds NO id at all and the first send carries
  // an empty one — the server mints the canonical, project-suffixed id.
  // A client-side id is the one place a second id format could reappear,
  // so there is none.
  useEffect(() => {
    let cancelled = false;
    const restore = async () => {
      try {
        // The URL's session is the DOOR: when it names one, that session
        // opens, whatever localStorage holds. It came second to the
        // stored id, so a link into a conversation landed on whatever
        // the browser last visited instead - the stored id was adopted,
        // the param was ignored, and the two effects raced for the
        // winner. A named session in the address bar is an explicit
        // request; a stored id is only a fallback.
        const requested = new URLSearchParams(window.location.search).get(
          "session",
        );
        if (requested) {
          await openSession(requested);
          return;
        }
        const storedId = readStoredSessionId();
        if (storedId) {
          try {
            const resp = await fetch(
              `${apiBase}/api/sessions/${encodeURIComponent(storedId)}`,
            );
            if (resp.ok && !cancelled) {
              const data = await resp.json();
              if (Array.isArray(data.messages) && data.messages.length > 0) {
                await restoreMessages(
                  data.messages,
                  storedId,
                  (data as { working_history?: WorkingHistoryInfo | null })
                    .working_history ?? null,
                );
              }
              adoptSession(storedId);
              if (data.session && typeof data.session.title === "string") {
                setSessionTitle(data.session.title);
              }
              return;
            }
            if (resp.status === 404) {
              // The stored session is gone (deleted
              // server-side). Forget it rather than retrying
              // a dead id on every mount - and so a later
              // send never resurrects it through the lazy
              // row-create on first message.
              forgetStoredSessionId();
            }
          } catch {
            // Server unreachable - fall through to the
            // project's active session.
          }
        } else {
          // No session yet: adopt the project's active session
          // when one exists, so every window converges on the
          // same conversation. With none, the first send mints.
          try {
            const currentResp = await fetch(`${apiBase}/api/sessions/current`);
            if (currentResp.ok && !cancelled) {
              const current = await currentResp.json();
              if (typeof current.id === "string" && current.id) {
                await openSession(current.id);
                return;
              }
            }
          } catch {
            // Server unreachable - the first send retries.
          }
        }
      } finally {
        // No local copy: the server session is the only source.
      }
    };
    void restore();
    return () => {
      cancelled = true;
    };
    // Runs once on mount: a re-run would re-restore over a live chat.
    // Every dependency listed here is referentially stable (see the
    // `useCallback` on `openSession`), so listing them satisfies the
    // check without the effect ever firing twice.
  }, [apiBase, adoptSession, openSession, restoreMessages]);

  return {
    workingHistory,
    sessionId,
    sessionTitle,
    setSessionTitle,
    sessionIdRef,
    adoptSession,
    restoreMessages,
    reloadSession,
    openSession,
    newServerChat};
}
