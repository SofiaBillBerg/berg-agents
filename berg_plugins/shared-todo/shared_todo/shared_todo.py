# Berg Agents Shared ToDo Plugin — the plan store's surface
#
# Copyright (c) 2026.
#
# This program is free software: you can redistribute it and/or modify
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
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""The Todos panel, and nothing else.

This plugin used to own the plan store itself: eleven tools, a todo
directory, a user-config validator and a distribution-mode check. All of
that moved into ``berg_agents.plans`` because a plan is the substrate the
whole collaborative loop runs on, and core capability in a plugin registry
needed a bypass (``get_plan_store_tools``, which resolved the store for
every agent while ignoring the manifest's own role list) just to stay
reachable.

What is left is the half that genuinely belongs to a plugin: the interface
a human reads and edits the list through. The host mounts it by id, serves
this package's built bundle from ``ui/dist/``, and never imports plugin
source — so the panel can change without a berg release, and berg's plan
store can change without rebuilding the panel.

The panel talks to berg directly now (``/api/plans/tools/{tool}``), not
through the plugin system's generic dispatch, so this class contributes no
capabilities at all. It exists so the manifest has an entry point and the
host has something to discover.
"""

# NOTE: The real plugin base class, so PluginManager's isinstance check
# passes and the host can mount the surface declared in the manifest.
from plugin_system.lifecycle.bergplugin import BergPlugin
from plugin_system.plugin_context import PluginContext


class SharedToDoPlugin(BergPlugin):
    """A surface-only plugin: no tools, no settings, no lifecycle work."""

    async def on_load(self, context: PluginContext) -> None:
        """Accept the load and do nothing.

        The lifecycle contract requires this method, and a plugin that
        ships only a surface has no work to do in it: the panel is a
        bundle the host serves, so there is no store to create, no
        settings to validate and no tools to register. Anything added
        here would be the plan store creeping back into a plugin.

        :param context: Plugin context (unused).
        """
        _ = context

    def get_capabilities(self) -> list:
        """No capabilities - the plan store's tools are berg's own.

        Returning berg's tools from here would register them a SECOND
        time (once for the agent through ``berg_agents.plans``, once for
        this plugin registry), and two registrations of one tool set is
        exactly the near-duplicate the project rule removes.

        :return: Always empty.
        """
        return []
