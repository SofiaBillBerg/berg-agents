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
 * Executable checks for the tool-trace derivations in ../components/
 * toolOutput.ts - the terminal titles, exit-code failures and stack
 * splits the transcript rows render from. Run with:
 *
 *   bun run app/__tests__/tool-output.test.ts
 *
 * (from berg_agents/ui/webapp). Exits non-zero on the first failure.
 */

import {
  callPresentation,
  changedFilesFromMessages,
  exitCodeFromOutput,
  isFrameworkFrame,
  isTerminalTool,
  splitErrorStack,
  terminalCommand,
  toolLineDescription} from "../components/toolOutput.ts";
import { readMessageParts } from "../../harness/messageParts.ts";

let checks = 0;

function eq(actual: unknown, expected: unknown, label: string): void {
  checks += 1;
  const a = JSON.stringify(actual);
  const e = JSON.stringify(expected);
  if (a !== e) {
    throw new Error(`${label}: expected ${e}, got ${a}`);
  }
}

// Terminal detection and command extraction.
eq(isTerminalTool("execute_command"), true, "execute_command is terminal");
eq(isTerminalTool("run_tests"), true, "run_* is terminal");
eq(isTerminalTool("read_file"), false, "read_file is not terminal");
eq(
  terminalCommand(
    "execute_command",
    JSON.stringify({ command: "pnpm lint", timeout: 30 }),
  ),
  "pnpm lint",
  "command field wins over other input fields",
);
eq(
  terminalCommand("execute_command", "pytest -q"),
  "pytest -q",
  "plain-string input is the command",
);
eq(
  terminalCommand("write_file", JSON.stringify({ path: "x.txt" })),
  undefined,
  "a non-terminal call has no terminal command",
);

// Exit codes: a printed non-zero code is a failure whatever the state.
eq(exitCodeFromOutput("exited with code 1"), 1, "exited-with-code parses");
eq(
  exitCodeFromOutput("✓ Compiled\nELIFECYCLE Command failed with exit code 2."),
  2,
  "ELIFECYCLE line parses",
);
eq(exitCodeFromOutput("exited with code 0"), 0, "zero is reported, not hidden");
eq(exitCodeFromOutput("all good"), undefined, "no code printed");

const failedLint = callPresentation({
  tool: "execute_command",
  input: JSON.stringify({ command: "pnpm lint" }),
  output: "✖ 2 problems\nELIFECYCLE Command failed with exit code 1.",
  state: "output-available"});
eq(failedLint.status, "error", "non-zero exit overrides output-available");
eq(failedLint.title, "pnpm lint exited with code 1", "error titles the code");

const ranBuild = callPresentation({
  tool: "execute_command",
  input: JSON.stringify({ command: "pnpm build" }),
  output: "✓ Compiled",
  state: "output-available"});
eq(ranBuild.status, undefined, "clean terminal output is done");
eq(ranBuild.title, "Ran pnpm build", "done titles the command");

eq(
  callPresentation({ tool: "write_file", state: "output-available" }).title,
  "Ran write_file",
  "non-terminal titles keep the tool name",
);
eq(
  callPresentation({ tool: "write_file", state: "expired" }).title,
  "Not run write_file",
  "expired keeps saying nothing ran",
);

// Descriptions name what the call acted on, not raw JSON.
eq(
  toolLineDescription({
    tool: "write_file",
    input: JSON.stringify({ path: "notes/x.md", content: "long body" })}),
  "notes/x.md",
  "file path is the description",
);
eq(
  toolLineDescription({
    tool: "execute_command",
    input: JSON.stringify({ command: "pnpm lint" })}),
  undefined,
  "a terminal call has no JSON description",
);
eq(
  toolLineDescription({
    tool: "wait_tasks",
    input: JSON.stringify({ task_ids: ["20ae9862", "cbe7c065"] })}),
  "20ae9862, cbe7c065",
  "task ids join into one description",
);
eq(
  toolLineDescription({
    tool: "spawn_team",
    input: JSON.stringify({ team_name: "verify-two-team", members: [] })}),
  "verify-two-team",
  "a team's name is its description",
);

// Stack splitting: a Python traceback titles from its exception line,
// framework frames mute, the user's own frames do not.
const traceback = [
  "Traceback (most recent call last):",
  '  File "/x/berg_agents/agents/build.py", line 42, in build',
  '  File "/venv/lib/python3.14/site-packages/pydantic_ai/agent.py", line 9, in run',
  "ValueError: bad config"].join("\n");
const stack = splitErrorStack(traceback);
eq(stack?.title, "ValueError: bad config", "traceback titles its exception");
eq(stack?.frames.length, 2, "traceback keeps its frames, sans header");
eq(
  stack && isFrameworkFrame(stack.frames[1]),
  true,
  "site-packages frames are framework frames",
);
eq(
  stack && isFrameworkFrame(stack.frames[0]),
  false,
  "berg_agents frames are the user's own",
);
eq(splitErrorStack("one line only"), undefined, "one line is not a stack");
eq(
  splitErrorStack("plain output\nsecond line")?.title,
  undefined,
  "ordinary output is not a stack",
);

// A failed call's errorText reaches the UI as its output: the harness
// reads the output-error shape, so the row opens into its stack.
const failedParts = readMessageParts({
  id: "m1",
  role: "assistant",
  parts: [
    {
      type: "tool-execute",
      toolCallId: "c9",
      input: { command: "ls analysis/" },
      state: "output-error",
      errorText: traceback}]} as unknown as Parameters<typeof readMessageParts>[0]);
const failedCall = failedParts.toolCalls?.[0];
eq(
  failedCall?.output?.includes("ValueError: bad config"),
  true,
  "errorText becomes the call's output",
);
eq(
  failedCall && callPresentation(failedCall).status,
  "error",
  "an output-error call presents as failed",
);
eq(
  failedCall && splitErrorStack(failedCall.output)?.title,
  "ValueError: bad config",
  "its stack splits for the trace detail",
);

// Changed files: only landed writes count, nested subagent work included,
// duplicates collapse to first-change order.
eq(
  changedFilesFromMessages([
    {
      id: "m1",
      role: "assistant",
      content: "",
      toolCalls: [
        {
          tool: "write_file",
          input: JSON.stringify({ path: "a.txt", content: "1" }),
          state: "output-available"},
        {
          tool: "edit_file",
          input: JSON.stringify({ file_path: "b.txt" }),
          state: "output-available",
          children: {
            text: "",
            toolCalls: [
              {
                tool: "write_file",
                input: JSON.stringify({ path: "a.txt", content: "2" }),
                state: "output-available"},
              {
                tool: "write_file",
                input: JSON.stringify({ path: "c.txt", content: "3" }),
                state: "approval-requested"}]}},
        {
          tool: "read_file",
          input: JSON.stringify({ path: "d.txt" }),
          state: "output-available"}]}]),
  ["a.txt", "b.txt"],
  "landed writes list once, pending and reads excluded",
);

console.log(`tool-output checks passed (${checks})`);
