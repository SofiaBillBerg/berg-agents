/*
 * The agent settings drawer.
 *
 * One conversation runs as one agent, and every agent in the tree runs on
 * a model. Both are the session's own choice, so both are set here rather
 * than in a process-global picker: reopening the conversation runs what
 * it ran, and the header's agent and model selectors show what was
 * chosen.
 *
 * Two choices, kept apart because they change for different reasons: you
 * switch agent to get a different brain for the work, and you switch a
 * model when a brain is too slow or too weak. The drawer therefore edits
 * both and writes only what CHANGED - the record merges, so a row left
 * alone keeps what it holds and an empty model restores that agent's
 * configured default.
 *
 * It opens from the chat tab and closes on save, but it is not a modal
 * you must answer first: one can reopen it at any moment during a chat,
 * to look or to edit.
 */

import * as React from "react";
import { Autocomplete, useFilter } from "react-aria-components";
import { RiCheckLine, RiCloseLine, RiSettings3Line } from "@remixicon/react";

import { useAgentSettings } from "@/app/hooks/useAgentSettings";
import { DEFAULT_AGENT } from "@/lib/backendCatalog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import {
  Drawer,
  DrawerClose,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
  DrawerTrigger} from "@/components/ui/drawer";
import { useSidebar } from "@/components/ui/sidebar.tsx";
import {
  Select,
  SelectEmpty,
  SelectInput,
  SelectItem,
  SelectList,
  SelectPopover,
  SelectTrigger,
  SelectValue} from "@/components/ui/select";

export interface AgentSettingsDrawerProps {
  /** The open conversation; null until one exists. */
  sessionId: string | null;
}

/** Default panel width, matching the 24rem the popup would use anyway. */
const DEFAULT_WIDTH = 384;
/** Narrowest the panel may be dragged to: below this the agent rows
    cannot show a model name and its picker side by side. */
const MIN_WIDTH = 320;
/** Widest, so a very wide panel cannot swallow the transcript it is
    meant to sit beside. */
const MAX_WIDTH_FRACTION = 0.8;

/** The panel width, restored from what the user last dragged it to. */
function loadWidth(): number {
  if (typeof window === "undefined") return DEFAULT_WIDTH;
  const stored = Number(window.localStorage.getItem(DRAWER_WIDTH_KEY) ?? "");
  return Number.isFinite(stored) && stored >= MIN_WIDTH
    ? stored
    : DEFAULT_WIDTH;
}

/** Where the chosen width is remembered between opens and reloads. */
const DRAWER_WIDTH_KEY = "berg-agent-settings-width";

/**
 * Which agent this conversation talks as.
 *
 * Kept apart from the model rows on purpose: the pointer says which brain
 * the chat is, and the map says which model each brain uses. They change
 * for different reasons, so they are edited in different places.
 */
function ActiveAgentPicker({
  agents,
  active,
  onChange}: {
  agents: { id: string; name: string }[];
  active: string;
  onChange: (id: string) => void;
}) {
  const [query, setQuery] = React.useState("");
  const contains = useSearchFilter();
  const matches = React.useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) return agents;
    return agents.filter((agent) =>
      `${agent.id} ${agent.name}`.toLowerCase().includes(needle),
    );
  }, [agents, query]);

  return (
    <div className="py-3">
      <label className="text-xs font-medium" htmlFor="active-agent-search">
        This chat talks as
      </label>
      <div className="mt-1.5 flex gap-2">
        <input
          aria-label="Search agents"
          className="h-8 min-w-0 flex-1 rounded-md border bg-transparent px-2 text-xs outline-none focus-visible:ring-1"
          id="active-agent-search"
          placeholder="Search agents"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Select
          aria-label="Agent this chat runs as"
          className="w-56 text-xs"
          placeholder="General"
          selectedKey={active || null}
          onSelectionChange={(key) => {
            if (key == null) return;
            onChange(String(key) === "chat" ? "" : String(key));
          }}
        >
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          <Autocomplete filter={contains}>
            <SelectPopover className="w-72">
              {/* Labelled: an unlabelled SearchField warns on every
                  render of this row, and leaves the model search box
                  unnamed for a screen reader. */}
              <SelectInput aria-label="Search agents" />
              <SelectList
                className="max-h-56"
                renderEmptyState={() => (
                  <SelectEmpty>
                    {query ? "No agent matches that." : "No agents loaded."}
                  </SelectEmpty>
                )}
              >
                {matches.map((agent) => (
                  <SelectItem
                    key={agent.id}
                    id={agent.id}
                    textValue={`${agent.id} ${agent.name}`}
                  >
                    {/* The description rides a span's own title: a list
                        row shows the description truncated, and
                        ListBoxItem takes no `title` of its own. */}
                    <span
                      className="truncate"
                      title={`${agent.id} — ${agent.name || "no description"}`}
                    >
                      {agent.name || agent.id}
                    </span>
                  </SelectItem>
                ))}
              </SelectList>
            </SelectPopover>
          </Autocomplete>
        </Select>
      </div>
    </div>
  );
}

/** One agent's row: who it is, and which model it runs on. */
/** Case-insensitive substring match, for the searchable selects. */
function useSearchFilter() {
  return useFilter({ sensitivity: "base" }).contains;
}

function AgentRow({
  id,
  label,
  description,
  model,
  catalog,
  onChange,
  origin,
  specPath}: {
  id: string;
  label: string;
  /** What the agent is, in a sentence - shown as a hover tooltip. */
  description?: string;
  model: string;
  catalog: { name: string; model: string }[];
  onChange: (model: string) => void;
  /** Which kind of agent this is: berg's own, or the user's installed file. */
  origin?: string;
  /** The file a spec agent was read from, so the drawer can point at it. */
  specPath?: string;
}) {
  const [open, setOpen] = React.useState(false);
  const contains = useSearchFilter();
  // The select's key resets it per open: react-aria keeps the last
  // filtered list mounted, so a second open would otherwise start on a
  // list already narrowed to the previously typed text.
  const [nonce, setNonce] = React.useState(0);
  const selected = catalog.find((entry) => entry.model === model);
  const display = selected
    ? `${selected.name} (${selected.model})`
    : "Configured default";
  const dirty = model !== "";

  return (
    <div className="flex items-center justify-between gap-3 py-2">
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          {/* The agent's NAME is the label - short and unique, so a row can be
              identified at a glance. The description is the long part,
              so it rides the hover and can be read whole: labelling a
              row by a truncated sentence (what this did before) made
              the list impossible to scan. */}
          <span
            className="truncate text-sm font-medium"
            title={description ? `${label} — ${description}` : label}
          >
            {label}
          </span>
          {/* The chat agent, by the CONSTANT rather than the literal:
              the roster renamed `chat` to `general`, and a row keyed on
              the old name silently stopped matching - a badge that
              renders for nothing is the same class of bug as a lookup
              that falls through. */}
          {id === DEFAULT_AGENT && (
            <Badge className="text-[10px]" variant="secondary">
              this chat
            </Badge>
          )}
          {/* A user's own agent, marked as theirs. Without this an
              installed agent is indistinguishable from a shipped one,
              and the file it lives in is invisible. */}
          {origin === "spec" && (
            <Badge className="text-[10px]" title={specPath} variant="outline">
              yours
            </Badge>
          )}
        </div>
        {/* The model line is truncated too, and "Configured default" says
              nothing about WHICH model - so the hover names it, or says
              plainly that configuration decides. */}
        <p
          className="truncate text-xs text-muted-foreground"
          title={model || "The model this agent's configuration gives it"}
        >
          {display}
        </p>
      </div>
      <div className="flex shrink-0 items-center gap-1.5">
        {dirty && (
          <Button
            aria-label={`Restore the configured default for ${label}`}
            className="size-7"
            size="icon"
            variant="ghost"
            onPress={() => onChange("")}
          >
            <RiCloseLine aria-hidden="true" className="size-3.5" />
          </Button>
        )}
        <Select
          aria-label={`Model for ${label}`}
          className="w-56 text-xs"
          isOpen={open}
          placeholder="Search a model"
          selectedKey={model || null}
          onOpenChange={(next) => {
            setOpen(next);
            if (next) setNonce((n) => n + 1);
          }}
          onSelectionChange={(key) => {
            if (key == null) return;
            onChange(String(key));
            setOpen(false);
          }}
        >
          <SelectTrigger className="h-8 text-xs">
            <SelectValue />
          </SelectTrigger>
          {/* Autocomplete is what makes the search box filter: without it
              the SelectInput takes text that goes nowhere. */}
          <Autocomplete filter={contains}>
            <SelectPopover className="w-72">
              <SelectInput aria-label={`Search models for ${label}`} />
              <SelectList
                key={`list-${nonce}`}
                className="max-h-64"
                renderEmptyState={() => (
                  <SelectEmpty>No model matches that.</SelectEmpty>
                )}
              >
                {catalog.map((entry, index) => (
                  <SelectItem
                    key={`${entry.name}-${entry.model}-${index}`}
                    id={entry.model}
                    textValue={`${entry.name} ${entry.model}`}
                  >
                    {entry.name} ({entry.model})
                  </SelectItem>
                ))}
              </SelectList>
            </SelectPopover>
          </Autocomplete>
        </Select>
      </div>
    </div>
  );
}

export function AgentSettingsDrawer({ sessionId }: AgentSettingsDrawerProps) {
  const {
    draft,
    error,
    saving,
    setModel,
    setActiveAgent,
    setDiscoverable,
    save} = useAgentSettings(sessionId);
  const [open, setOpen] = React.useState(false);
  // This drawer lives in the sidebar footer, so its trigger follows the
  // rail: a labelled button expanded, an icon button collapsed to the
  // rail's icon width. Hiding it when collapsed hid settings entirely.
  const { state: sidebarState } = useSidebar();
  const iconOnly = sidebarState === "collapsed";
  const rows = draft.rows;
  // The panel's width, draggable from its left edge. Read once on mount
  // rather than on every open: a width chosen last week is still the one
  // wanted, and reading per-open would fight a width dragged mid-session.
  const [width, setWidth] = React.useState(loadWidth);

  /**
   * Drag the panel's left edge.
   *
   * The drawer sits against the right of the window, so dragging LEFT
   * widens it and dragging right narrows it - which is the direction a
   * resize handle on a right-hand panel reads as, and the opposite of
   * what a naive `clientX` delta would do.
   *
   * @param event - The pointer press that starts the drag.
   */
  const onResizePointerDown = (event: React.PointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    const startX = event.clientX;
    const startWidth = width;
    const limit = Math.max(
      MIN_WIDTH,
      Math.round(window.innerWidth * MAX_WIDTH_FRACTION),
    );
    event.currentTarget.setPointerCapture(event.pointerId);
    const move = (moveEvent: PointerEvent) => {
      const next = startWidth + (startX - moveEvent.clientX);
      setWidth(Math.min(limit, Math.max(MIN_WIDTH, next)));
    };
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.localStorage.setItem(DRAWER_WIDTH_KEY, String(width));
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };

  return (
    <Drawer
      disablePointerDismissal
      // Trap focus so Tab stays inside the settings form, while the
      // page behind stays scrollable and clickable - this drawer is
      // meant to be opened mid-chat, not to take the conversation over.
      // An outside press must not close it either: that would silently
      // discard edits the user had not saved.
      modal="trap-focus"
      open={open}
      swipeDirection="right"
      onOpenChange={setOpen}
    >
      <DrawerTrigger
        render={
          iconOnly ? (
            <Button
              aria-label="Agent and model settings"
              size="icon-xs"
              variant="ghost"
            >
              <RiSettings3Line aria-hidden="true" className="size-3.5" />
            </Button>
          ) : (
            <Button
              aria-label="Agent and model settings"
              className="w-full justify-start rounded-md px-1.5 text-xs text-primary hover:bg-sidebar-accent"
              size="xs"
              variant="ghost"
            >
              <RiSettings3Line aria-hidden="true" className="size-3.5" />
              Settings
            </Button>
          )
        }
      />
      <DrawerContent
        className="w-[var(--drawer-content-width)]"
        style={
          {
            // The popup sizes itself from this variable; setting it here
            // is what makes the panel draggable at all, because its own
            // width is fixed at 24rem by the component's classes.
            "--drawer-content-width": `${width}px`} as React.CSSProperties
        }
      >
        {/* The handle, on the panel's free (left) edge. Invisible bars
            are hard to find, so it carries a visible grip; it sits above
            the panel's own content and takes the pointer exclusively. */}
        <div
          aria-hidden="true"
          className="absolute inset-y-0 left-0 z-10 w-1.5 cursor-col-resize bg-border/40 opacity-0 transition-opacity hover:opacity-100 focus-visible:opacity-100"
          role="separator"
          tabIndex={-1}
          title="Drag to resize"
          onPointerDown={onResizePointerDown}
        />
        <DrawerHeader className="border-b">
          <DrawerTitle>Agents & models</DrawerTitle>
          <DrawerDescription>
            Which agent this chat talks as, and the model each agent runs on. An
            agent left on its default keeps the model configuration gives it.
          </DrawerDescription>
        </DrawerHeader>

        <div className="flex-1 overflow-y-auto px-4">
          {sessionId === null ? (
            <p className="py-6 text-sm text-muted-foreground">
              Start the conversation first — a chat&apos;s settings are its own,
              so there is a session to record them on.
            </p>
          ) : error ? (
            <p className="py-6 text-sm text-destructive">
              Could not read this chat&apos;s settings: {error.message}
            </p>
          ) : (
            <>
              <div className="border-b">
                <ActiveAgentPicker
                  active={draft.activeAgent}
                  agents={rows.map((row) => ({
                    id: row.id,
                    // The NAME here too, not the description: the picker
                    // lists the agents, and a list of sentences cannot be
                    // scanned for the one wanted.
                    name: row.name || row.id,
                    description: row.description}))}
                  onChange={setActiveAgent}
                />
              </div>
              <div className="divide-y">
                {rows.map((row) => (
                  <AgentRow
                    key={row.id}
                    catalog={draft.catalog}
                    description={row.description}
                    id={row.id}
                    label={row.name || row.id}
                    model={draft.models[row.id] ?? ""}
                    origin={row.origin}
                    specPath={row.spec_path}
                    onChange={(model) => setModel(row.id, model)}
                  />
                ))}
              </div>
              <p className="py-4 text-xs text-muted-foreground">
                {rows.length} agent{rows.length === 1 ? "" : "s"}. A model that
                needs a key you have not configured will not appear until its
                provider does.
              </p>
              {/* This session's own consent. Off, and no other agent in
                  this project can message it - the peer list drops it and a
                  send to it is refused, so the switch is the boundary rather
                  than a hint. */}
              <label className="flex items-center justify-between gap-3 border-t py-3">
                <span className="text-xs">
                  Make this session discoverable for other agents
                </span>
                <Switch
                  aria-label="Make this session discoverable for other agents"
                  isSelected={draft.discoverable}
                  size="sm"
                  onChange={setDiscoverable}
                />
              </label>
            </>
          )}
        </div>

        <DrawerFooter className="border-t">
          {error ? null : (
            <div className="flex items-center gap-2">
              <Button
                className="flex-1"
                isDisabled={saving || sessionId === null}
                size="sm"
                onPress={async () => {
                  await save();
                  setOpen(false);
                }}
              >
                <RiCheckLine aria-hidden="true" className="size-3.5" />
                {saving ? "Saving…" : "Save settings"}
              </Button>
              <DrawerClose
                render={
                  <Button size="sm" variant="outline">
                    Cancel
                  </Button>
                }
              />
            </div>
          )}
        </DrawerFooter>
      </DrawerContent>
    </Drawer>
  );
}

export default AgentSettingsDrawer;
