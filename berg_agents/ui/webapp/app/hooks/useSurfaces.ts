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
 * Side surfaces (side-panel + canvas views): berg's own panels and the
 * ones plugins declare in their manifests.
 *
 * Which surface is open, how it is presented, how wide, and when it must
 * re-fetch is one machine, so it lives here rather than as a set of
 * `useState`s in the layout component. A native surface arrives from
 * GET /api/plans; a plugin surface arrives from GET /api/plugins with
 * the `ui:` block its manifest declares.
 */

import type { ChatMessage } from "@/harness";
import type { NativeSurface, PluginInfo } from "@/lib/backendCatalog";

import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState} from "react";
import useSWR from "swr";

import {
  CATALOG_KEYS,
  CATALOG_SWR_OPTIONS,
  fetchPlans,
  fetchPlugins} from "@/lib/backendCatalog";

/** What the hook needs from the layout component. */
export interface UseSurfacesDeps {
  /** The live transcript: completed tool calls refresh an open surface. */
  messages: readonly ChatMessage[];
}

/** One surface the host can offer in the tool bar. */
export interface SurfaceEntry {
  /** Native surface id or plugin id. */
  id: string;
  /** Declared `ui:` block (label, refresh tools) or null. */
  ui: Record<string, unknown> | null;
  /** Tool names the surface's own plugin registers. */
  tools: string[];
}

/** The surface machine's state and its actions. */
export interface SurfaceMachine {
  /** Surface id whose panel is open, or null. */
  sideSurfaceId: string | null;
  setSideSurfaceId: React.Dispatch<React.SetStateAction<string | null>>;
  /** Show the host's plugin catalog (enable/disable, no surface). */
  showCatalog: boolean;
  setShowCatalog: React.Dispatch<React.SetStateAction<boolean>>;
  /** Panel (narrow) vs canvas (wide) presentation. */
  surfaceView: "panel" | "canvas";
  setSurfaceView: React.Dispatch<React.SetStateAction<"panel" | "canvas">>;
  /** Width (px) of the docked side surface. */
  sideWidth: number;
  /** The surface's width setter (the close path resets it). */
  setSideWidth: React.Dispatch<React.SetStateAction<number>>;
  /** True while the divider is being dragged (drives the cursor). */
  sideDragging: boolean;
  /** Begin a divider drag (pointer capture). */
  startSideDrag: (e: React.PointerEvent) => void;
  /** Every surface the backend declared. */
  surfaces: SurfaceEntry[];
  /** The open surface's entry, when one is open. */
  activeSurface: SurfaceEntry | undefined;
  /** Bump to force the open surface to refetch after agent calls. */
  surfaceRefreshKey: number;
  /** Headline count reported by the open surface (badge). */
  surfaceCount: number;
  setSurfaceCount: React.Dispatch<React.SetStateAction<number>>;
}

/** A native surface as the tool bar needs it. */
function nativeEntry(surface: NativeSurface): SurfaceEntry {
  return {
    id: surface.id,
    ui: {
      label: surface.label,
      refresh_tools: surface.refresh_tools},
    tools: []};
}

/**
 * Own the side-surface machine.
 *
 * @param deps - The live transcript.
 * @returns The machine's state and its drag/refresh actions.
 */
export function useSurfaces(deps: UseSurfacesDeps): SurfaceMachine {
  /*eslint @typescript-eslint/no-unused-vars: "off"*/
  const { messages } = deps;

  const [sideSurfaceId, setSideSurfaceId] = useState<string | null>(null);
  const [showCatalog, setShowCatalog] = useState(false);
  const [surfaceView, setSurfaceView] = useState<"panel" | "canvas">("panel");
  /**
   * Width (px) of the docked side surface. Draggable via the handle
   * between the transcript and the surface — the fixed 340px clipped
   * the MCP/skill descriptions so toggles were unreadable.
   */
  const [sideWidth, setSideWidth] = useState(340);
  /** True while the divider is being dragged (drives the cursor). */
  const [sideDragging, setSideDragging] = useState(false);
  /** Bump to force the open surface to refetch after agent calls. */
  const [surfaceRefreshKey, setSurfaceRefreshKey] = useState(0);
  /** Headline count reported by the open surface (badge). */
  const [surfaceCount, setSurfaceCount] = useState(0);

  // Native surfaces come from the plan endpoint; plugin surfaces from
  // the plugin catalog. Both re-poll, so one installed or removed while
  // the app is open arrives without a reload.
  const { data: plans } = useSWR(
    CATALOG_KEYS.plans,
    fetchPlans,
    CATALOG_SWR_OPTIONS,
  );
  const { data: plugins } = useSWR<PluginInfo[]>(
    CATALOG_KEYS.plugins,
    fetchPlugins,
    CATALOG_SWR_OPTIONS,
  );
  const surfaces = useMemo<SurfaceEntry[]>(() => {
    const found: SurfaceEntry[] = [];
    if (plans?.surface) found.push(nativeEntry(plans.surface));
    for (const p of plugins ?? []) {
      if (!p || typeof p.id !== "string" || !p.ui) continue;
      // NOTE: the manifest is the only filter — any plugin that
      // declares a `ui:` block is offered. Whether its bundle loads
      // is the bridge's problem, reported on the surface itself.
      found.push({
        id: p.id,
        ui: p.ui as Record<string, unknown> | null,
        tools: Array.isArray(p.tools) ? (p.tools as string[]) : []});
    }
    // One button per panel: berg ships Todos natively, and the legacy
    // shared-todo plugin declares the same panel from its own bundle,
    // which would render a second, identical "Todos" button. Native
    // entries were pushed first, so they win a label collision.
    const seen = new Set<string>();
    return found.filter((entry) => {
      const label = String(
        (entry.ui as { label?: unknown } | null)?.label ?? entry.id,
      )
        .trim()
        .toLowerCase();
      if (seen.has(label)) {
        console.info(
          `surface "${entry.id}" hidden: duplicates a shipped surface`,
        );
        return false;
      }
      seen.add(label);
      return true;
    });
  }, [plans, plugins]);

  const activeSurface = surfaces.find((s) => s.id === sideSurfaceId);

  // Completed tool calls anywhere in the transcript refresh the open
  // surface, so agent edits appear without manual reloads. The observed
  // value is "<surface>:<count>" rather than the count alone: switching
  // surfaces recomputes the count against the NEW surface's tools, which
  // can land below the number the previous surface had reached — a
  // count-only comparison then never fired again and the surface went
  // stale. Keying on the surface as well resets the baseline on a
  // switch, and a transcript that is replaced (new session, restore)
  // changes the count and refreshes too.
  // A surface's refresh trigger is `ui.refresh_tools`, falling back to
  // the tools its own manifest declares. The fallback covers a plugin
  // that both declares tools and renders them.
  const declaredRefresh = activeSurface?.ui as
    { refresh_tools?: unknown } | null | undefined;
  const activeTools = Array.isArray(declaredRefresh?.refresh_tools)
    ? (declaredRefresh.refresh_tools as string[])
    : (activeSurface?.tools ?? []);
  const surfaceActivity = messages.reduce(
    (n, m) =>
      n +
      (m.toolCalls?.filter((c) => activeTools.includes(c.tool)).length ?? 0),
    0,
  );
  const seenSurfaceActivity = useRef("");
  useEffect(() => {
    const observed = `${sideSurfaceId ?? ""}:${surfaceActivity}`;
    if (seenSurfaceActivity.current === observed) return;
    seenSurfaceActivity.current = observed;
    setSurfaceRefreshKey((k) => k + 1);
  }, [sideSurfaceId, surfaceActivity]);

  // -------------------------------------------------------------------------
  // Side-surface resize: pointer-capture divider between the transcript
  // and the docked surface. Width is clamped so the transcript always
  // keeps a usable column, and reset when the surface closes.
  // -------------------------------------------------------------------------
  const sideDragStart = useRef<{ x: number; w: number } | null>(null);

  const onSideDragMove = useCallback((e: PointerEvent) => {
    const start = sideDragStart.current;
    if (!start) return;
    // Dragging left grows the surface (it sits to the right of the
    // divider), so the delta is inverted.
    const next = start.w - (e.clientX - start.x);
    const max = Math.max(320, window.innerWidth - 420);
    setSideWidth(Math.min(max, Math.max(280, next)));
  }, []);

  const onSideDragEnd = useCallback(() => {
    sideDragStart.current = null;
    setSideDragging(false);
  }, []);

  useEffect(() => {
    if (!sideDragging) return;
    window.addEventListener("pointermove", onSideDragMove);
    window.addEventListener("pointerup", onSideDragEnd);
    return () => {
      window.removeEventListener("pointermove", onSideDragMove);
      window.removeEventListener("pointerup", onSideDragEnd);
    };
  }, [sideDragging, onSideDragMove, onSideDragEnd]);

  const startSideDrag = (e: React.PointerEvent) => {
    sideDragStart.current = { x: e.clientX, w: sideWidth };
    setSideDragging(true);
  };

  return {
    sideSurfaceId,
    setSideSurfaceId,
    showCatalog,
    setShowCatalog,
    surfaceView,
    setSurfaceView,
    sideWidth,
    setSideWidth,
    sideDragging,
    startSideDrag,
    surfaces,
    activeSurface,
    surfaceRefreshKey,
    surfaceCount,
    setSurfaceCount};
}
