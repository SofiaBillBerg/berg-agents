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
 * App component - uses AI SDK v7's useChat hook directly via useAISDKChat.
 *
 * The backend (/api/chat/stream) uses pydantic_ai's VercelAIAdapter to emit
 * native Vercel AI protocol SSE. The frontend uses useChat from
 * @ai-sdk/react to consume it.
 */

import type { ChatMessage } from "@/harness";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  RiAddLine,
  RiArrowDownLine,
  RiArrowUpLine,
  RiFlashlightLine,
  RiHistoryLine} from "@remixicon/react";
import { useRouter } from "next/navigation";
import { Popover } from "react-aria-components";

import {
  type SlashCommandItem,
  SlashCommandPalette} from "./components/SlashCommandAutocomplete";
import { AskUserQuestionnaire } from "./components/AskUserQuestionnaire";
import InputBar from "./components/InputBar.tsx";
import SteeringStrip from "./components/SteeringStrip.tsx";
import ContextGauge from "./components/ContextGauge.tsx";
import ApprovalItem from "./components/ApprovalItem";
import ThemeToggle from "./components/ThemeToggle.tsx";
import ProviderSelector from "./components/ProviderSelector.tsx";
import AgentSettingsDrawer from "./components/AgentSettingsDrawer.tsx";
import SessionSidebar from "./components/SessionSidebar.tsx";
import AgentPanel from "./components/AgentPanel.tsx";
import AgentSelector from "./components/AgentSelector.tsx";
import ChatTranscript, {
  CHAT_SCROLL_ID} from "./components/ChatTranscript.tsx";
import FailureDialog from "./components/FailureDialog";
import { PluginUISurface } from "./plugins/PluginUISurface.tsx";
import { NATIVE_SURFACES } from "./surfaces/native.tsx";
import { PluginCatalog } from "./components/PluginCatalog.tsx";
import Navbar from "./components/Navbar.tsx";
import { setRuntimeSessionId } from "./runtime/berg-runtime.ts";
import { useBackendCatalog } from "./hooks/useBackendCatalog";
import { useSurfaces } from "./hooks/useSurfaces";
import { useSlashCommands } from "./hooks/useSlashCommands";

import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar.tsx";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle} from "@/components/ui/card.tsx";
import { Button } from "@/components/ui/button.tsx";
import { Switch } from "@/components/ui/switch.tsx";
import { Tooltip, TooltipTrigger } from "@/components/ui/tooltip.tsx";
import { buildExportMarkdown } from "@/utils/utils";
import { API_BASE } from "@/envConfig";
import { useAISDKChat, useLiveSessions } from "@/harness";

// Import KaTeX styles for math rendering
import "katex/dist/katex.min.css";

/*
 * Error boundary for lazy-loaded components.
 */
class LazyComponentErrorBoundary extends React.Component<
  { children: React.ReactNode; componentName: string },
  { hasError: boolean; error: Error | null }
> {
  constructor(props: { children: React.ReactNode; componentName: string }) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error(
      `${this.props.componentName} failed to load:`,
      error,
      errorInfo,
    );
  }

  render() {
    if (this.state.hasError) {
      return (
        <Card className="m-4 border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive">
              Failed to load {this.props.componentName}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm">
              The {this.props.componentName} component encountered an error.
            </p>
            <pre className="text-xs mt-2 bg-muted p-2 rounded">
              {this.state.error?.message}
            </pre>
          </CardContent>
        </Card>
      );
    }
    return this.props.children;
  }
}

/*
 * Main chat UI - receives state from useAISDKChat and renders the interface.
 */
function ChatContent() {
  const router = useRouter();
  const aiChat = useAISDKChat();
  /*eslint @typescript-eslint/no-unused-vars: "off"*/
  const {
    messages,
    input,
    setInput,
    isStreaming,
    error: chatError,
    sendMessage,
    stop,
    clearMessages,
    restoreMessages,
    workingHistory,
    steer,
    pendingSteering,
    approvalBatch,
    approvalNotice,
    dismissApprovalNotice,
    respondToApproval,
    respondToAllApprovals,
    editApprovalArgs,
    revertApproval,
    questionBatch,
    respondToQuestion,
    declineAllQuestions,
    failureNotice,
    dismissFailureNotice,
    retryLast,
    sessionId,
    sessionTitle,
    newServerChat,
    openSession} = aiChat;
  // The backend's two catalogs (tools, agents) - one SWR reader each,
  // in ./hooks/useBackendCatalog.
  const { backendTools, agents } = useBackendCatalog();

  // The session rail's width, restored from what the user last dragged it
  // to: a rail that resets on every reload is a rail nobody bothers to size.
  const [railWidth, setRailWidth] = React.useState(() => {
    if (typeof window === "undefined") return 288;
    const stored = Number(
      window.localStorage.getItem("berg.sessionRailWidth") ?? "",
    );
    return Number.isFinite(stored) && stored >= 220 && stored <= 560
      ? stored
      : 288;
  });

  // Publish the active session to plugin surfaces (via window.BergRuntime).
  // A plugin whose storage is per session reads this to name the store it
  // writes to; without it the panel would write to a store no session owns
  // and show a different plan than the model.
  useEffect(() => {
    setRuntimeSessionId(aiChat.sessionId ?? "");
  }, [aiChat.sessionId]);

  // Waiting is a property of the session, not of this client's stream:
  // a park that survived a backend restart belongs to no live run, so
  // the chip reads the pushed waiting set like the sidebar does.
  const { waiting: waitingSessions } = useLiveSessions();

  // Commands for the slash-autocomplete palette
  // Memoised on the catalog, because the palette's key handler reads it
  // on every keystroke and a fresh array each render would rebuild that
  // handler every time.
  const localCommands: SlashCommandItem[] = React.useMemo(
    () => [
      ...backendTools.map((t) => ({
        name: `/${t.name}`,
        description: t.description})),
      { name: "/help", description: "Show help info" },
      { name: "/agents", description: "List available agents" },
      { name: "/stats", description: "Show stats" },
      { name: "/clear", description: "Clear chat history" },
      { name: "/memory", description: "Show shared memory files" },
      { name: "/skills", description: "List agent skills" },
      { name: "/mcps", description: "Show MCP server status" },
      { name: "/exit", description: "Exit chat" },
      // Workspace tools are NOT hand-listed here: the spread above derives
      // one command per tool from the backend catalog, with the tool's own
      // description. A hardcoded entry for a tool that the backend also
      // serves duplicates it in the palette (same React key, two entries).
    ],
    [backendTools],
  );

  // Total questions across the active question batch (one call can carry
  // several), for the question card's header copy.
  const questionCount = questionBatch.reduce(
    (n, q) => n + Math.max(q.questions.length, 1),
    0,
  );

  // Slash commands - the local answers, the cards they land in, and the
  // auto-approve opt-in - live in ./hooks/useSlashCommands.
  const {
    autoApproveEdits,
    toggleAutoApproveEdits,
    toolResults,
    cmdCards,
    addCmdCard,
    dismissCmdCard,
    processSlashCommand} = useSlashCommands({
    apiBase: API_BASE,
    backendTools,
    agents,
    sendMessage,
    clearMessages,
    sessionId,
    openSession,
    messages,
    approvalBatch,
    respondToAllApprovals});

  // -------------------------------------------------------------------------
  // Sessions + conversation navigation
  // -------------------------------------------------------------------------
  /** Show/hide the inline Details & Activity panel. */
  const [showDetails, setShowDetails] = useState(false);
  // The chat input's textarea, so a surface that positions itself
  // against the caret - the slash palette - anchors to the field the
  // user is typing in rather than to the top of the page.
  const chatInputRef = useRef<HTMLTextAreaElement>(null);

  // Side surfaces: the whole machine - which surface is open, how it
  // is presented, how wide, when it re-fetches - lives in
  // ./hooks/useSurfaces.
  const {
    sideSurfaceId,
    setSideSurfaceId,
    showCatalog,
    setShowCatalog,
    surfaceView,
    setSurfaceView,
    sideWidth,
    setSideWidth,
    sideDragging,
    startSideDrag,
    surfaces,
    activeSurface,
    surfaceRefreshKey,
    surfaceCount,
    setSurfaceCount} = useSurfaces({ messages });

  // The open surface's native component, when berg ships one for that
  // id; otherwise the surface is a plugin bundle.
  const NativeSurface = activeSurface
    ? NATIVE_SURFACES[activeSurface.id]
    : undefined;

  /** Scroll the transcript (the page itself never scrolls). */
  const scrollChatTo = (where: "top" | "bottom") => {
    const el = document.getElementById(CHAT_SCROLL_ID);
    if (!el) return;
    el.scrollTo({ top: where === "top" ? 0 : el.scrollHeight });
  };

  /** Park the live chat as a resumable session, then start fresh. */
  const startNewChat = () => {
    stop();
    // NOTE: Server session first (numbered title); local clear only
    // when the backend is unreachable.
    void newServerChat().catch(() => clearMessages());
  };

  /*
   * Execute a tool via the backend /api/tool/execute endpoint.
   *
   * The backend is expected to accept a JSON payload:
   *   { tool: string, args: any }
   * and to respond with a JSON object that contains at least an `output` field
   * (the result of the tool).  Adjust the URL / payload shape to match your
   * actual API.
   */

  // -------------------------------------------------------------------------
  // Send handler - intercepts slash commands, otherwise forwards to AI SDK.
  // While a run is live, sending steers it: the message reaches the model at
  // its next request and nothing in flight is aborted. Otherwise it sends a
  // fresh turn.
  // -------------------------------------------------------------------------
  const forwardToModel = useCallback(
    (text: string) => {
      if (isStreaming) {
        void steer(text);
      } else {
        void sendMessage(text);
      }
    },
    [isStreaming, steer, sendMessage],
  );

  // Guards double submits (fast double-Enter / Enter+click fired two
  // identical POSTs before streaming state flipped). Released shortly
  // after; streaming state (or the interrupt path) owns re-entry
  // protection from there on.
  const sendGuardRef = useRef<string | null>(null);

  const handleSendWrapper = useCallback(() => {
    if (!input.trim()) return;
    if (sendGuardRef.current === input.trim()) return;
    sendGuardRef.current = input.trim();
    setTimeout(() => {
      sendGuardRef.current = null;
    }, 1500);

    // Detect a leading slash command.
    const cmdMatch = input.trim().match(/^\/(\w+)\s*(.*)/);
    if (cmdMatch) {
      void processSlashCommand(input.trim()).then((outcome) => {
        if (!outcome.handled) {
          // Not a recognized command - forward the original text.
          forwardToModel(input.trim());
          return;
        }
        // Handled: clear the box and surface the answer card (if any)
        // above the transcript. Without this the card is dropped and
        // every slash command looks like a no-op.
        setInput("");
        if (outcome.card) addCmdCard(outcome.card);
      });
      return;
    }

    // No slash prefix - just send the message to the AI model.
    forwardToModel(input.trim());
    // `setInput` and `addCmdCard` are read inside the slash branch above;
    // both are stable (a state setter and a `useCallback` with no deps),
    // so listing them costs nothing and keeps the closure honest.
  }, [input, processSlashCommand, forwardToModel, setInput, addCmdCard]);

  // -------------------------------------------------------------------------
  // Keyboard handling (Enter → send, Shift+Enter → new line)
  // -------------------------------------------------------------------------
  // The palette is open while the input is a bare slash command.
  const slashOpen = input.startsWith("/") && !input.includes(" ");

  const onKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
      // While the palette is open, Enter completes the command rather than
      // submitting it: typing "/mcp" and pressing Enter used to send an
      // unknown command, when the palette was already showing /mcps.
      if (slashOpen) {
        if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault();
          const wanted = localCommands.find((c) => c.name.startsWith(input));
          if (wanted) {
            setInput(`${wanted.name} `);
            return;
          }
        }
        if (e.key === "Escape") {
          e.preventDefault();
          setInput("");
          return;
        }
      }
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSendWrapper();
      }
    },
    [handleSendWrapper, slashOpen, localCommands, input, setInput],
  );

  // A slash command's answer belongs where the command was typed: right
  // after that user message, in the application's voice, rendered through
  // the transcript's own Streamdown pipeline like everything else. It is
  // NOT appended to the end - a card hung on the bottom of the transcript
  // reads as the newest thing said, above messages the user sent earlier.
  const transcriptWithAnswers: ChatMessage[] = React.useMemo(() => {
    if (cmdCards.length === 0) return messages;
    const answers: ChatMessage[] = cmdCards.map((card, index) => ({
      id: `cmd-${card.id}-${index}`,
      role: "system" as const,
      content: card.text,
      reasoning: "",
      toolCalls: []}));
    // The command is the last user message; the answer goes directly
    // under it, before anything the agent said after it.
    let lastUser = -1;
    for (let i = messages.length - 1; i >= 0; i -= 1) {
      if (messages[i].role === "user") {
        lastUser = i;
        break;
      }
    }
    if (lastUser < 0) return [...answers, ...messages];
    return [
      ...messages.slice(0, lastUser + 1),
      ...answers,
      ...messages.slice(lastUser + 1)];
  }, [messages, cmdCards]);

  // Client send failures no longer toast: the FailureDialog is the one
  // failure surface (modal, dismiss-when-read, with hint + Retry). The
  // raw error text stays visible in the Details panel below, so a
  // dismissed dialog never loses the information.

  // -------------------------------------------------------------------------
  // Status determination (error / streaming / waiting / idle)
  // -------------------------------------------------------------------------
  const sessionIdNow = sessionId ?? "";
  const sessionWaiting =
    sessionIdNow !== "" && waitingSessions.has(sessionIdNow);
  const statusInfo = chatError
    ? { label: "Error", color: "var(--berg-status-error)", pulse: false }
    : isStreaming
      ? {
          label: "Thinking...",
          color: "var(--berg-status-info)",
          pulse: true}
      : sessionWaiting
        ? {
            label: "Waiting on you",
            color: "var(--berg-status-warn)",
            pulse: true}
        : { label: "Ready", color: "var(--berg-muted)", pulse: false };

  return (
    <LazyComponentErrorBoundary componentName="Chat">
      <Navbar />
      {/* Sessions in a rail beside the conversation, not a page away:
          a spawned agent runs in its own session, so following it has to
          be one click from the chat the user is already in. */}
      {/* h-full, not a second viewport height: the app shell
          (body > #root) already sizes the conversation, and .app-container
          fills what is left with flex: 1 1 auto. Adding another
          viewport height on top is what cropped the input bar off the
          bottom of the screen. */}
      <SidebarProvider
        // FILLS WHAT THE NAVBAR LEAVES, never the whole viewport: this
        // rail is a sibling of the 44px header, so a wrapper sized to the
        // viewport (the primitive's default min-h-svh, and h-full after
        // it) makes the shell 44px taller than the window and pushes the
        // message input below the fold. flex-1 + min-h-0 is the space that
        // is actually available.
        className="min-h-0 flex-1 overflow-hidden"
        style={
          {
            "--sidebar-width": `${railWidth}px`} as React.CSSProperties
        }
      >
        <div className="flex h-full min-h-0 w-full">
          <SessionSidebar
            sessionId={sessionId}
            settings={<AgentSettingsDrawer sessionId={sessionId ?? null} />}
            width={railWidth}
            onNew={() => void newServerChat()}
            onOpen={(id) => void openSession(id)}
            onWidthChange={(next) => {
              setRailWidth(next);
              window.localStorage.setItem(
                "berg.sessionRailWidth",
                String(next),
              );
            }}
          />
          <SidebarInset className="flex min-h-0 min-w-0 flex-1 flex-col">
            <div className="app-container p-4 w-full max-w-[95vw] mx-auto">
              {/* Single chrome row: title + sessions + nav + provider + export.
            One row only, nothing shrinkable, so the transcript keeps
            every spare pixel. */}
              <div className="mb-1 flex items-center gap-1 flex-wrap shrink-0">
                <h1
                  className="m-0 whitespace-nowrap text-base font-bold bg-linear-to-r from-[#7d029c] via-[#3b528b] to-[#21908c] bg-clip-text text-transparent"
                  title="The agent that learns with you."
                >
                  Berg Agents Chat
                </h1>
                {sessionId ? (
                  <TooltipTrigger>
                    <span
                      aria-label={`Copy session ID: ${sessionId}`}
                      className="cursor-pointer truncate text-xs text-muted-foreground hover:text-foreground max-w-64"
                      role="button"
                      tabIndex={0}
                      onClick={() => {
                        void navigator.clipboard?.writeText(sessionId);
                      }}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          void navigator.clipboard?.writeText(sessionId);
                        }
                      }}
                    >
                      {sessionTitle || `${sessionId.slice(0, 8)}…`}
                    </span>
                    <Tooltip placement="bottom">
                      {`Click to copy session ID: ${sessionId}`}
                    </Tooltip>
                  </TooltipTrigger>
                ) : sessionTitle ? (
                  <span
                    className="truncate text-xs text-muted-foreground max-w-64"
                    title={`Session: ${sessionTitle}`}
                  >
                    {sessionTitle}
                  </span>
                ) : null}
                {/* Status lives inline in the title row so the transcript
              keeps the pixels (was its own row before). */}
                <span
                  className="flex items-center gap-1"
                  title={statusInfo.label}
                >
                  <span
                    className={`w-2 h-2 rounded-full ${statusInfo.pulse ? "animate-pulse" : ""}`}
                    style={{ background: statusInfo.color }}
                  />
                  <span className="text-xs text-muted-foreground">
                    {statusInfo.label}
                  </span>
                </span>
                <ContextGauge
                  sessionId={aiChat.sessionId ?? null}
                  streaming={aiChat.isStreaming ?? false}
                />
                <Button
                  aria-label="Open sessions (server-side history)"
                  size="xs"
                  variant="secondary"
                  onPress={() => router.push("/history")}
                >
                  <RiHistoryLine data-icon="inline-start" />
                  Sessions
                </Button>
                <Button
                  aria-label="Start a new chat (current chat is saved as a session)"
                  size="xs"
                  variant="secondary"
                  onPress={startNewChat}
                >
                  <RiAddLine data-icon="inline-start" />
                  New chat
                </Button>
                {/* Top and Bottom are navigation for a long transcript — the two
                least-used controls in the row, so they cost the least space:
                icons with tooltips, no labels. */}
                <TooltipTrigger>
                  <Button
                    aria-label="Jump to the top of the conversation"
                    size="xs"
                    variant="ghost"
                    onPress={() => scrollChatTo("top")}
                  >
                    <RiArrowUpLine data-icon="inline-start" />
                  </Button>
                  <Tooltip placement="bottom">Jump to the top</Tooltip>
                </TooltipTrigger>
                <TooltipTrigger>
                  <Button
                    aria-label="Jump to the bottom of the conversation"
                    size="xs"
                    variant="ghost"
                    onPress={() => scrollChatTo("bottom")}
                  >
                    <RiArrowDownLine data-icon="inline-start" />
                  </Button>
                  <Tooltip placement="bottom">Jump to the bottom</Tooltip>
                </TooltipTrigger>
                {/*
            One button per surface the backend declared: berg's own
            panels and the ones plugins declare. Labels come from each
            declaration, so a new surface appears here without touching
            this file.
          */}
                {surfaces.map((surface) => {
                  const decl = surface.ui as { label?: unknown } | null;
                  const label =
                    typeof decl?.label === "string" ? decl.label : "Surface";
                  const isOpen = sideSurfaceId === surface.id;
                  return (
                    <Button
                      key={surface.id}
                      aria-label={isOpen ? `Hide ${label}` : `Show ${label}`}
                      size="sm"
                      variant="secondary"
                      onPress={() => {
                        setSideSurfaceId((prev) =>
                          prev === surface.id ? null : surface.id,
                        );
                        if (!isOpen) {
                          setSurfaceView("panel");
                        }
                      }}
                    >
                      {label}
                      {isOpen && surfaceCount > 0 ? ` (${surfaceCount})` : ""}
                    </Button>
                  );
                })}
                <Button
                  aria-label={showCatalog ? "Hide plugins" : "Show plugins"}
                  size="sm"
                  variant="secondary"
                  onPress={() => {
                    setShowCatalog((prev) => !prev);
                    // The catalog owns the right-hand side on its own.
                    setSideSurfaceId(null);
                  }}
                >
                  🔌 Plugins
                </Button>
                <span className="flex-1" />
                <ThemeToggle />
                {/* Auto-approve is a boolean, so it is a Switch — not a
                state-labelled button whose width changes with its own
                value. The label sits beside it at caption size. */}
                <label className="flex items-center gap-1.5 text-xs">
                  <RiFlashlightLine
                    aria-hidden="true"
                    className="size-3.5 opacity-70"
                  />
                  <span className="opacity-80">Auto-approve</span>
                  <Switch
                    aria-label="Auto-approve edits in this session"
                    isSelected={autoApproveEdits}
                    size="sm"
                    onChange={toggleAutoApproveEdits}
                  />
                </label>
                <AgentSelector sessionId={aiChat.sessionId ?? null} />
                <ProviderSelector sessionId={aiChat.sessionId ?? null} />
                {/* The per-agent model choices live in one drawer rather than
              three process-global pickers: a chat's agents and their
              models are its own, and one place is where they are set. */}
                <AgentSettingsDrawer sessionId={aiChat.sessionId ?? null} />
                {/* Export the AGENT, not the conversation: the file is built by
              walking the agent this session actually turns under, so it
              carries the card's capabilities and the live plugin set that
              a CLI export from a bare build cannot see. */}
                <span title="Export this agent as an editable YAML spec">
                  <Button
                    aria-label="Export this agent as a spec"
                    className="w-fit border border-primary text-primary hover:bg-primary/10"
                    size="sm"
                    variant={"outline"}
                    onPress={async () => {
                      if (!sessionId) return;
                      try {
                        // "active" lets the backend resolve the selection it
                        // already routes on, so this button need not know which
                        // agent is chosen.
                        const resp = await fetch(
                          `${API_BASE}/api/agents/active/spec?session=${encodeURIComponent(sessionId)}`,
                        );
                        if (!resp.ok) {
                          throw new Error(
                            `${resp.status}: ${await resp.text()}`,
                          );
                        }
                        const text = await resp.text();
                        const blob = new Blob([text], { type: "text/yaml" });
                        const url = URL.createObjectURL(blob);
                        const link = document.createElement("a");
                        link.href = url;
                        link.download = "agent-spec.yaml";
                        document.body.appendChild(link);
                        link.click();
                        link.remove();
                        window.setTimeout(
                          () => URL.revokeObjectURL(url),
                          60_000,
                        );
                      } catch (e) {
                        // The app has no toast surface; a failure is logged
                        // rather than silently swallowed, which is the same
                        // contract as the conversation export beside it.
                        console.error("Agent spec export failed:", e);
                      }
                    }}
                  >
                    ⬇ Agent spec
                  </Button>
                </span>
                <span title="Download this conversation as a Markdown file">
                  <Button
                    aria-label="Export conversation as markdown"
                    className="w-fit border border-primary text-primary hover:bg-primary/10"
                    size="sm"
                    variant={"outline"}
                    onPress={() => {
                      // Large transcripts are multi-megabyte blobs: the
                      // object URL must outlive the click, so revocation is
                      // deferred (immediate revoke aborts big downloads).
                      // Any failure surfaces as a toast, never silence.
                      try {
                        const md = buildExportMarkdown(
                          messages,
                          [],
                          null,
                          null,
                        );
                        const blob = new Blob([md], { type: "text/markdown" });
                        const url = URL.createObjectURL(blob);
                        const link = document.createElement("a");
                        link.href = url;
                        link.download = `berg-agents-export-${new Date().toISOString().slice(0, 10)}.md`;
                        document.body.appendChild(link);
                        link.click();
                        link.remove();
                        window.setTimeout(
                          () => URL.revokeObjectURL(url),
                          60_000,
                        );
                        const sizeKb = Math.max(
                          1,
                          Math.round(blob.size / 1024),
                        );
                      } catch (e) {
                        /*
    /!**!/              const toastId = toast.danger("Export failed", {
                    description: String(e),
                    timeout: 0,
                    actionProps: {
                      children: "Dismiss",
                      onPress: () => toast.close(toastId)}});
*/
                      }
                    }}
                  >
                    ⬇ Export
                  </Button>
                </span>
              </div>
              {/* Activity details - one inline toggle line (no card chrome),
            so it costs almost no vertical space when collapsed. */}
              <div className="mb-1 shrink-0">
                <Button
                  aria-label={showDetails ? "Hide details" : "Show details"}
                  className="text-xs text-muted-foreground hover:text-foreground cursor-pointer"
                  size={"sm"}
                  type="button"
                  onClick={() => setShowDetails((prev) => !prev)}
                >
                  {showDetails ? "▾" : "▸"} Details & Activity
                </Button>
                {showDetails && (
                  <div className="mt-1">
                    <AgentPanel compact activeAgent={null} agents={agents} />

                    {chatError && (
                      <div className="text-red-500 mt-4">
                        Error: {String(chatError)}
                      </div>
                    )}
                  </div>
                )}
              </div>
              {/* Slash command palette - only while the input starts with "/".
            It is anchored to the chat field, not laid out above the
            conversation: the commands belong where the caret is, and a
            palette at the top of the page is a list the user has to look
            away from the input to read. */}
              {slashOpen && (
                <Popover
                  isNonModal
                  isOpen
                  className=""
                  offset={8}
                  placement="top start"
                  triggerRef={chatInputRef}
                >
                  <SlashCommandPalette
                    commands={localCommands}
                    query={input}
                    onClose={() => setInput("")}
                    onSelect={(cmd) => {
                      setInput(`${cmd.name} `);
                    }}
                  />
                </Popover>
              )}
              {/* HITL approval requests - the agent paused and needs a user
            decision per action: approve one, reject another, edit the
            next. The batch stays on screen (pending + decided items
            with undo) until every item is answered, then the backend
            resumes automatically. Approve-all / reject-all remain as
            batch conveniences. */}
              {/* Approval answer failure - shown beside the card it
                  belongs to. A failed answer must never leave the user
                  staring at an unresponsive card: the notice carries the
                  server's reason (or the generic one) while the reopened
                  card waits for the retry. A stale park instead expires
                  the card (no notice: the every-approve double-post
                  answers 409 on healthy approvals too). */}
              {approvalNotice && (
                <div
                  className="mb-1.5 flex shrink-0 items-center gap-2 rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm text-destructive"
                  role="alert"
                >
                  <span className="flex-1">{approvalNotice.detail}</span>
                  <button
                    aria-label="Dismiss approval notice"
                    className="shrink-0 cursor-pointer text-xs hover:opacity-70"
                    type="button"
                    onClick={dismissApprovalNotice}
                  >
                    Dismiss
                  </button>
                </div>
              )}
              {approvalBatch.length > 0 && (
                <Card className="mb-1.5 shrink-0 border-amber-500/50">
                  <CardHeader>
                    <CardTitle>⏸️ Approval needed</CardTitle>
                    <CardDescription>
                      The agent wants to run {approvalBatch.length} action
                      {approvalBatch.length > 1 ? "s" : ""}. Nothing executes
                      until you decide each one — the run resumes once all are
                      answered.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-1.5">
                    {approvalBatch.map((approval) => (
                      <ApprovalItem
                        key={approval.id}
                        approval={approval}
                        onApprove={(id) => respondToApproval(id, true)}
                        onEdit={editApprovalArgs}
                        onReject={(id) =>
                          respondToApproval(
                            id,
                            false,
                            "Rejected by the user. Do NOT attempt this action " +
                              "again in any form — neither the same call with " +
                              "different arguments nor an equivalent edit. " +
                              "Continue without it or ask what to do instead.",
                          )
                        }
                        onRevert={revertApproval}
                      />
                    ))}
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="default"
                        onPress={() => void respondToAllApprovals(true)}
                      >
                        ✅ Approve & run all
                      </Button>
                      <Button
                        size="sm"
                        variant="secondary"
                        onPress={() =>
                          void respondToAllApprovals(
                            false,
                            "Rejected by the user. Do NOT attempt these actions " +
                              "again in any form — neither the same calls with " +
                              "different arguments nor equivalent edits. " +
                              "Continue without them or ask what to do instead.",
                          )
                        }
                      >
                        ❌ Reject all
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              )}
              {/* HITL questions - the agent paused to ask the user something.
            Mirrors the approval card: one item per ask_user_question
            call (a call may carry several questions, answered
            together), per-call decline, and a decline-all convenience.
            The questions come from the model, so the card reads as the
            model asking - never like a system gate. */}
              {questionBatch.length > 0 && (
                <Card className="mb-1.5 shrink-0 border-amber-500/50">
                  <CardHeader>
                    <CardTitle>❓ The model is asking</CardTitle>
                    <CardDescription>
                      The agent paused to ask you {questionCount}{" "}
                      {questionCount > 1 ? "questions" : "question"}. Answer or
                      decline each call — the run continues once all are
                      answered.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-col gap-2">
                    {questionBatch.map((question) => (
                      <AskUserQuestionnaire
                        key={question.id}
                        isStreaming={isStreaming}
                        question={question}
                        onAnswer={respondToQuestion}
                      />
                    ))}
                    {questionBatch.some((q) => !q.answered) && (
                      <div className="flex gap-2 pt-1">
                        <Button
                          size="sm"
                          type="button"
                          variant="secondary"
                          onPress={declineAllQuestions}
                        >
                          🚫 Decline all
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}
              {/* Orchestrator HITL gate surfaced in the UI: when a gated
            tool call returns needs_human_review with planned actions,
            show them here and let the user approve/reject/edit. */}

              {/* The failure dialog - the ONE failure surface. A failed send,
            a failed run (the server's outcome, hint attached), or the
            system's recovery of one. Modal and dismiss-when-read; the
            journal text in the transcript is the durable record. Cleared
            on the next send. */}
              <FailureDialog
                failure={failureNotice}
                onDismiss={dismissFailureNotice}
                onRetry={retryLast}
              />
              {/* Chat transcript + side surface side by side when open:
            a panel berg ships itself or a plugin's own component (narrow
            side-panel by default, wide canvas on toggle), or the host's
            plugin catalog. The transcript keeps its own flex column so
            heights match. */}
              {sideSurfaceId !== null || showCatalog ? (
                <div className="mb-2 flex min-h-0 flex-1 gap-0">
                  <div className="flex min-w-0 flex-1 flex-col">
                    <ChatTranscript
                      hitlRequest={undefined}
                      isAnimating={isStreaming}
                      isExecuting={isStreaming}
                      sessionId={sessionId ?? undefined}
                      toolResults={toolResults}
                      transcript={transcriptWithAnswers}
                      workingHistory={workingHistory}
                      onAnswerApproval={respondToApproval}
                    />
                  </div>
                  {/*
              Drag divider. role=separator + keyboard support so it is
              reachable without a mouse; aria-valuenow reports the width.
            */}
                  <div
                    aria-orientation="vertical"
                    aria-valuemax={Math.max(320, 1200)}
                    aria-valuemin={280}
                    aria-valuenow={sideWidth}
                    className={`w-1 shrink-0 cursor-col-resize rounded bg-border transition-colors hover:bg-primary ${
                      sideDragging ? "bg-primary" : ""
                    }`}
                    role="separator"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === "ArrowLeft")
                        setSideWidth((w) =>
                          Math.min(
                            Math.max(320, window.innerWidth - 420),
                            w + 24,
                          ),
                        );
                      if (e.key === "ArrowRight")
                        setSideWidth((w) => Math.max(280, w - 24));
                    }}
                    onPointerDown={startSideDrag}
                  />
                  {sideSurfaceId && activeSurface ? (
                    NativeSurface ? (
                      <NativeSurface
                        key={activeSurface.id}
                        className={
                          surfaceView === "canvas" ? "flex-1" : "shrink-0"
                        }
                        refreshKey={surfaceRefreshKey}
                        style={
                          surfaceView === "canvas"
                            ? undefined
                            : { width: sideWidth }
                        }
                        view={surfaceView}
                        onClose={() => setSideSurfaceId(null)}
                        onCount={setSurfaceCount}
                        onToggleView={() =>
                          setSurfaceView((v) =>
                            v === "panel" ? "canvas" : "panel",
                          )
                        }
                      />
                    ) : (
                      <PluginUISurface
                        key={activeSurface.id}
                        className={
                          surfaceView === "canvas" ? "flex-1" : "shrink-0"
                        }
                        pluginId={activeSurface.id}
                        refreshKey={surfaceRefreshKey}
                        style={
                          surfaceView === "canvas"
                            ? undefined
                            : { width: sideWidth }
                        }
                        ui={activeSurface.ui}
                        view={surfaceView}
                        onClose={() => setSideSurfaceId(null)}
                        onCount={setSurfaceCount}
                        onToggleView={() =>
                          setSurfaceView((v) =>
                            v === "panel" ? "canvas" : "panel",
                          )
                        }
                      />
                    )
                  ) : (
                    <PluginCatalog
                      className="shrink-0"
                      style={{ width: sideWidth }}
                      onClose={() => setShowCatalog(false)}
                    />
                  )}
                </div>
              ) : (
                <ChatTranscript
                  hitlRequest={undefined}
                  isExecuting={isStreaming}
                  sessionId={sessionId ?? undefined}
                  toolResults={toolResults}
                  transcript={transcriptWithAnswers}
                  workingHistory={workingHistory}
                  onAnswerApproval={respondToApproval}
                />
              )}
              {/* Input bar - always visible at the bottom. shrink-0 so a
            tall transcript can never squeeze it out of view (the
            actual cause of the previous "cropped" input). */}
              <div className="shrink-0 rounded-lg bg-background/95 backdrop-blur">
                {/* Steering strip sits above the input: these are the messages
              the agent has not read yet. They move into the transcript the
              moment the model receives them - never shown in both places. */}
                <SteeringStrip messages={pendingSteering} />
                <InputBar
                  input={input}
                  inputRef={chatInputRef}
                  placeholder="Type a message... (e.g. 'hello' or 'write a Python script')"
                  setInput={setInput}
                  streaming={isStreaming}
                  onKeyDown={onKeyDown}
                  onSend={handleSendWrapper}
                  onStop={isStreaming ? stop : undefined}
                />
              </div>
            </div>
          </SidebarInset>
        </div>
      </SidebarProvider>
    </LazyComponentErrorBoundary>
  );
}

const ChatContentMemo = React.memo(ChatContent);

export default function App() {
  // No provider needed - useChat is hook-based with DefaultChatTransport.
  return <ChatContentMemo />;
}
