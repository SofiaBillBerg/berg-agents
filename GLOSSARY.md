# Berg Agents

Berg is a collaborative, human-owned multi-agent system: agents run as sessions, and humans and agents co-construct on shared context. This glossary fixes the coordination and durability vocabulary so prose, UI, and prompts use one name per concept.

## Coordination

**Agent**:
A Berg-built participant — a roster card or a user-installed spec — that runs as a session with its own instructions, model, and capabilities. Every other coordination term is a role or relationship an agent takes, never a different kind of thing.
_Avoid_: specialist; any roster name without a card behind it

**Co-agent**:
An agent running as its own session with a durable conversation record, addressable in-process from other agents. Every session becomes a co-agent the moment it has a conversation record; "co-agent" is Berg's word for another agent you can talk to — in prose, UI, and prompts.
_Avoid_: "peer" for this concept (reserved for the harness's Peers capability — `list_peers`/`send_message`); "subagent" (the engine's term, below)

**Subagent**:
The engine's term, not Berg's: the SubAgents API (pydantic-deep's deep-agent machinery) is the component the Teams API uses to drive teammates, and a component of what enables Berg's co-agent orchestration. Co-agents are reached whichever way they are called up — Teams, the harness's Peers capability, or A2A. Standalone one-off subagent execution is discouraged in Berg.
_Avoid_: "subagent" in Berg prose for a co-agent (say co-agent); standalone one-off subagent execution as a coordination shape

**Delegation**:
The hierarchical arrangement in which a parent agent hands work to another agent that runs as its own session. The parent adopts the child's parked approvals, so answering a child's approval never re-executes the hand-off. Names the arrangement, not a kind of agent.
_Avoid_: delegate (the old tool name; the tool is `task`)

**Team**:
The flat, peer-to-peer coordination arrangement on a shared registry — the library's surface for spawning and addressing teammates (`spawn_team`, `assign_task`, `message_teammate`, `dissolve_team`).

**Teammate**:
An agent taking part in a team — the same entity as a co-agent, differing only in topology (flat, no parent/child hierarchy). Berg prose uses "teammate" only when discussing the team surface; otherwise "co-agent".
_Avoid_: teammember (a doc variant with no tool behind it)

**A2A**:
The cross-process boundary surface: every registry agent is served at its own endpoint (`/a2a/<name>`) with an agent card, through the same build path, so an outside caller reaches the same agents Berg runs inside. Co-agents carry agent-to-agent inside Berg — through the harness's Peers capability; A2A carries it at the boundary — layers, not alternatives.
_Avoid_: A2A for in-process coordination

**Orchestrator**:
The agent role that advises the human, plans with them, and coordinates other agents' runs. Multi-agent orchestration with the human at the center is the foundation Berg is built on; the orchestrator is a role an agent carries, not separate machinery.

## Durability

**Durability**:
The durable path: conversation records that persist, parks on those records (tool calls held awaiting a human decision — `DeferredToolRequests`), and resumes that survive a restart. Built from step persistence + the conversation store + working history; not a separate engine.
_Avoid_: "durability engine" (none exists; pydantic-ai's `PGTaskDurability` was removed 2026-11-30); the JSONL transcript as the resume mechanism (it is a human-readable sidecar)
