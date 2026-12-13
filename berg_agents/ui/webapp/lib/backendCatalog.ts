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
 * The backend catalog client - one fetcher per catalog, for the whole app.
 *
 * The app's chrome reads four catalogs from the server: plugins, agents,
 * router stats and the tool list. Each used to fetch the endpoint itself,
 * with its own failure handling and its own copy of the response shape
 * (the plugin descriptor alone was declared three times, with three
 * different field sets). There is now one fetcher per catalog and one
 * type per catalog, keyed by CATALOG_KEYS so every reader shares SWR's
 * cache: five readers of the plugins endpoint cost one request, and every
 * reader sees the same bytes.
 *
 * The fetchers THROW on a failed request instead of answering `[]` or
 * `null`. That distinction is the whole point: SWR keeps the last good
 * `data` and records the failure in `error`, so one unreachable moment
 * never erases what the chrome is already showing. Returning a falsy
 * fallback made every caller's success path indistinguishable from its
 * failure path, and they all applied the fallback as if it were real —
 * clearing the plugin list whenever the backend was merely down.
 *
 * `invalidateCatalog()` is the one mutation hook: a plugin enabled or
 * disabled changes what the catalog reports, so the toggling surfaces
 * revalidate the keys and every reader refetches together.
 */

import type { AgentInfo } from "@/harness";

import { mutate } from "swr";

import { API_BASE } from "@/envConfig";

/** One capability descriptor from /api/plugins. */
export interface PluginCapabilityInfo {
  type: string;
  id?: string;
  name?: string;
  server_type?: string;
  enabled?: boolean;
  sensitive?: boolean;
}

/** The `ui:` block a plugin manifest declares. */
export interface PluginUiDeclaration {
  entry?: string;
  entry_url?: string;
  entry_built?: boolean;
  placement?: string;
  label?: string;
  width?: number;
  /**
   * Tool names whose appearance in a transcript refreshes this surface.
   *
   * A surface that renders data an agent writes through tools it does
   * NOT own needs this: the panel used to refresh off the plugin's own
   * declared tools, which worked while the plan store was a plugin's
   * and went silent once the tools became berg's. The manifest names
   * them so the host stays domain-agnostic.
   */
  refresh_tools?: string[];
}

/** One plugin as /api/plugins reports it. */
export interface PluginInfo {
  id: string;
  name: string;
  version: string;
  state: string;
  description: string;
  tools: string[];
  capabilities: PluginCapabilityInfo[];
  ui?: PluginUiDeclaration | null;
}

/** What the plugins endpoint answers. */
interface PluginsResponse {
  plugins?: PluginInfo[];
}

/**
 * The SWR key for every catalog, so a reader (`useSWR`) and a mutation
 * (`mutate`) name the same entry. Derived from API_BASE rather than
 * spelled out, because callers pass `apiBase` around and a mismatched
 * key would silently split one catalog into two caches.
 */
export const CATALOG_KEYS = {
  plans: `${API_BASE}/api/plans`,
  plugins: `${API_BASE}/api/plugins`,
  agents: `${API_BASE}/api/agents`,
  routerStats: `${API_BASE}/api/router-stats`,
  tools: `${API_BASE}/api/tools`} as const;

/**
 * How often a catalog is re-read on its own, in ms.
 *
 * A catalog is not only changed through the UI: a plugin file is edited
 * on disk, an agent's definition is saved, a new tool registers. Nothing
 * posts an event when that happens, so without a poll the browser keeps
 * serving the list it read at mount until someone reloads. Polling is
 * what closes that gap — the endpoints are cheap, local reads.
 */
export const CATALOG_REFRESH_MS = 15_000;

/**
 * Shared SWR options for every catalog reader: re-poll on the interval,
 * and keep the last good list visible while a re-poll fails (the fetchers
 * throw, so SWR records the error without dropping `data`). Pass this as
 * the third `useSWR` argument so the cadence lives in one place instead
 * of being restated — and drift — at each call site.
 */
export const CATALOG_SWR_OPTIONS = {
  refreshInterval: CATALOG_REFRESH_MS,
  keepPreviousData: true} as const;

/**
 * Revalidate every catalog. Used after a mutation (a plugin toggled, an
 * agent activated) that changes what one of them reports; SWR refetches
 * each key in place, so mounted readers update without a remount.
 */
export function invalidateCatalog(): void {
  for (const key of Object.values(CATALOG_KEYS)) void mutate(key);
}

/**
 * SWR key for the backend's active-agent pointer. It sits beside the
 * catalogs because the Agents page and the header AgentSelector both
 * read and write it — one key, so they can never hold two answers.
 */
export const ACTIVE_AGENT_KEY = `${API_BASE}/api/agents/active`;

/** What /api/agents/active answers. */
export interface ActiveResponse {
  agent: string | null;
}

/**
 * Read the backend's active-agent pointer.
 *
 * @returns The active agent, or null when none is set.
 * @throws When the request fails.
 */
export async function fetchActiveAgent(): Promise<ActiveResponse> {
  const resp = await fetch(ACTIVE_AGENT_KEY);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as { agent?: unknown };
  // A missing or oddly-typed agent is "none active", not a failure.
  return { agent: typeof data.agent === "string" ? data.agent : null };
}

/**
 * What /api/sessions/{id} answers about a session's own selection.
 *
 * The agent and model the CONVERSATION recorded, so opening it again
 * runs what it ran. The model the history already records per message
 * stays the record of what ran; this is the choice.
 */
export interface SessionSelection {
  agent: string;
  model: string;
}

/**
 * The default chat agent's registry id.
 *
 * A CONSTANT because the name changed once (`chat` -> `general`) and a
 * literal left behind stops matching quietly: a badge keyed on the old
 * name renders for nothing, which reads as a feature that never worked.
 * The server's own spelling of this lives in
 * `berg_agents/agent_utilities/agent_card.py`; the two must be renamed
 * together.
 */
export const DEFAULT_AGENT = "general";

/** One agent as the settings drawer lists it. */
export interface AgentModelRow {
  /** Registry id: `general`, `planner`, `implementation`, or a user's own. */
  id: string;
  /** The agent's own name: short, and unique in the roster. */
  name: string;
  /**
   * What the agent IS, in a sentence - shown as a hover tooltip rather
   * than as the row's label, because the label has to fit on one line
   * and identify the row, which a truncated description cannot.
   */
  description?: string;
  /** The model this agent effectively runs on; empty = configured default. */
  model: string;
  /** Where that value came from, so a row can show chosen vs inherited. */
  source: "session" | "config" | "default";
  /**
   * Which KIND of agent this is - a different question from ``source``,
   * which says where the MODEL value came from. ``"builtin"`` is berg's
   * own; ``"spec"`` is a file the user installed.
   */
  origin?: "builtin" | "spec";
  /** The file a spec agent was read from, so the drawer can point at it. */
  spec_path?: string;
}

/** What `GET /api/sessions/{id}/agents` answers, in one read. */
export interface AgentSettings {
  /** The agent this session runs as; "" is the default chat agent. */
  activeAgent: string;
  /** Every agent that exists, with its effective model. */
  agents: AgentModelRow[];
  /** The provider/model catalog the model dropdown searches. */
  models: { name: string; model: string }[];
  /** Whether other agents in this project may message this session. */
  discoverable: boolean;
}

/** Read one conversation's agent settings in a single request. */
export async function fetchAgentSettings(
  sessionId: string,
): Promise<AgentSettings> {
  const resp = await fetch(
    `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}/agents`,
  );
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as {
    active_agent?: unknown;
    agents?: unknown;
    models?: unknown;
    discoverable?: unknown;
  };
  return {
    activeAgent: typeof data.active_agent === "string" ? data.active_agent : "",
    agents: Array.isArray(data.agents) ? (data.agents as AgentModelRow[]) : [],
    models: Array.isArray(data.models)
      ? (data.models as { name: string; model: string }[])
      : [],
    // Absent means accepting, the server's default: a session nobody has
    // been asked has refused nothing.
    discoverable: data.discoverable !== false};
}

/**
 * Record which agent this session runs as, and which model each agent uses.
 *
 * Only the rows that CHANGED are sent: the record merges, so a half left
 * out keeps what the record already holds. An empty model clears that
 * agent's row back to the configured default rather than pinning it to
 * the blank — "not chosen" is a real state worth returning to.
 *
 * @param sessionId - The conversation the choice belongs to.
 * @param change - The agent, the per-agent models, or both.
 */
export async function storeAgentSettings(
  sessionId: string,
  change: {
    activeAgent?: string;
    agents?: Record<string, string>;
    discoverable?: boolean;
  },
): Promise<void> {
  const body: Record<string, unknown> = {};
  if (change.activeAgent !== undefined) {
    body.active_agent = change.activeAgent;
  }
  if (change.agents !== undefined) body.agents = change.agents;
  // Consent rides the same save: omitted leaves the recorded value alone,
  // so changing a model can never re-open or close the session to its peers.
  if (change.discoverable !== undefined) {
    body.discoverable = change.discoverable;
  }
  await fetch(
    `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}/selection`,
    {
      method: "PATCH",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body)},
  );
}

/** Read what a conversation recorded as its own choice. */
export async function fetchSessionSelection(
  sessionId: string,
): Promise<SessionSelection> {
  const resp = await fetch(
    `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}`,
  );
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as {
    session?: { agent?: unknown; model?: unknown };
  };
  const session = data.session ?? {};
  return {
    agent: typeof session.agent === "string" ? session.agent : "",
    model: typeof session.model === "string" ? session.model : ""};
}

/** localStorage key the header reads for offline display. */
const SELECTED_AGENT_KEY = "berg-selected-agent";

/**
 * Mirror the active agent into localStorage for offline display in the
 * header. An external-store write rather than component state, so it
 * belongs in an Effect; a failed read leaves the stored value alone
 * rather than clearing it, so the header still shows the last known
 * agent while the backend is unreachable.
 *
 * @param agent - The active agent, or null to clear the selection.
 */
export function storeActiveAgent(agent: string | null): void {
  try {
    if (agent) localStorage.setItem(SELECTED_AGENT_KEY, agent);
    else localStorage.removeItem(SELECTED_AGENT_KEY);
  } catch {
    // Private-mode storage: selection stays in memory only.
  }
}

/**
 * One native surface as the backend declares it.
 *
 * Berg's own panels are components in this app, so the backend names
 * only what it knows: the id the app looks up, the tool-bar label, and
 * the tool calls whose completion must reload the panel.
 */
export interface NativeSurface {
  id: string;
  label: string;
  refresh_tools: string[];
}

/** What `GET /api/plans` answers. */
export interface PlansInfo {
  /** The project's plan directory, for diagnostics. */
  directory: string;
  /** The plan panel's declaration, or null when the backend offers none. */
  surface: NativeSurface | null;
}

/**
 * Read the plan store's directory and surface declaration.
 *
 * @returns The plan info the backend reports.
 * @throws When the request fails or the payload is not an object.
 */
export async function fetchPlans(): Promise<PlansInfo> {
  const resp = await fetch(CATALOG_KEYS.plans);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as {
    directory?: unknown;
    surface?: unknown;
  };
  const surface = data.surface;
  return {
    directory: typeof data.directory === "string" ? data.directory : "",
    surface:
      surface &&
      typeof surface === "object" &&
      typeof (surface as NativeSurface).id === "string"
        ? {
            id: (surface as NativeSurface).id,
            label:
              typeof (surface as NativeSurface).label === "string"
                ? (surface as NativeSurface).label
                : (surface as NativeSurface).id,
            refresh_tools: Array.isArray(
              (surface as NativeSurface).refresh_tools,
            )
              ? (surface as NativeSurface).refresh_tools
              : []}
        : null};
}

/**
 * Read the plugin catalog.
 *
 * @returns The plugins the backend reports.
 * @throws When the request fails or the payload is not a plugin list.
 */
export async function fetchPlugins(): Promise<PluginInfo[]> {
  const resp = await fetch(CATALOG_KEYS.plugins);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as PluginsResponse;
  if (!Array.isArray(data.plugins)) {
    throw new Error("Malformed /api/plugins payload");
  }
  return data.plugins;
}

/**
 * Read the agent catalog.
 *
 * @returns The agents the backend reports.
 * @throws When the request fails or the payload is not an agent list.
 */
export async function fetchAgents(): Promise<AgentInfo[]> {
  const resp = await fetch(CATALOG_KEYS.agents);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = await resp.json();
  if (!Array.isArray(data)) throw new Error("Malformed /api/agents payload");
  return data as AgentInfo[];
}

/**
 * Read the router stats.
 *
 * @returns The stats payload (shape owned by the backend).
 * @throws When the request fails.
 */
export async function fetchRouterStats(): Promise<unknown> {
  const resp = await fetch(CATALOG_KEYS.routerStats);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  return await resp.json();
}

/** One entry in the tool catalog the slash palette and executor read. */
export interface ToolInfo {
  name: string;
  description: string;
  source: string;
}

/** What the tools endpoint answers. */
interface ToolsResponse {
  tools?: ToolInfo[];
}

/**
 * Read the tool catalog (workspace file tools, run_task, the delegated
 * plan/implement entries).
 *
 * @returns The tools the backend reports.
 * @throws When the request fails or the payload is not a tool list.
 */
export async function fetchTools(): Promise<ToolInfo[]> {
  const resp = await fetch(CATALOG_KEYS.tools);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as ToolsResponse;
  if (!Array.isArray(data.tools))
    throw new Error("Malformed /api/tools payload");
  return data.tools;
}
