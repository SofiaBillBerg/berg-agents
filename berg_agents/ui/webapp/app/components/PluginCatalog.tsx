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
 * along with this program.  If not, see <https://www.gnu.org/licenses/agpl-3.0.html>.
 */
"use client";

import type { PluginInfo } from "@/lib/backendCatalog";

import React, { useState } from "react";
import useSWR from "swr";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { API_BASE } from "@/envConfig";
import {
  CATALOG_KEYS,
  CATALOG_SWR_OPTIONS,
  fetchPlugins} from "@/lib/backendCatalog";

export interface PluginCatalogProps {
  /** Whether the dialog is open. */
  open: boolean;
  /** Called when it should close (Escape, backdrop click, the X). */
  onOpenChange: (open: boolean) => void;
}

function sectionOf(plugin: PluginInfo): string {
  if (plugin.tools.length > 0) return "tools";
  if (plugin.capabilities.some((c) => c.type === "skill")) return "skills";
  if (plugin.capabilities.some((c) => c.type === "mcp")) return "mcp";
  return "other";
}

const SECTION_TITLE: Record<string, string> = {
  tools: "🔧 Tool plugins",
  skills: "📚 Skills",
  mcp: "🌐 MCP servers",
  other: "📦 Other"};

/**
 * The plugin catalogue: what is loaded, and the switch for each one.
 *
 * A dialog rather than a side panel - enabling a plugin is a quick trip
 * that should not take the transcript's width away. Non-modal so the
 * chat stays visible and clickable behind it; the body scrolls inside
 * a bounded height because the list can be long.
 */
export function PluginCatalog({ open, onOpenChange }: PluginCatalogProps) {
  const {
    data: plugins = [],
    error,
    isLoading,
    mutate: mutatePlugins} = useSWR<PluginInfo[]>(
    CATALOG_KEYS.plugins,
    fetchPlugins,
    CATALOG_SWR_OPTIONS,
  );
  const [toggling, setToggling] = useState<string | null>(null);
  const [toggleError, setToggleError] = useState<string | null>(null);

  const togglePlugin = async (plugin: PluginInfo) => {
    const enabled = plugin.state === "enabled";
    setToggling(plugin.id);
    setToggleError(null);
    try {
      const resp = await fetch(
        `${API_BASE}/api/plugins/${encodeURIComponent(plugin.id)}/${enabled ? "disable" : "enable"}`,
        { method: "POST" },
      );
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      await mutatePlugins();
    } catch (e) {
      setToggleError(e instanceof Error ? e.message : String(e));
    } finally {
      setToggling(null);
    }
  };

  const sections = ["tools", "skills", "mcp", "other"]
    .map((key) => ({
      key,
      items: plugins.filter((p) => sectionOf(p) === key)}))
    .filter((s) => s.items.length > 0);

  return (
    <Dialog
      aria-label="Plugins"
      className="max-h-[80vh] max-w-2xl grid-rows-[auto_minmax(0,1fr)] overflow-hidden"
      isOpen={open}
      // Non-modal: no backdrop blur and no aria-hidden on the page, so
      // the transcript stays readable behind the catalogue. This is a
      // look-at-a-list dialog, not a decision that must be answered.
      trapFocus={false}
      onOpenChange={onOpenChange}
    >
      <DialogHeader className="flex flex-row items-center gap-2">
        <div className="min-w-0 flex-1">
          <DialogTitle>🔌 Plugins</DialogTitle>
          <p className="text-xs text-muted-foreground">
            {isLoading ? "Loading…" : `${plugins.length} loaded`}
          </p>
        </div>
        <Button
          aria-label="Refresh plugins"
          size="sm"
          variant="secondary"
          onPress={() => {
            void mutatePlugins();
          }}
        >
          ↻
        </Button>
      </DialogHeader>

      <div className="flex min-h-0 flex-col gap-2 overflow-y-auto pr-1">
        {(error || toggleError) && (
          <p className="text-xs text-destructive">
            {error ? error.message : toggleError}
          </p>
        )}
        {sections.map((section) => (
          <div key={section.key} className="flex flex-col gap-1">
            <p className="text-xs font-semibold text-muted-foreground">
              {SECTION_TITLE[section.key]} ({section.items.length})
            </p>
            {section.items.map((plugin) => (
              <div
                key={plugin.id}
                className="rounded-md border border-border px-2 py-1"
                title={plugin.description}
              >
                <div className="flex items-center gap-1.5">
                  <span className="flex-1 truncate text-sm font-medium">
                    {plugin.name}
                  </span>
                  <Badge variant="outline">v{plugin.version}</Badge>
                  <Badge
                    variant={
                      plugin.state === "enabled" ? "default" : "secondary"
                    }
                  >
                    {plugin.state}
                  </Badge>
                  <Button
                    aria-label={`${plugin.state === "enabled" ? "Disable" : "Enable"} ${plugin.name}`}
                    isDisabled={toggling === plugin.id}
                    size="sm"
                    variant="secondary"
                    onPress={() => void togglePlugin(plugin)}
                  >
                    {toggling === plugin.id
                      ? "…"
                      : plugin.state === "enabled"
                        ? "Disable"
                        : "Enable"}
                  </Button>
                </div>
                {plugin.tools.length > 0 && (
                  <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                    {plugin.tools.join(", ")}
                  </p>
                )}
                {section.key === "mcp" && (
                  <p className="mt-0.5 text-[11px] text-muted-foreground">
                    {plugin.capabilities
                      .filter((c) => c.type === "mcp")
                      .map((c) => (
                        <span key={c.id}>
                          {c.server_type ?? "unknown"}
                          {c.sensitive ? " · needs approval" : ""}
                        </span>
                      ))}
                  </p>
                )}
              </div>
            ))}
          </div>
        ))}
        {plugins.length === 0 && !isLoading && !error && (
          <p className="text-xs text-muted-foreground">
            No plugins loaded — check the backend log.
          </p>
        )}
      </div>
    </Dialog>
  );
}

export default PluginCatalog;
