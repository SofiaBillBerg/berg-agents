/*
 * A conversation's own agent and model.
 *
 * The chat's pickers used to write one process-global choice, so a
 * conversation ran whatever the last chat happened to select. The choice
 * is the session's: it rides the conversation record, and opening the
 * session again — from history, a link, a fork — runs what it ran and
 * shows it in the pickers.
 *
 * The model the run records per message stays the record of what RAN;
 * this is the choice, and the two differ only between a pick and the
 * next turn.
 */

"use client";

import useSWR from "swr";

import {
  fetchSessionSelection,
  storeSessionSelection} from "@/lib/backendCatalog";

/** What a conversation recorded as its own choice. */
export interface SessionSelectionState {
  /** Registry name, or "" for the default chat agent. */
  agent: string;
  /** Model id the picker names, or "" for the configured default. */
  model: string;
}

const EMPTY: SessionSelectionState = { agent: "", model: "" };

/**
 * One conversation's recorded choice, and the writer for it.
 *
 * The session id arrives as a prop because it is React state the App
 * already holds. Reading a mutable global during render gave the hook a
 * value it cannot see change, so a restore left the pickers showing the
 * previous conversation's choice.
 *
 * @param sessionId - The open conversation, or null for a fresh chat.
 * @returns The recorded choice (empty before one loads, or with no
 *   session) and a `record` that writes only the half changed.
 */
export function useSessionSelection(sessionId: string | null): {
  selection: SessionSelectionState;
  record: (change: Partial<SessionSelectionState>) => Promise<void>;
  sessionId: string;
} {
  const current = sessionId ?? "";

  const { data, mutate } = useSWR(
    current ? ["session-selection", current] : null,
    () => fetchSessionSelection(current),
  );

  const selection = data ?? EMPTY;

  /**
   * Record one half of the choice, leaving the other as recorded.
   *
   * Only the half that changed is sent, and the record fills in the
   * rest: merging on the client would race the read, and an unloaded
   * cache would clear the half it had not seen yet.
   *
   * @param change - The half to change: the agent or the model.
   */
  const record = async (
    change: Partial<SessionSelectionState>,
  ): Promise<void> => {
    if (!current) return;
    await storeSessionSelection(current, change);
    await mutate();
  };

  return { selection, record, sessionId: current };
}
