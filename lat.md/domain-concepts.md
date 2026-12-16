# Domain Concepts and Business Logic

This document defines the core domain concepts, business logic, and technical terminology that govern the Berg Agents system.

## Core Domain Concepts

The core concepts the domain is built from.

### 1. Agent Execution Lifecycle

The agents a session can run as, each one card in the harness roster.

- **general** - The default chat agent: talks with the user and calls on the others when the work needs them
- **planner** - Breaks complex work into steps
- **implementation** - Makes the code edits and runs the tools
- **guardian** - Decides when human review is needed (risk x complexity x confidence)
- **curator** - Derives doc and pattern actions from changed files
- **router_agent** - Routes tasks and advises on model/agent choice
- **orchestrator** - Plans work with the user and coordinates the other agents' runs

### 2. Configuration and Routing

How models are chosen per task and per agent.

- **Providers** - Model providers with their own `baseURL`, `apiKey`, `limit` and prices; no global provider flag
- **Model Routing** - One model pool per complexity level (`trivial`, `standard`, `complex`, `critical`)
- **Per-Agent Model Choice** - `agents.<name>.preferred_complexity` is an agent's default tier, overridable per project in `selection.json`
- **Permission Ruleset** - The `permissions` block, compiled once and delivered to every agent
- **Plugin Configuration** - Runtime plugin capabilities and settings

### 3. Memory and Persistence

What survives a turn, and where it is kept.

- **Shared Context** - Plain-Markdown sections with an append-only journal per layer, project scope shadowing global
- **Memory Notebook** - `MEMORY.md` plus topic files, injected every request and written through the memory tools
- **Step Persistence** - Individual steps stored for audit and replay
- **Keyword Recall** - Fast retrieval of past decisions and learned patterns
- **Tiered Compaction** - Memory optimization with different compaction levels
- **Working History** - The derived model-facing view, stored beside the authoritative record

### 4. Workflow Management

How work moves from a user request to a recorded outcome.

- **Task Lifecycle** - Complete lifecycle management from initial task to final outcome
- **Approval Gates** - Explicit human approval points in execution, one card for every gate
- **Outcome Database** - Storage for execution results and decisions
- **Plan Store** - The project's Markdown todo list, bound away from the model

### 5. Session States

The states a session can be in, and what each one means.

- **Ready** - Nothing running, nothing parked
- **Thinking...** - A run is live on this session
- **Waiting on you** - A park is waiting for an approval or an ask-user answer
- **Error** - The last turn failed

### 5. Plugin System

How plugins extend the system at runtime.

- **Plugin Discovery** - Runtime detection of available plugins
- **Capability Dispatch** - Routing of capabilities to appropriate plugins
- **UI Bundles** - Plugin-owned user interfaces and interactions

## Technical Terminology

The vocabulary the rest of this documentation uses.

### 1. System Components

The named pieces of the system.

- **Harness Engine** - The core execution engine managing agent workflows
- **Configuration Manager** - Handles provider and system configuration
- **Memory Engine** - Manages long-term memory and persistence
- **Plugin Loader** - Runtime plugin discovery and loading

### 2. Execution Context

The state a turn carries while it runs.

- **Turn Context** - Per-turn execution state and information
- **Shared Context** - Persistent context across multiple turns
- **Working History** - What the model is sent, derived from the authoritative record
- **Checkpointing** - Conversation checkpoints, off unless a `checkpoints` block asks for them
- **Outcome Storage** - Final result and decision storage

### 3. Interfaces and Tools

The surfaces a user or a plugin interacts with.

- **CLI Interface** - Command-line interaction and control
- **Web UI** - Browser-based user interface
- **Plugin UI** - Runtime plugin user interface components
- **Tool Catalog** - Available tools and capabilities

## Business Logic

The rules that govern how the system behaves.

### 1. Task Execution

How a request becomes work the system performs.

- Human-in-the-loop approval gates ensure safety
- Complex tasks are broken down into manageable steps
- Execution outcomes are reviewed and validated

### 2. Code Modification

How edits are made, reviewed, and recorded.

- Implementation agents make precise code changes
- Review agents provide quality assurance feedback
- Changes are audited and validated before application

### 3. System Learning

How recorded outcomes inform later runs.

- Learning agents gather statistics and insights
- Historical decisions inform future execution patterns
- Learning data is stored and available for analysis

## Session Model Concepts

How sessions relate to the shared context they work in.

### 1. Session vs Shared Context

**Shared Context** is the foundation everything is based on:

- Living; evolves as human + agent interact; project-wide and/or global; persists across sessions
- Holds the current task state, relevant files, and any other information needed to work together effectively
- The agent learns/remembers here: projects, preferences, how work is done well
- Human-owned; human + agent both read/write

**Sessions** are instances of collaboration that LEVERAGE (and contribute to) it:

- Several possible; never isolated boxes; all draw on the SAME shared context
- A session is a part of the shared context, not equal to it
- Turn loop: human ↔ agent; approvals / corrections / retries / decomposition are the session's own history
- HITL is the collaboration surface — you edit/approve/correct ON the shared context, not a black-box pause

### 2. Session Persistence

Where a session's history lives and how it is restored.

- Sessions persist in the Postgres conversation store: global across projects, self-hosted, shared between agents
- Transcripts autosave to JSONL on every completed turn
- History is a first-class, human-owned record
