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
 * The drawer edits a DRAFT, and the draft is LOCAL STATE rather than the
 * SWR cache. That is not a style choice - it is the difference between
 * saving and silently doing nothing. When the draft lived in the same SWR
 * cache the record was loaded into, `save()` diffed the new value against
 * itself, found every row "unchanged", sent an empty PATCH and returned
 * before the request. The drawer showed the pick; the revalidation that
 * followed wiped it. The server's copy is the baseline to diff against, so
 * it must stay untouched until the record is re-read after a save.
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
 * @returns The draft, a setter per field, and a `save` that writes only
 *   what differs from the record the draft was seeded from.
 */
/**
 * What a draft would write, given the record it was seeded from.
 *
 * Pure on purpose. The bug that made every save a no-op lived in exactly this
 * diff: when the draft and the baseline were the same object - the draft was
 * the SWR cache the record loaded into - every row compared equal, the change
 * set came back empty, and `save` returned before it sent anything. Isolating
 * the diff makes that failure visible instead of something you only discover
 * by pressing Save twenty times.
 *
 * @param draft - The drawer's current draft.
 * @param record - The settings as the server holds them.
 * @returns The rows to write plus the agent and consent changes — each
 *   omitted when there is nothing to send for it.
 */
export function draftChanges(
  draft: AgentSettingsDraft,
  record: {
    activeAgent: string;
    agents: AgentModelRow[];
    discoverable: boolean;
  },
): {
  agents: Record<string, string>;
  activeAgent?: string;
  discoverable?: boolean;
} {
  const agents: Record<string, string> = {};
  for (const row of record.agents) {
    const model = (draft.models[row.id] ?? "").trim();
    if (model !== (row.model ?? "")) {
      agents[row.id] = model;
    }
  }
  const activeAgentChanged = draft.activeAgent !== record.activeAgent;
  const discoverableChanged = draft.discoverable !== record.discoverable;
  return {
    agents,
    ...(activeAgentChanged ? { activeAgent: draft.activeAgent } : {}),
    ...(discoverableChanged ? { discoverable: draft.discoverable } : {})};
}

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
  /** Write only what changed, then re-seed the draft from the record. */
  save: () => Promise<void>;
} {
  const current = sessionId ?? "";
  // The record as the SERVER holds it, and the baseline every save diffs
  // against. Nothing else writes it.
  const { data, error, mutate } = useSWR(
    current ? ["agent-settings", current] : null,
    () => fetchAgentSettings(current),
  );

  const [draft, setDraft] = React.useState<AgentSettingsDraft>(EMPTY);
  const [saving, setSaving] = React.useState(false);
  // The session the draft was seeded from, so switching conversations
  // re-seeds instead of leaving the previous one's edits on screen.
  const [seeded, setSeeded] = React.useState("");

  // Seeding from fetched data is an ADJUSTMENT during render, not an effect:
  // React's own pattern for "derive local state when a source changes". It
  // also means switching conversations re-seeds synchronously, so the
  // previous conversation's unsaved edits never paint for a frame.
  if (data && seeded !== current) {
    setSeeded(current);
    setDraft(toDraft(data));
  }

  return {
    draft,
    error: error ?? null,
    saving,
    setModel: (agentId, model) => {
      setDraft((prev) => ({
        ...prev,
        models: { ...prev.models, [agentId]: model }}));
    },
    setActiveAgent: (agentId) => {
      setDraft((prev) => ({ ...prev, activeAgent: agentId }));
    },
    setDiscoverable: (discoverable) => {
      setDraft((prev) => ({ ...prev, discoverable }));
    },
    save: async () => {
      if (!current || !data) return;
      const change = draftChanges(draft, data);
      if (
        Object.keys(change.agents).length === 0 &&
        change.activeAgent === undefined &&
        change.discoverable === undefined
      ) {
        return;
      }
      setSaving(true);
      try {
        await storeAgentSettings(current, change);
        // Re-read the record: what it holds is the truth the next turn runs
        // under, so the drawer shows what was SAVED rather than what was
        // asked for - and the draft re-seeds from it, or a rejected row
        // would stay on screen looking saved.
        const saved = await mutate();
        const fresh = Array.isArray(saved) ? saved[0] : undefined;
        if (fresh) {
          setDraft(toDraft(fresh));
        }
      } finally {
        setSaving(false);
      }
    }};
}
