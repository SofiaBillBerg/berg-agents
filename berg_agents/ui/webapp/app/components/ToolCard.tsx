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

import { useState } from "react";
import { RiRobotLine, RiTerminalLine, RiToolsLine } from "@remixicon/react";

import { ToolCallDetail } from "./ToolOutput.tsx";
import {
  callPresentation,
  isTerminalTool,
  toolLineDescription} from "./toolOutput.ts";

import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceDescription,
  TraceIcon,
  TraceLine,
  TraceTitle} from "@/components/ui/trace";

export interface ToolCardProps {
  /** Name of the tool (e.g. 'read_file', 'write_file') */
  tool: string;
  /** Raw input argument string (optional) */
  input?: string;
  /** Output from the tool (any JSON-serializable value) */
  output?: unknown;
  /** Whether the card starts expanded */
  expanded?: boolean;
  /** Tool execution state (e.g. "output-available", "approval-requested") */
  state?: string;
  /** Callback to toggle expansion (optional) */
  onToggle?: () => void;
}

/**
 * One tool result as a Trace row - the same rendering the transcript's
 * tool lines use (ui.shadcn.com/docs/ai-elements/aria/tool): a slim
 * title line collapsed, the input and output in code blocks (a stack
 * trace for a failed stack) opened. A terminal result titles itself by
 * its command and by its exit code when the command failed.
 */
export const ToolCard = ({
  tool,
  input,
  output,
  expanded,
  state,
  onToggle}: ToolCardProps) => {
  const [open, setOpen] = useState(expanded ?? false);

  const outputText =
    output === undefined
      ? undefined
      : typeof output === "string"
        ? output
        : JSON.stringify(output, null, 2);

  const call = { tool, input, output: outputText, state };
  const { status, title } = callPresentation(call);
  const summary = toolLineDescription(call);
  const icon = isTerminalTool(tool) ? (
    <RiTerminalLine />
  ) : tool.endsWith("_task") ? (
    <RiRobotLine />
  ) : (
    <RiToolsLine />
  );
  const line = (
    <TraceLine status={status}>
      <TraceIcon>{icon}</TraceIcon>
      <TraceTitle>{title}</TraceTitle>
      {summary !== undefined && (
        <TraceDescription>
          {summary.length > 80 ? `${summary.slice(0, 80)}…` : summary}
        </TraceDescription>
      )}
    </TraceLine>
  );
  const hasDetail =
    (input !== undefined && input.trim() !== "") ||
    (outputText !== undefined && outputText.trim() !== "");
  if (!hasDetail) return <Trace>{line}</Trace>;

  return (
    <Trace>
      <TraceCollapsible
        isExpanded={open}
        onExpandedChange={(next) => {
          setOpen(next);
          onToggle?.();
        }}
      >
        <TraceCollapsibleTrigger>{line}</TraceCollapsibleTrigger>
        <TraceCollapsibleContent>
          <ToolCallDetail call={call} status={status} />
        </TraceCollapsibleContent>
      </TraceCollapsible>
    </Trace>
  );
};

export default ToolCard;
