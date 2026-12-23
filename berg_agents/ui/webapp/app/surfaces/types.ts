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
 * The props every side surface receives: berg's own components and
 * plugin-loaded bundles alike. Kept apart from both so neither has to
 * import the other just for the contract.
 */

import type React from "react";

/** Props the host passes to any surface component. */
export interface SurfaceProps {
  /** Side-panel (dragged width) or canvas (wide) presentation. */
  view: "panel" | "canvas";
  /** Bump to force a refetch (e.g. after an agent tool call). */
  refreshKey: number;
  /** Close the surface. */
  onClose?: () => void;
  /** Switch between panel and canvas views. */
  onToggleView?: () => void;
  /** Report a headline count for the host tool-bar badge. */
  onCount?: (n: number) => void;
  /**
   * True when the surface fills the drawer the host mounted for it: the
   * surface should be a full-height column with its own header and
   * scroll body rather than a bordered card floating in a flex row.
   */
  drawer?: boolean;
  /** Layout classes from the host. */
  className?: string;
  /** Inline style from the host. */
  style?: React.CSSProperties;
}

/** A component the host can mount as a side surface. */
export type SurfaceComponent = React.ComponentType<SurfaceProps>;
