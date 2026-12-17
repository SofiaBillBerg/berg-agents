# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
#
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.

"""Configuration directory resolution — one rule for the whole app.

Precedence (first match wins):

1. ``BERG_AGENTS_CONFIG_DIR`` — explicit override, always wins.
2. ``<project_root>/.berg-config`` — the project's current layout.
3. ``<project_root>/.berg-agents`` — the scheme's canonical name.
4. ``~/.berg-agents`` — the global fallback.

Both project names are accepted because the tree historically used
``.berg-agents`` (bergagents.jsonc, mcp.json, plugin configs) while new
per-project state (session DBs) landed in ``.berg-agents``. Accepting
either — rather than renaming live files — keeps existing setup working
and lets the scheme be adopted gradually.
"""

from __future__ import annotations

import os
from pathlib import Path
import re

from loguru import logger

#: Directory names, in precedence order, that may hold project config.
_PROJECT_DIR_NAMES = (".berg-agents", ".berg-config")

#: Name used when creating a fresh global directory.
#:
#: A plain NAME, never a path: both call sites below join it onto
#: ``Path.home()``, so the resolved global directory is always
#: ``~/.berg-agents`` and the process's working directory never enters
#: into it. It used to read ``"${HOME}/.berg-agents"``, which
#: ``Path.home() / ...`` joined as a LITERAL segment - producing a real
#: directory named ``${HOME}`` under the home directory for every process
#: that did not set ``BERG_AGENTS_CONFIG_DIR``. The dev server and the
#: test suite set that variable, so neither ever saw it; a bare process
#: (the spec-export CLI, any script) silently wrote its config, project
#: records and plan store into the wrong tree.
_GLOBAL_DIR_NAME = ".berg-agents"

#: Environment variable that names the project root. NEVER derived from
#: ``__file__``: an installed wheel has no checkout around it, so a path
#: relative to this module would resolve inside site-packages and describe
#: a project that is not the one running.
ROOT_DIR_ENV = "BERG_AGENT_ROOT_DIR"


#: Environment variable that names the plugin directories as a LIST, in
#: precedence order. Every entry is scanned (``berg_plugins`` first), so a
#: global install and a project install both load.
def plugins_dir() -> Path:
    """The plugins directory to MOUNT statically.

    The first of :func:`plugins_dirs` that exists, so a static mount and
    the loader's scan agree on which one is primary. Never derived from
    ``__file__``: an installed wheel has no checkout around it.
    """
    for directory in plugins_dirs():
        if directory.is_dir():
            return directory
    return plugins_dirs()[0].resolve()


def installed_root() -> Path:
    """The root of the project berg itself is installed from.

    Anchored to this file, never to the CWD: ``paths.py`` sits at
    ``<root>/berg_agents/config/``, so the project root is three levels
    up. That holds for a source checkout and for an installed package,
    and it is what makes "this project" mean the same thing no matter
    which directory the backend was launched from.

    :return: The absolute path of berg's own project root.
    """
    return Path(__file__).resolve().parents[2]


def project_root() -> Path:
    """The project root: ``BERG_AGENT_ROOT_DIR``, else this process's CWD.

    Berg-Agents runs from the project it is working on (``make`` targets, ``uv run``), so
    the CWD names that project and a wheel install names site-packages.
    A configured root always wins.

    **Example**:
    >>> # No override, no config: defaults to CWD:
    >>> project_root()
    PosixPath('/home/sofiabillberg/code-projects/berg-agents')
    >>> # Explicit override in .env file:
    >>> import os
    >>> os.environ["BERG_AGENT_ROOT_DIR"] = "/home/user/projects/berg-config"
    >>> project_root()
    PosixPath('/home/user/projects/berg-config')
    """
    override = (os.environ.get(ROOT_DIR_ENV) or "").strip()
    if override:
        # "." is not "wherever this process happened to be started": it
        # means this project, and it resolves to berg's own root, which
        # comes from where the package is installed rather than from the
        # launch directory. `make`, an IDE, a worktree and a subdirectory
        # all start the backend from somewhere else, and each of them
        # would silently point the agent's file tools at a different tree.
        if override in {".", "./"}:
            return installed_root()
        return resolve_against_cwd(Path(override).expanduser())
    configured = _configured_root_dir()
    if configured:
        return resolve_against_cwd(Path(configured).expanduser())
    return resolve_root(None)


def _configured_root_dir() -> str | None:
    """A literal ``BERG_AGENT_ROOT_DIR`` from the project's own config.

    The config file is searched for by walking up from the CWD — never
    from this module — so berg reads the config of the project it runs
    in. An ``${env:...}`` reference is skipped: it forwards to the
    environment, which :func:`project_root` already consulted.
    """
    for directory in [Path.cwd().resolve(), *Path.cwd().resolve().parents]:
        for name in _PROJECT_DIR_NAMES:
            candidate = directory / name / "bergagents.jsonc"
            if not candidate.is_file():
                continue
            try:
                from berg_agents.config.jsonc import loads

                value = str(
                    loads(candidate.read_text(encoding="utf-8")).get(
                        ROOT_DIR_ENV
                    )
                    or ""
                )
            except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - unreadable config
                logger.debug("Config {} unreadable: {}", candidate, exc)
                continue
            value = value.strip()
            if value and not value.startswith("${"):
                return value
    return None


def global_config_dir() -> Path:
    """The global shared config dir (``~/.berg-agents``).

    NOT :func:`resolve_config_dir`: resolving would pick a project's
    ``.berg-agents/`` when one exists, which copies global state
    (sessions) inside each repo and hides it from every other project.
    The project overlay shadows this per section, and the Shared Context
    layer reads both, so this is the one place the global location is
    defined. ``BERG_AGENTS_CONFIG_DIR`` still overrides.

    :return: Absolute path to the global config dir.

    **Example**:
    >>> global_config_dir()
    PosixPath('/home/sofiabillberg/.berg-agents')
    """
    override = (os.environ.get("BERG_AGENTS_CONFIG_DIR") or "").strip()
    if override:
        return resolve_against_cwd(Path(override).expanduser())
    return Path.home() / _GLOBAL_DIR_NAME


def resolve_config_dir(root: str | Path | None = None) -> Path:
    """Resolve the config directory this process should read and write.

    Takes the RAW root and resolves it here, so no caller pre-resolves a
    path - this is the one place "which root" is answered.

    :param root: Project root; defaults to this checkout.
    :return: The directory to use. Created by the caller when needed.

    **Example**:
    >>> # Default behavior
    >>> resolve_config_dir()
    PosixPath('/home/sofiabillberg/.berg-agents')
    >>> ## With explicit override, put BERG_AGENTS_CONFIG_DIR in .env file:
    >>> import os
    >>> os.environ["BERG_AGENTS_CONFIG_DIR"] = (
    ...     "/home/user/projects/berg-agents/.berg-config"
    ... )
    >>> resolve_config_dir()
    PosixPath('/home/user/projects/berg-agents/.berg-config')
    """
    # 1. Explicit override always wins.
    override = (os.environ.get("BERG_AGENTS_CONFIG_DIR") or "").strip()
    if override:
        return resolve_against_cwd(Path(override).expanduser())

    # No root named: the GLOBAL directory, not whichever project this
    # process happens to sit in. This is what the callers that keep
    # per-user state mean, and it is why a project's own ``.berg-agents/``
    # must not win by merely existing — settling that silently is what
    # copied sessions, plans and specs inside each repo and hid them from
    # every other project. A caller that wants the project's config names
    # its root, which makes the choice visible at the call site.
    if root is None:
        return global_config_dir()

    base = Path(root).expanduser().resolve()

    # 2-3. Existing project layout, in precedence order.
    for name in _PROJECT_DIR_NAMES:
        candidate = base / name
        if candidate.is_dir():
            return candidate

    # 4. Global fallback.
    return global_config_dir()


def config_file(filename: str, root: Path | None = None) -> Path:
    """Path of a named file inside the resolved config directory.

    :param filename: File name (e.g. ``"bergagents.jsonc"``).
    :param root: Project root; defaults to this checkout.
    :return: Resolved absolute path.
    """
    return resolve_config_dir(root) / filename


def plugin_config_dir(plugin_id: str, root: Path | None = None) -> Path:
    """Config directory dedicated to one plugin.

    Plugins own their config under ``<config-dir>/.<slug>/`` (e.g.
    ``.berg-agents/.my_plugin/config.yaml``), keyed by the slug
    derived from the plugin id.

    :param plugin_id: Plugin identifier.
        :param root: Project root; defaults to this checkout.
    :return: The plugin's directory (may not exist yet).
    """
    from plugin_system import plugin_slug

    return resolve_config_dir(root) / f".{plugin_slug(plugin_id)}"


def web_dist() -> Path:
    """The built UI bundle the server serves."""
    return Path(__file__).resolve().parent.parent / "ui" / "webapp" / "dist"


def theme_dir() -> Path:
    """The UI theme assets."""
    return Path(__file__).resolve().parent.parent / "ui" / "theme"


def resolve_root(raw: str | Path | None) -> Path:
    """A workspace root as an absolute path; the CWD when none is given.

    The one rule for "which root does this caller mean", so no module
    re-derives it from ``Path.cwd()``.
    """
    if raw is None:
        return Path.cwd().resolve()
    return Path(raw).expanduser().resolve()


def project_name(raw: str | Path | None) -> str:
    """A workspace root's display name (its directory name)."""
    return resolve_root(raw).name or "project"


def resolve_against_cwd(path: Path) -> Path:
    """A relative path resolved against the process CWD."""
    return path if path.is_absolute() else (Path.cwd() / path).resolve()


def projects_dir() -> Path:
    """The base holding one folder per project.

    **Example**:
    >>> global_projects_dir = projects_dir()
    >>> print(global_projects_dir)
    /home/sofiabillberg/.berg-agents/projects
    """
    return global_config_dir() / "projects"


def project_dir(project_id: str) -> Path:
    """One project's folder (the model for its scope).

    :param project_id: Folder-safe project id
    :return: Absolute path of the project's folder.

    **Example**:
    >>> project_dir(project_id="my_project")
    /home/sofiabillberg/.berg-agents/projects/my_project
    """
    return projects_dir() / project_id


def project_id_of(root_dir: str | Path | None) -> str:
    """The project id a workspace root's durable rows are scoped by.

    The TWO-step the durable stores each used to spell for themselves -
    ``project_name`` then ``project_id_for`` - in ONE function, so a row
    is scoped the same way whichever store wrote it. Two copies of the
    two-step is how two stores quietly disagree about what "this project"
    means, and a row then lands under a project nobody chose.

    :param root_dir: Workspace root; None resolves from the working
        directory.
    :return: Folder-safe project id such as ``berg-agents``.

    **Example**:
    >>> project_id_of(root_dir="berg-agents")
    'berg-agents'
    >>> project_id_of(root_dir=resolve_config_dir())
    'berg-agents'
    """
    return project_id_for(project_name(root_dir))


#: Characters collapsed to a single dash in a project id.
_SLUG_RE = re.compile(r"[^a-z0-9]+")
#: Longest project id, so path names stay usable.
_SLUG_MAX = 64


def project_id_for(name: str | None) -> str:
    """The id a project name maps to.

    Lives here, beside the directory functions that consume it, so "which
    project folder" is answered in one module. A second copy elsewhere is
    how the plan store ended up deriving its location from the working
    directory: the rule was re-derived, the re-derivation drifted, and
    data landed somewhere nobody chose.

    :param name: Project display name (its directory name).
    :return: Slug such as ``berg-agents``, or ``unknown-project``.

    **Example**:
    >>> project_id_for("My Project")
    'my-project'
    """
    raw = (name or "").strip().lower()
    slug = _SLUG_RE.sub("-", raw).strip("-")[:_SLUG_MAX].strip("-")
    return slug or "unknown-project"


def resolve_data_dir(subdir: str, root: str | Path | None = None) -> Path:
    """Where one concern's data lives, under the global config dir.

    THE one rule for every concern - plans, and whatever comes after -
    because a per-module fallback is the drift that put data under the
    working directory. Both outcomes are under
    :func:`global_config_dir`, so ``BERG_AGENTS_CONFIG_DIR`` overrides
    either one and nothing is written wherever a process was started.

    A named root means a project, and the data goes to
    ``~/.berg-agents/projects/<project-id>/<subdir>``. No root means no
    project, and the data goes to the global ``~/.berg-agents/<subdir>``.
    The working directory is never consulted: a location chosen by where
    a server happened to start is not a choice the user made.

    Like :func:`resolve_config_dir`, this RETURNS a path and leaves
    creating it to the caller.

    :param subdir: Concern's folder name (``"todos"``, ...).
    :param root: Project root; ``None`` when no project is in play.
    :return: Absolute path, not created.

    **Example**:
    >>> resolve_data_dir("todos")
    PosixPath('/home/sofiabillberg/.berg-agents/todos')
    >>> root_dir = project_dir("berg-agents")
    >>> resolve_data_dir("todos", root=root_dir)
    PosixPath('/home/sofiabillberg/.berg-agents/projects/berg-agents/todos')
    """
    if root:
        return project_dir(project_id_for(resolve_root(root).name)) / subdir
    return global_config_dir() / subdir


def transcripts_dir(project_dir: Path) -> Path:
    """A project's transcripts folder.

    **Example**:
    >>> project_dir = project_dir("my_project")
    >>> transcripts_dir(project_dir)
    PosixPath('/home/sofiabillberg/.berg-agents/projects/my_project/transcripts')
    """
    return project_dir / "transcripts"


def peers_dir(project_id: str) -> Path:
    """A project's peer-inbox folder, one file per session.

    Beside the transcripts it belongs with, under the project's own folder:
    coordination messages are project-scoped state, and a per-recipient file
    survives a restart so a message that arrived while no run was reading is
    not lost.

    :param project_id: Folder-safe project id (see
        :func:`berg_agents.durable_management.projects.project_id_for`).
    :return: Absolute path of the project's peers folder.
    """
    return project_dir(project_id) / "peers"


#: Filename of the agent/model selection, under a project's folder.
SELECTION_FILE = "selection.json"


def selection_path(project_id: str) -> Path:
    """A project's agent/model selection file.

    Project-scoped rather than checkout-scoped: the choice belongs to the
    project the user works in, so every checkout of it reads one file and
    a fresh clone does not start from the configured default. Stored
    beside the transcripts it governs, under the project's own folder.

    :param project_id: Folder-safe project id (see
        :func:`berg_agents.durable_management.projects.project_id_for`).
    :return: Absolute path of the project's selection file.
    """
    return project_dir(project_id) / SELECTION_FILE


def global_selection_path() -> Path:
    """The global selection file, read when no project resolved.

    :return: Absolute path under the global config dir.
    """
    return global_config_dir() / SELECTION_FILE


def _env_list(name: str) -> list[str]:
    """A path-list setting from the environment, in precedence order.

    Accepts a JSON array or a comma-separated list, so ``BERG_AGENT_SKILLS_DIR``
    works the same in a shell and in a file.
    """
    import json

    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return []
    if raw.startswith("["):
        try:
            parsed = json.loads(raw)
            return [str(item) for item in parsed if str(item).strip()]
        except ValueError:
            pass
    return [part.strip() for part in raw.split(",") if part.strip()]


def search_path(name: str, defaults: list[str]) -> list[Path]:
    """Every directory a search-path setting names, in precedence order.

    A LIST of directories, not first-hit: a global install and a project
    install both load, and a name found in an earlier directory shadows
    the same name in a later one.
    """
    entries = _env_list(name) or list(defaults)
    return [Path(entry).expanduser().resolve() for entry in entries]


def skills_dirs() -> list[Path]:
    """The skill libraries, global first, project after."""
    return search_path(
        "BERG_AGENT_SKILLS_DIR",
        ["~/.berg-agents/skills", ".agents/skills", ".berg-agents/skills"],
    )


def plugins_dirs() -> list[Path]:
    """The directories a USER installs plugins into, global first.

    Deliberately NOT a checkout-relative path: a plugin is an installed
    package that depends on berg-agents, never the reverse. berg names no
    plugin's location — a plugin declares its ``berg_plugins`` entry point
    and lands here only when someone installs it (see the ``dev-usage``
    extra). Naming a plugin's source tree here would make berg depend on
    a package that depends on berg.
    """
    return search_path(
        "BERG_AGENT_PLUGINS_DIR",
        ["~/.berg-agents/plugins", ".berg-agents/plugins"],
    )
