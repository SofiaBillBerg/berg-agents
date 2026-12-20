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
 * The run watch - knowing what a run did, from any tab.
 *
 * A run can outlive this tab (reload, tab switch, second browser) - or
 * start in one while this tab sits idle. This module is how the client
 * keeps up: it samples the server's run status, follows a live run by
 * subscribing to its journal replay, and accounts for a settled run
 * exactly once per tab.
 *
 * The fingerprint is the heart of it: a settled run is identified by
 * boot|generation|outcome|detail. boot is the server process identity -
 * generation restarts with the process, so without boot a fresh
 * process's run #1 could collide with an already-handled run #1 of the
 * previous process and be missed.
 *
 * Two effects, one vocabulary:
 * - the watch: follows live runs, accounts for settled ones, and never
 *   pops a modal for a run this browser never saw (a failure that aged
 *   in before the tab loaded is history - the transcript already carries
 *   the durable ❌ note). A run this tab started that vanishes with
 *   neither result nor failure draws the turn-ended notice - the live
 *   messages stay exactly as they streamed, nothing is replaced;
 * - the sent-run check: a run THIS client sent failed in a way the wire
 *   cannot show (a failed run streams its failure text and then closes
 *   the SSE stream cleanly), so the outcome is read once on the
 *   streaming→idle transition.
 */

import { useEffect, useRef } from "react";

/** How often the watch samples a live run (it is following it). */
const FOLLOW_POLL_LIVE_MS = 3000;
/** How often it samples an idle session (it must notice a new run). */
const FOLLOW_POLL_IDLE_MS = 15000;

/**
 * Whether a settled run should be adopted WITHOUT acting on it.
 *
 * True only when this tab neither followed the run nor started it: a
 * failure that aged in before the tab loaded is history, the transcript
 * already carries the durable note, and a load must never pop a modal for
 * a run this browser never watched.
 *
 * A run THIS tab started must never be adopted silently, even when the
 * server never reported it live - a capability error, an unsupported tool
 * or an unresolvable model raises before the first model request, so a
 * turn can fail without `live` ever being observed. Without the
 * `startedRun` term, such a failure was swallowed here: no dialog, no
 * reload, and a sent message that simply vanished.
 *
 * @param known - The settled run this tab last accounted for, if any.
 * @param isFollowing - Whether this tab is subscribed to a live run.
 * @param startedRun - Whether this tab started a run not yet accounted for.
 * @returns True when the settled run is history rather than news.
 */
export function shouldAdoptSilently(
  known: { session: string; fingerprint: string } | null,
  isFollowing: boolean,
  startedRun: boolean,
): boolean {
  return known === null && !isFollowing && !startedRun;
}

/** The run status as the server sends it, untyped. */
interface RunStatusPayload {
  live?: unknown;
  boot?: unknown;
  generation?: unknown;
  state?: unknown;
  detail?: unknown;
  outcome?: unknown;
  hint?: unknown;
}

/** What a settled run means to this tab, once the shapes agree. */
interface SettledRun {
  /** Identifies the settled run, so one is reported once. */
  fingerprint: string;
  /** Whether the run failed, which is what the dialog reports. */
  failed: boolean;
  /** The server's own reason, verbatim and in full. */
  detail: string;
  /** The server's recovery hint when it offers one. */
  hint?: string;
}

/**
 * Read a settled run out of the server's status payload.
 *
 * Two fields name the same thing on two layers, and only one of them was
 * read: the server answers `state: "failed"` as a string AND an
 * `outcome` object (`{kind, detail, success}`). The watch compared
 * `outcome` against the string "failed", so every object read as null
 * and a failed run looked EXACTLY like an idle one — no dialog, no
 * transcript reload, and the user was shown nothing about a turn that
 * had died with a reason. The failure was in the record and unreadable.
 *
 * `null` means nothing settled here: an idle-clean session, or one whose
 * run has left the journal grace window.
 *
 * @param status - The parsed status payload.
 * @returns The settled run, or null when none is readable.
 */
function readSettledRun(status: RunStatusPayload): SettledRun | null {
  const generation =
    typeof status.generation === "number" ? status.generation : 0;
  const state = typeof status.state === "string" ? status.state : "";
  const outcome = status.outcome;
  const outcomeSuccess =
    typeof outcome === "object" && outcome !== null
      ? (outcome as { success?: unknown }).success
      : undefined;
  const outcomeDetail =
    typeof outcome === "object" && outcome !== null
      ? (outcome as { detail?: unknown }).detail
      : undefined;
  const detail =
    (typeof status.detail === "string" && status.detail) ||
    (typeof outcomeDetail === "string" && outcomeDetail) ||
    "";
  // A settled run is either named by its state or by an outcome object.
  const settled =
    Boolean(state && state !== "running" && state !== "waiting") ||
    outcomeSuccess === true ||
    outcomeSuccess === false;
  if (generation === 0 && !state && !settled) {
    return null;
  }
  if (!settled) {
    return null;
  }
  const hint =
    typeof status.hint === "string" && status.hint ? status.hint : undefined;
  return {
    fingerprint: [
      String(status.boot ?? ""),
      String(status.generation ?? ""),
      state || (outcomeSuccess === false ? "failed" : "done"),
      detail.slice(0, 160)].join("|"),
    failed: state === "failed" || outcomeSuccess === false,
    detail,
    hint};
}

/** What the hook needs from the chat hook's own render. */
export interface UseRunWatchDeps {
  /** Active session id, or null when none is adopted yet. */
  sessionId: string | null;
  /** Whether a run is streaming right now. */
  isStreaming: boolean;
  /** Base URL of the Berg Agents API. */
  apiBase: string;
  /** Subscribe to a live run's journal (AI SDK resume stream). */
  resumeStream: () => Promise<unknown>;
  /** Reload a session's transcript from the server. */
  reloadSession: (id: string) => Promise<unknown>;
  /** Report a failed run or an ended turn (the failure dialog). */
  setFailureNotice: (notice: {
    kind: "run" | "ended";
    detail: string;
    hint?: string;
  }) => void;
  /** Clear the steering strip when the run it belonged to ends. */
  setPendingSteering: (texts: string[]) => void;
}

/** What the hook hands back to the chat hook. */
export interface RunWatch {
  /** Drop the follow state: nothing is being followed any more. */
  stopFollowing: () => void;
}

/**
 * Follow and account for the session's runs.
 *
 * @param deps - Session, streaming state, API base and the three
 *     channels back into the chat hook.
 * @returns The one action the chat hook needs: drop the follow state
 *     (an explicit Stop ends the run for good).
 */
export function useRunWatch(deps: UseRunWatchDeps): RunWatch {
  const {
    sessionId,
    isStreaming,
    apiBase,
    resumeStream,
    reloadSession,
    setFailureNotice,
    setPendingSteering} = deps;

  // Whether this client is currently subscribed to a run it did not start
  // (after a reload, a tab switch, or a second browser).
  const isFollowingRef = useRef(false);
  // Whether THIS tab started a run that has not been accounted for yet.
  // Set from the moment its send begins streaming, cleared once the watch
  // has handled the run it produced.
  //
  // It exists because a turn can fail before the server ever reports the
  // run live - the model request is what makes a run "live", and a
  // capability error, an unsupported tool or a bad model raises before
  // that. Such a run leaves no `live` observation behind, so
  // `isFollowingRef` stays false, and the watch's "predates this tab's
  // watch" branch then adopts a failure THIS TAB JUST CAUSED as history:
  // silently, with no dialog and no reload. The send is the fact that
  // distinguishes the two, and only this tab knows it.
  const startedRunRef = useRef(false);
  useEffect(() => {
    if (isStreaming) startedRunRef.current = true;
  }, [isStreaming]);
  // Consecutive observations of "the run this tab started is gone with
  // no outcome readable". The turn-ended notice fires only on the
  // second: a status read in the gap between a run ending and its
  // outcome landing would otherwise report a normal turn as ended.
  const vanishedRef = useRef(0);
  // The last settled run this tab has accounted for (reloaded its
  // transcript, reported its failure once): a session key plus a
  // fingerprint of the settled status. ``null`` means the tab has not
  // looked yet; ``fingerprint: ""`` means it has looked and the session
  // was idle-clean at that moment, so any settled run seen later is
  // unambiguously news.
  const settledRunRef = useRef<{ session: string; fingerprint: string } | null>(
    null,
  );

  // A run can outlive this tab (reload, tab switch, second browser) — or
  // start in one while this tab sits idle. While the server reports a
  // run live, this client stays subscribed to it at a tight cadence;
  // when it is not live the watch does NOT stop — it keeps re-asking at
  // a wider cadence, so a run opened in another tab is noticed within
  // one idle poll, and one that started and settled entirely between
  // two polls is still caught: a finished run stays readable for the
  // journal grace window (JOURNAL_GRACE_SECONDS), and its settled
  // status is fingerprinted (boot|generation|outcome|detail). boot is
  // the server process identity — generation restarts with the process,
  // so without boot a fresh process's run #1 could collide with an
  // already-handled run #1 of the previous process and be missed.
  //
  // A settled run is handled exactly once per tab: reload the saved
  // turn, and if it failed open the dialog. The one exception is a
  // settled run that predates this tab's watch of the session — seen on
  // the very first poll, with the tab not following anything — which is
  // adopted silently: a failure that aged in before the tab loaded is
  // history, the transcript already carries the durable ❌ note, and a
  // load must never pop a modal for a run this browser never watched.
  useEffect(() => {
    if (!sessionId || isStreaming) return;
    // A session switch must not inherit the previous session's watch
    // memory: this tab has not watched anything in the new session yet.
    if (settledRunRef.current && settledRunRef.current.session !== sessionId) {
      settledRunRef.current = null;
      isFollowingRef.current = false;
      startedRunRef.current = false;
      vanishedRef.current = 0;
    }
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const watch = async () => {
      if (cancelled) return;
      let sawLive = false;
      try {
        const resp = await fetch(
          `${apiBase}/api/chat/status?session=${encodeURIComponent(sessionId)}`,
        );
        if (cancelled) return;
        if (resp.ok) {
          const status = (await resp.json()) as {
            live?: unknown;
            boot?: unknown;
            generation?: unknown;
            state?: unknown;
            outcome?: unknown;
            detail?: unknown;
            hint?: unknown;
          };
          if (cancelled) return;
          if (status.live === true) {
            // The GET stream replays the run's journal from the
            // start, so the turn rebuilds exactly as it happened.
            // A follow that fails must not strand the page: the run
            // is still live, so the next watch subscribes again.
            isFollowingRef.current = true;
            sawLive = true;
            void resumeStream().catch(() => {
              // A run can end in the instant between the status
              // check and the subscribe. The backend answers that
              // with 204 ("nothing to follow"), which is not an
              // error; anything else is retried by the next watch,
              // and the saved transcript is the fallback either way.
            });
          } else {
            // Not live. Two shapes reach here: plain idle (the run
            // was pruned, or none settled in this server process) or
            // a settled run still inside the journal grace window,
            // which carries an outcome.
            const generation =
              typeof status.generation === "number" ? status.generation : 0;
            const settled = readSettledRun(status);
            const state = typeof status.state === "string" ? status.state : "";
            // A run still going on the server (or parked for an answer)
            // is not gone: the watch follows it, or the park's own
            // surfaces hold it.
            const stillGoing = state === "running" || state === "waiting";
            // The run THIS tab started has vanished: no live run, no
            // settled outcome - the stream ended with neither result nor
            // failure frame, and the server has nothing more to say about
            // it. The live messages are left exactly as they are (the
            // record may not hold the turn, and a reload would replace
            // what streamed live); once the vanishing is confirmed twice,
            // the user is told.
            const startedButGone =
              startedRunRef.current &&
              !isFollowingRef.current &&
              !stillGoing &&
              settled === null;
            if (!startedButGone) vanishedRef.current = 0;
            if (startedButGone) {
              vanishedRef.current += 1;
              if (vanishedRef.current >= 2) {
                startedRunRef.current = false;
                vanishedRef.current = 0;
                setPendingSteering([]);
                setFailureNotice({
                  kind: "ended",
                  detail: "Message saved — retry resends your message."});
              }
            } else if (generation === 0 && settled === null) {
              if (isFollowingRef.current) {
                // A followed run whose settled status is gone
                // entirely: a throttled background tab slept
                // through the whole grace window. Reload the
                // transcript it missed. A run this tab started
                // (when both flags are set) is accounted for by
                // this reload, exactly like the settled path
                // below.
                isFollowingRef.current = false;
                startedRunRef.current = false;
                setPendingSteering([]);
                await reloadSession(sessionId);
              } else if (settledRunRef.current === null) {
                // First look at a session with nothing settled:
                // prime the sentinel so any run that settles
                // while this tab is open is unmistakably new.
                settledRunRef.current = {
                  session: sessionId,
                  fingerprint: ""};
              }
            } else if (settled !== null) {
              // A run's settled fingerprint.
              const fingerprint = settled.fingerprint;
              const known = settledRunRef.current;
              if (
                shouldAdoptSilently(
                  known,
                  isFollowingRef.current,
                  startedRunRef.current,
                )
              ) {
                // The settled run predates this tab's watch of
                // the session — adopt it without acting. The run this
                // tab started has now been accounted for either way.
                settledRunRef.current = {
                  session: sessionId,
                  fingerprint};
                startedRunRef.current = false;
              } else if (
                known === null ||
                known.session !== sessionId ||
                known.fingerprint !== fingerprint
              ) {
                // A settled run this tab has not accounted for:
                // it either followed it to the end or the whole
                // run happened between two polls. Take the
                // server's saved turn as the transcript of what
                // happened — that turn is also where an unread
                // steer now lives, so the strip empties with
                // the run it belonged to. A failure is reported
                // once, here: the journal's failure text is the
                // record, the dialog is the read-me-once
                // notice, and the hint comes from the server
                // (one hint logic, never copied here).
                if (isFollowingRef.current) {
                  isFollowingRef.current = false;
                  setPendingSteering([]);
                }
                startedRunRef.current = false;
                await reloadSession(sessionId);
                if (!cancelled) {
                  settledRunRef.current = {
                    session: sessionId,
                    fingerprint};
                  if (settled.failed) {
                    setFailureNotice({
                      kind: "run",
                      detail: settled.detail,
                      hint: settled.hint});
                  }
                }
              }
            }
          }
        }
      } catch {
        // Backend unreachable - the next watch retries.
      }
      // Only re-arm while something is unaccounted for: a run being
      // followed, or one this tab started that has not settled yet. An
      // idle settled session polls nothing — the SSE stream carries
      // live transitions now.
      if (!cancelled && (isFollowingRef.current || startedRunRef.current)) {
        // A first vanishing sighting re-polls at the live cadence: the
        // confirming look comes quickly, and a run that settles (or a
        // status read that recovers) is caught before it can age into
        // the notice.
        timer = setTimeout(
          () => void watch(),
          vanishedRef.current > 0 || sawLive
            ? FOLLOW_POLL_LIVE_MS
            : FOLLOW_POLL_IDLE_MS,
        );
      }
    };
    void watch();
    // Coming back to the tab is the one moment the server's news is
    // worth a check even when nothing was following: a run may have
    // started and settled while the tab was parked.
    const onVisible = () => {
      if (document.visibilityState === "visible") void watch();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      cancelled = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [
    sessionId,
    isStreaming,
    apiBase,
    resumeStream,
    reloadSession,
    setFailureNotice,
    setPendingSteering]);

  // When a run this client SENT ends, check how it ended. A failed run
  // streams its failure text and then closes the SSE stream "cleanly" -
  // the wire never errors - so the browser's own turn can only learn the
  // outcome from the run's status. Without this check the failure would
  // ride the journal text alone and never open the dialog.
  // Fires on the streaming→idle transition only: an old failure seen on
  // mount never pops a modal for a run this browser never watched.
  const ranHereRef = useRef(false);
  useEffect(() => {
    if (isStreaming) {
      ranHereRef.current = true;
      return;
    }
    if (!ranHereRef.current || !sessionId) return;
    ranHereRef.current = false;
    let cancelled = false;
    void (async () => {
      try {
        const resp = await fetch(
          `${apiBase}/api/chat/status?session=${encodeURIComponent(sessionId)}`,
        );
        if (!resp.ok || cancelled) return;
        const s = (await resp.json()) as RunStatusPayload;
        const settled = readSettledRun(s);
        // The string comparison this used to make (`outcome !== "failed"`)
        // never matched the OBJECT the server sends, so a run this very
        // client sent could fail with a full reason and say nothing.
        if (cancelled || settled === null || !settled.failed) return;
        setFailureNotice({
          kind: "run",
          detail: settled.detail,
          hint: settled.hint});
      } catch {
        // Status unreachable - the journal text in the transcript
        // is the durable record; the dialog is the transient notice.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [isStreaming, sessionId, apiBase, setFailureNotice]);

  return {
    stopFollowing: () => {
      isFollowingRef.current = false;
    }};
}
