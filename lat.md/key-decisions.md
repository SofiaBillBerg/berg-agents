# Key Design Decisions and Principles

This document captures the key architectural decisions and design principles that guide the development of the Berg Agents system.

## 1. Core Design Principles

The principles every part of the system is built around.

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

## 2. Configuration Strategy

How providers and secrets are configured.

### Provider-centric Configuration

Each provider carries its own configuration block.

- **Decision**: Each provider has its own configuration block
- **Rationale**: Allows for different providers with different capabilities and requirements
- **Implementation**: Configuration file with provider-specific settings
- **Benefits**: Flexibility, separation of concerns, and easy provider management

### Secret Management

Secrets live outside the configuration file, referenced by name.

- **Decision**: Secrets stored in `.env` with environment variable references
- **Rationale**: Keeps sensitive information separate from codebase
- **Implementation**: `${env:VAR_NAME}` references in configuration
- **Benefits**: Security, separation of concerns, and easy secret management

## 3. System Constraints and Boundaries

The boundaries the system does not cross.

### Git Operations

Remote git operations never run without explicit user approval.

- **Decision**: No remote git operations without explicit approval
- **Rationale**: Prevents unintended changes to remote repositories
- **Implementation**: All git operations require user approval
- **Benefits**: Safety, prevention of accidental commits, and controlled operations

### Memory Management

Memory growth is bounded by automatic compaction.

- **Decision**: Memory is automatically managed with compaction
- **Rationale**: Prevents memory bloat and ensures optimal performance
- **Implementation**: Tiered compaction and persistence strategies
- **Benefits**: Efficient memory usage, long-term persistence, and performance

## 4. Key Implementation Details

How a turn, a task and a tool call move through the system.

### Execution Flow

One user turn runs through the turn spine in this process, with gates only the user answers.

- **Decision**: Linear execution flow with approval gates
- **Rationale**: Clear execution path with safety checks
- **Implementation**: One turn through the live run [[berg_agents/ui/live_run.py#LiveRun]] owns; every agent built by the single `build_agent` assembly
- **Benefits**: Predictable execution, clear audit trail, and safety

### Task Management

Tasks move from initiation through execution and review to a recorded outcome.

- **Decision**: Complete task lifecycle management
- **Rationale**: Full lifecycle for complex operations
- **Implementation**: Task initiation, execution, review, and completion
- **Benefits**: Complete workflow, auditability, and proper state management

### Tool System

Tools are dispatched generically, with risk classes deciding what needs approval.

- **Decision**: Generic tool dispatch with capability routing
- **Rationale**: Flexible tool system that adapts to different execution contexts
- **Implementation**: Tool catalog with risk classes and capability routing
- **Benefits**: Extensible tools, runtime adaptability, and clear interfaces

## 5. Key Architectural Decisions from Decisions Log

Outcomes recorded in the project's decisions log that shaped the architecture.

### Session Management

Runs are server-owned: one live run per session, owned by the process that started it.

- **Decision**: Server-owned runs - one live run per session, held by `ui/live_run.py`
- **Rationale**: Prevents accidental session termination and ensures proper session lifecycle management
- **Implementation**: Session state managed by server process; closing a stream never cancels a run, `stop` does
- **Benefits**: Reliable session persistence and proper lifecycle handling

### Shared Context Architecture

Shared Context is the core; memory systems are optional plugins.

- **Decision**: Shared Context is core, Hindsight/MemPalace optional plugins
- **Rationale**: Separates concerns between core functionality and optional features
- **Implementation**: Core depends on Shared Context, plugins connect to it
- **Benefits**: Flexible architecture, easy plugin management, and clear boundaries

### Memory System

Sessions persist in the project's Postgres database.

- **Decision**: Sessions persist in Postgres, over the one pool the durable module owns
- **Rationale**: One database serves conversations and step persistence, and a store that owns its own connection drifts
- **Implementation**: The conversation, step and checkpoints stores on the pool [[berg_agents/durable_management/postgres.py#pool]] starts
- **Benefits**: Shared sessions across projects, and a restart that resumes a park

### Turn Spine

The live run is the single execution path for every turn.

- **Decision**: One live-run path in `ui/live_run.py` owns every turn
- **Rationale**: Centralized execution flow with consistent state management
- **Implementation**: Single execution path for all turns, on the live run [[berg_agents/ui/live_run.py#LiveRun]] owns
- **Benefits**: Consistent execution model, unified state management, and reliable turn processing

### Server-Owned Runs

A run belongs to the server, so closing a tab never cancels it.

- **Decision**: One live run per session, owned by the process that started it
- **Rationale**: An HTTP disconnect or a page reload is not a request to abandon work
- **Implementation**: `POST /api/chat/stream` starts, steers or resumes; closing the response stops nothing and `POST /api/chat/stop` stops
- **Benefits**: A mid-run message is steering rather than an interruption, and a restart resumes the parked turn

## 6. Session Model Decisions

How a session is identified, persisted and restored.

### Session Identity

A session id names its project, and only the server mints it.

- **Decision**: Session id names its project (`<uuid-hex>__<project-id>`)
- **Rationale**: Ensures session identification is consistent and project-aware
- **Implementation**: Session ID minted in single location, client never mints
- **Benefits**: Clear project association, consistent ID format, and proper session management

### Session Persistence

History is written on every completed turn, so a reload restores it.

- **Decision**: The conversation record is the authoritative history; transcripts autosave to JSONL as a human-readable copy
- **Rationale**: Ensures session history is preserved and available for future reference
- **Implementation**: One record per session in the Postgres conversation store ([[berg_agents/durable_management/conversation_store.py]]), plus a JSONL transcript per project
- **Benefits**: Reliable session history, persistent state, and easy recovery

### Working History

What the model is sent is derived, and never a rewrite of the record.

- **Decision**: A compaction summary plus retained tail is stored beside the authoritative record
- **Rationale**: Compaction must shrink the request without destroying what happened
- **Implementation**: [[berg_agents/durable_management/working_history.py]] serializes the view into the record's metadata; a corrupt view is discarded and the full record is used
- **Benefits**: The model sees a bounded request, the transcript keeps every turn, and stop and status survive a restart

## 7. Memory Architecture

How long-term memory is structured and persisted.

### Shared Context

Human and agent both read and write the shared context.

- **Decision**: Human + agent both read/write, project scope shadowing global
- **Rationale**: Enables collaborative interaction where both parties contribute to shared knowledge
- **Implementation**: `SharedContext.resolve`, `read`, `write`, `append`, `render` in [[berg_agents/core/shared_context.py]]
- **Benefits**: Shared ownership, collaborative editing, and consistent access patterns

### The Memory Notebook

The notebook is native, not a plugin's: a `MEMORY.md` the model writes and the user edits.

- **Decision**: `FileMemoryStore` over a workspace pinned to the resolved config directory, attached by every agent profile
- **Rationale**: A memory system behind a plugin toggle can be switched off mid-collaboration, and a second store would put the notebook somewhere it cannot be read
- **Implementation**: [[berg_agents/capabilities/context_capabilities.py#build_memory_capability]] builds it with an empty namespace, so files land at `{config}/memory/MEMORY.md`; there is no SQLite fallback
- **Benefits**: Plain Markdown, grep-able, version-controlled, and present in every request

### Memory Persistence

Compaction keeps memory bounded while important data survives.

- **Decision**: Tiered compaction with a no-LLM fallback, registered before Memory
- **Rationale**: Compaction edits history persistently while the memory block is request-only, so a pre-compaction injection would be discarded
- **Implementation**: `TieredCompaction` (dedupe reads, clear old tool results, clamp an oversized part, then summarise) wrapped in `FallbackCompaction` over `SlidingWindowCompaction`, from [[berg_agents/capabilities/context_capabilities.py#build_compaction_capabilities]]. The escalation fraction and the retained tail's share of it are user configuration — `context_window.fraction` (0.8) and `context_window.keep_fraction` (0.5), read by [[berg_agents/capabilities/context_capabilities.py#_context_window_fraction]] with a logged warning and the default for a malformed value; the retired `summarization_*` settings were read by nothing and are deleted
- **Benefits**: Efficient memory usage, preserved data, and a request that degrades to a shorter history instead of dying

### Conversation Recall

Step persistence and conversation search share one store.

- **Decision**: `StepPersistence` and `ConversationSearch` over the same Postgres store
- **Rationale**: Recall is only useful if it reads exactly what the runs recorded
- **Implementation**: One `PostgresStepStore` pool in [[berg_agents/durable_management/step_store.py]]
- **Benefits**: Compacted-away turns stay recallable by keyword

## 8. Agent Construction

How an agent comes to exist.

### One Build Path

Every agent is assembled by one call, whatever its kind.

- **Decision**: `build_agent` → `_assemble` → `_deep_agent_for_one_path` → pydantic-deep's `create_deep_agent`
- **Rationale**: A second construction branch is how an agent's own tools silently vanished
- **Implementation**: What differs between agents is a field on `AgentProfile` in [[berg_agents/agents/build.py]]; a user-installed spec reaches the same model, tools and prompt, and the same construction site — its declared capabilities resolve through [[berg_agents/agents/build.py#_spec_capability_instances]] and join berg's list, with berg's copy of a declared name dropped
- **Benefits**: One skeleton, one place to extend, and a spec agent that is not a second-class citizen

### The Orchestrator Is An Advisor

The coordinating agent plans with the user; it does not hand work to a black box.

- **Decision**: The orchestrator coordinates peers as separately-owned runs, and anything releasing work waits for approval
- **Rationale**: A delegate that cannot be followed is not a simplification of the design, it is a different product
- **Implementation**: [[berg_agents/coordination/gate.py#gate_capability]] holds the calls that start, hand work to or steer a peer; reads and management are deliberately ungated
- **Benefits**: Visible, auditable and steerable delegation, with the user as master

### Peers Inside, A2A At The Boundary

Agent-to-agent coordination rides one of two layers, and which one is decided by the process boundary, not by preference.

- **Decision**: `Peers` carries agent-to-agent _inside_ berg; A2A carries the _boundary_ — an agent in another process, framework or tool addressing berg's agents (both directions)
- **Rationale**: A delegated run and its parent are asyncio tasks in one loop, so in-process delivery is immediate and durable without a transport; a peer on another machine cannot be a queue in that loop, and only a protocol reaches it
- **Implementation**: [[berg_agents/coordination/peers.py]] and [[berg_agents/coordination/bus.py]] deliver in-process with Postgres records; [[berg_agents/a2a_surface/serve.py#serve_berg_agents]] mounts one card and JSON-RPC endpoint per registry entry at `/a2a/<name>`, user-installed spec agents included, and the A2A agent is each agent whatever its role
- **Benefits**: One in-process path that stays durable and steerable, plus a standards front door for outside callers, without the two competing for the same job

## 9. Permissions

One engine decides what the agent may do.

### One Compiled Ruleset

The `permissions` block is the only permission layer.

- **Decision**: `compile_ruleset` produces one `PermissionRuleset`, delivered as a console capability to every agent
- **Rationale**: Two gates disagree about what is safe, and a per-tool risk class says nothing about a command
- **Implementation**: Rule order is the policy — deny commands, the backend preset's dangerous-command denials, ask commands, allow commands — with `mode` (`full` | `auto` | `read-only`) as the baseline; a read-only profile always compiles read-only
- **Benefits**: Deny refuses and hides, ask parks on the approval card, allow runs, and no broad allow can override a deny
