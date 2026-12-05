"""Shared ToDo plugin package — the plan store's surface.

The plan store's tools and storage live in ``berg_agents.plans``; this
package is the panel the user reads and edits that list through.
"""

# NOTE: Relative import so `import shared_todo` exposes the plugin class
# both from a checkout (plugin dir on sys.path) and installed dist.
from shared_todo.shared_todo import SharedToDoPlugin


__all__ = ["SharedToDoPlugin"]
