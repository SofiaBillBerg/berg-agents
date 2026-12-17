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

"use client";

import useSWR from "swr";

import { API_BASE } from "@/envConfig";

interface UsageReading {
  used_tokens: number;
  window_tokens: number;
  fraction: number;
  resolved: boolean;
}

/** How often to refresh while a turn is running, in ms. */
const POLL_MS = 4000;

/**
 * Read the latest context-window reading for a session.
 *
 * @param url - The fully-built request URL (the SWR key doubles as the
 *   request, so the session in the key is the session in the request).
 * @returns The current reading, or null when none is known yet.
 * @throws When the request fails — SWR then keeps the last good reading,
 *   which is what the gauge wants: a dropped poll must not blank it.
 */
async function fetchUsage(url: string): Promise<UsageReading | null> {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const data = (await resp.json()) as { usage?: UsageReading | null };
  return data?.usage ?? null;
}

/**
 * Live context-window gauge.
 *
 * The harness emits `ContextUsageMeasuredEvent` on every model request; the
 * backend serves the latest reading. Without this the user only learned
 * the context was full when compaction silently shortened their history.
 *
 * Tone is driven by the fraction (matching the project's status colors)
 * and `~` marks an unresolved window — the harness's fallback rather than
 * the model's real one, so the number is a good guess and says so.
 */
export default function ContextGauge({
  sessionId,
  streaming}: {
  sessionId: string | null;
  streaming: boolean;
}) {
  // One key per session: switching session moves to its own cache entry,
  // so the gauge never shows session A's reading under session B.
  const usageKey =
    `${API_BASE}/api/context/usage` +
    (sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : "");
  const { data: usage } = useSWR<UsageReading | null>(usageKey, fetchUsage, {
    // Poll only while a turn runs (the reading changes every request),
    // then a few more times so the final number settles. 0 stops it.
    refreshInterval: streaming ? POLL_MS : 0,
    // A transient error must not blank the gauge: keep the last reading
    // and retry when the window refocuses or the interval comes round.
    keepPreviousData: true});

  // No reading yet - a session that has not run a turn has no context
  // usage to report. A missing bar read as a broken header, so the row
  // stays visible as a dimmed placeholder that says so.
  if (!usage || usage.window_tokens <= 0) {
    return (
      <span
        aria-label="No context window reading yet"
        className="flex items-center gap-1.5 text-xs text-muted-foreground/60"
        title="No context reading for this session yet — it appears once a turn has run."
      >
        <span
          aria-hidden
          className="relative h-1.5 w-12 overflow-hidden rounded-full"
          style={{ background: "var(--muted)" }}
        />
        <span className="tabular-nums">–%</span>
      </span>
    );
  }

  const pct = Math.min(100, Math.max(0, Math.round(usage.fraction * 100)));
  const tone =
    pct >= 90
      ? "var(--danger, #ef4444)"
      : pct >= 75
        ? "var(--warning, #f59e0b)"
        : "var(--success, #22c55e)";
  const guess = usage.resolved ? "" : "~";

  return (
    <span
      aria-label={`Context window ${pct} percent full`}
      className="flex items-center gap-1.5 text-xs text-muted-foreground"
      title={
        `${guess}${pct}% of ${guess}${usage.window_tokens.toLocaleString()} tokens` +
        ` used (${usage.used_tokens.toLocaleString()})` +
        (usage.resolved
          ? ""
          : " — window size is estimated, not the model's real one")
      }
    >
      <span
        aria-hidden
        className="relative h-1.5 w-12 overflow-hidden rounded-full"
        style={{ background: "var(--muted)" }}
      >
        <span
          className="absolute inset-y-0 left-0 rounded-full"
          style={{ width: `${pct}%`, background: tone }}
        />
      </span>
      <span className="tabular-nums">
        {guess}
        {pct}%
      </span>
    </span>
  );
}
