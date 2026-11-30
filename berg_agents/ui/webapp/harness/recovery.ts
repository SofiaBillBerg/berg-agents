/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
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
 * Failed-send recovery - and the one failure surface that reports it.
 *
 * The backend is stateless, so any approval parts pending when a send
 * errors belong to a run that can never resume: replaying them only
 * reproduces the mismatch error forever. Recovery therefore auto-rejects
 * those pending approvals with the retry-friendly system reason (NOT the
 * firm user-rejection text), tells the user visibly, and lets
 * sendAutomaticallyWhen resume so the model may retry.
 *
 * The loop needs two guards, and both are load-bearing:
 * - already-handled ids are never touched twice, so a persistently
 *   failing backend cannot loop sends forever;
 * - each auto-reject mints NEW approval ids, so an id set can never bound
 *   the loop itself. One failed recovery round disarms it and the next
 *   step needs a human send (observed without it: ~100 messages in
 *   seconds).
 *
 * The failure notice is transient UI on top of the durable record: the
 * journal text in the transcript is what survives (and reloads); the
 * dialog asks to be read once. Recovery actions the system took ride in
 * the notice too, so there is exactly one failure surface.
 */

import type { UIMessage } from "ai";

import { useEffect, useRef, useState } from "react";

/**
 * One failure the failure dialog presents. The dialog is the ONE
 * surface for fatal failures (a warning toast + a hidden debug line
 * used to duplicate it); the journal text in the transcript is the
 * separate durable record and stays.
 */
export interface FailureNotice {
  /** Which class of failure this is - the dialog titles on it. */
  kind: "send" | "run" | "recovery";
  /** The raw error text, truncated for display. */
  detail: string;
  /**
   * Actionable hint, when one is known. Server-side failures carry the
   * backend's hint (one hint logic, no client duplication); client-side
   * failures derive a network hint from the error text.
   */
  hint?: string;
}

// Client-side hint for transport failures - the one failure class whose
// cause the client can see better than the server (it never reached the
// backend). Provider-level diagnosis stays server-side and arrives on the
// run's status; the client never duplicates that matching logic.
function clientFailureHint(detail: string): string | undefined {
  if (/fetch|network|econn|connection|refused|timeout/i.test(detail)) {
    return "The chat backend could not be reached — is the server running?";
  }
  return undefined;
}

/** What the hook needs from the chat hook's own render. */
export interface UseSendRecoveryDeps {
  /** The SDK's error for the last send, or null. */
  error: unknown;
  /** The messages as the user currently sees them. */
  uiMessages: readonly UIMessage[];
  /** The SDK's streaming status. */
  status: string;
}

/** The failure surface and the reset a new send performs. */
export interface SendRecovery {
  /** The active failure notice, or null. */
  failureNotice: FailureNotice | null;
  /** Set the notice (the chat hook clears it on a manual send). */
  setFailureNotice: (notice: FailureNotice | null) => void;
  /** Forget which ids were auto-rejected: the user is driving again. */
  resetRecovery: () => void;
}

/** Whether an error is the server's card-expiry answer (HTTP 409).

 * The SDK's error object does not reliably carry the response status, so
 * the server's own ``stale`` marker is honoured alongside it. A run that
 * already ended leaves nothing to answer, which is not a failure.
 */
function _is_stale(error: unknown): boolean {
  const status = (error as { statusCode?: number }).statusCode;
  return status === 409 || /stale/i.test(String(error));
}

/**
 * Own failed-send recovery and the failure dialog's contents.
 *
 * @param deps - The SDK's error/messages/status and the reject channel.
 * @returns The notice, its setter, and the reset a new send performs.
 */
export function useSendRecovery(deps: UseSendRecoveryDeps): SendRecovery {
  const { error, uiMessages, status } = deps;

  const [failureNotice, setFailureNotice] = useState<FailureNotice | null>(
    null,
  );
  const handledErrorRef = useRef<unknown>(null);
  // Hard stop on the recovery loop itself. Each auto-reject mints NEW
  // approval ids, so an id set can never bound this: reject → auto-resume →
  // fail → reject again is an unbounded message storm (observed: ~100
  // messages in seconds). After one failed recovery round the loop is
  // disarmed and the next step needs a human send.
  const recoveryRoundsRef = useRef(0);
  useEffect(() => {
    // The recovery routine runs as a local of the effect (the shape
    // harness/sessions.ts uses): the dialog is the routine's report of a
    // failed send, an outcome of synchronizing with an external system,
    // so its setFailureNotice stays - it is not a render sync, and it
    // runs outside the effect body proper, which is what
    // react-hooks/set-state-in-effect asks for.
    const recover = () => {
      if (!error) {
        // A clean turn in between proves the pipeline works again.
        recoveryRoundsRef.current = 0;
        return;
      }
      if (handledErrorRef.current === error) return;
      handledErrorRef.current = error;
      // A stale deferred answer (HTTP 409) means the run being answered
      // already ended, so there is nothing to diagnose and no card to
      // keep open. It must never read as a failure. The SDK's error object
      // does not reliably surface the status code, so the server's own
      // marker is honoured too - a 409 arriving as a bare "network error"
      // is exactly this case.
      if (_is_stale(error)) return;
      if (recoveryRoundsRef.current >= 1) {
        setFailureNotice({
          kind: "recovery",
          detail: `Send keeps failing (${String(error).slice(0, 160)}).`,
          hint: "Automatic recovery stopped after one round — send a new message to try again."});
        return;
      }
      recoveryRoundsRef.current += 1;
      // A parked approval is NEVER answered on the user's behalf. The
      // library's own contract is that an unresolved request ends the run
      // with the request still pending, so a failed send leaves the card
      // exactly where it was: the run owns it, the journal replays it, and
      // the user answers it whenever they choose. Rejecting here is what
      // wrote "The user rejected this call" into the durable record for
      // calls nobody denied - and the model, reading that as a real
      // decision, retried the same call until the pass gave up.
      const pending = uiMessages.some(
        (msg) =>
          msg.role === "assistant" &&
          Array.isArray(msg.parts) &&
          msg.parts.some((p) => {
            const part = p as unknown as { state?: unknown };
            return part.state === "approval-requested";
          }),
      );
      setFailureNotice(
        _is_stale(error)
          ? {
              kind: "recovery",
              detail:
                "That run had already ended, so there was nothing to answer.",
              hint: "Send a message to start a new turn."}
          : pending
            ? {
                kind: "recovery",
                detail:
                  "The connection dropped, but your approval card is still open — " +
                  "the run is parked and waiting for your answer.",
                hint: "Answer the card to continue, or Stop to end the run."}
            : {
                kind: "send",
                detail: String(error).slice(0, 300),
                hint: clientFailureHint(String(error))},
      );
    };
    recover();
  }, [error, uiMessages, clientFailureHint, setFailureNotice]);

  return {
    failureNotice,
    setFailureNotice,
    resetRecovery: () => {}};
}
