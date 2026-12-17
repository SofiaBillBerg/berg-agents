# Architecture Overview

A multi-agent system built on Pydantic AI: a framework-agnostic core, provider-centric configuration, and human-in-the-loop approval gates.

## Core Components

The pieces the system is assembled from: the agent roster, the system layers, and the patterns they share.

### 1. Agent Architecture

Every agent — berg's roster and a user-installed spec file — is built through one assembly.

- **Agent roster** - `general`, `planner`, `guardian`, `implementation`, `curator`, `router_agent` and `orchestrator`, each built by the one assembly in [[berg_agents/agents/build.py#build_agent]], whose construction site is [[berg_agents/agents/build.py#_deep_agent_for_one_path]] over pydantic-deep's `create_deep_agent`. A user-installed spec agent builds through the same site: its declared capabilities are resolved by the library's own `_capabilities_from_spec` (see [[berg_agents/agents/build.py#_spec_capability_instances]]) and its declared fields ride the same kwargs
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
│  │  │  router_agent, orchestrator)               │   │   │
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
- **Implementation**: One turn through [[berg_agents/core/turn.py#run_turn]]; every agent built by the single `build_agent` assembly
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
- **Implementation**: [[berg_agents/durable_management/postgres.py#dsn]] names the DSN; the conversation, step, outcomes and checkpoints stores share that pool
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
