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

/*
 * The right-hand sidebar that hosts every surface: berg's own Todos and
 * the ones plugins declare.
 *
 * It is a flex sibling of the chat column, not an overlay: opening it
 * takes width from the transcript, so the user can keep working in the
 * conversation while the panel stays open. A docked column is also
 * naturally bounded by the row's height, so its body scrolls inside the
 * panel instead of spilling past the viewport.
 *
 * It never closes because the user clicked elsewhere, changed session,
 * or pressed Escape - only its own close button or the toolbar toggle
 * does that. Width is remembered under its own storage key, separate
 * from the session rail's, and the chat always keeps a usable column:
 * the panel stops 320px short of the left edge.
 */

"use client";

import type { ReactNode } from "react";

import * as React from "react";

import { Sidebar } from "@/components/ui/sidebar";

/** Width the panel opens at before the user drags it. */
const DEFAULT_WIDTH = 380;
/** Narrowest the panel may be dragged to - a thin strip is allowed. */
const MIN_WIDTH = 260;
/** Pixels of window the transcript always keeps, whatever the drag. */
const CHAT_FLOOR = 320;
/** Canvas mode is this fraction of the window, capped by CHAT_FLOOR. */
const CANVAS_FRACTION = 0.85;
/** Where the chosen width is remembered between opens and reloads. */
const WIDTH_KEY = "berg-surface-drawer-width";

/** The panel width, restored from what the user last dragged it to. */
function loadWidth(): number {
  if (typeof window === "undefined") return DEFAULT_WIDTH;
  const stored = Number(window.localStorage.getItem(WIDTH_KEY) ?? "");
  return Number.isFinite(stored) && stored >= MIN_WIDTH
    ? Math.min(stored, Math.max(MIN_WIDTH, window.innerWidth - CHAT_FLOOR))
    : DEFAULT_WIDTH;
}

/** Largest width the window can give the panel without crushing chat. */
function maxWidth(reservedLeft: number): number {
  if (typeof window === "undefined") return DEFAULT_WIDTH * 2;
  return Math.max(MIN_WIDTH, window.innerWidth - reservedLeft - CHAT_FLOOR);
}

export interface SurfaceDrawerProps {
  /** Whether the panel is open. */
  open: boolean;
  /** Panel (dragged width) vs canvas (85% of the window). */
  view: "panel" | "canvas";
  /** Width already taken left of the chat (the session rail); the
   * chat floor is measured against what remains. */
  reservedLeft?: number;
  /** The surface's body. */
  children: ReactNode;
}

/**
 * A right-hand sidebar column hosting the active surface.
 *
 * @param props - Open state, presentation, and the panel body.
 * @returns The panel column, or null when closed.
 */
export function SurfaceDrawer({
  open,
  view,
  reservedLeft = 0,
  children}: SurfaceDrawerProps) {
  // Read once on mount rather than per open: a width chosen last week is
  // still the one wanted, and reading per-open would fight a drag that
  // is still in flight.
  const [width, setWidth] = React.useState(loadWidth);
  /** Latest width while a drag is in flight, for the pointerup write. */
  const liveWidth = React.useRef(width);

  if (!open) return null;

  const limit = maxWidth(reservedLeft);
  const windowWidth = typeof window === "undefined" ? 0 : window.innerWidth;
  const effectiveWidth =
    view === "canvas"
      ? Math.min(Math.round(windowWidth * CANVAS_FRACTION), limit)
      : Math.min(width, limit);

  /**
   * Drag the panel's left edge. Dragging LEFT widens it and right
   * narrows it - the direction a handle on a right-hand panel reads as.
   *
   * @param event - The pointer press that starts the drag.
   */
  const onResizePointerDown = (event: React.PointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    const startX = event.clientX;
    const startWidth = effectiveWidth;
    event.currentTarget.setPointerCapture(event.pointerId);
    const move = (moveEvent: PointerEvent) => {
      const next = startWidth + (startX - moveEvent.clientX);
      const clamped = Math.min(limit, Math.max(MIN_WIDTH, next));
      liveWidth.current = clamped;
      setWidth(clamped);
    };
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.localStorage.setItem(WIDTH_KEY, String(liveWidth.current));
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };

  // The sidebar primitive reads its width from --sidebar-width on the
  // element itself, so the inline override keeps the session rail's own
  // width untouched.
  return (
    <Sidebar
      className="relative min-h-0 shrink-0 overflow-hidden border-l border-border"
      collapsible="none"
      side="right"
      style={
        {
          "--sidebar-width": `${effectiveWidth}px`} as React.CSSProperties
      }
    >
      {/* The handle on the panel's free (left) edge. Keyboard
          reachable as a separator so the width is changeable without
          a mouse. */}
      <div
        aria-label="Resize side panel"
        aria-orientation="vertical"
        aria-valuemax={limit}
        aria-valuemin={MIN_WIDTH}
        aria-valuenow={effectiveWidth}
        className="absolute inset-y-0 left-0 z-10 w-1.5 cursor-col-resize bg-border/40 opacity-0 transition-opacity hover:opacity-100 focus-visible:opacity-100"
        role="separator"
        tabIndex={0}
        title="Drag to resize"
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft") {
            liveWidth.current = Math.min(limit, liveWidth.current + 24);
            setWidth(liveWidth.current);
          }
          if (e.key === "ArrowRight") {
            liveWidth.current = Math.max(MIN_WIDTH, liveWidth.current - 24);
            setWidth(liveWidth.current);
          }
          window.localStorage.setItem(WIDTH_KEY, String(liveWidth.current));
        }}
        onPointerDown={onResizePointerDown}
      />
      <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        {children}
      </div>
    </Sidebar>
  );
}

export default SurfaceDrawer;
