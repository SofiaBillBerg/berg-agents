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
 * How one tool call reads in the transcript: the pure derivations behind
 * the Trace rows (ui.shadcn.com/docs/ai-elements/aria/terminal,
 * .../aria/stack-trace and .../aria/tool), shared by the transcript's
 * tool lines and the legacy tool-result cards so the two surfaces cannot
 * drift into different answers for the same call.
 *
 * A shell-shaped call reads as a terminal: the title carries the command
 * ("Ran pnpm lint"), a non-zero exit in its output makes it a failure
 * even when the protocol state says the output landed, and the output
 * streams in a code block. A failed call whose output is a stack reads
 * as a stack trace: the error line as its title, its own frames first,
 * framework frames muted.
 */

import type { ChatMessage, MessageToolCall } from "@/harness";

/**
 * Parse a tool call's recorded input: the JSON the harness stringified,
 * or undefined when it is not a JSON object.
 *
 * @param input - The call's raw input string.
 * @returns The parsed value, or undefined.
 */
function parseInputObject(input: string | undefined): unknown {
  if (!input) return undefined;
  try {
    return JSON.parse(input) as unknown;
  } catch {
    return undefined;
  }
}

/**
 * Whether a tool runs a shell command, by the same naming rule its icon
 * follows: `execute_command`, anything `run_*`, or a name carrying
 * "command".
 *
 * @param tool - The tool name.
 * @returns True when the call reads as a terminal.
 */
export function isTerminalTool(tool: string): boolean {
  return (
    tool === "execute_command" ||
    // Berg's console tool runs shell commands under this name.
    tool === "execute" ||
    tool === "bash" ||
    tool === "shell" ||
    tool.startsWith("run_") ||
    tool.includes("command")
  );
}

/**
 * The command a terminal call ran, when its input names one: a
 * `command`/`cmd`/`script` field, or the raw input itself when it is a
 * plain (non-JSON) string.
 *
 * @param tool - The tool name.
 * @param input - The call's raw input string.
 * @returns The one-line command, or undefined for a non-terminal call or
 *   a terminal call whose input names no command.
 */
export function terminalCommand(
  tool: string,
  input: string | undefined,
): string | undefined {
  if (!isTerminalTool(tool)) return undefined;
  const parsed = parseInputObject(input);
  if (parsed && typeof parsed === "object") {
    const record = parsed as Record<string, unknown>;
    for (const field of ["command", "cmd", "script"]) {
      const value = record[field];
      if (typeof value === "string" && value.trim() !== "") {
        return value.replace(/\s+/g, " ").trim();
      }
    }
    return undefined;
  }
  const plain = (input ?? "").trim();
  return plain === "" ? undefined : plain.replace(/\s+/g, " ").trim();
}

/**
 * The exit code a terminal output reports, when it prints one
 * ("exited with code 1", "exit code: 2", an ELIFECYCLE line). Zero is a
 * success worth distinguishing from "no code printed", so it returns
 * the number either way.
 *
 * @param output - The call's raw output.
 * @returns The reported exit code, or undefined.
 */
export function exitCodeFromOutput(
  output: string | undefined,
): number | undefined {
  if (!output) return undefined;
  const match =
    /exited with code[:\s]+(\d+)/i.exec(output) ??
    /exit code[:\s]+(\d+)/i.exec(output) ??
    /exited with status (\d+)/i.exec(output);
  if (!match) return undefined;
  const code = Number.parseInt(match[1], 10);
  return Number.isFinite(code) ? code : undefined;
}

/** Fields whose value names what a call acted on, in priority order. */
const DESCRIPTION_FIELDS = [
  "path",
  "file_path",
  "filepath",
  "filename",
  "query",
  "pattern",
  "url",
  "task_description",
  "member_name",
  "task_id",
  "task_ids",
  "team_name",
  "name",
  "title",
  "text"] as const;

/**
 * The one-line description beside a tool row's title: the path, query or
 * task the call named when its input carries one, else the collapsed
 * input itself. A terminal call returns nothing here - its command is
 * in the title already, and repeating it as a raw JSON fragment is the
 * noise this replaced.
 *
 * @param call - The tool call.
 * @returns The description text, or undefined when there is none.
 */
export function toolLineDescription(
  call: Pick<MessageToolCall, "tool" | "input">,
): string | undefined {
  if (isTerminalTool(call.tool)) return undefined;
  const parsed = parseInputObject(call.input);
  if (parsed && typeof parsed === "object") {
    const record = parsed as Record<string, unknown>;
    for (const field of DESCRIPTION_FIELDS) {
      const value = record[field];
      if (typeof value === "string" && value.trim() !== "") {
        return value.replace(/\s+/g, " ").trim();
      }
      if (
        Array.isArray(value) &&
        value.length > 0 &&
        value.every((item) => typeof item === "string")
      ) {
        return value.join(", ");
      }
    }
  }
  const collapsed = (call.input ?? "").replace(/\s+/g, " ").trim();
  return collapsed === "" ? undefined : collapsed;
}

/**
 * Whether a stack frame belongs to a framework rather than the code
 * being written: dependency and interpreter frames stay muted so the
 * frames that can be fixed stand out (the Stack Trace pattern).
 *
 * @param frame - One frame line.
 * @returns True for a framework/dependency frame.
 */
export function isFrameworkFrame(frame: string): boolean {
  return (
    frame.includes("node_modules") ||
    frame.includes("/site-packages/") ||
    frame.includes("/dist-packages/") ||
    frame.includes("<frozen") ||
    frame.includes("/.venv/")
  );
}

/** An error output split for stack-trace rendering. */
export interface ErrorStack {
  /** The error line, repeated at the top of the opened detail. */
  title: string;
  /** Every other line, in order. */
  frames: string[];
}

const ERROR_LINE = /^[A-Za-z_][\w.]*(Error|Exception|Failure|Warning):\s/;

/**
 * Split a failed output into its error line and its frames, when the
 * output reads as a stack: a Python traceback (whose title is the
 * exception line at its end) or an error-headed multi-line output.
 * Anything else returns undefined and renders as a plain code block.
 *
 * @param output - The call's raw output.
 * @returns The title and frames, or undefined when not stack-shaped.
 */
export function splitErrorStack(
  output: string | undefined,
): ErrorStack | undefined {
  if (!output) return undefined;
  const lines = output
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line !== "");
  if (lines.length < 2) return undefined;
  const isTraceback = lines[0].startsWith("Traceback (most recent call last)");
  if (!isTraceback && !ERROR_LINE.test(lines[0])) return undefined;
  if (isTraceback) {
    const titleIndex = lines.findLastIndex((line) => ERROR_LINE.test(line));
    if (titleIndex <= 0) return undefined;
    return {
      title: lines[titleIndex],
      // The traceback header repeats what the title already says.
      frames: lines.filter((_, i) => i !== titleIndex && i !== 0)};
  }
  const [title, ...frames] = lines;
  return { title, frames };
}

/** Tools that change a file on disk when they complete. */
const FILE_CHANGE_TOOLS = new Set(["write_file", "edit_file", "create_file"]);

/** Input fields naming the file a write tool acted on, in priority order. */
const FILE_PATH_FIELDS = ["path", "file_path", "filepath", "filename"] as const;

/**
 * The files this conversation's own completed tool calls changed, in
 * first-change order: a write/edit call that landed (`output-available`)
 * names its path in its input. Streamed subagent work nested inside a
 * call counts too - the file changed either way. A peer's completed
 * writes are not in this conversation's messages, so they are not
 * claimed here; its in-flight write shows in its pending call instead.
 *
 * @param messages - The conversation's rendered messages.
 * @returns The changed paths, unique, in order.
 */
export function changedFilesFromMessages(messages: ChatMessage[]): string[] {
  const paths: string[] = [];
  const seen = new Set<string>();
  const visit = (calls: MessageToolCall[] | undefined) => {
    for (const call of calls ?? []) {
      if (call.children) {
        visit(call.children.toolCalls);
      }
      if (!FILE_CHANGE_TOOLS.has(call.tool)) continue;
      if (call.state !== "output-available") continue;
      const parsed = parseInputObject(call.input);
      if (!parsed || typeof parsed !== "object") continue;
      const record = parsed as Record<string, unknown>;
      for (const field of FILE_PATH_FIELDS) {
        const value = record[field];
        if (typeof value === "string" && value.trim() !== "") {
          const path = value.trim();
          if (!seen.has(path)) {
            seen.add(path);
            paths.push(path);
          }
          break;
        }
      }
    }
  };
  for (const message of messages) {
    visit(message.toolCalls);
  }
  return paths;
}

/**
 * The status one tool call's row carries: the state-to-status mapping
 * from the Tool pattern, shared by every row shape so a plain tool line
 * and a subagent row read the same states the same way. A non-zero exit
 * code in the output is a failure whatever the protocol state says.
 *
 * @param state - The call's raw state string.
 * @param isAnimating - Whether the turn still streams.
 * @param exitCode - The exit code parsed from the output, if any.
 * @returns The row's status.
 */
export function callStatus(
  state: string,
  isAnimating?: boolean,
  exitCode?: number,
): "running" | "error" | "pending" | undefined {
  // Denied is a plain row: the title says so, no status needed.
  if (state === "output-denied") return undefined;
  if (state.includes("error")) return "error";
  if (exitCode !== undefined && exitCode !== 0) return "error";
  // A pending approval is not a step the agent took; the buttons live in
  // the turn's approval surface, so the line only marks the wait.
  if (state === "approval-requested") return "pending";
  if (state === "output-available") return undefined;
  // In flight: running while the turn streams. A call whose output has
  // not landed after the turn stopped is waiting on something outside
  // the stream - pending work, not a failure.
  return isAnimating ? "running" : "pending";
}

/**
 * How one tool call reads on its line: status and title from the Tool
 * pattern, with a terminal call titled by its command and a non-zero
 * exit titled by its code (the Terminal pattern). Status is carried by
 * the title's wording as well as its color, so the state is legible
 * without relying on color.
 *
 * @param call - The tool call.
 * @param isAnimating - Whether the turn still streams.
 * @returns The line's status and title.
 */
export function callPresentation(call: MessageToolCall, isAnimating?: boolean) {
  const state = call.state ?? "";
  const command = terminalCommand(call.tool, call.input);
  // A terminal row names the command, every other row names the tool.
  const subject = command ?? call.tool;
  const exitCode = exitCodeFromOutput(call.output);
  if (state === "expired") {
    // The run ended before this call was answered: nothing ran and
    // nobody refused it, so the row says exactly that.
    return { status: undefined, title: `Not run ${subject}` };
  }
  const status = callStatus(state, isAnimating, exitCode);
  if (status === "error") {
    return {
      status,
      title:
        command !== undefined && exitCode !== undefined && exitCode !== 0
          ? `${command} exited with code ${exitCode}`
          : `Failed to run ${subject}`};
  }
  if (state === "output-denied") {
    return { status, title: `Denied ${subject}` };
  }
  if (state === "approval-requested") {
    return { status, title: `Waiting for approval: ${subject}` };
  }
  if (status === "running") {
    return { status, title: `Running ${subject}` };
  }
  if (state === "output-available") {
    return { status, title: `Ran ${subject}` };
  }
  return { status, title: `Waiting for ${subject}` };
}
