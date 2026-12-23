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

/* ModelSelector - the prompt input's agent and model pickers, as one control pair.
 *
 * Follows the shadcn/ui Model Selector pattern
 * (ui.shadcn.com/docs/ai-elements/aria/model-selector): two dropdown menus
 * built on DropdownMenu, rendered as InputGroupButtons in the prompt
 * input's bottom addon - one picking which agent this conversation talks
 * as, the other picking the model that agent runs on, grouped by provider.
 * Menus open upward (placement="top start"): the input is pinned to the
 * bottom of the window, so a downward menu would leave the viewport.
 *
 * The semantics are the ones the separate AgentSelector and ProviderSelector
 * carried, merged into one component living where a message is composed
 * instead of in the header: the agent pick writes this conversation's
 * recorded agent, the model pick writes this conversation's model row for
 * the agent it runs as (through the same session-selection writer the
 * settings drawer uses). The drawer in the sidebar remains the place for
 * per-agent rows for every agent; this is the quick switch for the
 * conversation at hand.
 */

"use client";

import type { AgentInfo } from "@/harness";
import type { ActiveProviderState, ProviderItem } from "../actions/providers";

import { useEffect, useMemo, useState } from "react";
import useSWR, { mutate } from "swr";
import { RiArrowDownSLine } from "@remixicon/react";

import { getProviderData, switchProvider } from "../actions/providers";

import { useSessionSelection } from "@/app/hooks/useSessionSelection";
import {
  ACTIVE_AGENT_KEY,
  CATALOG_KEYS,
  CATALOG_SWR_OPTIONS,
  fetchActiveAgent,
  fetchAgents,
  storeActiveAgent} from "@/lib/backendCatalog";
import {
  DropdownMenu,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger} from "@/components/ui/dropdown-menu";
import { InputGroupButton } from "@/components/ui/input-group";
import { Spinner } from "@/components/ui/spinner";

const PROVIDERS_KEY = "berg/providers";

interface ProviderData {
  providers: ProviderItem[];
  active: ActiveProviderState | null;
}

async function fetchProviderData(): Promise<ProviderData> {
  const data = await getProviderData();
  return {
    providers: data.providers ?? [],
    active: data.active ?? null};
}

/** The header's quick agent + model switcher. */
export default function ModelSelector({
  sessionId}: {
  /** The open conversation, or null for a fresh chat. */
  sessionId: string | null;
}) {
  const { selection, record } = useSessionSelection(sessionId);
  const { data: agents = [] } = useSWR<AgentInfo[]>(
    CATALOG_KEYS.agents,
    fetchAgents,
    CATALOG_SWR_OPTIONS,
  );
  const { data: activePayload } = useSWR(ACTIVE_AGENT_KEY, fetchActiveAgent);
  const { data: providerData, error: providerError } = useSWR<ProviderData>(
    PROVIDERS_KEY,
    fetchProviderData,
    CATALOG_SWR_OPTIONS,
  );
  const active = activePayload?.agent ?? null;

  const [isSwitching, setIsSwitching] = useState(false);
  const [switchedTo, setSwitchedTo] = useState<ActiveProviderState | null>(
    null,
  );
  const [errorText, setErrorText] = useState<string | null>(null);

  // Mirror the server's active agent into localStorage for offline display,
  // as AgentSelector did. Writing an external store, so an Effect is the
  // right home for it.
  useEffect(() => {
    if (activePayload === undefined) return;
    storeActiveAgent(activePayload.agent);
  }, [activePayload]);

  useEffect(() => {
    if (!errorText) return;
    const timer = setTimeout(() => setErrorText(null), 4000);
    return () => clearTimeout(timer);
  }, [errorText]);

  const providers = useMemo(
    () => providerData?.providers ?? [],
    [providerData],
  );
  const activeProvider = switchedTo ?? providerData?.active ?? null;

  // Which agent the picker shows: this conversation's own recorded choice,
  // falling back to the process-global pointer a fresh chat starts from.
  const shownAgent = selection.agent || active || "";
  const shownAgentLabel =
    agents.find((a) => a.name === shownAgent)?.name ||
    shownAgent ||
    "Default agent";

  // What the open conversation runs on: its recorded model wins, otherwise
  // the process-global selection it starts from.
  const shownModel = selection.model || activeProvider?.model || "";
  const shownModelLabel = shownModel
    ? `${activeProvider?.provider ?? ""} (${shownModel})`.replace(/^\(/, "")
    : "Select model";

  const selectedModelKey =
    activeProvider && shownModel
      ? `${activeProvider.provider}:${shownModel}`
      : null;

  // Models grouped under their provider's own heading, so a long catalog
  // reads as providers with their models rather than one flat list.
  const modelsByProvider = useMemo(() => {
    const groups = new Map<string, ProviderItem[]>();
    for (const p of providers) {
      const list = groups.get(p.name) ?? [];
      list.push(p);
      groups.set(p.name, list);
    }
    return [...groups.entries()];
  }, [providers]);

  const handleAgentChange = (name: string) => {
    const next = name === "" ? null : name;
    storeActiveAgent(next);
    void record({ agent: next ?? "" });
  };

  const handleSwitch = async (provider: string, model: string) => {
    if (
      provider === activeProvider?.provider &&
      model === activeProvider?.model
    ) {
      return;
    }
    setIsSwitching(true);
    try {
      const result = await switchProvider(provider, model);
      if (result.success) {
        const newState = result.active || { provider, model };
        // This conversation's row for the agent it runs as: the one writer
        // the settings drawer also uses.
        void record({
          agents: { [activePayload?.agent || selection.agent || ""]: model }});
        setSwitchedTo(newState);
        void mutate(
          PROVIDERS_KEY,
          (prev: ProviderData | undefined) =>
            prev ? { ...prev, active: newState } : prev,
          { revalidate: false },
        );
      } else {
        setErrorText(`Failed to switch: ${result.error || "unknown error"}`);
      }
    } catch (err) {
      const detail = err instanceof Error ? err.message : "Network error";
      setErrorText(`Error switching provider: ${detail}`);
    } finally {
      setIsSwitching(false);
    }
  };

  const firstKey = (keys: unknown): string => {
    if (keys instanceof Set) {
      const [first] = [...keys];
      return first == null ? "" : String(first);
    }
    return "";
  };

  return (
    <div className="flex items-center gap-1">
      {/* Which agent this conversation talks as. Rendered for the prompt
          input's bottom addon (the Model Selector pattern), so the
          triggers are InputGroupButtons, not header selects. */}
      <DropdownMenuTrigger>
        <InputGroupButton
          aria-label="Active agent"
          className="max-w-44"
          size="sm"
        >
          <span className="truncate">{shownAgentLabel}</span>
          <RiArrowDownSLine aria-hidden="true" className="size-3.5 shrink-0" />
        </InputGroupButton>
        <DropdownMenu
          disallowEmptySelection
          className="min-w-56"
          placement="top start"
          selectedKeys={shownAgent ? [shownAgent] : []}
          selectionMode="single"
          onSelectionChange={(keys) => handleAgentChange(firstKey(keys))}
        >
          <DropdownMenuGroup>
            <DropdownMenuLabel>Agent</DropdownMenuLabel>
            {agents.map((a) => (
              <DropdownMenuItem key={a.name} id={a.name} textValue={a.name}>
                {a.name}
                {a.source === "spec" ? " (yours)" : ""}
              </DropdownMenuItem>
            ))}
          </DropdownMenuGroup>
        </DropdownMenu>
      </DropdownMenuTrigger>

      {/* The model that agent runs on, grouped by provider. */}
      <DropdownMenuTrigger>
        <InputGroupButton
          aria-label="Model"
          className="max-w-60"
          isDisabled={isSwitching || providers.length === 0}
          size="sm"
        >
          <span className="truncate">
            {providers.length === 0
              ? providerError
                ? "No providers"
                : "Loading models…"
              : shownModelLabel}
          </span>
          <RiArrowDownSLine aria-hidden="true" className="size-3.5 shrink-0" />
        </InputGroupButton>
        <DropdownMenu
          disallowEmptySelection
          className="min-w-64"
          placement="top start"
          selectedKeys={selectedModelKey ? [selectedModelKey] : []}
          selectionMode="single"
          onSelectionChange={(keys) => {
            const val = firstKey(keys);
            const colon = val.indexOf(":");
            if (colon === -1) return;
            void handleSwitch(val.slice(0, colon), val.slice(colon + 1));
          }}
        >
          {modelsByProvider.map(([provider, models]) => (
            <DropdownMenuGroup key={provider}>
              <DropdownMenuLabel>{provider}</DropdownMenuLabel>
              {models.map((p, idx) => (
                <DropdownMenuItem
                  key={`${p.name}-${p.model}-${idx}`}
                  id={`${p.name}:${p.model}`}
                  textValue={`${p.name} (${p.model})`}
                >
                  {p.model}
                </DropdownMenuItem>
              ))}
            </DropdownMenuGroup>
          ))}
        </DropdownMenu>
      </DropdownMenuTrigger>

      {isSwitching && (
        <span className="flex items-center gap-1 text-xs text-muted-foreground">
          <Spinner />
          Switching…
        </span>
      )}

      {errorText && (
        <span
          className="max-w-56 truncate text-xs text-destructive"
          role="alert"
          title={errorText}
        >
          {errorText}
        </span>
      )}
    </div>
  );
}
