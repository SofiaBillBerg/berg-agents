/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 *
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
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 *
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
 * along with this program.  If not, see <https://gnu.org>.
 */

import type { ChatMessage } from "@/harness";

import React, { useRef, useState } from "react";
import { RiArchive2Line, RiPauseCircleLine } from "@remixicon/react";
import { math } from "@streamdown/math";

import { ToolCard } from "./ToolCard";
import { MessageList } from "./MessageList.tsx";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Card, CardContent } from "@/components/ui/card";
import { Spinner } from "@/components/ui/spinner";

// Import KaTeX styles for math rendering
// ignore: this import is necessary for KaTeX to work properly, even if it seems unused
const katexImportPath = math.getStyles?.();
// eslint-disable-next-line @typescript-eslint/no-floating-promises
import("katex/dist/katex.min.css");

export interface ChatTranscriptProps {
  transcript: ChatMessage[];
  isExecuting: boolean;
  hitlRequest: unknown;
  onExport?: () => void;
  /** Whether the assistant turn is currently streaming (animates code blocks). */
  isAnimating?: boolean;
  /** Answer a delegated task's gated write from its own card. */
  onAnswerApproval?: (callId: string, approved: boolean) => void;
  /** The session whose run tree carries the pending gates. */
  sessionId?: string;
  /**
   * The derived model view for this session, when one is stored. The
   * authoritative history is still recorded and rendered in full; this
   * only says that the next request uses a shorter working view.
   */
  workingHistory?: {
    present: boolean;
    working_messages: number;
    authoritative_messages: number;
    compacted: boolean;
  } | null;
  /** Optional tool results to display as collapsible cards */
  toolResults?: ToolResult[];
}

/** Minimal description of a tool result for rendering */
export interface ToolResult {
  /** Name of the tool (e.g. "read_file", "run_task") */
  tool: string;
  /** Raw input arguments (JSON-serialized string) - optional */
  input?: string;
  /** Output from the tool - must be JSON-serializable */
  output?: unknown;
  /** Whether the card is currently expanded */
  expanded?: boolean;
  /** Callback to toggle expansion */
  onToggle?: () => void;
}

/** DOM id of the transcript scroll region (jump buttons target it). */
export const CHAT_SCROLL_ID = "chat-scroll";
/*eslint @typescript-eslint/no-unused-vars: "off"*/
export function ChatTranscript({
  transcript,
  isExecuting,
  isAnimating,
  hitlRequest,
  onExport,
  toolResults,
  onAnswerApproval,
  sessionId,
  workingHistory}: ChatTranscriptProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Follow the live edge only while the reader is AT it.
  //
  // The old rule was "scroll when the message count changes", which fails
  // both ways: an answer that grows inside one message never moved the
  // viewport, so reading a streaming reply meant scrolling by hand; and a
  // reader who scrolled up to read back was pulled to the bottom on the
  // next chunk, losing the place they had found. Both are the reader
  // being moved against their intent.
  //
  // So the truth is measured, not assumed: `atLiveEdge` records whether
  // the viewport is at the bottom, every scroll updates it, and content
  // growth only follows while it holds. Scrolling away releases the
  // follow; "Jump to latest" re-engages it and moves.
  const [autoScroll, setAutoScroll] = useState(true);
  const [atEdge, setAtEdge] = useState(true);
  const lastHeight = useRef(0);

  // Distance from the bottom that still counts as "at the live edge".
  const LIVE_EDGE_SLACK = 48;

  const scrollToBottom = React.useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
    setAtEdge(true);
  }, []);

  const handleScroll = React.useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    setAtEdge(
      el.scrollHeight - el.scrollTop - el.clientHeight <= LIVE_EDGE_SLACK,
    );
  }, []);

  React.useEffect(() => {
    const el = scrollRef.current;
    if (!el || !autoScroll || !atEdge) return;
    // Follow growth, not just new rows: a streaming answer gets taller
    // inside one message, and that is exactly when the reader needs the
    // viewport held to the live edge.
    if (el.scrollHeight !== lastHeight.current) {
      lastHeight.current = el.scrollHeight;
      el.scrollTop = el.scrollHeight;
    }
  }, [transcript, autoScroll, atEdge]);

  return (
    <>
      {workingHistory?.present && workingHistory.compacted ? (
        <div
          className="mb-2 flex shrink-0 items-center gap-2 rounded-md border border-border/60 bg-muted/40 px-3 py-1.5 text-xs text-muted-foreground"
          role="note"
        >
          <RiArchive2Line aria-hidden className="size-4 shrink-0" />
          <span>
            <span className="font-medium text-foreground">
              Compacted for the model: {workingHistory.working_messages} of{" "}
              {workingHistory.authoritative_messages} recorded messages in its
              working view
            </span>
            {" · "}
            an earlier stretch is carried as a summary; your full history is
            still here and still searchable.
          </span>
        </div>
      ) : null}
      <Card className="mb-2 flex min-h-0 flex-1 flex-col">
        <CardContent className="flex min-h-0 flex-1 flex-col p-1.5">
          {/* Auto-scroll toggle - stays with the transcript so the user can
              follow streaming output or pin the viewport to read back. */}
          <div className="mb-0.5 flex items-center gap-1.5">
            <button
              aria-label={
                autoScroll ? "Disable auto-scroll" : "Enable auto-scroll"
              }
              className="rounded-md border border-border bg-background px-2 py-0.5 text-xs"
              type="button"
              onClick={() => setAutoScroll((prev) => !prev)}
            >
              {autoScroll ? "⏬ Autoscroll ON" : "⏸ Autoscroll OFF"}
            </button>
            <span className="text-[10px] text-muted-foreground">
              {autoScroll && atEdge
                ? "following new messages"
                : "viewport pinned"}
            </span>
            {/* The way back to the live edge, which also re-engages
                following: a reader who scrolled away to read back has an
                explicit way back instead of being dragged. */}
            <button
              aria-label="Jump to the latest message"
              className="ml-auto rounded-md border border-border bg-background px-2 py-0.5 text-xs disabled:opacity-40"
              disabled={autoScroll && atEdge}
              type="button"
              onClick={() => {
                setAutoScroll(true);
                scrollToBottom();
              }}
            >
              ⏬ Jump to latest
            </button>
          </div>
          <div
            ref={scrollRef}
            className="conversation-container"
            id={CHAT_SCROLL_ID}
            onScroll={handleScroll}
          >
            <MessageList
              history={transcript}
              isAnimating={isAnimating}
              sessionId={sessionId}
              onAnswerApproval={onAnswerApproval}
            />

            {/* HITL Pending Notice */}
            {hitlRequest != null && (
              <Alert className="mt-3 border-amber-500/50 bg-amber-500/10 text-foreground">
                <RiPauseCircleLine className="size-4 text-amber-500" />
                <AlertTitle>Waiting for your approval</AlertTitle>
                <AlertDescription>
                  A task is pending your review above. Please check the HITL
                  surface below to approve, reject, or edit the proposed action.
                </AlertDescription>
              </Alert>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Thinking Bubble */}
      {isExecuting && !hitlRequest && (
        <div className="thinking-bubble mb-4 flex items-center gap-2 rounded-lg border bg-secondary/50 p-3">
          <Spinner className="text-primary" />
          <span className="text-sm">Thinking...</span>
        </div>
      )}

      {/* Tool Result Cards - rendered below the thinking bubble */}
      {toolResults && toolResults.length > 0 && (
        <div className="mt-4 space-y-3">
          {toolResults.map((tr, idx) => (
            <ToolCard key={idx} {...tr} onToggle={tr.onToggle} />
          ))}
        </div>
      )}
    </>
  );
}

export default ChatTranscript;
