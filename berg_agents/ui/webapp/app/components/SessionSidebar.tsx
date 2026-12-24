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
  RiApps2Line,
  RiCheckLine,
  RiDeleteBinLine,
  RiEditLine,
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
  SESSIONS_KEY,
  fetchSessions,
  sessionRowLabel as rowLabel,
  type SessionListItem} from "@/app/hooks/useSessionParent";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger} from "@/components/ui/collapsible.tsx";

/** One session as the server reports it (the shared list item shape). */
type ServerSession = SessionListItem;

/** Revalidate on focus and on any live-set change; no fixed timer —
 * a session that starts working announces it over the shared
 * /api/chat/live stream, and the list re-reads when that flips. */
const CATALOG_SWR_OPTIONS = {
  revalidateOnFocus: true} as const;

/* The row label is sessionRowLabel from the shared session-list hook,
 * imported as rowLabel below. */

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
  /** Plugins catalog open state and setter (moved from header). */
  showCatalog: boolean;
  setShowCatalog: React.Dispatch<React.SetStateAction<boolean>>;
  /** Clears the open side surface, so the catalog owns the side alone. */
  setSideSurfaceId: React.Dispatch<React.SetStateAction<string | null>>;
}

/** Sessions, live, in one rail: open any of them without leaving chat. */
export default function SessionSidebar({
  sessionId,
  onOpen,
  onNew,
  settings,
  width,
  onWidthChange,
  showCatalog,
  setShowCatalog,
  setSideSurfaceId}: SessionSidebarProps) {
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

  /** Delete a session from the rail, with the browser's own confirmation.
   *
   * The record is the server's; deleting the session this window is in
   * would leave the transcript pointing at nothing, so that case starts a
   * fresh chat instead of leaving a dead conversation open.
   */
  const deleteSession = React.useCallback(
    async (id: string) => {
      if (!window.confirm("Delete this session? This cannot be undone.")) {
        return;
      }
      await fetch(`${API_BASE}/api/sessions/${encodeURIComponent(id)}`, {
        method: "DELETE"});
      await mutate();
      if (id === sessionId) onNew();
    },
    [mutate, onNew, sessionId],
  );

  // A delegated peer's session names its lead on the record (`parent`,
  // written when the record is created); the older sessions predate that
  // field and carry "peer of <parent id>" as their subtitle instead, so
  // that spelling is read as a fallback. Fold the flat list into roots
  // and their children so a lead's sessions sit under it, not beside it.
  const { roots, childrenByParent, parentByChild } = React.useMemo(() => {
    const byId = new Map(sessions.map((session) => [session.id, session]));
    const childrenByParent = new Map<string, ServerSession[]>();
    const parentByChild = new Map<string, string>();
    const childIds = new Set<string>();
    for (const session of sessions) {
      const legacy = /^peer of (\S+)/.exec(session.subtitle ?? "");
      const parent = (session.parent || legacy?.[1] || "").trim();
      if (!parent || parent === session.id || !byId.has(parent)) continue;
      const list = childrenByParent.get(parent) ?? [];
      list.push(session);
      childrenByParent.set(parent, list);
      parentByChild.set(session.id, parent);
      childIds.add(session.id);
    }
    const roots = sessions.filter((session) => !childIds.has(session.id));
    return { roots, childrenByParent, parentByChild };
  }, [sessions]);

  // Whether the session list itself is folded by its header toggle.
  const [sessionsOpen, setSessionsOpen] = React.useState(true);
  /** Active row briefly marked when "This session" is pressed. */
  const [highlightedId, setHighlightedId] = React.useState<string | null>(null);
  const highlightTimer = React.useRef<number | null>(null);

  // Which lead rows are expanded. Collapsed by default: the member
  // sessions are the detail, the lead is the thing a user scans for.
  const [expandedLeads, setExpandedLeads] = React.useState<Set<string>>(
    () => new Set(),
  );
  const toggleLead = React.useCallback((id: string) => {
    setExpandedLeads((previous) => {
      const next = new Set(previous);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  // Follow the open session: when the selection changes to a session that
  // sits in a tree, expand that tree (its lead chain, and itself when it
  // has children) so the active row is visible inside a 60-session list
  // instead of hidden under collapsed chevrons. Applied during render
  // (React's "adjust state when a prop changes" pattern) rather than in an
  // effect, so the list is expanded by the same paint the selection lands.
  // The key includes the parentage maps' size, so a session opened before
  // its tree data loaded still expands once the data arrives. Only on
  // change: a tree the reader collapses by hand while staying put stays
  // collapsed.
  const followKey = sessionId
    ? `${sessionId}|${parentByChild.size}|${(childrenByParent.get(sessionId) ?? []).length}`
    : null;
  const [appliedFollowKey, setAppliedFollowKey] = React.useState<string | null>(
    null,
  );
  if (sessionId !== null && followKey !== appliedFollowKey) {
    setAppliedFollowKey(followKey);
    const toExpand = new Set<string>();
    let cursor: string | undefined = parentByChild.get(sessionId);
    const seen = new Set<string>();
    while (cursor && !seen.has(cursor)) {
      seen.add(cursor);
      toExpand.add(cursor);
      cursor = parentByChild.get(cursor);
    }
    if ((childrenByParent.get(sessionId) ?? []).length > 0) {
      toExpand.add(sessionId);
    }
    if (toExpand.size > 0) {
      setExpandedLeads((previous) => {
        const next = new Set(previous);
        for (const id of toExpand) next.add(id);
        return next;
      });
    }
  }

  // Scroll the active row into view once its tree is expanded and the
  // rows have rendered, so opening a nested session lands the reader on
  // that row rather than the top of the list.
  const rowRefs = React.useRef(new Map<string, HTMLElement | null>());
  React.useEffect(() => {
    if (!sessionId) return;
    const frame = requestAnimationFrame(() => {
      rowRefs.current.get(sessionId)?.scrollIntoView({ block: "nearest" });
    });
    return () => cancelAnimationFrame(frame);
  }, [sessionId, expandedLeads, sessions]);

  /** "This session" in the footer: reveal and briefly mark the active row.
   *
   * Opening the session that is already open is a no-op, so the footer
   * button instead brings that row back into view - expanding its tree
   * and the list itself when folded - and flashes a highlight on it.
   */
  const jumpToActiveSession = React.useCallback(() => {
    if (!sessionId) return;
    setSessionsOpen(true);
    const toExpand = new Set<string>();
    let cursor = parentByChild.get(sessionId);
    const seen = new Set<string>();
    while (cursor && !seen.has(cursor)) {
      seen.add(cursor);
      toExpand.add(cursor);
      cursor = parentByChild.get(cursor);
    }
    if ((childrenByParent.get(sessionId) ?? []).length > 0) {
      toExpand.add(sessionId);
    }
    if (toExpand.size > 0) {
      setExpandedLeads((previous) => {
        const next = new Set(previous);
        for (const id of toExpand) next.add(id);
        return next;
      });
    }
    setHighlightedId(sessionId);
    if (highlightTimer.current !== null) {
      window.clearTimeout(highlightTimer.current);
    }
    highlightTimer.current = window.setTimeout(
      () => setHighlightedId(null),
      1400,
    );
    // Wait a frame for the list and trees to expand before scrolling.
    window.setTimeout(() => {
      rowRefs.current.get(sessionId)?.scrollIntoView({ block: "nearest" });
    }, 50);
  }, [childrenByParent, parentByChild, sessionId]);

  React.useEffect(
    () => () => {
      if (highlightTimer.current !== null) {
        window.clearTimeout(highlightTimer.current);
      }
    },
    [],
  );

  /** One session row, with the sessions it spawned nested beneath it.
   *
   * A row is the same at every depth: live marker, label, age, rename and
   * delete on hover. A lead whose delegated peers have their own sessions
   * gets a chevron that expands them in place, collapsed by default -
   * the lead is what a user scans for, the members are the detail.
   */
  const renderSessionRow = (
    session: ServerSession,
    depth: number,
  ): React.ReactNode => {
    const active = session.id === sessionId;
    const isWaiting = waiting.has(session.id);
    const isLive = !isWaiting && live.has(session.id);
    const renaming = renamingId === session.id;
    const children = childrenByParent.get(session.id) ?? [];
    const hasChildren = children.length > 0;
    const expanded = expandedLeads.has(session.id);
    // This row's lead chain contains the open session: the row itself is
    // not active, but its tree is the one being worked in, so it carries
    // a quiet highlight beside the active row's own.
    const descendantActive =
      !active &&
      sessionId !== null &&
      (() => {
        let cursor: string | undefined = parentByChild.get(sessionId);
        const seen = new Set<string>();
        while (cursor && !seen.has(cursor)) {
          if (cursor === session.id) return true;
          seen.add(cursor);
          cursor = parentByChild.get(cursor);
        }
        return false;
      })();
    return (
      <SidebarMenuSubItem
        key={session.id}
        ref={(el: HTMLLIElement | null) => {
          if (el) rowRefs.current.set(session.id, el);
          else rowRefs.current.delete(session.id);
        }}
      >
        {renaming ? (
          /* Rename in the rail: the generated titles are all
             `project - date`, so without this a user cannot tell two
             sessions apart or find one again. */
          <div className="flex items-center gap-1 px-1 py-0.5">
            <input
              autoFocus
              className="h-7 min-w-0 flex-1 rounded border bg-transparent px-2 text-xs outline-none focus-visible:ring-1"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onClick={(e) => e.stopPropagation()}
              onKeyDown={(e) => {
                if (e.key === "Enter") void commitRename(session.id);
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
          <div className="flex items-center" style={{ paddingLeft: depth * 4 }}>
            {hasChildren ? (
              <button
                aria-expanded={expanded}
                aria-label={expanded ? "Collapse sessions" : "Expand sessions"}
                className="shrink-0 rounded p-0.5 text-muted-foreground hover:text-foreground"
                type="button"
                onClick={(event) => {
                  event.stopPropagation();
                  toggleLead(session.id);
                }}
              >
                <ChevronDown
                  className={`size-3 transition-transform ${expanded ? "" : "-rotate-90"}`}
                />
              </button>
            ) : (
              <span aria-hidden="true" className="size-3 shrink-0" />
            )}
            <SidebarMenuButton
              className={`h-7 min-w-0 flex-1 rounded-md px-1.5 text-xs [&_svg]:size-3.5 ${
                descendantActive
                  ? "bg-sidebar-accent/70 text-sidebar-foreground"
                  : ""
              } ${highlightedId === session.id ? "ring-1 ring-primary" : ""}`}
              isActive={active}
              tooltip={`${rowLabel(session)}\n${session.id}${isWaiting ? "\nWaiting on you" : isLive ? "\nRunning now" : "\nReady"}`}
              onClick={() => onOpen(session.id)}
            >
              {/* Live marker: waiting (needs the user) beats working
                  beats resting. */}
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
          </div>
        )}
        <SidebarMenuAction
          showOnHover
          className="group-hover/menu-sub-item:opacity-100"
          onClick={(e: React.MouseEvent) => {
            e.stopPropagation();
            setDraft(rowLabel(session));
            setRenamingId(session.id);
          }}
        >
          <RiEditLine size={12} />
          <span className="sr-only">Rename session</span>
        </SidebarMenuAction>
        <SidebarMenuAction
          showOnHover
          className="right-7 group-hover/menu-sub-item:opacity-100 hover:text-destructive"
          onClick={(e: React.MouseEvent) => {
            e.stopPropagation();
            void deleteSession(session.id);
          }}
        >
          <RiDeleteBinLine size={12} />
          <span className="sr-only">Delete session</span>
        </SidebarMenuAction>
        {hasChildren && expanded && (
          <SidebarMenuSub className="mx-1.5">
            {children.map((child) => renderSessionRow(child, depth + 1))}
          </SidebarMenuSub>
        )}
      </SidebarMenuSubItem>
    );
  };

  return (
    <div className="relative h-full min-h-0">
      {/* No height utility here: the primitive's fixed container sizes
          itself below the 44px navbar (top-11 + h-[calc(100vh-44px)]),
          and an h-full merged after it would win the conflict and push
          the footer 44px past the bottom of the window. */}
      <Sidebar className="border-r" collapsible="icon">
        <SidebarHeader className="gap-1.5 p-1.5">
          <div className="flex items-center justify-between gap-1 px-1 py-0.5">
            {/* Text does not fit a rail collapsed to icons: hiding the
                label and the new-chat button (instead of letting them
                shrink) is what keeps the header at the trigger's own
                width when collapsed. */}
            <span className="text-xs font-semibold group-data-[collapsible=icon]:hidden">
              Sessions
            </span>
            <SidebarTrigger className="ml-auto size-6 [&_svg]:size-3.5" />
            <button
              aria-label="New chat"
              className="rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground group-data-[collapsible=icon]:hidden"
              title="New chat"
              type="button"
              onClick={onNew}
            >
              <RiAddLine size={14} />
            </button>
          </div>
          <SidebarInput
            className="h-7 text-xs group-data-[collapsible=icon]:hidden"
            id={"session-search"}
            placeholder="Search sessions"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </SidebarHeader>
        <SidebarContent>
          <Collapsible
            className="group/collapsible"
            isExpanded={sessionsOpen}
            onExpandedChange={setSessionsOpen}
          >
            <SidebarGroup className="p-1">
              <SidebarGroupLabel
                className="h-7 px-1.5 text-[11px]"
                elementType={CollapsibleTrigger}
              >
                {isLoading ? "Loading…" : `${sessions.length} sessions`}
                <ChevronDown className="ml-auto size-3 transition-transform group-data-expanded/collapsible:rotate-180" />
              </SidebarGroupLabel>
              <CollapsibleContent>
                <SidebarGroupContent>
                  <SidebarMenuSub>
                    {roots.map((session) => renderSessionRow(session, 0))}
                    <SidebarSeparator />
                    {/* The runs this session started, nested under it: each
                  one opens the peer's OWN session, which is the whole
                  point - following a run into the conversation it is
                  having, not reading a summary of it. */}

                    <SidebarMenuSubItem>
                      {sessionId && runs.length > 0 && (
                        <Collapsible defaultExpanded className="group/runs">
                          <div className="mt-1 border-l border-border/60 pl-2">
                            <SidebarGroupLabel
                              className="h-6 px-1 text-[10px] uppercase tracking-wide"
                              elementType={CollapsibleTrigger}
                            >
                              Runs this session started
                              <ChevronDown className="ml-auto size-3 transition-transform group-data-expanded/runs:rotate-180" />
                            </SidebarGroupLabel>
                            <CollapsibleContent>
                              {runs.map((run) => (
                                <SidebarMenuSubButton
                                  key={
                                    run.task_id ||
                                    run.run_id ||
                                    run.child_session
                                  }
                                  aria-label={`${run.agent}: ${run.description}\n${run.child_session}`}
                                  className="flex h-7 w-full items-center gap-1.5 rounded px-1.5 py-0 text-left text-xs hover:bg-muted"
                                  type="button"
                                  onClick={() => {
                                    if (run.child_session)
                                      onOpen(run.child_session);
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
                            </CollapsibleContent>
                          </div>
                        </Collapsible>
                      )}
                      {!isLoading && sessions.length === 0 && (
                        <p className="px-2 py-1.5 text-xs text-muted-foreground">
                          No sessions yet.
                        </p>
                      )}
                    </SidebarMenuSubItem>
                  </SidebarMenuSub>
                </SidebarGroupContent>
              </CollapsibleContent>
            </SidebarGroup>
          </Collapsible>
        </SidebarContent>

        <SidebarSeparator />
        <SidebarFooter className="shrink-0 gap-0.5 p-1.5">
          {/* The agent/model drawer IS the settings surface; the separate
              "Agent & model" menu item was a duplicate. Plugins lives here
              from the header so the top bar only carries quick switches.
              Nothing here hides when the rail collapses to icons: the
              drawer trigger becomes an icon button and the menu buttons
              shrink to icons with tooltips, so every item stays reachable
              in both states (hiding the whole footer is what made Plugins
              unfindable). */}
          {settings}
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton
                className="h-7 rounded-md px-1.5 text-xs [&_svg]:size-3.5"
                isDisabled={!sessionId}
                tooltip="This session"
                onClick={jumpToActiveSession}
              >
                <RiUserLine size={14} />
                <span>This session</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
            <SidebarMenuItem>
              <SidebarMenuButton
                aria-label={showCatalog ? "Hide plugins" : "Show plugins"}
                className="h-7 rounded-md px-1.5 text-xs [&_svg]:size-3.5"
                tooltip="Plugins"
                onPress={() => {
                  setShowCatalog((prev) => !prev);
                  setSideSurfaceId(null);
                }}
              >
                <RiApps2Line size={14} />
                <span>Plugins</span>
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
