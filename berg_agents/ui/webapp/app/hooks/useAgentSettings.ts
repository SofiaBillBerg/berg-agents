/*
 * A conversation's agent settings: which agent it runs as, and the model
 * each agent in the tree runs on.
 *
 * These are two different choices, and they are kept apart on purpose.
 * `activeAgent` says which brain this conversation talks as. `agents`
 * says which model each brain uses. You switch agent when you want a
 * different brain for the work; you switch a model when a brain is too
 * slow or too weak. Mixing them would let a model edit change the live
 * agent by accident.
 *
 * The drawer edits a DRAFT and writes only what changed, because the
 * record merges: a row left alone keeps what the record holds, and an
 * empty value clears a row back to the configured default. Sending the
 * whole map instead would clear every row the drawer never showed.
 */

"use client";

import * as React from "react";
import useSWR from "swr";

import {
  fetchAgentSettings,
  storeAgentSettings,
  type AgentModelRow} from "@/lib/backendCatalog";

/** An empty draft row, before the server answers. */
const EMPTY_ROWS: AgentModelRow[] = [];

export interface AgentSettingsDraft {
  /** Agent this session runs as; "" is the default chat agent. */
  activeAgent: string;
  /** Editable agent id -> model, "" meaning the configured default. */
  models: Record<string, string>;
  /** The loaded rows, so the drawer can show what each one is. */
  rows: AgentModelRow[];
  /** The catalog the dropdown searches. */
  catalog: { name: string; model: string }[];
  /** Whether other agents in this project may message this session. */
  discoverable: boolean;
}

const EMPTY: AgentSettingsDraft = {
  activeAgent: "",
  models: {},
  rows: EMPTY_ROWS,
  catalog: [],
  discoverable: true};

function toDraft(data: {
  activeAgent: string;
  agents: AgentModelRow[];
  models: { name: string; model: string }[];
  discoverable: boolean;
}): AgentSettingsDraft {
  return {
    activeAgent: data.activeAgent,
    models: Object.fromEntries(data.agents.map((row) => [row.id, row.model])),
    rows: data.agents,
    catalog: data.models,
    discoverable: data.discoverable};
}

/**
 * One conversation's agent settings, with the writer for them.
 *
 * @param sessionId - The open conversation, or null for a fresh chat.
 * @returns The loaded settings, a setter for one row, and a `save` that
 *   writes only the rows that differ from the record.
 */
export function useAgentSettings(sessionId: string | null): {
  draft: AgentSettingsDraft;
  error: Error | null;
  saving: boolean;
  /** Set one agent's model in the draft. Empty restores the default. */
  setModel: (agentId: string, model: string) => void;
  /** Point this conversation at another agent. */
  setActiveAgent: (agentId: string) => void;
  /** Open or close this session to other agents' messages. */
  setDiscoverable: (discoverable: boolean) => void;
  /** Write only what changed, then refresh what the record holds. */
  save: () => Promise<void>;
} {
  const current = sessionId ?? "";
  const { data, error, mutate } = useSWR(
    current ? ["agent-settings", current] : null,
    () => fetchAgentSettings(current),
  );

  // The draft is derived per render rather than held in state: SWR is the
  // source of truth, and a second copy would drift from it the moment
  // another writer moved the record.
  const [saving, setSaving] = React.useState(false);

  // The draft is derived per render rather than held in state: SWR is the
  // source of truth, and a second copy would drift from it the moment
  // another writer moved the record.
  const draft = data ? toDraft(data) : EMPTY;

  return {
    draft,
    error: error ?? null,
    saving,
    setModel: (agentId, model) => {
      void mutate(
        (prev: typeof data) =>
          prev
            ? {
                ...prev,
                agents: prev.agents.map((row) =>
                  row.id === agentId
                    ? { ...row, model, source: "session" as const }
                    : row,
                )}
            : prev,
        { revalidate: false },
      );
    },
    setActiveAgent: (agentId) => {
      void mutate(
        (prev: typeof data) =>
          prev ? { ...prev, activeAgent: agentId } : prev,
        { revalidate: false },
      );
    },
    setDiscoverable: (discoverable) => {
      void mutate(
        (prev: typeof data) => (prev ? { ...prev, discoverable } : prev),
        { revalidate: false },
      );
    },
    save: async () => {
      if (!current || !data) return;
      const changed: Record<string, string> = {};
      for (const row of data.agents) {
        const model = (draft.models[row.id] ?? "").trim();
        if (model !== (row.model ?? "")) {
          changed[row.id] = model;
        }
      }
      const agentChanged = draft.activeAgent !== data.activeAgent;
      const consentChanged = draft.discoverable !== data.discoverable;
      if (
        Object.keys(changed).length === 0 &&
        !agentChanged &&
        !consentChanged
      ) {
        return;
      }
      setSaving(true);
      try {
        await storeAgentSettings(current, {
          ...(agentChanged ? { activeAgent: draft.activeAgent } : {}),
          ...(consentChanged ? { discoverable: draft.discoverable } : {}),
          agents: changed});
        // Re-read the record: what it holds is the truth the next turn
        // runs under, so the drawer shows what was saved rather than
        // what was asked for.
        await mutate();
      } finally {
        setSaving(false);
      }
    }};
}
