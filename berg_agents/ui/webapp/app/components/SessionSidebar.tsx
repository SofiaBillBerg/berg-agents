/* Session sidebar - every session, live, one click away.
 *
 * The problem this answers: a spawned agent runs in ITS OWN session, and
 * with no way to reach that session the user cannot follow it, join it, or
 * work in it - which is the whole point of coordination being peers rather
 * than black boxes. Sessions used to be reachable only through the history
 * page, so following a live run meant leaving the conversation.
 *
 * The list is the server's: sessions are server-side and shared, so the
 * sidebar is the same in every browser. Each row opens that session and
 * the current one stays marked, so switching is one click and going back is
 * one more. Live runs are polled and marked, because a session that is
 * working right now is the one worth opening.
 *
 * Settings live in the same rail: which agent this conversation runs as and
 * which model each agent uses are per-session choices, so they belong beside
 * the session list rather than in a drawer that opens over the transcript.
 */

"use client";

import React from "react";
import useSWR from "swr";
import {
  RiAddLine,
  RiCheckLine,
  RiEditLine,
  RiSettings3Line,
  RiUserLine} from "@remixicon/react";

import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInput,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarSeparator,
  SidebarTrigger} from "@/components/ui/sidebar.tsx";
import { API_BASE } from "@/envConfig";

/** One session as the server reports it. */
interface ServerSession {
  id: string;
  title: string;
  subtitle: string;
  updated_at: string;
  model: string | null;
  agent?: string | null;
}

const SESSIONS_KEY = `${API_BASE}/api/sessions?limit=60`;

const fetchSessions = async (url: string) => {
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`sessions: HTTP ${resp.status}`);
  return (await resp.json()).sessions as ServerSession[];
};

/** Revalidate on focus and every few seconds: a session that starts working
 *  should appear as live without the user reloading the page. */
const CATALOG_SWR_OPTIONS = {
  revalidateOnFocus: true,
  refreshInterval: 5000} as const;

/**
 * Which of the listed sessions are running right now.
 *
 * Polled per session rather than derived from the list: the list holds no
 * run state, and a peer working in its own session is exactly the row the
 * user needs to find. A session that answers nothing is simply absent,
 * which is the same as idle - a run that ended is not an error here.
 *
 * @param ids - The session ids to ask about.
 * @returns The subset that are live.
 */
function useLiveSessions(ids: string[]): Set<string> {
  const key =
    ids.length > 0
      ? `${API_BASE}/api/chat/status?session=${ids.join(",")}`
      : null;
  const { data } = useSWR<Record<string, { live?: boolean }>>(
    key,
    async () => {
      const entries = await Promise.all(
        ids.map(async (id) => {
          try {
            const resp = await fetch(
              `${API_BASE}/api/chat/status?session=${encodeURIComponent(id)}`,
            );
            if (!resp.ok) return [id, { live: false }] as const;
            const body = await resp.json();
            return [id, { live: body.live === true }] as const;
          } catch {
            return [id, { live: false }] as const;
          }
        }),
      );
      return Object.fromEntries(entries);
    },
    { refreshInterval: 4000 },
  );
  const live = React.useMemo(() => {
    const out = new Set<string>();
    for (const [id, state] of Object.entries(data ?? {})) {
      if (state?.live) out.add(id);
    }
    return out;
  }, [data]);
  return live;
}

/**
 * What a row shows: the session's own title once it has been renamed, and
 * the first user message until then.
 *
 * The two fields hold different things - `title` starts as the generated
 * `project - date` and `subtitle` is the first user message - so showing
 * the subtitle over the title made a rename in the history page invisible
 * here. A renamed title is the user's own words and wins.
 *
 * @param session - The session to label.
 * @returns The label for its row.
 */
function rowLabel(session: ServerSession): string {
  const generated = /^[\w.-]+ · \d{4}-\d{2}-\d{2}$/.test(session.title);
  return generated ? session.subtitle || session.title : session.title;
}

/**
 * How long ago a session moved, in words a list can show.
 *
 * @param iso - The session's `updated_at`.
 * @returns A short relative label.
 */
function ago(iso: string): string {
  const then = new Date(iso).getTime();
  if (!Number.isFinite(then)) return "";
  const seconds = Math.max(0, Math.round((Date.now() - then) / 1000));
  if (seconds < 60) return "just now";
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

/** One delegated run as the runs endpoint reports it. */
interface SessionRun {
  task_id: string;
  agent: string;
  description: string;
  status: string;
  child_session: string;
  run_id: string;
}

/**
 * The delegated runs a session started, so the rail can show them.
 *
 * Read per session, from the library's own handle fields - ``conversation_id``
 * for the child's own session, ``parent_run_id`` for where it came from -
 * folded into an index that outlives the turn. A run the endpoint does not
 * name is simply absent, which is the same as none.
 *
 * @param sessionId - The session to read, or null to read nothing.
 * @returns Its runs, empty until the request answers.
 */
function useSessionRuns(sessionId: string | null): SessionRun[] {
  const key = sessionId
    ? `${API_BASE}/api/sessions/${encodeURIComponent(sessionId)}/runs`
    : null;
  const { data } = useSWR<{ runs?: SessionRun[] }>(
    key,
    async (url: string) => {
      const resp = await fetch(url);
      if (!resp.ok) return { runs: [] };
      return resp.json();
    },
    { refreshInterval: 5000 },
  );
  return data?.runs ?? [];
}

export interface SessionSidebarProps {
  /** The session this browser is in. */
  sessionId: string | null;
  /** Open one session, adopting it as this window's conversation. */
  onOpen: (id: string) => void;
  /** Start a fresh chat. */
  onNew: () => void;
  /** The agent and model panel, rendered inside the rail. */
  settings?: React.ReactNode;
  /** Rail width in px, and the setter the drag handle drives. */
  width: number;
  onWidthChange: (width: number) => void;
}

/** Sessions, live, in one rail: open any of them without leaving chat. */
export default function SessionSidebar({
  sessionId,
  onOpen,
  onNew,
  settings,
  width,
  onWidthChange}: SessionSidebarProps) {
  const [query, setQuery] = React.useState("");
  const { data, isLoading, mutate } = useSWR<ServerSession[]>(
    SESSIONS_KEY,
    fetchSessions,
    CATALOG_SWR_OPTIONS,
  );

  const sessions = React.useMemo(() => {
    const all = data ?? [];
    const needle = query.trim().toLowerCase();
    if (!needle) return all;
    return all.filter((s) =>
      `${s.title} ${s.subtitle} ${s.id}`.toLowerCase().includes(needle),
    );
  }, [data, query]);

  // Drag the rail's right edge to resize. A pointer-capture loop rather
  // than a library dependency: the handle moves the provider's own
  // ``--sidebar-width`` variable by reporting px upward, so the primitive
  // stays untouched and the width survives a reload.
  const onResizePointerDown = React.useCallback(
    (event: React.PointerEvent<HTMLDivElement>) => {
      event.preventDefault();
      const startX = event.clientX;
      const startWidth = width;
      const move = (e: PointerEvent) => {
        const next = Math.min(
          Math.max(220, startWidth + (e.clientX - startX)),
          560,
        );
        onWidthChange(next);
      };
      const up = () => {
        window.removeEventListener("pointermove", move);
        window.removeEventListener("pointerup", up);
        document.body.style.cursor = "";
      };
      window.addEventListener("pointermove", move);
      window.addEventListener("pointerup", up);
      document.body.style.cursor = "col-resize";
    },
    [onWidthChange, width],
  );

  const live = useLiveSessions(
    React.useMemo(() => (data ?? []).map((s) => s.id), [data]),
  );
  const runs = useSessionRuns(sessionId);
  const [renamingId, setRenamingId] = React.useState<string | null>(null);
  const [draft, setDraft] = React.useState("");

  /** Rename in place: the row's own title, sent to the session's record. */
  const commitRename = React.useCallback(
    async (id: string) => {
      const title = draft.trim();
      setRenamingId(null);
      if (!title) return;
      await fetch(`${API_BASE}/api/sessions/${encodeURIComponent(id)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title })});
      await mutate();
    },
    [draft, mutate],
  );

  return (
    <div className="relative h-full min-h-0">
      <Sidebar className="h-full border-r" collapsible="icon">
        <SidebarHeader>
          <div className="flex items-center justify-between gap-1 px-2 py-1.5">
            <span className="text-sm font-semibold">Sessions</span>
            {/* The rail's own collapse control: without one the rail can be
              hidden only by resizing it to nothing. */}
            <SidebarTrigger className="ml-auto" />
            <button
              aria-label="New chat"
              className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
              title="New chat"
              type="button"
              onClick={onNew}
            >
              <RiAddLine size={16} />
            </button>
          </div>
          <SidebarInput
            placeholder="Search sessions"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>
              {isLoading ? "Loading…" : `${sessions.length} sessions`}
            </SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {sessions.map((session) => {
                  const active = session.id === sessionId;
                  const isLive = live.has(session.id);
                  const renaming = renamingId === session.id;
                  return (
                    <SidebarMenuItem key={session.id}>
                      {renaming ? (
                        /* Rename in the rail: the generated titles are all
                         `project - date`, so without this a user cannot
                         tell two sessions apart or find one again. */
                        <div className="flex items-center gap-1 px-1 py-0.5">
                          <input
                            autoFocus
                            className="h-7 min-w-0 flex-1 rounded border bg-transparent px-2 text-xs outline-none focus-visible:ring-1"
                            value={draft}
                            onChange={(e) => setDraft(e.target.value)}
                            onClick={(e) => e.stopPropagation()}
                            onKeyDown={(e) => {
                              if (e.key === "Enter")
                                void commitRename(session.id);
                              if (e.key === "Escape") setRenamingId(null);
                            }}
                          />
                          <button
                            aria-label="Save title"
                            className="rounded p-1 text-muted-foreground hover:text-foreground"
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              void commitRename(session.id);
                            }}
                          >
                            <RiCheckLine size={14} />
                          </button>
                        </div>
                      ) : (
                        <SidebarMenuButton
                          isActive={active}
                          tooltip={`${rowLabel(session)}\n${session.id}${isLive ? "\nRunning now" : ""}`}
                          onClick={() => onOpen(session.id)}
                        >
                          {/* Live marker: a session that is working right now
                            is the one worth opening, and nothing on screen
                            said so. */}
                          <span
                            aria-label={isLive ? "Running now" : "Idle"}
                            className={`size-1.5 shrink-0 rounded-full ${isLive ? "bg-success" : "bg-muted-foreground/40"}`}
                            role="status"
                          />
                          <span className="min-w-0 flex-1 truncate text-left">
                            {rowLabel(session)}
                          </span>
                          <span className="shrink-0 text-[10px] text-muted-foreground">
                            {ago(session.updated_at)}
                          </span>
                        </SidebarMenuButton>
                      )}
                      <SidebarMenuAction
                        showOnHover
                        onClick={(e: React.MouseEvent) => {
                          e.stopPropagation();
                          setDraft(rowLabel(session));
                          setRenamingId(session.id);
                        }}
                      >
                        <RiEditLine size={12} />
                        <span className="sr-only">Rename session</span>
                      </SidebarMenuAction>
                    </SidebarMenuItem>
                  );
                })}
                {/* The runs this session started, nested under it: each
                  one opens the peer's OWN session, which is the whole
                  point - following a run into the conversation it is
                  having, not reading a summary of it. */}
                {sessionId && runs.length > 0 && (
                  <div className="mt-1 border-l border-border/60 pl-2">
                    <p className="px-1 py-1 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                      Runs this session started
                    </p>
                    {runs.map((run) => (
                      <button
                        key={run.task_id || run.run_id || run.child_session}
                        className="flex w-full items-center gap-1.5 rounded px-1.5 py-1 text-left text-xs hover:bg-muted"
                        title={`${run.agent}: ${run.description}\n${run.child_session}`}
                        type="button"
                        onClick={() => {
                          if (run.child_session) onOpen(run.child_session);
                        }}
                      >
                        <span
                          className={`size-1.5 shrink-0 rounded-full ${run.status === "running" ? "bg-success" : "bg-muted-foreground/40"}`}
                          role="status"
                        />
                        <span className="min-w-0 flex-1 truncate">
                          {run.agent || "peer"}
                        </span>
                        <span className="shrink-0 text-[10px] text-muted-foreground">
                          {run.status}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
                {!isLoading && sessions.length === 0 && (
                  <p className="px-2 py-1.5 text-xs text-muted-foreground">
                    No sessions yet.
                  </p>
                )}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>

        <SidebarSeparator />
        <SidebarFooter>
          {/* Rendered ALWAYS, with its own trigger. Gating it behind a
            second toggle made the rail's button open an empty panel: the
            drawer's own Settings button was the real one, two clicks
            away, which is exactly what "does nothing" looked like. */}
          {settings}
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton tooltip="Agent & model settings">
                <RiSettings3Line size={14} />
                <span>Agent & model</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem>
              <SidebarMenuButton
                isDisabled={!sessionId}
                onClick={() => onOpen(sessionId ?? "")}
              >
                <RiUserLine size={14} />
                <span>This session</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarFooter>
      </Sidebar>
      <div
        aria-label="Resize session sidebar"
        aria-orientation="vertical"
        className="absolute inset-y-0 right-0 z-20 hidden w-1 cursor-col-resize bg-border/40 transition-colors hover:bg-primary md:block"
        role="separator"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft") onWidthChange(Math.max(220, width - 24));
          if (e.key === "ArrowRight") onWidthChange(Math.min(560, width + 24));
        }}
        onPointerDown={onResizePointerDown}
      />
    </div>
  );
}
