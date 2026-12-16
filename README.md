Berg Agents
================

Sofia Billger Bergström

<!-- README.md is generated from index.qmd. Please edit that file -->

<!-- badges: start -->

> BergAgents — a local, LLM-driven coding assistant with a
> **framework-agnostic core** and provider-centric configuration. Every
> agent — berg’s roster and a user-installed spec file alike — is built
> through one assembly, `berg_agents/agents/build.py` (`_assemble` →
> `_deep_agent_for_one_path`), which calls pydantic-deep’s
> `create_deep_agent`. Peers are **full berg agents** in sessions of
> their own, so a delegated run is visible, auditable and steerable
> rather than a black box. One permission engine, compiled from
> `bergagents.jsonc`, decides what runs unattended, what parks on an
> approval card and what is refused. Any OpenAI-compatible provider
> works with zero code changes, surfaced through a FastAPI web UI that
> serves the API and the static build from one origin.

<!-- badges: end -->

<figure>
<img src="docs/visualizations/svg/packages_berg_agents.svg"
title="Berg Agents overview" alt="Berg-Agents Overview" />
<figcaption aria-hidden="true">Berg-Agents Overview</figcaption>
</figure>

## Quick Start

```bash
# Install dependencies (uv is recommended)
uv venv .venv
source .venv/bin/activate
uv pip install -e .

# The whole stack: PostgreSQL + backend (:8001) + Next UI (:3100)
make run-berg-agents-web
# → open http://localhost:3100
```

Full walkthrough: [QUICKSTART](docs/QUICKSTART.qmd).

## What it is

- **One agent build path** — every agent is assembled by
  `berg_agents/agents/build.py` (`build_agent` → `_assemble` →
  `_deep_agent_for_one_path`) on top of pydantic-deep’s
  `create_deep_agent`. What differs between agents is a field on
  `AgentProfile`, not a second construction branch. A user-installed
  agent spec — `{config}/agents/`, exported from the running app or from
  `python -m scripts.agent_spec` — reaches the same model, tools and
  prompt, and appears in the roster and the selector.
- **Peers, not subordinates** — the orchestrator is an **advisor**: it
  plans with the user and coordinates the other agents as
  separately-owned runs. A delegated peer is built by the same
  `build_agent` call, records its own conversation, and anything that
  starts, hands work to or steers a peer parks on an approval card
  (`berg_agents/coordination/gate.py`).
- **One permission engine** — the `permissions` block of
  `bergagents.jsonc` compiles to a single `PermissionRuleset`
  (`berg_agents/config/permissions.py`) delivered by
  `berg_agents/agents/console_gate.py` (`BergConsoleCapability`). Denied
  commands are refused and their tools hidden; “ask” parks on the
  approval card; allowed commands run. Read-only profiles always compile
  read-only.
- **Durable backend** — PostgreSQL holds conversations, step persistence
  and message-bus records. One pool is owned by
  `berg_agents/durable_management/postgres.py`; its DSN comes from
  `BERG_DSN` and defaults to
  `postgres://world:world@127.0.0.1:5434/agents`. An approval park
  survives a server restart; `POST /api/chat/stop` and
  `GET /api/chat/status` are the working stop and status routes.
- **Two history tracks** — the authoritative append-only conversation
  record, plus a derived _working history_ (compaction summary +
  retained tail) that the model is sent.
  `POST /api/sessions/{id}/compact` is **report-only**: it measures what
  compaction would reclaim and never rewrites the record.
- **Todos panel** — a native surface over berg’s own plan store
  (`berg_agents/plans`), compiled into the app and served by
  `GET /api/plans`.
- **Memory that persists** — a `MEMORY.md` notebook injected every
  request, tiered compaction, step persistence with keyword recall. See
  [MEMORY](docs/MEMORY.qmd).

```
// {config}/bergagents.jsonc — providers, permissions, harness, routing
{
  "providers": {
    "ollama": {
      "options": { "baseURL": "http://localhost:11434/v1", "apiKey": "" },
      "models": {
        "qwen3.5:9b": { "limit": { "context": 128000 }, "options": { "input_price": 0, "output_price": 0 } }
      }
    }
  },
  "permissions": {
    "mode": "auto",
    "allow_commands": ["ls", "cat", "grep", "git status"],
    "ask_commands": ["rm", "pip", "uv "],
    "deny_commands": ["rm -rf /", "git push"]
  },
  "harness": { "enable_learning": true, "enable_hitl": true },
  "defaultModel": "qwen3.5:9b"
}
```

Secrets live in `.env` as `${env:VAR_NAME}` references — never inline.
The config directory resolves via `BERG_AGENTS_CONFIG_DIR` → an existing
`{project}/.berg-agents` or `{project}/.berg-config` → `~/.berg-agents`.

## Configuration

```bash
{config}/bergagents.jsonc   # providers, permissions, harness, model_routing, plugins, agents
.env                        # secrets referenced as `${env:VAR_NAME}`
```

| Layer          | Source                                                                                                                            |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Config file    | `{config}/bergagents.jsonc` — `providers` / `permissions` / `context_window` / `harness` / `model_routing` / `plugins` / `agents` |
| Secrets        | `.env` file, referenced with `${env:VAR_NAME}`                                                                                    |
| Overrides      | `BERG_AGENT_*` environment variables                                                                                              |
| External tools | `{config}/mcp.json` for MCP server configuration                                                                                  |

See [CONFIGURATION](docs/CONFIGURATION.qmd) for the full reference.

<figure>

<img src="docs/visualizations/svg/packages_berg_agents.svg"
title="Berg Agents Config Modules" alt="Berg-Agents Config" />
<figcaption aria-hidden="true">

Berg-Agents Config
</figcaption>

</figure>

## Documentation

| Page                                    | Description                                   |
| --------------------------------------- | --------------------------------------------- |
| [QUICKSTART](docs/QUICKSTART.qmd)       | Installation and first run                    |
| [USAGE](docs/USAGE.qmd)                 | Web workflows, Python API, and approvals      |
| [API](docs/API.qmd)                     | Module map for the codebase                   |
| [TOOLS](docs/TOOLS.qmd)                 | Tool catalog with signatures and risk classes |
| [CONFIGURATION](docs/CONFIGURATION.qmd) | Provider-centric config, permissions, `.env`  |
| [MEMORY](docs/MEMORY.qmd)               | Memory, compaction, working history           |
| [TODOS](docs/TODOS.qmd)                 | The plan store and its panel                  |
| [PLUGIN-UI](docs/plugins/PLUGIN-UI.qmd) | Runtime plugin UI bridge                      |
| [MANIFEST](docs/plugins/MANIFEST.qmd)   | Plugin manifest reference                     |
| [CHEATSHEET](docs/CHEATSHEET.qmd)       | Commands, endpoints, and env keys             |
| [CONTRIBUTING](docs/CONTRIBUTING.qmd)   | Guidelines for contributing                   |
| [FAQ](docs/FAQ.qmd)                     | Common questions and troubleshooting          |
| [CHANGELOG](docs/CHANGELOG.qmd)         | Versioned change tracking                     |

## Getting Help

- Read the [QUICKSTART guide](docs/QUICKSTART.qmd) for installation
- Check [USAGE examples](docs/USAGE.qmd) for common workflows
- See [TOOLS documentation](docs/TOOLS.qmd) to understand agent
  capabilities
- Review [FAQ](docs/FAQ.qmd) for troubleshooting tips
- API reference is in [API](docs/API.qmd)

## Contributing

Please read our [CONTRIBUTING](docs/CONTRIBUTING.qmd) guide for
architecture rules, coding standards, testing, and the submission
process. Note: git remote operations always need explicit approval.

## License

**Version**: 0.1.0 \| **License**: [GNU Affero General Public License
v3](agpl-3.0.md) \| **Copyright**: 2026 Sofia Billger Bergström
