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

/* AgentSelector - pick the active agent for the chat session.
 *
 * Mirrors ProviderSelector: reads the agent list + the active selection,
 * and PUTs the choice to /api/agents/active so the next chat turn routes
 * to that agent (the chat agent adopts its persona). The selection is
 * also persisted on the backend session, so the Agents page and the
 * header agree.
 *
 * Both reads are the same SWR keys the Agents page uses, so the header
 * and that page share one cache rather than each fetching their own copy
 * and occasionally disagreeing about which agent is active.
 */

"use client";

import type { AgentInfo } from "@/harness";

import { useEffect } from "react";
import useSWR from "swr";

import {
  ACTIVE_AGENT_KEY,
  CATALOG_KEYS,
  CATALOG_SWR_OPTIONS,
  fetchActiveAgent,
  fetchAgents,
  storeActiveAgent} from "@/lib/backendCatalog";
import { useSessionSelection } from "@/app/hooks/useSessionSelection";

/** AgentSelector - header control for the active agent. */
export default function AgentSelector({
  sessionId}: {
  /** The open conversation, or null for a fresh chat. */
  sessionId: string | null;
}) {
  // One reader for the conversation's recorded choice (see the hook).
  const { selection, record } = useSessionSelection(sessionId);
  // One reader per catalog — the shared keys, so a change made on the
  // Agents page shows up here without a reload.
  const { data: agents = [] } = useSWR<AgentInfo[]>(
    CATALOG_KEYS.agents,
    fetchAgents,
    CATALOG_SWR_OPTIONS,
  );
  const { data: activePayload } = useSWR(ACTIVE_AGENT_KEY, fetchActiveAgent);
  const active = activePayload?.agent ?? null;

  // Mirror the server's answer into localStorage for offline display.
  // Writing an external store rather than state, so an Effect is the
  // right home for it.
  useEffect(() => {
    if (activePayload === undefined) return;
    storeActiveAgent(activePayload.agent);
  }, [activePayload]);

  /**
   * Set the active agent on the backend (and locally).
   *
   * @param name - The chosen agent, or "" to fall back to the default.
   */
  // Which agent the picker shows: the OPEN CONVERSATION's own choice,
  // and nothing else. The process-global pointer is what a fresh chat
  // starts from, never what an open conversation runs under - merging the
  // two showed a mixture after a reload, and the user's pick appeared to
  // have been forgotten.
  // The conversation's recorded agent wins when it names one; without a
  // record the effective agent is the process-global pointer, which is
  // what a fresh chat starts from.
  const shown = selection.agent || active || "";

  const onChange = (name: string) => {
    const next = name === "" ? null : name;
    // Optimistic in the local mirror, then the recorder: ONE writer.
    // The PUT to the process-global pointer went with it - that pointer
    // is what a fresh chat starts from, and a restore overwrites it from
    // the record anyway, so writing it here only ever created a second
    // place that could disagree with this one.
    storeActiveAgent(next);
    void record({ agent: next ?? "" });
  };

  return (
    <select
      aria-label="Active agent"
      className="rounded-md border border-border bg-background px-2 py-1 text-sm"
      id="active-agent"
      name="active-agent"
      title={
        active
          ? `Active agent: ${active} - next message routes to it`
          : "General"
      }
      value={shown}
      onChange={(e) => onChange(e.target.value)}
    >
      <option value="">Default chat agent</option>
      {agents.map((a) => (
        <option
          key={a.name}
          // A native option cannot hold a nested tooltip, so the
          // description rides the option's own title: the picker is one
          // line wide and the description is not.
          title={`${a.name} — ${a.description || "no description"}`}
          value={a.name}
        >
          {a.name}
          {/* A user's own agent is marked as theirs in the picker too,
              not only in the drawer - the two lists should not disagree
              about which agents are whose. */}
          {a.source === "spec" ? " (yours)" : ""}
        </option>
      ))}
    </select>
  );
}
