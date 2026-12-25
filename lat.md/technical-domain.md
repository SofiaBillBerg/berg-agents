# Technical Domain Overview

This document captures the technical domain concepts that define the operational boundaries and implementation details of the Berg Agents system.

## 1. Core Technical Components

The components a turn is assembled from.

### Agent System Architecture

The system operates through a multi-agent architecture that includes:

- **general** - The default chat agent: talks with the user and calls on the others when the work needs them
- **planner** - Breaks complex work into steps
- **implementation** - Makes the code edits and runs the tools
- **guardian** - Decides when human review is needed (risk x complexity x confidence)
- **curator** - Derives doc and pattern actions from changed files
- **orchestrator** - Plans work with the user and coordinates the other agents' runs

### Execution Engine

The execution pieces a turn is built from.

- **Harness Engine**: Core execution engine managing agent workflows
- **Tool Catalog**: Collection of available tools and capabilities
- **Configuration Manager**: Handles provider and system configuration
- **Memory Engine**: Manages long-term memory and persistence
- **Plugin Loader**: Runtime plugin discovery and loading

### Agent and Model Selection

The chat surface's agent and model choice is persisted per project in
`~/.berg-agents/projects/<project-id>/selection.json`.

The file holds two halves: `agents` maps an agent id to the model it runs on,
and `active_agent` names the agent the surface currently runs as. One writer
keeps both, because a writer rebuilding the file from one half alone silently
dropped the other. An ABSENT agent is the tier default; an empty value is
never stored, so "no choice" is a missing row rather than a blank. A session's
own choice shadows the project file from its conversation record.

[[berg_agents/ui/selection.py#_write_file]] writes both halves in one atomic
replace, so a crash mid-write cannot leave half a choice.

### Peer sessions

Each delegated peer is a first-class session: its turns are recorded under the peer's own conversation id by [[berg_agents/coordination/peer_sessions.py#PeerSessionRecord]].

[[berg_agents/coordination/peer_sessions.py#PeerSessionRecord#handle_deferred_tool_calls]] writes a park onto that record the moment the run pauses - messages and deferred requests in one record write - because a run that ends by raising the suspension never reaches `after_run`, and a park held only by the in-memory task handle is invisible to the peer's own session and lost on restart; [[berg_agents/coordination/peer_sessions.py#PeerSessionRecord#on_run_error]] writes the conversation a failed run carries, so a resume that consumed a park cannot leave the answered card behind.

[[berg_agents/coordination/peer_sessions.py#snapshot_backfill]] recovers the turns from the step-persistence snapshots for a record that predates the peer writing its own session (or that never got written, e.g. the peer's run was cancelled before completing). A peer that is mid-delegation refuses new turns (409): its conversation belongs to the run that is holding it, and a new turn would race it for the record; a user who opens the session anyway sees the transcript grow via the snapshot. An approval or question ANSWER is not a new turn: the busy gate ([[berg_agents/ui/route_handlers/chat.py#_busy_peer_detail]]) lets a body carrying answered deferred calls through, and [[berg_agents/ui/route_handlers/chat.py#_answer_parked]] routes it to the parent's live run — [[berg_agents/ui/live_run.py#holder_of]] finds the run holding the peer parked — so answering the card from the peer's own transcript view resumes the peer through the delegation exactly as the parent's session does. The sidebar marks live sessions from [[berg_agents/ui/route_handlers/chat.py#register_chat_routes]], an SSE push of the set of session ids with a live run — no per-session polling.

A peer session's lead rides the record, not the subtitle: [[berg_agents/coordination/peer_sessions.py#_ensure_peer_record]] passes the spawning session to [[berg_agents/durable_management/conversation_store.py#ensure_session]], which stores it as the record's `parent` metadata, and [[berg_agents/durable_management/conversation_store.py#summary_to_dict]] surfaces it on the sessions API. The rail ([[berg_agents/ui/webapp/app/components/SessionSidebar.tsx]]) folds the flat list into roots and children with it and renders each lead's peers nested and collapsed by default; the older `peer of …` subtitle is only a fallback, because the peer's first message overwrites it.

Surfaces share the chat row instead of covering it: [[berg_agents/ui/webapp/app/components/SurfaceDrawer.tsx#SurfaceDrawer]] renders a right-hand `Sidebar` (`collapsible="none"`) as a flex sibling of the transcript, so opening Todos or a plugin surface narrows the chat and bounds the panel to the row's height; its width is draggable between 260px and `window − sessionRail − 320px`, canvas mode is 85vw capped by the same chat floor, and the chosen width persists in `berg-surface-drawer-width`. [[berg_agents/ui/webapp/app/components/TodoSurface.tsx#TodoSurface]] scrolls its own body and folds subtasks per todo; [[berg_agents/ui/webapp/app/components/SessionSidebar.tsx#SessionSidebar]] folds the session list and the runs list through disclosure panels and its footer "This session" reveals and briefly highlights the active row; [[berg_agents/ui/webapp/app/components/PluginCatalog.tsx#PluginCatalog]] is a centred dismissable [[berg_agents/ui/webapp/components/ui/dialog.tsx#Dialog]] rather than a side panel. Sidebar rows stay compact and borderless: the generic `button` defaults in [[berg_agents/ui/webapp/app/styles.css]] live in `@layer base` so Tailwind variants and sizes win.

A tool call reads the same everywhere it appears: [[berg_agents/ui/webapp/app/components/toolOutput.ts#callPresentation]] titles it by state (Ran, Running, Failed, Denied, Not run), a terminal call by its command and a non-zero exit printed in its output by its code - `execute` included, since berg's console tool runs shell commands under that name. [[berg_agents/ui/webapp/harness/messageParts.ts#readMessageParts]] carries a failed call's `errorText` as its output, so the failure opens into its detail: [[berg_agents/ui/webapp/app/components/ToolOutput.tsx#StackTraceDetail]] when the output is stack-shaped (its own frames first, framework frames muted), a code block with copy otherwise. The prompt input's bottom addon carries the agent and model quick switch as one control pair ([[berg_agents/ui/webapp/app/components/ModelSelector.tsx#ModelSelector]], the shadcn Model Selector pattern, menus opening upward), and the settings drawer lives only in the sidebar footer in both rail states - the header and sidebar no longer each carry a second copy of it, Plugins opens from the sidebar footer, and pending approval/question cards fold away behind a slim counts bar so the history can be read before answering. Details & Activity ([[berg_agents/ui/webapp/app/components/DetailsPanel.tsx]]) is the run-tree view of the same session: each delegated run's status and parked calls from [[berg_agents/ui/route_handlers/sessions.py#_session_runs]], a link into the co-agent's own session, this conversation's changed files ([[berg_agents/ui/webapp/app/components/toolOutput.ts#changedFilesFromMessages]]), and the exports.

When no parent run holds the park any more, the answer is instead taken by a standalone run on the peer's own session: [[berg_agents/ui/route_handlers/chat.py#_resume_peer_session]] rebuilds the peer from its record and hands the run the delegation's handle ([[berg_agents/coordination/subagents.py#parked_delegation_handle]]). The run writes its outcome back when it ends ([[berg_agents/ui/live_run.py#LiveRun#_record_peer_outcome]]): the handle is settled to COMPLETED with the peer's final output, or FAILED with the error, its deferred calls cleared and its run scope released ([[berg_agents/coordination/subagents.py#settle_peer_handle]]) so a later parent turn reads the result through check_task/wait_tasks instead of "not found". A peer that parks again stays deferred, carrying the new calls the next answer decides. The runs tree ([[berg_agents/ui/route_handlers/sessions.py#_session_runs]]) reads the same handle, so a finished member shows as completed with no card.

### Configured model identity for cost tracking

Price lookup uses the configured provider and model, never the canonical wire name.

[[berg_agents/providers/registry.py#resolve_model]] accepts both bare declared ids and config-qualified `provider:model` ids: a bare match wins, then the first colon separates a provider only when that provider is configured and declares the remainder exactly. The chosen provider block supplies endpoint, prices and limits, and [[berg_agents/providers/pricing.py#ModelIdentity]] is carried on each model instance by [[berg_agents/providers/models.py#resolve_model_instance]] without changing the endpoint or client. [[berg_agents/providers/pricing.py#BergCostTracking]] replaces the library's default cost capability on the deep agent: manual `input_price` / `output_price` from the resolved model options are authoritative, in USD per token (zero included), otherwise genai-prices is queried by configured provider, configured URL, then model id, and an unknown model keeps a warning and no invented cost. The resolved cost is not yet surfaced: nothing registers the capability's `on_cost_update` and no `ModelResponse.usage.cost` is written, so the number exists only inside the capability — a known gap. `GET /api/sessions/{id}` reports [[berg_agents/ui/route_handlers/sessions.py#working_history_status]] instead of the old marker: stored view size vs authoritative message count, with no fabricated covered prefix.

### Session history: two tracks

A session keeps an authoritative append-only record and a derived model-facing view, so compaction shrinks what the model sees without rewriting what happened.

[[berg_agents/durable_management/working_history.py]] serializes the view — the pass's `result.all_messages()`, i.e. summary, receipts and retained tail — into the record's metadata under `working_history`; `load` discards a corrupt value so the model falls back to the full record. [[berg_agents/durable_management/conversation_store.py#SessionStore#save_working_history]] writes it through the record's CAS path, and [[berg_agents/ui/live_run.py#LiveRun#_apply_working_history]] hands those messages to the model at pass start while pinning the authoritative originals as `_full_history`. [[berg_agents/ui/live_run.py#LiveRun#_finish_pass]] appends only genuinely new messages to the record and transcript and saves the view after every pass, including one that did not compact. The view is complete messages, not a diff or hash of a covered prefix; no compaction artifact is ever a source for the record.

### Durable Turn Host

One turn per session runs in this process, held by [[berg_agents/ui/live_run.py#LiveRun]] — there is no external durable engine. The turn agent carries the [[berg_agents/durable_management/step_store.py#persistence_capability]] capability, a `PostgresStepStore` observer, and every pass persists its messages and session state through [[berg_agents/durable_management/conversation_store.py#get_store]].

A gated tool parks the run, and approvals and ask_user questions are only ever answered by the user. [[berg_agents/ui/route_handlers/chat.py#register_chat_routes]] routes start, steer, answer, stop and status against that live run: `POST /api/chat/stream` starts a fresh turn, steers a live one, or resumes a parked one with the user's decisions, and [[berg_agents/ui/route_handlers/chat.py#_with_heartbeat]] wraps the SSE feed so a parked run keeps the connection warm.

A parked run survives a backend restart only in its conversation record, so [[berg_agents/ui/live_run.py#durable_pending_status]] answers `GET /api/chat/status` with the record's parked calls — same shape as a live run's `pending` — when no live run exists. The browser restores its approval cards as answerable from that status instead of expiring them, and the answer reaches the record through the same `POST /api/chat/stream` resume path a live park uses. Stopping such a run is [[berg_agents/ui/route_handlers/chat.py#_stop_requested_run]]: the same `stopped` flag serves the live path and the durable one, which clears the record's park and records a `stop` marker on the metadata ([[berg_agents/durable_management/conversation_store.py#SessionStore#stop_parked]]); [[berg_agents/ui/live_run.py#durable_stop_status]] reads the marker so the status reports the cancelled outcome a live stop leaves behind, and the next turn's save drops the marker again.

When a peer parks on its own gated call, the library raises the suspension into the parent run keyed by the parent's delegation call — [[berg_agents/ui/live_run.py#_adopt_deferred_peers]] instead surfaces the peer's own calls from its task handle (or, when the handle is gone, from the peer's record) as the pending ones, [[berg_agents/ui/live_run.py#LiveRun#_drive_parked_peers]] resumes the peer from the history its handle carries, and the peer's output returns to the parent as the delegation call's result, so approving never re-executes the delegation. A peer that already finished is delivered the same way without a card: its recorded output is staged as the delegation's result ([[berg_agents/ui/live_run.py#_adopt_peers_from_records]]), and an entry another surface already settled is skipped rather than resumed again. [[berg_agents/ui/route_handlers/chat.py#_normalise_tool_parts]] drops the undeclared `toolName` a synthesized `tool-<name>` part may carry, without which the whole resume body failed to parse and the answer was lost.

A parked peer is resumable after a restart: its deferred requests ride its own record (written at park time and advanced by the pass that consumes them), an ad-hoc peer's rebuild spec (name, description, instructions, model) rides the same record, and a transcript scan recovers parks from records written before the stamp existed. [[berg_agents/coordination/subagents.py#settle_task_handles]] reconciles the task handles before the model reads the task tools: a handle's run scope is released (a member outlives the pass that started it, and the toolset is session-scoped, so the scope only hid the member from the session's next turn), and a handle still reading deferred after its record stopped parking is settled from that record. On a durable resume, peers are paired with the parent's parked delegation calls by delegation argument and creation order ([[berg_agents/ui/live_run.py#match_parked_peers]]); a peer rebuilt from its record resumes before the parent's pass, and its output returns as the delegation's tool result, never as a re-executed delegation. A peer that finished before the crash delivers its recorded final text the same way, without a prompt — at boot a sweep ([[berg_agents/ui/route_handlers/chat.py#resume_finished_peer_parks]]) delivers it for parents that died parked. Concurrent answers for one park share a single resume ([[berg_agents/ui/route_handlers/chat.py#_resume_parked_turn]]), so a re-sent approval cannot spawn the delegation twice; stopping after a restart clears the parent's park and every peer park under it, and the stop marker rides the record until the next turn's save clears it.

Console tools come from [[berg_agents/agents/console_gate.py#BergConsoleCapability]] for every agent, not the deep agent's built-in console and not a berg file-tool capability (deleted). Shell-spawning profiles also get the deep agent's monitor tools: [[berg_agents/agents/console_gate.py#BergConsoleCapability#before_tool_execute]] governs `start_monitor`'s command under the same compiled ruleset (deny refuses before spawn, ask parks on the card), and monitor events steer into the run through the one shared queue ([[berg_agents/agents/monitor_queue.py#shared_message_queue]]) that both the built agent's drain capability and the turn's deps carry. The one permission engine is the ruleset [[berg_agents/config/permissions.py#compile_ruleset]] compiles from the `permissions` block (deny, then ask, then allow command rules; auto asks before mutating, `full` allows, read-only denies and hides): the toolset's guard refuses denied paths and commands inside the tools with no card, and the capability's hook parks an "ask" verdict on the same durable approval card (the library's ask callback cannot complete an execution — its tool guard is synchronous and refuses every ask verdict, so the guard runs an ask-to-allow projection of the same policy). The implementer's write ledger is [[berg_agents/agents/console_gate.py#ChangeLedger]], recording successful writes and edits into `deps.changes` from the tool calls themselves.

Runaway-guard pauses release on any explicit user decision on the parked call and on any fresh user message: [[berg_agents/capabilities/runaway_guard.py#RunawayGuard#before_tool_execute]] resets the unattended stretch when the framework marks the call approved, and the live run resets it on answer, steer and start, so an approval never re-parks on the next call. Guard-paused calls carry their origin and reason in pending payloads, and a durable answer naming them resumes the turn after a restart. The delegation encoder ([[berg_agents/ui/delegation_stream.py#DelegationVercelAIEventStream]]) synthesizes a text or reasoning start for any delta whose start that encoder instance never emitted, so a reader joining mid-part never receives delta-without-start.

## 2. Implementation Details

The modules, storage and configuration the system is built on.

### Core Modules

The modules every turn path runs through.

- **`core/shared_context.py`**: Shared context management with persistent storage
- **`durable_management/step_store.py`**: The `StepPersistence` capability and its `PostgresStepStore`
- **`durable_management/conversation_store.py`**: The conversation store: messages, session state and selection
- **`ui/live_run.py`**: The in-process live run: one turn per session, parked on user gates
- **`agents/build.py`**: The one agent assembly every roster agent builds through
- **`config/paths.py`**: The one place a location is answered — `resolve_config_dir`, `resolve_data_dir` and `project_id_for`. No module re-derives a path; the working directory is never consulted
- **`config/permissions.py`**: The one permission engine — the `permissions` block as a compiled `PermissionRuleset`, plus `guard_projection`'s ask-to-allow view for the toolset's synchronous guard
- **`plans/store.py`**: The plan store at PROJECT scope — the directory a project's plan lives in via `resolve_data_dir`, and `todo_path` bound away from the model
- **`plans/capability.py`**: The plan tools as a capability with the `plan_tools` toolset id, plus the `from_spec` that lets a spec file name it
- **`agent_utilities/spec_export.py`**: Walks a built agent and writes three-form capability entries carrying real arguments, so an exported spec rebuilds the agent
- **`plans/tools.py`**: The plan tools themselves, over Markdown files the user edits by hand
- **`plans/adapter.py`**: The adapter between berg's files and pydantic-deep's models — [[berg_agents/plans/adapter.py#BergPlanStore]] maps file checklists to library child todos and back (`parent_id` ⇄ `## Subtasks` lines), and [[berg_agents/plans/adapter.py#enable_deep_todo_subtasks]] forces `enable_subtasks` on the library's todo factory so the hierarchy survives `write_todos`
- **`ui/route_handlers/plans.py`**: `/api/plans/tools/{tool}` — the panel's data path, resolving the same project-scoped tools a turn carries

### Data Storage

Where a session's data is persisted.

- **Conversation Store**: Postgres — sessions are global; one database serves conversations, run records and steps
- **Step Persistence**: Snapshots, a step-event trail and a tool-effect ledger over the same pool
- **Coordination Traffic**: Postgres — one row per message the peer bus delivers, by `durable_management/coordination.py` over the shared pool, `project_id`-scoped so one database serves many projects. Delivery itself is in-process: [[berg_agents/coordination/bus.py#BergMessageBus]] is the library's own `InMemoryMessageBus` with one override, never a re-implementation
- **Conversation Checkpoints**: Postgres — `durable_management/checkpoints.py` implements pydantic-deep's `CheckpointStore` Protocol over the same pool, messages serialised through pydantic-ai's own `ModelMessagesTypeAdapter`. Off unless a `checkpoints` config block asks for it
- **Transcript Storage**: JSONL files for autosaved session history — the user reads and manages these by hand
- **Plan Store**: Markdown files under `~/.berg-agents/projects/<project-id>/todos/`, written by both the agent and the user — berg's own (`berg_agents/plans/`), not a plugin's. With no project in play the global `~/.berg-agents/todos/` is used, per `resolve_data_dir`; never the working directory. Berg's file checklist is the authoritative subtask representation: a coordinating agent's deep-todo tools map onto it through `PlanTodoSync` (children are checklist lines in the parent file, never separate files), peers use the plan tools directly, and the Todos panel reads the same files via `/api/plans/tools/{tool}`

### Configuration Management

How configuration is read at runtime.

- **Provider Configuration**: `.berg-agents/bergagents.jsonc` with provider-specific settings
- **Plugin Configuration**: `.berg-agents/plugins/*.yaml` for plugin management
- **Runtime Profiles**: `.berg-agents/profiles.yaml` for named configurations

## 3. Technical Constraints

The boundaries a contributor and the runtime must respect.

### Execution Environment

The environment every command runs in.

- **Non-Interactive Shell**: All operations run in non-interactive mode
- **No Interactive Tools**: Banned tools include `vim`, `nano`, `less`, `more`, `man`
- **Privileged Operations**: No `sudo` commands; all operations are non-privileged
- **Security Boundaries**: All operations must be within user's permissions

### System Integration

What a new component must integrate with.

- **Plugin Architecture**: Must follow plugin contract for proper integration
- **Tooling Integration**: Must integrate with tool catalog and capability routing
- **Memory System**: Must interface with shared context and memory systems
- **Router Integration**: Must work with router statistics and routing decisions

## 4. Technical Interface Standards

The shapes the system's interfaces keep.

### Tool Interface

How tools are exposed and dispatched.

- **Tool Catalog**: Standardized tool interfaces with risk classification
- **Capability Routing**: Dynamic capability routing based on execution context
- **Tool Validation**: Validation of tool calls and parameter sets

### Memory Interface

How memory is read and written.

- **Shared Context API**: Standardized interface for shared context operations
- **Memory Persistence**: Standardized persistence patterns with compaction
- **Memory Access**: Read/write access with explicit `why` for contributions

### Configuration Interface

How configuration values are resolved.

- **Configuration Schema**: Standardized configuration schemas
- **Environment Integration**: Integration with environment variables and `.env` files
- **Runtime Resolution**: Runtime resolution of configuration values

## 5. Technical Implementation Patterns

The recurring patterns implementation follows.

### Execution Patterns

How a run is structured.

- **Human-in-the-Loop**: Explicit approval gates for all mutating actions
- **State Management**: Centralized state management through the live run (`ui/live_run.py`)
- **Execution Flow**: Linear execution with approval gates

### Memory Patterns

How memory is managed over time.

- **Persistence Patterns**: Tiered compaction and persistence strategies
- **Context Management**: Shared context management with cross-session persistence
- **Memory Optimization**: Automatic memory management with compaction

### Plugin Patterns

How plugins plug in.

- **Plugin Registration**: Standardized plugin registration and discovery
- **Plugin Integration**: Integration with core systems through defined contracts
- **Plugin Lifecycle**: Defined plugin lifecycle management
- **Surface-only plugins**: A plugin may ship ONLY a UI bundle, declaring `ui:` and registering no capabilities. Core capability does not live in a plugin: the plan store sits in `berg_agents/plans/`, because a manifest's role list cannot be allowed to withhold something the collaborative loop runs on. Berg's own Todos panel is a native surface (`app/surfaces/native.tsx`), declared by `GET /api/plans` rather than by a manifest.
