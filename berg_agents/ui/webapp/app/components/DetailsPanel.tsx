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

/* Details & Activity: what this conversation's delegations are doing.
 *
 * Replaces the old registered-agents badge row (every agent in the
 * catalog, none marked active, nothing actionable) with the run tree the
 * sessions API already serves: each co-agent this conversation spawned,
 * its status, the calls it is parked on, and a door into its own session.
 * Below that, the files this conversation's landed writes changed, and
 * the export actions that used to crowd the header row.
 */

"use client";

import type { ReactNode } from "react";

import useSWR from "swr";
import { RiDownload2Line, RiDownloadLine } from "@remixicon/react";

import { API_BASE } from "@/envConfig";
import { useLiveSessions } from "@/harness";
import { useSessionParent } from "@/app/hooks/useSessionParent";
import { Button } from "@/components/ui/button";

/** One pending call a run is waiting on, as the runs endpoint reports it. */
interface PendingGate {
  tool_call_id: string;
  tool_name: string;
  args: unknown;
  kind?: string;
}

/** One delegated run, as the runs endpoint reports it. */
interface SessionRun {
  child_session: string;
  agent: string;
  description: string;
  status: string;
  pending?: PendingGate[];
}

interface RunTree {
  runs?: SessionRun[];
  pending?: PendingGate[];
}

export interface DetailsPanelProps {
  /** The open conversation; null until one exists. */
  sessionId: string | null;
  /** Open one session (a co-agent's own), adopting it here. */
  onOpenSession: (id: string) => void;
  /** Export this conversation's agent as a YAML spec. */
  onExportAgent: () => void;
  /** Download this conversation as a Markdown file. */
  onExportConversation: () => void;
  /** Files this conversation's landed writes changed, in order. */
  changedFiles: string[];
  /** The chat's current error text, when there is one. */
  errorText?: string | null;
}

/**
 * The dot colour one run status carries: working and waiting stand out,
 * finished rest, failed is destructive.
 *
 * @param status - The run's raw status string.
 * @returns The dot's class fragment.
 */
function statusDot(status: string): string {
  if (status === "running") return "bg-success";
  if (status === "waiting" || status === "deferred") return "bg-warning";
  if (status === "failed") return "bg-destructive";
  return "bg-muted-foreground/40";
}

/** One section heading in the panel's small-caps style. */
function SectionTitle({ children }: { children: ReactNode }) {
  return (
    <p className="text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
      {children}
    </p>
  );
}

/**
 * The Details & Activity panel: co-agent runs with their pending calls
 * and session links, this conversation's changed files, and the exports.
 */
export default function DetailsPanel({
  sessionId,
  onOpenSession,
  onExportAgent,
  onExportConversation,
  changedFiles,
  errorText}: DetailsPanelProps) {
  const { live, waiting } = useLiveSessions();
  const active =
    sessionId !== null && (live.has(sessionId) || waiting.has(sessionId));
  const { data } = useSWR<RunTree | null>(
    sessionId
      ? `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}/runs`
      : null,
    (url: string) => fetch(url).then((r) => (r.ok ? r.json() : null)),
    // Poll only while the session is doing something; an idle tree is
    // fetched once and revalidated on focus, like the sidebar's list.
    { refreshInterval: active ? 4000 : 0, revalidateOnFocus: true },
  );
  const runs = data?.runs ?? [];
  // A co-agent's own session names its lead here, with the door back -
  // otherwise reaching the lead means hunting it in the session list.
  const lead = useSessionParent(sessionId);
  // Pending writes name their target in their args; surface those paths
  // with the landed ones so both halves of "what changed" are in one list.
  const pendingPaths = runs.flatMap((run) =>
    (run.pending ?? []).flatMap((gate) => {
      if (gate.tool_name !== "write_file" && gate.tool_name !== "edit_file") {
        return [];
      }
      const args = gate.args as { path?: unknown; file_path?: unknown } | null;
      const path = args?.path ?? args?.file_path;
      return typeof path === "string" && path.trim() !== ""
        ? [path.trim()]
        : [];
    }),
  );
  const files = [...new Set([...changedFiles, ...pendingPaths])];

  return (
    <div className="flex max-h-[45vh] flex-col gap-2 overflow-y-auto rounded-md border border-border bg-card p-2.5">
      {lead && (
        <div className="flex items-center gap-1.5 text-xs">
          <span className="shrink-0 text-muted-foreground">Lead session:</span>
          <span className="min-w-0 flex-1 truncate font-medium">
            {lead.title}
          </span>
          <Button
            className="ml-auto shrink-0"
            size="xs"
            variant="ghost"
            onPress={() => onOpenSession(lead.id)}
          >
            Open lead →
          </Button>
        </div>
      )}
      <div className="flex flex-col gap-1">
        <SectionTitle>Co-agents &amp; subagents</SectionTitle>
        {sessionId === null ? (
          <p className="text-xs text-muted-foreground">
            Start the conversation first — delegated runs gather here.
          </p>
        ) : runs.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No delegated runs in this conversation yet.
          </p>
        ) : (
          runs.map((run) => (
            <div
              key={run.child_session}
              className="flex flex-col gap-0.5 rounded border border-border/60 px-2 py-1.5"
            >
              <div className="flex items-center gap-1.5 text-xs">
                <span
                  className={`size-1.5 shrink-0 rounded-full ${statusDot(run.status)}`}
                  role="status"
                />
                <span className="font-medium">{run.agent || "agent"}</span>
                <span className="text-muted-foreground">{run.status}</span>
                {run.description && (
                  <span className="min-w-0 flex-1 truncate text-muted-foreground">
                    {run.description}
                  </span>
                )}
                <Button
                  className="ml-auto shrink-0"
                  size="xs"
                  variant="ghost"
                  onPress={() => onOpenSession(run.child_session)}
                >
                  Open session →
                </Button>
              </div>
              {(run.pending ?? []).map((gate) => (
                <p key={gate.tool_call_id} className="truncate text-[11px]">
                  <span className="text-warning">⏳ waiting</span>{" "}
                  <span className="font-medium">{gate.tool_name}</span>{" "}
                  <code className="text-muted-foreground">
                    {typeof gate.args === "string"
                      ? gate.args.slice(0, 120)
                      : JSON.stringify(gate.args).slice(0, 120)}
                  </code>
                </p>
              ))}
            </div>
          ))
        )}
      </div>

      <div className="flex flex-col gap-1">
        <SectionTitle>Changed files</SectionTitle>
        {files.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No landed writes in this conversation yet.
          </p>
        ) : (
          <ul className="flex flex-col gap-0.5 font-mono text-[11px]">
            {files.map((path) => (
              <li key={path} className="truncate">
                {path}
              </li>
            ))}
          </ul>
        )}
      </div>

      {errorText ? (
        <p className="text-xs text-destructive">Error: {errorText}</p>
      ) : null}

      <div className="flex items-center gap-1.5 border-t border-border/60 pt-2">
        <Button
          aria-label="Export this agent as an editable YAML spec"
          size="sm"
          variant="outline"
          onPress={onExportAgent}
        >
          <RiDownload2Line data-icon="inline-start" />
          Export agent spec
        </Button>
        <Button
          aria-label="Download this conversation as a Markdown file"
          size="sm"
          variant="outline"
          onPress={onExportConversation}
        >
          <RiDownloadLine data-icon="inline-start" />
          Download conversation
        </Button>
      </div>
    </div>
  );
}
