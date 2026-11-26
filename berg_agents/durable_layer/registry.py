"""Where the retired host left its run records.

The Vercel-Workflow host is retired: turns now run on the pgtask host with
Postgres checkpoints. This helper stays because the retired records are
frozen history berg still reads — the specialist sessions list, the two
in-process doors that have not yet moved over.
"""

from __future__ import annotations

import os


def _workflow_data_dir() -> os.PathLike[str]:
    """The retired host's run records: events, snapshots and stream chunks.

    :return: The data directory under berg's config dir.
    """
    from berg_agents.config.paths import resolve_config_dir

    return resolve_config_dir(None) / "workflow-data"
