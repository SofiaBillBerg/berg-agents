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
 */

/*
 * One SSE subscription per tab, shared by every consumer.
 *
 * `/api/chat/live` pushes {"live": [ids], "waiting": [ids]} on connect,
 * on every change, and on a short tick. `waiting` ⊂ ids is a superset of
 * the parked-live-runs plus the durably parked sessions (no live run, so
 * no transition to observe).
 *
 * Several components need the sets (sidebar dots, header chip, message
 * list). They all subscribe to ONE EventSource kept at module scope -
 * opening a second one per component would double the server's stream
 * count for no reason. The source stays open while at least one consumer
 * is mounted and closes when the last one unmounts; EventSource
 * reconnects on its own after a network drop or a backend reload.
 */

import { useSyncExternalStore } from "react";

import { API_BASE } from "@/envConfig";

export interface LiveSessions {
  /** Sessions with a run live in this process (running or parked). */
  live: Set<string>;
  /** Sessions waiting on a user decision, live or durable. */
  waiting: Set<string>;
}

const strings = (value: unknown): string[] =>
  Array.isArray(value)
    ? value.filter((x): x is string => typeof x === "string")
    : [];

const EMPTY: LiveSessions = { live: new Set(), waiting: new Set() };

let source: EventSource | null = null;
let state: LiveSessions = EMPTY;
const listeners = new Set<() => void>();

function publish(next: LiveSessions): void {
  state = next;
  for (const notify of listeners) notify();
}

function ensureSource(): void {
  if (source || typeof window === "undefined") return;
  const es = new EventSource(`${API_BASE}/api/chat/live`);
  es.addEventListener("message", (event: MessageEvent) => {
    try {
      const payload = JSON.parse(event.data as string) as {
        live?: unknown;
        waiting?: unknown;
      };
      const live = strings(payload.live);
      const waiting = strings(payload.waiting);
      const same = (a: string[], b: Set<string>) =>
        a.length === b.size && a.every((id) => b.has(id));
      if (same(live, state.live) && same(waiting, state.waiting)) return;
      publish({ live: new Set(live), waiting: new Set(waiting) });
    } catch {
      // A malformed frame is not worth tearing down the stream for;
      // the next frame resyncs both sets.
    }
  });
  // EventSource reconnects on its own after errors/reload; nothing to do.
  source = es;
}

function releaseSource(): void {
  if (source && listeners.size === 0) {
    source.close();
    source = null;
    state = EMPTY;
  }
}

function subscribe(notify: () => void): () => void {
  ensureSource();
  listeners.add(notify);
  return () => {
    listeners.delete(notify);
    releaseSource();
  };
}

function getSnapshot(): LiveSessions {
  return state;
}

function getServerSnapshot(): LiveSessions {
  return EMPTY;
}

/** Subscribe to the live session sets; one EventSource per tab. */
export function useLiveSessions(): LiveSessions {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}
