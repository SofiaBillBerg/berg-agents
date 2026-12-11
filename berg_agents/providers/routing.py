# Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture. The system follows a harness-based execution model with multiple specialized agents working together.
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

"""Reason-based routing. NOT WIRED — no caller uses this module.

Grades a request to a provider tier and resolves that tier's model. Two
constraints shape the code, both from the library and the tier table
rather than from preference:

* the decision model answers pick-one questions and rejects free text
  (``ModelFeatureUnsupportedError``), so a grade is a ``Literal`` output
  type, never prose to parse;
* ``AgentDeps`` carries no request text — only ``task_type``, which the
  chat path leaves at ``"generic"`` — so ``_grade_prompt`` currently has
  nothing to grade on. That is why nothing calls ``grade``.

What a working router needs beyond this: real request text to grade, and
the §C acceptance loop (a suggestion the user accepts, rejects or
corrects) before a grade may move a model. Until both exist this module
stays un-referenced rather than half-wired.
"""

from __future__ import annotations

import logging
from typing import Any, Literal

logger = logging.getLogger(__name__)

#: The levels a grade may answer with. Taken from the provider tier
#: vocabulary rather than restated, so a routing change cannot invent a
#: level the config has no models for.
_LEVELS = ("trivial", "standard", "complex", "critical")

#: The grading question, as a decision model answers it.
#:
#: A ``Literal`` is a pick-one question, which is the kind of answer a
#: decision model returns: an option and its probability, not prose. A
#: grade that came back as text would have to be parsed, and parsing
#: prose is where a router starts being wrong quietly. Built at import
#: because the type is fixed — the levels are the tier vocabulary, so a
#: runtime-built one would only add a way to get it wrong.
_GRADE_OUTPUT_TYPE: Any = Literal[  # type: ignore[valid-type]
    "trivial", "standard", "complex", "critical"
]

#: What the grader is told about what it is choosing between. The
#: decision model puts each field's description in its own question, so
#: these sentences are the question it answers — not framing it may
#: ignore.
_GRADE_GOAL = """Which capability tier does this request need?

- trivial: a single obvious step, a lookup, a mechanical edit, a
  one-line command
- standard: normal work in one file or a few, clear requirements
- complex: many steps or files, design decisions, or work that has to
  be verified afterwards
- critical: irreversible, wide-reaching, or security-sensitive

Use the project's recorded learnings when they say a kind of request
went better on a particular size of model.
"""


def grade(deps: Any, requested_complexity: str | None = None) -> str | None:
    """Grade this request's complexity, or None when it cannot.

    One small model call, memoised on the deps so a multi-step turn
    grades once rather than per request step — ``SelectModel`` answers
    every step, and a grader behind it that called a model each time
    would spend more on routing than on the work.

    Every failure returns None. A router that can fail a turn is worse
    than no router: the user's message should never be lost to a grade.

    :param deps: This run's ``AgentDeps`` (the memoisation site).
    :param requested_complexity: A tier the caller already knows — an
        agent whose card declares a preferred complexity has already
        said what its work is, and present means no call is made.
    :return: The graded level, or None when unavailable or unparseable.
    """
    if requested_complexity:
        return _normalise(requested_complexity)

    cached = getattr(deps, "graded_complexity", None)
    if isinstance(cached, str) and cached:
        return cached

    model = _decision_model()
    if model is None:
        return None

    try:
        from pydantic import BaseModel
        from pydantic_ai import Agent

        prompt = _grade_prompt(deps)
        if not prompt.strip():
            return None

        class _Grade(BaseModel):
            """The tier this request needs, as one pick-one question."""

            level: _GRADE_OUTPUT_TYPE  # type: ignore[valid-type]

        _Grade.__doc__ = _GRADE_GOAL
        grader = Agent(model, output_type=_Grade)
        result = grader.run_sync(prompt)
        level = _normalise(str(getattr(result.output, "level", "") or ""))
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - routing must not fail a turn
        logger.info("complexity grade unavailable: %s", exc)
        return None

    if level is None:
        return None
    # Memoise: same turn, same answer, no second call.
    deps.graded_complexity = level
    return level


def _grade_prompt(deps: Any) -> str:
    """The request as the grader sees it, with the project's learnings.

    The learnings are here because they are the whole point: a grade that
    ignores them is a router reading only the current message, which is
    the same information a rule would use. What the learnings add is
    which kinds of request went better on which size of model, and why.

    THIS IS THE PART THAT FAILED. `task_type` is the only request signal
    the chat path carries and it is `"generic"`, so the prompt reduced to
    a section placeholder and the grade was a guess. Whatever replaces
    this module must take the actual request, or it must not grade.

    :param deps: This run's ``AgentDeps``.
    :return: The prompt, or empty when there is nothing to grade.
    """
    from berg_agents.core.shared_context import SharedContext

    request = str(getattr(deps, "task_type", "") or "").strip()
    if not request:
        return ""

    blocks: list[str] = [f"Request type: {request}"]
    learnings = ""
    try:
        learnings = SharedContext.resolve(
            getattr(deps, "workspace_root", None)
        ).read("learnings")
    except Exception as exc:  # ruff: ignore[catch-exception-or-base-exception] - context is optional
        logger.debug("learnings unreadable for grading: %s", exc)
    if learnings.strip():
        blocks.append(f"Project learnings:\n{learnings.strip()}")
    return "\n\n".join(blocks)


def _decision_model() -> Any | None:
    """The configured decision model, or None.

    Reuses the compaction judge's builder rather than building a second
    one: one decision model per deployment, already configured through
    ``TYPESAFE_BASE_URL`` / ``TYPESAFE_API_KEY`` / ``TYPESAFE_MODEL``.
    """
    from berg_agents.capabilities.context_capabilities import (
        build_decision_model,
    )

    return build_decision_model()


def _normalise(raw: str) -> str | None:
    """One declared level, or None when the answer is not one.

    A model that answers "this looks complex to me" is a None, not a
    ``complex``: routing on a word that appeared inside prose is how a
    router ends up confidently wrong. Only an exact level counts.
    """
    level = raw.strip().lower()
    for candidate in _LEVELS:
        if level == candidate:
            return candidate
    # A one-word answer wrapped in punctuation or quotes.
    stripped = level.strip(".,;:!?\"'`* \n\t")
    return stripped if stripped in _LEVELS else None
