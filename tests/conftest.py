"""The test-suite's one piece of setup: which project root tests run against.

``berg_agents.config.settings.Settings`` resolves its config file from the
process's CWD, so a test that builds an agent - or exports one - reads
whichever ``.berg-agents/bergagents.jsonc`` happens to sit under the
directory pytest was INVOKED from. Run the suite from the repo root and it
works; run it from ``berg_agents/`` or from an editor's test runner and it
fails with "No models configured", because the CWD holds no config.

That is a bug in the tests, not in the caller: a suite that passes only
from one directory is a suite nobody can run. The root is therefore pinned
here, at import - before any test module is imported, so the first
``Settings()`` call reads the project this file lives in.
"""

from __future__ import annotations

import os

from pathlib import Path


#: The repository root, from this file's own location.
REPO_ROOT = Path(__file__).resolve().parent.parent

os.chdir(REPO_ROOT)
