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
 * The session list and the parent link between a delegated peer's session
 * and the lead session that spawned it, shared by every surface that
 * names sessions: the sidebar tree, the Details panel's lead row, and the
 * chrome row's back-to-lead link. One SWR key, so all of them read the
 * same list from one cache.
 *
 * The parent link rides the record (`parent`, written when a peer record
 * is created); sessions predating that field carry "peer of <lead id>" as
 * their subtitle instead, read here as a fallback. The list is the newest
 * 60 sessions, so a lead older than that simply has no link to show -
 * the same bound the sidebar tree already groups within.
 */

"use client";

import useSWR from "swr";

import { API_BASE } from "@/envConfig";

/** One session as the sessions API reports it. */
export interface SessionListItem {
  id: string;
  title: string;
  subtitle: string;
  updated_at: string;
  model: string | null;
  agent?: string | null;
  /** The session that spawned this one; empty for a root session. */
  parent?: string | null;
}

export const SESSIONS_KEY = `${API_BASE}/api/sessions?limit=60`;

export async function fetchSessions(url: string): Promise<SessionListItem[]> {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`sessions: HTTP ${resp.status}`);
  return (await resp.json()).sessions as SessionListItem[];
}

/**
 * What a session row shows: the session's own title once renamed, and the
 * first user message until then. `title` starts as the generated
 * `project · date` and `subtitle` is the first user message, so a renamed
 * title (the user's own words) wins over the subtitle.
 *
 * @param session - The session to label.
 * @returns The label.
 */
export function sessionRowLabel(
  session: Pick<SessionListItem, "title" | "subtitle">,
): string {
  const generated = /^[\w.-]+ · \d{4}-\d{2}-\d{2}$/.test(session.title);
  return generated ? session.subtitle || session.title : session.title;
}

/**
 * The lead session that spawned `sessionId`, from a session list.
 *
 * @param sessions - The list to read.
 * @param sessionId - The possibly-delegated session.
 * @returns The lead's id and label, or undefined for a root session, an
 *   unknown session, or a lead outside the list's bound.
 */
export function findSessionParent(
  sessions: SessionListItem[],
  sessionId: string,
): { id: string; title: string } | undefined {
  const self = sessions.find((s) => s.id === sessionId);
  if (!self) return undefined;
  const legacy = /^peer of (\S+)/.exec(self.subtitle ?? "");
  const parentId = (self.parent || legacy?.[1] || "").trim();
  if (!parentId || parentId === sessionId) return undefined;
  const parent = sessions.find((s) => s.id === parentId);
  return {
    id: parentId,
    title: parent ? sessionRowLabel(parent) : parentId.slice(0, 8)};
}

/**
 * The lead session of the open conversation, if it is a delegated peer's.
 *
 * @param sessionId - The open session, or null for a fresh chat.
 * @returns The lead's id and label, or undefined.
 */
export function useSessionParent(sessionId: string | null) {
  const { data } = useSWR<SessionListItem[]>(SESSIONS_KEY, fetchSessions, {
    revalidateOnFocus: true});
  if (!sessionId || !data) return undefined;
  return findSessionParent(data, sessionId);
}
