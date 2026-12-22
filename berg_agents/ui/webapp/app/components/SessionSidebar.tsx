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
 * one more. Live runs arrive over one SSE subscription and are marked, because a session that is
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
import { ChevronDown } from "lucide-react";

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
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  SidebarSeparator,
  SidebarTrigger} from "@/components/ui/sidebar.tsx";
import { API_BASE } from "@/envConfig";
import { useLiveSessions } from "@/harness";
import {
  Collapsible,
  CollapsibleTrigger} from "@/components/ui/collapsible.tsx";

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

/** Revalidate on focus and on any live-set change; no fixed timer —
 * a session that starts working announces it over the shared
 * /api/chat/live stream, and the list re-reads when that flips. */
const CATALOG_SWR_OPTIONS = {
  revalidateOnFocus: true} as const;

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
function useSessionRuns(
  sessionId: string | null,
  active: boolean,
): SessionRun[] {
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
    // Poll only while the session is actually running; idle sessions
    // load once and wait for the live-set flip or a focus to revalidate.
    { refreshInterval: active ? 4000 : 0, revalidateOnFocus: true },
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

  const { live, waiting } = useLiveSessions();
  const sessionActive =
    sessionId !== null && (live.has(sessionId) || waiting.has(sessionId));
  const runs = useSessionRuns(sessionId, sessionActive);
  const [renamingId, setRenamingId] = React.useState<string | null>(null);
  const [draft, setDraft] = React.useState("");
  // A session that starts (or stops) working reorders the list by
  // updated_at; re-read when the live set actually changes, not on a
  // timer.
  const liveKey = React.useMemo(
    () => [...live, ...waiting].sort().join("|"),
    [live, waiting],
  );
  const previousLiveKey = React.useRef(liveKey);
  React.useEffect(() => {
    if (previousLiveKey.current !== liveKey) {
      previousLiveKey.current = liveKey;
      void mutate();
    }
  }, [liveKey, mutate]);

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
          <Collapsible className={"group/collapsible"} defaultExpanded={false}>
            <SidebarGroup>
              <SidebarGroupLabel elementType={CollapsibleTrigger}>
                {isLoading ? "Loading…" : `${sessions.length} sessions`}
                <ChevronDown className="ml-auto transition-transform group-data-expanded/collapsible:rotate-180" />
              </SidebarGroupLabel>
              <SidebarGroupContent>
                <SidebarMenuSub>
                  {sessions.map((session) => {
                    const active = session.id === sessionId;
                    const isWaiting = waiting.has(session.id);
                    const isLive = !isWaiting && live.has(session.id);
                    const renaming = renamingId === session.id;
                    return (
                      <SidebarMenuSubItem key={session.id}>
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
                            tooltip={`${rowLabel(session)}\n${session.id}${isWaiting ? "\nWaiting on you" : isLive ? "\nRunning now" : "\nReady"}`}
                            onClick={() => onOpen(session.id)}
                          >
                            {/* Live marker: waiting (needs the user) beats
                            working beats resting. */}
                            <span
                              aria-label={
                                isWaiting
                                  ? "Waiting on you"
                                  : isLive
                                    ? "Running now"
                                    : "Ready"
                              }
                              className={`size-1.5 shrink-0 rounded-full ${isWaiting ? "bg-warning" : isLive ? "bg-success" : "bg-muted-foreground/40"}`}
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
                      </SidebarMenuSubItem>
                    );
                  })}
                  <SidebarSeparator />
                  {/* The runs this session started, nested under it: each
                  one opens the peer's OWN session, which is the whole
                  point - following a run into the conversation it is
                  having, not reading a summary of it. */}

                  <SidebarMenuSubItem>
                    {sessionId && runs.length > 0 && (
                      <div className="mt-1 border-l border-border/60 pl-2">
                        <SidebarGroupLabel elementType={CollapsibleTrigger}>
                          <p className="px-1 py-1 text-[10px] font-medium uppercase tracking-wide text-muted-foreground">
                            Runs this session started
                          </p>
                          <ChevronDown className="ml-auto transition-transform group-data-expanded/collapsible:rotate-180" />
                        </SidebarGroupLabel>
                        {runs.map((run) => (
                          <SidebarMenuSubButton
                            key={run.task_id || run.run_id || run.child_session}
                            aria-label={`${run.agent}: ${run.description}\n${run.child_session}`}
                            className="flex w-full items-center gap-1.5 rounded px-1.5 py-1 text-left text-xs hover:bg-muted"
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
                          </SidebarMenuSubButton>
                        ))}
                      </div>
                    )}
                    {!isLoading && sessions.length === 0 && (
                      <p className="px-2 py-1.5 text-xs text-muted-foreground">
                        No sessions yet.
                      </p>
                    )}
                  </SidebarMenuSubItem>
                </SidebarMenuSub>
              </SidebarGroupContent>
            </SidebarGroup>
          </Collapsible>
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
