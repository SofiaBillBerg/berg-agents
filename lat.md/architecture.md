# Architecture Overview

A multi-agent system built on Pydantic AI: a framework-agnostic core, provider-centric configuration, and human-in-the-loop approval gates.

## Core Components

The pieces the system is assembled from: the agent roster, the system layers, and the patterns they share.

### 1. Agent Architecture

Every agent — berg's roster and a user-installed spec file — is built through one assembly.

- **Agent roster** - `general`, `planner`, `guardian`, `implementation`, `curator` and `orchestrator`, each built by the one assembly in [[berg_agents/agents/build.py#build_agent]], whose construction site is [[berg_agents/agents/build.py#_deep_agent_for_one_path]] over pydantic-deep's `create_deep_agent`. A user-installed spec agent builds through the same site: its declared capabilities are resolved by the library's own `_capabilities_from_spec` (see [[berg_agents/agents/build.py#_spec_capability_instances]]) and its declared fields ride the same kwargs
- **Provider-centric config** - Each model carries its own provider, `baseURL`, `apiKey`, `limit` and prices; no global provider flag
- **Peers, not subordinates** - A coordinating profile gets pydantic-deep's subagent and team toolsets on one shared registry, and [[berg_agents/coordination/gate.py#CoordinationGate]] holds the calls that release work
- **Real plugin system** - Discovery, capabilities, generic tool dispatch, and plugin-owned UI bundles

### 2. System Layers

The layers a turn runs through, from configuration down to the services a live run uses.

#### Configuration Layer

Where providers, secrets and overrides are read from.

- Configuration file: `{config}/bergagents.jsonc`
- Secrets: `.env` file with `${env:VAR_NAME}` references
- Overrides: `BERG_AGENT_*` environment variables
- External tools: `{config}/mcp.json` for MCP server configuration

#### Runtime Layer

The services a live turn runs on.

- **Durable backend** - PostgreSQL on :5434 holds conversations, step persistence and coordination bus records, over the one pool [[berg_agents/durable_management/postgres.py#dsn]] names
- **Memory and compaction** - `FileMemoryStore` notebook injected every request, tiered compaction, step persistence with keyword recall, all from [[berg_agents/capabilities/context_capabilities.py#build_context_capabilities]]
- **Plugin System** - Runtime plugin UI bridge with shared capabilities
- **Live run host** - One in-process run per session, persisted through the conversation store

### 3. Key Design Patterns

The system implements several key design patterns:

- **Provider-centric configuration** - No global provider flag
- **Framework-agnostic core** - Works with any OpenAI-compatible provider
- **Human-in-the-loop execution** - One permission ruleset, one approval card, and nothing is answered on the user's behalf
- **Plugin architecture** - Extensible with runtime discovery and capabilities
- **Memory Persistence** - Long-term memory with compaction and recall
- **Two history tracks** - An authoritative append-only record beside a derived model-facing view

## Component Relationships

How the components above fit together while a turn runs.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Berg Agents                        │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Core Components                          │                  │
│  │  ┌─────────────────────────────────────────────┐   │   │
│  │  │  Agent Roster (general, planner,           │   │   │
│  │  │  guardian, implementation, curator,        │   │   │
│  │  │  orchestrator)                             │   │   │
│  │  └─────────────────────────────────────────────┘   │   │
│  │  ┌─────────────────────────────────────────────────────┐   │
│  │  │  Plugin System (Discovery, Capabilities, UI)        │   │   │
│  │  │  ┌─────────────────────────────────────────────────────┘   │
│  │  ┌─────────────────────────────────────────────┐
│  │  │  Configuration Layer (Providers, Secrets, Overrides)     │   │
│  │  │  ┌─────────────────────────────────────────────────────┘   │
│  │  ┌─────────────────────────────────────────────────────┐   │
│  │  │  Memory Layer (Hindsight, Compaction, Persistence)    │   │   │
│  │  │  ┌─────────────────────────────────────────────────────┘   │
│  └─────────────────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────────────┘
```

## Coordination machinery

One machinery with several surfaces: every agent is built through one construction path, and delegation, flat teams, in-process co-agents and the A2A boundary are surfaces of that same machinery.

- **The one construction path** - Every agent — roster card, user-installed spec, delegated co-agent, or A2A executor — is assembled by [[berg_agents/agents/build.py#build_agent]] → [[berg_agents/agents/build.py#_assemble]] → [[berg_agents/agents/build.py#_deep_agent_for_one_path]] → pydantic-deep's `create_deep_agent`, the same single build path [[lat.md/key-decisions#Key Design Decisions and Principles#8. Agent Construction#One Build Path|One Build Path]] records
- **Both task surfaces on one registry** - [[berg_agents/coordination/subagents.py#BergSubAgents]] combines the library's subagent toolset (delegated tasks: `create_agent`, `task`, …) and the team toolset (flat teams: `spawn_team`, `assign_task`, `message_teammate`, …) on one shared registry and `TaskManager`, attached to every coordinating profile — one that delegates but is not itself inside a delegation. A co-agent is built as a full berg agent through the same assembly by [[berg_agents/coordination/subagents.py#berg_agent_factory]]
- **The approval gate** - [[berg_agents/coordination/gate.py#CoordinationGate]] raises `ApprovalRequired` from `before_tool_execute` for every tool in the [[berg_agents/coordination/subagents.py#GATED_TOOLS]] frozenset — the calls that release or steer work — parking the run on the user's approval card. Reads and management (`check_task`, `list_active_tasks`, `check_teammates`) are deliberately ungated
- **In-process co-agents: the harness's `Peers` capability** - [[berg_agents/coordination/capabilities.py#peers_capability]] configures pydantic_ai_harness's `Peers` capability with [[berg_agents/coordination/peers.py#StorePeerConnection]] (the session roster, read from the Postgres conversation store) and a per-session `LocalPeerInbox` file, exposing the library's `list_peers`/`send_message` tools. Every session is a co-agent the moment it has a conversation record
- **Cross-process boundary: A2A** - [[berg_agents/a2a_surface/serve.py#serve_berg_agents]] serves every registry agent at `/a2a/<name>` with its own Agent card, through the same `build_agent` assembly, so an outside caller reaches the same agent berg runs ([[lat.md/key-decisions#Key Design Decisions and Principles#8. Agent Construction#Peers Inside, A2A At The Boundary|Peers Inside, A2A At The Boundary]])
- **Delegated sessions are first-class** - [[berg_agents/coordination/peer_sessions.py#PeerSessionRecord]] creates the co-agent's own conversation record, persists its spec for rebuild, and writes its turns under its own conversation id; the parent run adopts the co-agent's parked calls via [[berg_agents/ui/live_run.py#_adopt_deferred_peers]] — live handles first, the peer's own record when the handles come up short — so approving never re-executes the delegation, and a peer neither source can produce blocks its approval with the reason instead (see "Peer sessions" in [[technical-domain]])
- **Coordination traffic is recorded** - [[berg_agents/coordination/bus.py#BergMessageBus]] records every delivered message to the Postgres coordination table, best-effort (a recording failure logs and proceeds; delivery stays in-memory), bound to the toolset's task manager by [[berg_agents/coordination/subagents.py#bind_bus]]
- **The console gate is orthogonal** - [[berg_agents/agents/console_gate.py#BergConsoleCapability]] governs shell/file tools under the compiled permission ruleset; it does not gate delegation. The coordination gate and the console gate are two independent capabilities on the same agent

The dependency spine: `build_agent` → `_assemble` → `_deep_agent_for_one_path` → `create_deep_agent`, carrying `BergSubAgents` (subagent + team toolsets), `gate_capability` (guards `GATED_TOOLS`), `peers_capability` (in-process `Peers`) and `BergConsoleCapability` (shell/file tools); A2A reuses `build_agent` at the boundary. Terminology: "co-agent" is Berg's word for another agent you can talk to, per [[GLOSSARY.md]]; "peer" appears here only where it names the harness's `Peers` capability surface and its tool names.

## Durability stack

Durability is the durable path — conversation records, approval parks, restart-surviving resumes — built from the stores below; it is not a separate engine.

- **One shared pool** - [[berg_agents/durable_management/postgres.py#pool]] owns a single connection pool on :5434 for the server's lifespan; every store below shares it, and the conversation and step stores share one table prefix
- **Step persistence** - [[berg_agents/durable_management/step_store.py#persistence_capability]] gives every turn agent a `StepPersistence` capability over the `PostgresStepStore` [[berg_agents/durable_management/step_store.py#step_store]] builds: an append-only event log, snapshots at each settled tool-call boundary, and a tool-effect ledger. Readers reconstruct durable history from those snapshots ([[berg_agents/durable_management/step_store.py#latest_snapshot_messages]])
- **Conversation store** - [[berg_agents/durable_management/conversation_store.py#SessionStore]] (built by [[berg_agents/durable_management/conversation_store.py#get_store]]) wraps the library's `PostgresConversationStore`: the session record with entry-chain messages, usage, `deferred_tool_requests` and metadata. [[berg_agents/durable_management/conversation_store.py#SessionStore#conversation]] is the single source for both live runs and durable resumes
- **Working history** - The derived model-facing view (summary + receipts + retained tail), serialized into the record's metadata under [[berg_agents/durable_management/working_history.py#WORKING_HISTORY_KEY]] by [[berg_agents/durable_management/conversation_store.py#SessionStore#save_working_history]] and applied at pass start by [[berg_agents/ui/live_run.py#LiveRun#_apply_working_history]]. A corrupt view is discarded and the model falls back to the full record; the authoritative originals are never rewritten (see "Working History" in [[key-decisions]])
- **Compaction and recall** - [[berg_agents/capabilities/context_capabilities.py#build_compaction_capabilities]] builds the tiered compaction that shrinks the live request; the order is load-bearing — compaction first (rewrites the request), then memory injection, then persistence and search. `ConversationSearch` recalls compacted-away turns from the step-persistence snapshots ([[berg_agents/capabilities/context_capabilities.py#build_context_capabilities]], see "Conversation Recall" in [[key-decisions]])
- **JSONL sidecar** - [[berg_agents/durable_management/transcripts.py#ensure_transcript]] and [[berg_agents/durable_management/transcripts.py#append_new_messages]] / [[berg_agents/durable_management/transcripts.py#append_event]] autosave a human-readable transcript per session. It is a sidecar, not the resume mechanism: [[berg_agents/durable_management/transcripts.py#restore_messages]] only rehydrates a session whose store write never landed
- **Parks and resumes** - A gated call ends the pass with `DeferredToolRequests` on the record; [[berg_agents/ui/live_run.py#durable_pending_status]] serves them on `GET /api/chat/status` when no live run exists, [[berg_agents/ui/route_handlers/chat.py#_resume_parked_turn_locked]] rebuilds the conversation from the record and passes `deferred_tool_results` back into the run, and [[berg_agents/durable_management/conversation_store.py#SessionStore#stop_parked]] clears the park and writes the `stop` marker that [[berg_agents/ui/live_run.py#durable_stop_status]] reads back. The record survives the process, so the resume works after a restart. A peer that cannot be produced fails the answer visibly with its reason rather than re-executing the delegation ([[berg_agents/ui/route_handlers/chat.py#ResumeBlockedError]])

What "durable" never means here: no external worker, no replay process — the execution engine is the in-process turn ([[berg_agents/ui/live_run.py#LiveRun]]) and durability is the persistence layer it writes through. pydantic-ai's `PGTaskDurability` / `durable_execution` path was removed on 2026-11-30; the word points only at the durable path built from the components above.

## Architecture Decisions and Principles

The standing decisions behind the architecture, each with its rationale.

### Framework Agnostic Architecture

The system talks to any OpenAI-compatible provider without code changes.

- **Decision**: The system works with any OpenAI-compatible provider
- **Rationale**: Enables flexibility in model selection and deployment
- **Implementation**: Provider-centric configuration with no global provider flag
- **Benefits**: Zero code changes required for different providers

### Human-in-the-Loop Execution

Every mutating action passes a gate the user answers; the system never answers on the user's behalf.

- **Decision**: All major actions require explicit approval
- **Rationale**: Prevents unintended behavior and ensures safety
- **Implementation**: Risk gates, approval points, and review cycles
- **Benefits**: Controlled execution, safety guarantees, and auditability

### Plugin Extensibility

Plugins are discovered at runtime and contribute capabilities and UI.

- **Decision**: Runtime plugin discovery and capabilities
- **Rationale**: Enables extensibility without modifying core system
- **Implementation**: Plugin discovery, capability dispatch, and UI bundles
- **Benefits**: Flexible architecture, runtime customization

### Memory Persistence

Long-term memory survives sessions through compaction and recall.

- **Decision**: Long-term memory with compaction and recall
- **Rationale**: Enables collaboration and learning across sessions
- **Implementation**: Tiered compaction, keyword recall, and step persistence
- **Benefits**: Shared knowledge, improved performance, and context retention

## System Constraints and Boundaries

The boundaries the system does not cross.

### Git Operations

Remote git operations never run without explicit user approval.

- **Decision**: No remote git operations.
- **Rationale**: Prevents unintended changes to remote repositories
- **Implementation**: All git operations require user approval
- **Benefits**: Safety, prevention of accidental commits, and controlled operations

### Memory Management

Memory growth is bounded by automatic compaction.

- **Decision**: Memory is automatically managed with compaction
- **Rationale**: Prevents memory bloat and ensures optimal performance
- **Implementation**: Tiered compaction and persistence strategies
- **Benefits**: Efficient memory usage, long-term persistence, and performance

## Key Implementation Details

How a turn, a task and a tool call move through the system.

### Coordination Surface

Peers are full berg agents, not black boxes: every delegated run is visible, auditable and steerable, and anything that releases work waits for the user.

- **Decision**: Peers over delegated tasks, with the user as master
- **Rationale**: A delegate that cannot be followed is a black box; a peer's session, transcript and steering are the user's to read and change
- **Implementation**: One coordination surface built on pydantic-deep's `create_subagent_toolset` + `create_team_toolset` (teams have no engine of their own — a member is a registered subagent), with the approval gate as a capability — [[berg_agents/coordination/gate.py#CoordinationGate]] raises `ApprovalRequired` from `before_tool_execute`, so a call that starts, hands work to or steers a peer parks on the user's card. A wrapper toolset cannot do this: `Agent.toolsets` is read-only, and the tools are built by the library. A delegated peer is a first-class session of its own: its turns are recorded under the library-minted chat trace id by [[berg_agents/coordination/peer_sessions.py#PeerSessionRecord]], the sidebar links it, and opening it continues the peer's own conversation (see "Peer sessions" in technical-domain.md)
- **Benefits**: One gated path for every surface, including ones berg did not build

### Execution Flow

One user turn runs through the turn spine in this process, with gates only the user answers.

- **Decision**: Linear execution flow with approval gates
- **Rationale**: Clear execution path with safety checks
- **Implementation**: One turn through [[berg_agents/ui/live_run.py#LiveRun]]; every agent built by the single `build_agent` assembly
- **Benefits**: Predictable execution, clear audit trail, and safety

### Task Management

Tasks move from initiation through execution and review to a recorded outcome.

- **Decision**: Complete task lifecycle management
- **Rationale**: Full lifecycle for complex operations
- **Implementation**: Task initiation, execution, review, and completion
- **Benefits**: Complete workflow, auditability, and proper state management

### Tool System

One permission engine decides what runs, what parks and what is refused.

- **Decision**: One compiled ruleset from the `permissions` block, delivered to every agent as a console capability
- **Rationale**: A second gate would answer a call the user never saw, and a risk class on a tool says nothing about a command
- **Implementation**: [[berg_agents/config/permissions.py#compile_ruleset]] compiles deny → preset denials → ask → allow, and [[berg_agents/agents/console_gate.py#BergConsoleCapability]] parks an "ask" verdict on the same durable approval card every other gate uses. Deny refuses inside the tool and hides it from the schema; a read-only profile always compiles read-only
- **Benefits**: One policy, one surface, and a rule order a broad allow cannot override

### Durable Backend

State that must survive a restart lives in PostgreSQL, over one pool.

- **Decision**: PostgreSQL on :5434 holds conversations, step persistence and message-bus records
- **Rationale**: A parked approval must outlive the process that parked it, and every store reading its own database drifts
- **Implementation**: [[berg_agents/durable_management/postgres.py#dsn]] names the DSN; the conversation, step and checkpoints stores share that pool
- **Benefits**: An approval park resumes after a restart, and `POST /api/chat/stop` stops a parked run too

### Two History Tracks

The recorded conversation and what the model is sent are two different things.

- **Decision**: An authoritative append-only record beside a derived working history
- **Rationale**: Compaction shrinks the request, not the history — rewriting the record would destroy what happened
- **Implementation**: [[berg_agents/durable_management/working_history.py]] serializes the view into the record's metadata; a corrupt view is discarded and the model falls back to the full record
- **Benefits**: Restores keep every original turn while the model sees a bounded request, and `POST /api/sessions/{id}/compact` can report without ever rewriting

### Plan Store

The plan is berg's own, at project scope, bound away from the model.

- **Decision**: One native plan store in `berg_agents/plans`, not a plugin's
- **Rationale**: A manifest's role list cannot be allowed to withhold something the collaborative loop runs on
- **Implementation**: [[berg_agents/plans/store.py#plan_tools]] resolves the project's directory and binds every tool's `todo_path` out of the model-visible schema
- **Benefits**: One list the user reads and edits by hand, shared by the panel and every turn
