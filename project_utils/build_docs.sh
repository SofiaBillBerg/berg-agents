#!/usr/bin/env bash

# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
# The system follows a harness-based execution model with multiple specialized agents working together.
#
# Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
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
# along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.
# set -euo pipefail
set +e
set -o pipefail
echo "Activating virtual environment..."
if [[ $OSTYPE == "msys" || $OSTYPE == "win32" || $OSTYPE == "cygwin" ]]; then
  if [ -f ".venv/Scripts/activate" ]; then
    source .venv/Scripts/activate
  else
    echo "✗ Could not find .venv/Scripts/activate"
  fi
else
  if [ -f ".venv/bin/activate" ]; then
    source .venv/bin/activate
  else
    echo "✗ Could not find .venv/bin/activate"
  fi
fi
if ! command -v quarto >/dev/null 2>&1; then
  echo "Quarto not found in PATH. Install Quarto." >&2
else
  echo "============================================"
  echo "Building diagrams..."
  project_utils/run_diagrams.sh
  echo "============================================"
  echo "Building Quarto site to _site..."
  quarto render
  echo "Quarto site built to _site"
#  quarto render docs/index.qmd --to gfm --output README.md
#  bash project_utils/render_readme.sh
#  echo "README.md generated"
  echo "============================================"
  echo "Building API docs..."
  project_utils/run_apidocs.sh
fi
