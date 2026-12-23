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
 * The side panel that hosts every surface: berg's own Todos and the
 * ones plugins declare.
 *
 * It is a Base-UI drawer anchored to the right, and it is NON-MODAL on
 * purpose (the same posture as the Agents & models settings drawer):
 *
 *   modal="trap-focus"      Tab stays inside the panel while the page
 *                           behind stays scrollable and clickable
 *   disablePointerDismissal an outside press must NOT close it - the
 *                           panel stays open for as long as the user
 *                           wants it, while they chat, switch sessions
 *                           and click around
 *
 * The drawer floats over the right side of the window, so the chat
 * keeps its full width underneath; closing it is an explicit act (its
 * own close button, or the toolbar toggle). It never closes because
 * the user clicked elsewhere, changed session, or pressed Escape.
 *
 * Width is remembered under its own storage key, separate from the
 * settings drawer's, and the chat always keeps a usable column: the
 * panel stops 320px short of the left edge.
 */

"use client";

import type { ReactNode } from "react";

import * as React from "react";

import { Drawer, DrawerContent } from "@/components/ui/drawer";

/** Width the panel opens at before the user drags it. */
const DEFAULT_WIDTH = 420;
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
function maxWidth(): number {
  if (typeof window === "undefined") return DEFAULT_WIDTH * 2;
  return Math.max(MIN_WIDTH, window.innerWidth - CHAT_FLOOR);
}

export interface SurfaceDrawerProps {
  /** Whether the panel is open. */
  open: boolean;
  /** Called when the user asks to close it (its own close button/Escape). */
  onOpenChange: (open: boolean) => void;
  /** Panel (dragged width) vs canvas (85% of the window). */
  view: "panel" | "canvas";
  /** The surface's body. */
  children: ReactNode;
}

/**
 * The non-modal right-hand drawer every surface is hosted in.
 *
 * @param props - Open state, presentation, and the panel body.
 * @returns The drawer.
 */
export function SurfaceDrawer({
  open,
  onOpenChange,
  view,
  children}: SurfaceDrawerProps) {
  // Read once on mount rather than per open: a width chosen last week is
  // still the one wanted, and reading per-open would fight a drag that
  // is still in flight.
  const [width, setWidth] = React.useState(loadWidth);
  /** Latest width while a drag is in flight, for the pointerup write. */
  const liveWidth = React.useRef(width);

  const windowWidth = typeof window === "undefined" ? 0 : window.innerWidth;
  const effectiveWidth =
    view === "canvas"
      ? Math.min(Math.round(windowWidth * CANVAS_FRACTION), maxWidth())
      : width;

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
    const limit = maxWidth();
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

  return (
    <Drawer
      // Non-modal, like the settings drawer: keep focus reachable but do
      // not block the page, and do not close on an outside press - the
      // panel stays open until the user closes it deliberately.
      disablePointerDismissal
      modal={false}
      open={open}
      swipeDirection="right"
      onOpenChange={onOpenChange}
    >
      <DrawerContent
        className="w-[var(--drawer-content-width)]"
        style={
          {
            // The primitive sizes the popup from this variable; the
            // panel is draggable only because we set it here.
            "--drawer-content-width": `${effectiveWidth}px`} as React.CSSProperties
        }
      >
        {/* The handle on the panel's free (left) edge. Keyboard
            reachable as a separator so the width is changeable without
            a mouse. */}
        <div
          aria-label="Resize side panel"
          aria-orientation="vertical"
          aria-valuemax={maxWidth()}
          aria-valuemin={MIN_WIDTH}
          aria-valuenow={effectiveWidth}
          className="absolute inset-y-0 left-0 z-10 w-1.5 cursor-col-resize bg-border/40 opacity-0 transition-opacity hover:opacity-100 focus-visible:opacity-100"
          role="separator"
          tabIndex={0}
          title="Drag to resize"
          onKeyDown={(e) => {
            if (e.key === "ArrowLeft") {
              liveWidth.current = Math.min(maxWidth(), effectiveWidth + 24);
              setWidth(liveWidth.current);
            }
            if (e.key === "ArrowRight") {
              liveWidth.current = Math.max(MIN_WIDTH, effectiveWidth - 24);
              setWidth(liveWidth.current);
            }
          }}
          onPointerDown={onResizePointerDown}
        />
        <div className="flex min-h-0 flex-1 flex-col">{children}</div>
      </DrawerContent>
    </Drawer>
  );
}

export default SurfaceDrawer;
