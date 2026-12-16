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
"""Plugin discovery process."""

# Discovery Algorithm

import asyncio
from importlib.metadata import entry_points
import logging
from pathlib import Path
import sys
from typing import Any

from plugin_system.discovery.plugin_metadata import PluginMetadata
from plugin_system.discovery.plugin_sources import PluginSource

from berg_agents.config.paths import plugins_dirs
import yaml

logger = logging.getLogger(__name__)


# **Discovery mechanism:**


def extract_metadata(plugin_class: Any) -> PluginMetadata:
    """Extract metadata from an installed plugin (the entry-point path).

    Identity comes from the plugin's OWN packaged ``plugin.yaml``, found
    by walking up from the module that exports the class — the same
    manifest and schema the directory path reads, so an installed plugin
    and a checked-out one describe themselves identically (id, version,
    capabilities, ``toolset.roles``, ``session_scope``, ``ui``). berg names
    no plugin location: the plugin finds its own manifest through its own
    code, which is what keeps the dependency pointing plugin -> berg.

    :param plugin_class: A :class:`~plugin_system.berg_types.BergPlugin` subclass exported through
        the ``berg_plugins`` entry point.
    :return: Metadata describing that plugin.
    """
    manifest = _manifest_for_class(plugin_class)
    if manifest is not None:
        return load_manifest(manifest)
    # No manifest beside the code: describe the class directly.
    plugin_id = (
        getattr(plugin_class, "plugin_id", None) or plugin_class.__name__
    )
    return PluginMetadata(
        id=str(plugin_id),
        version=str(getattr(plugin_class, "plugin_version", "0.0.1")),
        name=str(getattr(plugin_class, "plugin_name", None) or plugin_id),
        description=str(getattr(plugin_class, "plugin_description", "")),
        source=PluginSource.PACKAGE,
        path=None,
        entry_point=f"{plugin_class.__module__}.{plugin_class.__name__}",
        permissions=getattr(plugin_class, "plugin_permissions", []),
        dependencies=getattr(plugin_class, "plugin_dependencies", []),
        tags=getattr(plugin_class, "plugin_tags", []),
    )


def _manifest_for_class(plugin_class: Any) -> Path | None:
    """The ``plugin.yaml`` a plugin ships with its own code.

    Two sources, in order:

    1. The installed distribution's own file list — the precise answer,
       because the RECORD names exactly which ``plugin.yaml`` belongs to
       this plugin, whatever directory the build put it in.
    2. The checkout: walk up from the exporting module, looking for a
       ``plugin.yaml`` or the ``plugin_manifest/`` tree a plugin declares
       as build data.

    No plugin's location is hardcoded anywhere: the plugin finds its own
    manifest through its own package, which is what keeps the dependency
    pointing plugin -> berg.
    """
    from importlib.metadata import distribution, packages_distributions

    top_level = plugin_class.__module__.split(".", 1)[0]
    for name in packages_distributions().get(top_level, []):
        try:
            dist = distribution(name)
        except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - try the next name
            logger.debug("Distribution %s unreadable: %s", name, exc)
            continue
        for shipped in dist.files or ():
            if shipped.name == "plugin.yaml":
                return Path(str(dist.locate_file(shipped)))
    module = sys.modules.get(plugin_class.__module__)
    origin = getattr(module, "__file__", None)
    if origin:
        for parent in Path(origin).resolve().parents:
            direct = parent / "plugin.yaml"
            if direct.is_file():
                return direct
            nested = parent / "plugin_manifest"
            if nested.is_dir():
                found = sorted(nested.glob("*/plugin.yaml"))
                if found:
                    return found[0]
    return None


# **Discovery:**


def load_manifest(manifest_path: Path) -> PluginMetadata:
    """Parse and validate one ``plugin.yaml`` into discovery metadata.

    The manifest is validated by :class:`~plugin_system.plugin_schema.PluginManifest` (the single
    schema) and converted by ``to_metadata`` — one place where a file
    field becomes a runtime field, so nothing can be validated and then
    dropped on the way.

    :param manifest_path: Path to the plugin's ``plugin.yaml``.
    :return: Populated ``PluginMetadata``.
    :raises Exception: On unreadable YAML or an invalid manifest; callers
        log and skip the plugin.
    """
    from plugin_system.plugin_schema import PluginManifest

    with Path(manifest_path).open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    manifest = PluginManifest(**raw)
    # The record keeps the plugin's *folder*: plugin code and its UI
    # bundle resolve relative to it, not to the manifest file.
    return manifest.to_metadata(path=Path(manifest_path).parent)


class PluginDiscovery:
    """Plugin discovery coordinator."""

    def __init__(self, config: dict[str, Any] | None = None) -> None:
        """Initialize the discovery process with optional configuration."""
        config = config or {}
        self.plugin_dir = Path(config.get("plugin_dir", ".berg-agents/plugins"))
        self.cache_dir = Path(config.get("cache_dir", ".cache/plugins"))

    async def discover_all(
        self, search_paths: list[Path] | None = None
    ) -> list[PluginMetadata]:
        """Discover plugins from all sources.

        The search paths are ADDITIONAL, never exclusive. An earlier
        version treated a non-empty list as "scan only these", which
        silently skipped :meth:`_discover_packages` — so a plugin
        installed as a package (the ``berg_plugins`` entry-point group)
        was invisible to the host even though it was importable. An
        explicitly configured path runs FIRST, so it still wins on a
        duplicate id (a checkout copy shadows the installed package,
        which is the development loop), and a plain ``None`` keeps the
        built-in, package and local sources.

        :param search_paths: Extra directories to scan, before the
            built-in, package and local sources.
        :return: List of discovered plugin metadata
        """
        sources: list[Any] = [
            *(self._scan_directory(path) for path in (search_paths or [])),
            self._discover_builtin(),
            self._discover_packages(),
            self._discover_local()]
        results = await asyncio.gather(*sources, return_exceptions=True)
        # Flatten and filter errors
        discovered: list[PluginMetadata] = []
        for result in results:
            if isinstance(result, BaseException):
                logger.exception("Discovery failed: %s", result)
            else:
                discovered.extend(result)

        # Deduplicate by plugin_id (priority order)
        seen: dict[str, PluginMetadata] = {}
        for plugin in discovered:
            if plugin.id not in seen:
                seen[plugin.id] = plugin
            else:
                logger.debug(f"Skipping duplicate plugin: {plugin.id}")

        return list(seen.values())

    async def _discover_builtin(self) -> list[PluginMetadata]:
        """Discover built-in plugins."""
        found: list[PluginMetadata] = []
        for directory in plugins_dirs():
            if directory.is_dir():
                found.extend(await self._scan_directory(directory))
        return found

    @staticmethod
    async def _discover_packages() -> list[PluginMetadata]:
        """Discover installed package plugins."""
        discovered: list[PluginMetadata] = []
        for ep in entry_points(group="berg_plugins"):
            try:
                plugin_class = ep.load()
                metadata = extract_metadata(plugin_class)
                discovered.append(metadata)
            except Exception as e:
                logger.warning(f"Failed to load plugin {ep.name}: {e}")
        return discovered

    async def _discover_local(self) -> list[PluginMetadata]:
        """Discover local directory plugins."""
        if not self.plugin_dir.exists():
            return []
        return await self._scan_directory(self.plugin_dir)

    @staticmethod
    async def _scan_directory(directory: Path) -> list[PluginMetadata]:
        """Scan directory for plugin manifests."""
        discovered: list[PluginMetadata] = []
        items = await asyncio.to_thread(lambda: list(directory.iterdir()))
        for item in items:
            if not item.is_dir():
                continue
            manifest_path = item / "plugin.yaml"
            if manifest_path.exists():
                try:
                    metadata = load_manifest(manifest_path)
                    discovered.append(metadata)
                except Exception as e:
                    logger.warning(f"Failed to parse {manifest_path}: {e}")
        return discovered
