#!/usr/bin/env bash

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
FAILURES=()
run_step() {
  local label="$1"
  shift
  echo ""
  echo "▶ $label"
  if "$@"; then
    echo "  ✓ $label passed"
  else
    local code=$?
    echo "  ✗ $label failed (exit $code) - continuing..."
    FAILURES+=("$label (exit $code)")
  fi
}
rm -rf stubs
echo "Starting code quality script..."
echo "Current working directory: $(pwd)"
echo "Creating output directories..."
CODE_QUALITY_DIR="$(pwd)/.code_quality_outputs"
mkdir -p "$CODE_QUALITY_DIR" stubs
echo "Output directories created: $CODE_QUALITY_DIR, stubs"
run_step "uv format --check" uv format --check --diff > "$CODE_QUALITY_DIR/uv_format_report.txt" || true
run_step "ruff format" uv run ruff format --check --diff > "$CODE_QUALITY_DIR/ruff_format_report.txt" || true
run_step "ruff check" uv run ruff check berg_agents --extend-ignore E501 --output-file "$CODE_QUALITY_DIR"/ruff_report.txt || true
# run_step "pyrefly check" uv run pyrefly check --remove-unused-ignores --check-unannotated-defs=true --infer-return-types=checked --use-ignore-files=true --summary=full --dependency-graph="$CODE_QUALITY_DIR/pyrefly_deps_graph.json" --color=always --python-interpreter-path .venv/bin/python3 --output="$CODE_QUALITY_DIR/pyrefly_report.txt"
run_step "ty check" uv run ty check > "$CODE_QUALITY_DIR/ty_report.txt" || true
run_step "pyrefly stubgen" uv run pyrefly stubgen --output-dir ./stubs --include-docstrings --include-private --check-unannotated-defs=true --infer-return-types=checked --use-ignore-files=true --color=always --config pyproject.toml --permissive-ignores=true
#run_step "pytype" uv run pytype berg_agents --config pyproject.toml --use-fiddle-overlay --precise-return --protocols --overriding-renamed-parameter-count-checks --unresolved
#run_step "flake8" uv run flake8 berg_agents --show-source --extend-exclude "_build,.venv,*cache*,_extensions,.*/,node_modules,dist,build,.ipynb_checkpoints,*support-libs" --enable-extensions pycodestyle --format=pylint --max-line-length 100 --extend-ignore=E501,W505 --output-file "$CODE_QUALITY_DIR/flake_report.txt" --max-doc-length 100 --statistics --tee --color always --count --doctests
echo ""
run_step "pip install -e ." uv pip install -e .
run_step "uv build" uv build
echo ""
echo "============================================"
if [ ${#FAILURES[@]} -eq 0 ]; then
  echo "All tasks completed successfully!"
  exit 0
else
  echo "⚠ Completed with ${#FAILURES[@]} failure(s):"
  for f in "${FAILURES[@]}"; do
    echo "   ✗ $f"
  done
  echo ""
  echo "You can review errors above and decide which to fix, saved to: $CODE_QUALITY_DIR/ruff_report.txt, $CODE_QUALITY_DIR/uv_format_report.txt, $CODE_QUALITY_DIR/ty_report.txt"
  echo "============================================"
  exit 0
fi
