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

import type { MessageToolCall } from "@/harness";

import { useState } from "react";
import { RiCheckLine, RiFileCopyLine } from "@remixicon/react";

import {
  isFrameworkFrame,
  splitErrorStack,
  terminalCommand} from "./toolOutput.ts";

import { Button } from "@/components/ui/button";
import {
  CodeBlock,
  CodeBlockActions,
  CodeBlockContent,
  CodeBlockCopyButton,
  CodeBlockHeader,
  CodeBlockTitle} from "@/components/ui/code-block";

/**
 * A failed call's output as a stack trace (ui.shadcn.com/docs/
 * ai-elements/aria/stack-trace): the error line repeated at the top in
 * the destructive colour - the row's title truncates, so the detail
 * carries it whole - and the frames beneath it, the framework's muted
 * so the frames that can be fixed stand out. The copy button sits
 * beside the block, never inside the row's trigger.
 */
function StackTraceDetail({
  title,
  frames,
  raw}: {
  title: string;
  frames: string[];
  raw: string;
}) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(raw);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard unavailable (permissions, insecure context) - no-op.
    }
  };
  return (
    <div className="relative">
      <div className="flex max-h-64 flex-col gap-2 overflow-y-auto rounded-md bg-muted p-3 font-mono text-xs">
        <p className="text-destructive">{title}</p>
        <ol className="flex flex-col gap-1">
          {frames.map((frame, index) => (
            <li
              key={index}
              className={
                isFrameworkFrame(frame)
                  ? "text-muted-foreground"
                  : "text-foreground"
              }
            >
              {frame}
            </li>
          ))}
        </ol>
      </div>
      <Button
        aria-label={copied ? "Copied" : "Copy stack trace"}
        className="absolute top-1.5 right-1.5 bg-background/80"
        size="icon-xs"
        variant="ghost"
        onPress={() => void copy()}
      >
        {copied ? <RiCheckLine /> : <RiFileCopyLine />}
      </Button>
    </div>
  );
}

/**
 * One tool call's opened detail, shared by the transcript's tool lines
 * and the tool-result cards: the input block when the call is not a
 * terminal (a terminal's command already reads in its row's title), then
 * the output - a stack trace for a failed stack-shaped output, a code
 * block with a copy button otherwise. Each block scrolls inside its own
 * cap, so one big result cannot push the conversation out of view.
 *
 * @param props - The call and its row status.
 * @returns The detail blocks.
 */
export function ToolCallDetail({
  call,
  status}: {
  call: MessageToolCall;
  status?: "running" | "error" | "pending";
}) {
  const detail = (call.output ?? "").trim();
  const command = terminalCommand(call.tool, call.input);
  const stack = status === "error" ? splitErrorStack(detail) : undefined;
  return (
    <div className="flex flex-col gap-1.5">
      {call.input && command === undefined && (
        <CodeBlock size="sm">
          <CodeBlockHeader>
            <CodeBlockTitle>Input</CodeBlockTitle>
            <CodeBlockActions>
              <CodeBlockCopyButton value={call.input} />
            </CodeBlockActions>
          </CodeBlockHeader>
          <CodeBlockContent wrap className="max-h-40">
            {call.input}
          </CodeBlockContent>
        </CodeBlock>
      )}
      {detail !== "" &&
        (stack ? (
          <StackTraceDetail
            frames={stack.frames}
            raw={detail}
            title={stack.title}
          />
        ) : (
          <CodeBlock
            size="sm"
            variant={status === "error" ? "destructive" : "default"}
          >
            <CodeBlockHeader>
              <CodeBlockTitle>Output</CodeBlockTitle>
              <CodeBlockActions>
                <CodeBlockCopyButton value={detail} />
              </CodeBlockActions>
            </CodeBlockHeader>
            <CodeBlockContent wrap className="max-h-64">
              {detail}
            </CodeBlockContent>
          </CodeBlock>
        ))}
    </div>
  );
}

export default ToolCallDetail;
