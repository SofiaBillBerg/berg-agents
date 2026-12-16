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

"""Dependency management for the plugin system."""

import logging

from collections import defaultdict

from plugin_system.dependency.version_parsing import Version, VersionConstraint
from plugin_system.discovery.plugin_metadata import PluginMetadata
from plugin_system.discovery.plugin_registry import PluginRegistry
from plugin_system.exceptions import (
    DependencyCycleError,
    DependencyError,
    DependencyNotFoundError,
    DependencyVersionError,
    VersionConflictError,
)


logger = logging.getLogger(__name__)


class DependencyGraph:
    """Plugin dependency graph."""

    def __init__(self) -> None:
        """Initialize an empty dependency graph."""
        self.nodes: dict[str, PluginMetadata] = {}
        self.edges: dict[str, list[str]] = defaultdict(list)
        self.reverse_edges: dict[str, list[str]] = defaultdict(list)

    def add_plugin(self, metadata: PluginMetadata) -> None:
        """Add plugin to graph."""
        self.nodes[metadata.id] = metadata

        for dep in metadata.dependencies:
            if not dep.optional:
                self.edges[metadata.id].append(dep.id)
                self.reverse_edges[dep.id].append(metadata.id)

    def get_dependencies(self, plugin_id: str) -> list[str]:
        """Get direct dependencies."""
        return self.edges.get(plugin_id, [])

    def get_dependents(self, plugin_id: str) -> list[str]:
        """Get plugins that depend on this one."""
        return self.reverse_edges.get(plugin_id, [])

    def has_cycle(self) -> list[str] | None:
        """Detect circular dependencies.

        Returns:
            Cycle path if found, None otherwise
        """
        visited = set()
        rec_stack = set()
        parent: dict[str, str] = {}

        def dfs(node: str) -> list[str] | None:
            """Depth-first search to detect cycles."""
            visited.add(node)
            rec_stack.add(node)

            for neighbor in self.edges.get(node, []):
                if neighbor not in visited:
                    parent[neighbor] = node
                    cycle: list[str] | None = dfs(neighbor)
                    if cycle:
                        return cycle
                elif neighbor in rec_stack:
                    # Found cycle - reconstruct path
                    cycle: list[str] = [neighbor]
                    current = node
                    while current != neighbor:
                        cycle.append(current)
                        current = parent[current]
                    cycle.append(neighbor)
                    return list(reversed(cycle))

            rec_stack.remove(node)
            return None

        for node in self.nodes:
            if node not in visited:
                cycle = dfs(node)
                if cycle:
                    return cycle

        return None

    def topological_sort(self) -> list[str]:
        """Get load order (topological sort).

        Returns:
            List of plugin IDs in load order

        Raises:
            DependencyCycleError: If circular dependency detected
        """
        # Check for cycles first
        cycle = self.has_cycle()
        if cycle:
            raise DependencyCycleError(
                f"Circular dependency: {' -> '.join(cycle)}"
            )

        # Kahn's algorithm
        from collections import deque

        in_degree = dict.fromkeys(self.nodes, 0)
        for node in self.nodes:
            for neighbor in self.edges.get(node, []):
                in_degree[neighbor] += 1

        queue = deque([
            node for node, degree in in_degree.items() if degree == 0
        ])
        result: list[str] = []

        while queue:
            node = queue.popleft()
            result.append(node)

            for neighbor in self.edges.get(node, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return result


class DependencyResolver:
    """Resolve plugin dependencies."""

    def __init__(self, registry: PluginRegistry) -> None:
        """Initialize resolver with plugin registry."""
        self.registry = registry

    async def resolve(
        self, plugins: list[PluginMetadata]
    ) -> tuple[list[str], list[str]]:
        """Resolve dependencies and return load order.

        Args:
            plugins: List of plugin metadata

        Returns:
            Tuple of (load_order, warnings)

        Raises:
            DependencyError: If dependencies cannot be resolved
        """
        graph = DependencyGraph()
        warnings: list[str] = []

        # Add all plugins to graph
        for plugin in plugins:
            graph.add_plugin(plugin)

        # Validate dependencies
        for plugin in plugins:
            for dep in plugin.dependencies:
                if dep.id not in graph.nodes:
                    if dep.optional:
                        warnings.append(
                            f"Optional dependency missing: {plugin.id} -> {dep.id}"
                        )
                    else:
                        raise DependencyNotFoundError(
                            f"Required dependency missing: {plugin.id} -> {dep.id}"
                        )
                else:
                    # Check version compatibility
                    dep_plugin = graph.nodes[dep.id]
                    if not dep.is_satisfied_by(dep_plugin.version):
                        raise DependencyVersionError(
                            f"Version mismatch: {plugin.id} requires "
                            f"{dep.id} {dep.version}, found {dep_plugin.version}"
                        )

        # Get load order
        try:
            load_order = graph.topological_sort()
        except DependencyCycleError as e:
            raise DependencyError(f"Circular dependency detected: {e}")

        return load_order, warnings


class ConflictResolver:
    """Resolve version conflicts."""

    def resolve_conflicts(
        self, plugins: list[PluginMetadata]
    ) -> list[PluginMetadata]:
        """Resolve version conflicts.

        When multiple plugins require different versions of the same
        dependency, choose the highest version that satisfies all constraints.

        Args:
            plugins: List of plugin metadata

        Returns:
            Resolved plugin list

        Raises:
            VersionConflictError: If no compatible version exists
        """
        # Group plugins by ID
        by_id: dict[str, list[PluginMetadata]] = defaultdict(list)
        for plugin in plugins:
            by_id[plugin.id].append(plugin)

        resolved = []

        for plugin_id, versions in by_id.items():
            if len(versions) == 1:
                resolved.append(versions[0])
                continue

            # Multiple versions - find highest compatible
            candidates = sorted(
                versions, key=lambda p: Version.parse(p.version), reverse=True
            )

            # Collect all constraints for this plugin
            constraints: list[str] = []
            for plugin in plugins:
                for dep in plugin.dependencies:
                    if dep.id == plugin_id:
                        constraints.append(dep.version)

            # Find version that satisfies all constraints
            for candidate in candidates:
                version = Version.parse(candidate.version)
                if all(
                    VersionConstraint.parse(c).matches(version)
                    for c in constraints
                ):
                    resolved.append(candidate)
                    break
            else:
                raise VersionConflictError(
                    f"No compatible version found for {plugin_id}. "
                    f"Constraints: {', '.join(constraints)}"
                )

        return resolved
