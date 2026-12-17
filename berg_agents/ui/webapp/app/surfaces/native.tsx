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
 * Surfaces berg ships itself, keyed by the id the backend declares.
 *
 * A plugin surface is a bundle loaded at runtime, so the host only knows
 * its id. A native surface is compiled in, so the id is the whole lookup:
 * the component is imported here, where the bundler can see it.
 */

import type { SurfaceComponent } from "./types";

import { TodoSurface } from "../components/TodoSurface.tsx";

/** Native surface components by id (see GET /api/plans for ids). */
export const NATIVE_SURFACES: Record<string, SurfaceComponent> = {
  todos: TodoSurface};
