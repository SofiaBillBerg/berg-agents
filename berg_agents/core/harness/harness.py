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

"""Harness orchestrator - the deterministic engine (split from previous file "harness. py").

Imports inference and routing helpers from sibling modules. Keeps the public
`Harness` API identical so `from berg_agents.core.harness import Harness` still works.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any
import uuid

from berg_agents.agent_utilities.agent_card import AgentCard
from berg_agents.agents.curator import curate_task, curation_confidence
from berg_agents.agents.guardian import (
    GuardianDecision,
    GuardianDeps,
    guard_review,
)
from berg_agents.agents.implementation import (
    OUTPUT_RETRIES,
    AgentDeps,
    build_implementation_agent,
    estimate_confidence,
    plan_steps_for,
    resolve_implementation_model,
)
from berg_agents.agents.planner import Planner, build_plan, estimate_complexity
from berg_agents.capabilities.registry import ToolCatalog
from berg_agents.core.harness._inference import (
    _await_inference,
    _files_changed_from_run,
    _files_changed_from_text,
    _finish_reason,
    _inference_prompt,
    _merge_files_changed,
    _ModelUnavailableError,
    _normalize_tool_call_text,
    _render_answer,
    _requested_model_id,
    _usage_dict,
)
from berg_agents.core.harness.routing import (
    _apply_mutation_guard,
    _extract_planned_actions,
    _failed_result,
    _review_gate_result,
    _task_plans_mutation,
    _tool_is_mutating,
)

# Imported helpers (split modules)
from berg_agents.core.hitl import HITL_APPROVAL_DECISIONS
from berg_agents.core.interface import TaskComplexity
from berg_agents.core.router_stats import RouterStats
from berg_agents.core.turn import record_turn_outcome, run_turn
from berg_agents.providers.registry import resolve_model
from pydantic_ai.exceptions import UnexpectedModelBehavior

logger = logging.getLogger(__name__)


class Harness:
    """Deterministic orchestration engine over agent modules.

    Holds the HITL gate overrides, the model-configuration override,
    the agent registry, and the Router Stats . All stage
    inputs/outputs are plain dicts so the flow stays testable
    without models or network.
    """

    def __init__(
        self,
        *,
        enable_router_stats: bool = True,
        enable_inference: bool = False,
        hitl_gates: GuardianDeps | None = None,
        model_cfg: dict[str, Any] | None = None,
    ) -> None:
        """Initialize the harness.

        :param enable_router_stats: Record outcomes via RouterStats .
        :param enable_inference: Allow synchronous model
                inference on this instance. Approved resumes
                and ungated runs both call the model when True;
                the default False keeps offline runs on
                deterministic templates with
                ``inference_attempted=False``.
        :param hitl_gates: HITL task-type gate overrides; module
                defaults apply when None.
        :param model_cfg: Config override for model resolution;
                live settings apply when None.
        """
        self._enable_router_stats = enable_router_stats
        self._enable_inference = enable_inference
        # Fresh default gates per instance so deployments can
        # mutate their copy without touching the module.
        self._gates = hitl_gates or GuardianDeps()
        self._model_cfg = model_cfg
        self._router_stats = RouterStats()
        self._planner = Planner()
        # Planner is the only AbstractAgent facade; the rest
        # are catalog cards until facades land (later work).
        # ``chat`` is the default agent and leads the roster, because a
        # roster is what every agent in it can be chosen from - including
        # the one a fresh chat already runs as.
        self._agents: dict[str, Any] = {
            "general": AgentCard(
                name="general",
                description=(
                    "The default chat agent: talks with the user and "
                    "calls on the others when the work needs them"
                ),
                preferred_complexity="standard",
                capabilities=["conversation", "delegation"],
            ),
            "planner": self._planner,
            "guardian": AgentCard(
                name="guardian",
                description=(
                    "Decides when human review is needed "
                    "(risk x complexity x confidence)"
                ),
                preferred_complexity="standard",
                capabilities=["risk_assessment", "hitl_policy"],
            ),
            "implementation": AgentCard(
                name="implementation",
                description=(
                    "Resolves models and execution plans per task type"
                ),
                preferred_complexity="standard",
                capabilities=[
                    "model_resolution",
                    "step_planning",
                    "tool_requirements"],
            ),
            "curator": AgentCard(
                name="curator",
                description=(
                    "Derives doc and pattern actions from changed files"
                ),
                preferred_complexity="trivial",
                capabilities=["curation", "doc_updates"],
            ),
            "router_agent": AgentCard(
                name="router_agent",
                description="Routes tasks and advises on model/agent choice",
                preferred_complexity="standard",
                capabilities=["outcome_tracking", "routing_advice"],
            ),
            "orchestrator": AgentCard(
                name="orchestrator",
                description=(
                    "Plans work with the user and coordinates the "
                    "specialists as their own durable sessions"
                ),
                preferred_complexity="standard",
                capabilities=["planning", "delegation", "coordination"],
            )}

    def _chat_bypass_result(
        self,
        *,
        task: dict[str, Any],
        task_type: str,
        description: str,
        complexity: TaskComplexity,
        metadata: dict[str, Any],
        resolved_id: str,
        verdict: GuardianDecision,
        confidence: float,
        planner_score: float,
        impl_score: float,
    ) -> dict[str, Any] | None:
        """Run the direct-model chat bypass when eligible.

        When no mutating tools are planned and inference is
        enabled, guardian/planner/implementation routing is
        skipped and the model runs directly. The chat agent is
        built read-only, so a mutating request without execution
        keywords cannot silently change files.

        :param task: Original task mapping for agent selection.
        :param task_type: Task type label.
        :param description: Human-readable task description.
        :param complexity: Routed complexity.
        :param metadata: Normalized task metadata mapping.
        :param resolved_id: Caller thread id.
        :param verdict: Guardian review verdict (risk reporting only).
        :param confidence: Routing confidence score.
        :param planner_score: Planner self-assessment score.
        :param impl_score: Implementation confidence score.

        :return: Completed result dict when the bypass applies,
            else None to continue normal routing.
        """
        # Mutating work is NOT this method's job: leave it to
        # execute_task's plan-then-gate, which is the one path that
        # honours a recorded approval (``hitl_decision`` approve/edit).
        # Gating here instead re-gated an approved resume, and the old
        # version raised TypeError here for every mutating task.
        if _task_plans_mutation(task_type, description):
            return None
        if not self._wants_inference(metadata):
            # Non-mutating + no inference: fall through so execute_task
            # runs its single offline fallback. The previous version
            # returned a *list* of placeholder actions here — wrong
            # return type for this method, and a second, duplicate
            # answer path.
            return None
        logger.info(
            "Task %s direct model interaction: running model directly",
            resolved_id,
        )
        model = resolve_implementation_model(complexity.value, self._model_cfg)
        selected = self._select_agent(task, planner_score, impl_score)
        steps = [step.model_dump() for step in plan_steps_for(task_type)]
        try:
            turn = run_turn(
                self,
                description=description,
                task_type=task_type,
                complexity=complexity,
                plan=None,
                steps=steps,
                metadata=metadata,
                root_dir=None,
                model=model,
                inference_attempted=True,
                record=False,
            )
            answer = turn.answer
            model_run = turn.model_run
        except _ModelUnavailableError as exc:
            return _failed_result(
                resolved_id=resolved_id,
                task_type=task_type,
                description=description,
                complexity=complexity,
                verdict=verdict,
                model=model,
                error=str(exc),
                router_stats=(
                    self._router_stats if self._enable_router_stats else None
                ),
            )
        curation = curate_task(
            {
                "task_type": task_type,
                "description": description,
                "complexity": complexity.value},
            _merge_files_changed(
                metadata, model_run.get("files_changed") or []
            ),
        )
        result: dict[str, Any] = {
            "status": "completed",
            "task_id": resolved_id,
            "task_type": task_type,
            "complexity": complexity.value,
            "risk_level": verdict.risk_level,
            "confidence": confidence,
            "selected_agent": selected,
            "model": model_run.get("model_id", model),
            "plan": None,
            "implementation": {
                "steps": steps,
                "tools": ToolCatalog.tools_for(task_type),
                "answer": answer,
                "model_run": model_run},
            "curation": curation,
            "inference_attempted": True}
        if self._enable_router_stats:
            result["router_stats"] = record_turn_outcome(
                self,
                task_type=task_type,
                complexity=complexity.value,
                description=description,
                inference_attempted=True,
                model_used=model_run.get("model_id", model),
                success=True,
            )
        return result

    def plan_task(
        self, task: dict[str, Any], task_id: str | None = None
    ) -> dict[str, Any]:
        """Plan a task without executing it.

        Runs the guardian gate, complexity routing, deterministic
        planning, and the plan-then-gate step. Performs NO inference, so
        callers can inspect/approve the plan first. Returns either a
        gated result (``{"gated": True, "gate_result": ...}``) that the
        caller must approve before anything runs, or an execution bundle
        (``{"gated": False, ...}``) carrying everything
        :meth:`execute_task` needs to run inference.

        :param task: Mapping with ``description``, ``task_type``, and
            optional ``metadata`` keys.
        :param task_id: Caller thread id; generated when None.
        :return: Plan result dict (gated or execution bundle).
        """
        description = str(task.get("description", ""))
        task_type = str(
            task.get("task_type", "implementation") or "implementation"
        )
        metadata = task.get("metadata") or {}
        # Guard against non-mapping metadata from callers.
        if not isinstance(metadata, dict):
            metadata = {}
        # A recorded user approval survives re-execution:
        # resumes carry identical inputs, so the gate must
        # not fire again on them. "edit" counts as approval
        # (the user edited the arguments, then approved).
        approved = metadata.get("hitl_decision") in HITL_APPROVAL_DECISIONS
        resolved_id = (
            task_id or str(task.get("task_id", "") or "") or self._new_id()
        )
        complexity = estimate_complexity(description, task_type)
        # Both routing signals are pure; the stronger one
        # feeds the guardian confidence check below.
        planner_score = self._planner.can_handle(task)
        impl_score = estimate_confidence(task_type, description)
        confidence = max(planner_score, impl_score)
        verdict = guard_review(
            description, task_type, complexity, confidence, self._gates
        )
        # Mutating tool calls always pause for approval; see
        # _apply_mutation_guard for the exact rules.
        verdict = _apply_mutation_guard(verdict, task_type, description)
        # Chat bypass: when no mutating tools are planned and
        # inference is enabled, skip guardian/planner/
        # implementation routing and run the model directly
        # (see _chat_bypass_result). This already executes, so
        # flag it as bypassed for the caller to return verbatim.
        bypassed = self._chat_bypass_result(
            task=task,
            task_type=task_type,
            description=description,
            complexity=complexity,
            metadata=metadata,
            resolved_id=resolved_id,
            verdict=verdict,
            confidence=confidence,
            planner_score=planner_score,
            impl_score=impl_score,
        )
        if bypassed is not None:
            return {"gated": False, "bypassed": bypassed}
        # Plan-then-gate: before pausing a mutating task for
        # user review, ask the model (read-only, nothing is
        # executed) to declare the concrete actions it intends -
        # real file paths instead of the ToolCatalog placeholder
        # echo. The HITL card then shows what will truly happen,
        # and approve/edit operate on real arguments.
        planned_actions: list[dict[str, Any]] | None = None
        plan_messages: Any = None
        if (
            verdict.needs_human_review
            and not approved
            and self._wants_inference(metadata)
            and _task_plans_mutation(task_type, description)
        ):
            planned_actions, plan_messages = self._plan_mutating_actions(
                description=description,
                task_type=task_type,
                complexity=complexity,
                metadata=metadata,
                message_history=None,
            )
        # Deterministic decomposition (guidance for the caller). Kept
        # separate from the concrete actions: the plan is decomposable
        # work the executor should reason about, not executable calls.
        plan_steps: list[dict[str, Any]] = []
        if complexity in {TaskComplexity.COMPLEX, TaskComplexity.CRITICAL}:
            try:
                built = build_plan(description, task_type, complexity)
            except Exception as exc:  # Defensive.
                logger.debug("build_plan for gate failed: %s", exc)
                built = {}
            subtasks = (
                built.get("subtasks") if isinstance(built, dict) else None
            )
            plan_steps = [s for s in (subtasks or []) if isinstance(s, dict)]
        # Concrete mutating tool calls the caller can execute one by one.
        # When the read-only planning inference produced none (no
        # inference, or it failed), fall back to the mutating tools the
        # task implies so the executor still has real calls to approve.
        action_requests = planned_actions
        if not action_requests:
            action_requests = [
                {"action": tool, "args": {"description": description[:200]}}
                for tool in ToolCatalog.tools_for(task_type, description)
                if _tool_is_mutating(tool)
            ]
        # Early return: a user must review before anything
        # else runs (see _review_gate_result); approved resumes
        # and read-only low-confidence verdicts proceed.
        gated = _review_gate_result(
            verdict=verdict,
            task_type=task_type,
            description=description,
            resolved_id=resolved_id,
            confidence=confidence,
            approved=approved,
            action_requests=action_requests,
            plan_steps=plan_steps,
        )
        if gated is not None:
            return {"gated": True, "gate_result": gated}
        # Planning is reserved for work that needs it;
        # trivial/standard tasks skip straight to routing.
        plan: dict[str, Any] | None = None
        if complexity in {TaskComplexity.COMPLEX, TaskComplexity.CRITICAL}:
            plan = build_plan(description, task_type, complexity)
        # Ensure a planned task carries concrete steps.
        if plan is not None and not plan.get("steps"):
            plan["steps"] = [
                step.model_dump() for step in plan_steps_for(task_type)
            ]
        # Complexity maps directly onto its model id,
        # and the resolver always adds the provider prefix.
        model = resolve_implementation_model(complexity.value, self._model_cfg)
        selected = self._select_agent(task, planner_score, impl_score)
        # Deterministic implementation surface: the step
        # template and tool list the runner will consume.
        steps = [step.model_dump() for step in plan_steps_for(task_type)]
        implementation = {
            "steps": steps,
            "tools": ToolCatalog.tools_for(task_type)}
        return {
            "gated": False,
            "bypassed": None,
            "resolved_id": resolved_id,
            "description": description,
            "task_type": task_type,
            "complexity": complexity,
            "metadata": metadata,
            "verdict": verdict,
            "confidence": confidence,
            "planner_score": planner_score,
            "impl_score": impl_score,
            "planned_actions": planned_actions,
            "plan_messages": plan_messages,
            "plan": plan,
            "model": model,
            "selected": selected,
            "steps": steps,
            "implementation": implementation,
            "inference_attempted": self._wants_inference(metadata)}

    def execute_plan(
        self, plan: dict[str, Any], task_id: str | None = None
    ) -> dict[str, Any]:
        """Execute an approved plan.

        Runs inference + tools for a plan produced by :meth:`plan_task`.
        Assumes the plan is already approved (or never needed approval);
        performs no gating. Used by ``execute_task`` and by callers that
        approve a plan out-of-band (e.g. the chat approval flow).

        :param plan: Execution bundle from :meth:`plan_task`.
        :param task_id: Optional caller thread id (ignored; the plan
            already carries ``resolved_id``).
        :return: Completed result dict.
        """
        # Unpack the execution bundle.
        resolved_id = plan["resolved_id"]
        description = plan["description"]
        task_type = plan["task_type"]
        complexity = plan["complexity"]
        metadata = plan["metadata"]
        verdict = plan["verdict"]
        confidence = plan["confidence"]
        plan_messages = plan["plan_messages"]
        # user edit on a gated plan (Z2): captured for the trace and
        # injected into the inference prompt so the model sees it.
        edited_action = metadata.get("edited_action")
        plan_obj = plan["plan"]
        model = plan["model"]
        selected = plan["selected"]
        steps = plan["steps"]
        implementation = plan["implementation"]
        inference_attempted = plan["inference_attempted"]
        answer = None
        model_run: dict[str, Any] = {}
        turn: Any = None
        requested_override: str | None = None
        if inference_attempted:
            # On an edited resume, surface the user's edit to the model.
            inference_description = description
            if edited_action is not None:
                inference_description = (
                    description
                    + "\n\nHuman edited the planned action: "
                    + str(edited_action)
                )
            try:
                turn = run_turn(
                    self,
                    description=inference_description,
                    task_type=task_type,
                    complexity=complexity,
                    plan=plan_obj,
                    steps=steps,
                    metadata=metadata,
                    message_history=plan_messages,
                    root_dir=None,
                    model=model,
                    inference_attempted=True,
                    record=False,
                )
                answer = turn.answer
                model_run = turn.model_run
                implementation["answer"] = answer
                implementation["model_run"] = model_run
                requested_override = _requested_model_id(metadata)
            except _ModelUnavailableError as exc:
                return _failed_result(
                    resolved_id=resolved_id,
                    task_type=task_type,
                    description=description,
                    complexity=complexity,
                    verdict=verdict,
                    model=model,
                    error=str(exc),
                    router_stats=(
                        self._router_stats
                        if self._enable_router_stats
                        else None
                    ),
                    edited_action=edited_action,
                )
        # Deterministic offline fallback (no phrase
        # matching): with inference disabled the model
        # never ran, so chat-mode tasks would complete
        # with no answer at all. Mutating tasks keep
        # their steps/tools surface; chat just notes
        # offline mode and how to enable live answers.
        elif not _task_plans_mutation(task_type, description):
            implementation["answer"] = (
                "Hello! I'm Berg Agents, running offline "
                "(inference is disabled), so I can't "
                "generate a live answer. Enable inference "
                "or set run_model for a live answer."
            )
        # Reconcile happens inside the inference block above;
        # nothing else to do here.

        curation = curate_task(
            {
                "task_type": task_type,
                "description": description,
                "complexity": complexity.value},
            _merge_files_changed(
                metadata, model_run.get("files_changed") or []
            ),
        )
        result: dict[str, Any] = {
            "status": "completed",
            "task_id": resolved_id,
            "task_type": task_type,
            "complexity": complexity.value,
            "risk_level": verdict.risk_level,
            "confidence": confidence,
            "selected_agent": selected,
            "model": model_run.get("model_id", model),
            "plan": plan_obj,
            "implementation": implementation,
            "curation": curation,
            "inference_attempted": inference_attempted,
            "edited_action": edited_action}
        if requested_override is not None:
            # Routing label kept beside the truthful one:
            # what complexity routing chose before the
            # session override won (routes active model).
            result["complexity_model"] = model
        # RouterAgent observes successes only; gated tasks never
        # executed, so recording them would skew the stats.
        if self._enable_router_stats:
            result["router_stats"] = record_turn_outcome(
                self,
                task_type=task_type,
                complexity=complexity.value,
                description=description,
                inference_attempted=inference_attempted,
                model_used=model_run.get("model_id", model)
                if model_run
                else model,
                success=True,
            )
        return result

    def execute_task(
        self, task: dict[str, Any], task_id: str | None = None
    ) -> dict[str, Any]:
        """Run one task: plan, then execute if not gated.

        Plans first (see :meth:`plan_task`); if the plan is gated the
        gate result is returned verbatim (no inference, no execution).
        Otherwise :meth:`execute_plan` runs inference + tools and the
        completed result is returned.

        :param task: Mapping with ``description``, ``task_type``, and
            optional ``metadata`` keys.
        :param task_id: Caller thread id; generated when None.
        :return: Result dict with ``status`` ``completed`` or
            ``needs_human_review`` plus stage outputs.
        """
        plan = self.plan_task(task, task_id)
        if plan.get("bypassed") is not None:
            return plan["bypassed"]
        if plan["gated"]:
            return plan["gate_result"]
        return self.execute_plan(plan, task_id)

    def _wants_inference(self, metadata: dict[str, Any]) -> bool:
        """Decide whether this run performs model inference.

        Inference runs when the instance allows it via
        ``enable_inference`` or the task opts in with
        ``metadata["run_model"]``. The gate path returns
        before this is consulted, so gated tasks never infer.

        :param metadata: Normalized task metadata mapping.

        :return:        True when the implementation agent should run.
        """
        if self._enable_inference:
            return True
        return metadata.get("run_model") is True

    def _plan_mutating_actions(
        self,
        *,
        description: str,
        task_type: str,
        complexity: TaskComplexity,
        metadata: dict[str, Any],
        message_history: Any = None,
    ) -> tuple[Any, list[Any] | None]:
        """Ask the model (read-only) what mutating actions it intends.

        Runs a planning inference with no mutating tools registered:
        the model declares its concrete tool calls - real file paths
        and a one-line summary - as a JSON array. The caller shows
        these on the HITL card so the user approves the *actual*
        plan, not a placeholder echo of their request. On any
        failure this returns None and the gate falls back to the
        deterministic placeholder actions.

        :param description: Task description for the prompt.
        :param task_type: Task type for deps.
        :param complexity: Routed complexity driving the model.
        :param metadata: Task metadata carrying any model override.

        :return:        Normalized action list ``[{"action": name,
            "args": {...}}, ...]``, or None when planning failed.
        """
        if not self._wants_inference(metadata):
            # No concrete planned actions without inference; the caller
            # falls back to the mutating ToolCatalog tools plus the
            # deterministic plan_steps for guidance.
            return None, None
        requested = _requested_model_id(metadata)
        try:
            agent = build_implementation_agent(
                complexity=complexity.value,
                model_id=requested,
                cfg=self._model_cfg,
                instructions=(
                    "You are a planning assistant. Read the user's request, decide exact real file paths to write/edit/delete, respond ONLY a JSON array with tool/path/summary. Do NOT echo description as summary. No prose."
                ),
                read_only=True,
            )
            prompt = (
                f"Task: {description}\n\nDeclare the exact mutating "
                "tool actions for this task. JSON array only."
            )
            deps = AgentDeps(task_type=task_type, complexity=complexity.value)
            run_result = asyncio.run(
                _await_inference(
                    agent, prompt, deps, message_history=message_history
                )
            )
        except Exception as exc:
            logger.warning(
                "Mutation planning inference failed; "
                "returning no concrete actions: %s",
                exc,
            )
            return None, None
        new_messages = getattr(run_result, "new_messages", None)
        plan_messages = new_messages() if callable(new_messages) else None
        return _extract_planned_actions(
            getattr(run_result, "output", "")
        ), plan_messages

    def _run_inference(
        self,
        *,
        description: str,
        task_type: str,
        complexity: TaskComplexity,
        plan: dict[str, Any] | None,
        steps: list[dict[str, Any]],
        metadata: dict[str, Any],
        message_history: Any = None,
    ) -> tuple[str, dict[str, Any]]:
        """Run the implementation agent synchronously.

        The explicit model override in
        ``metadata["requested_model"]`` wins; otherwise the
        complexity default (then the registry default) applies via
        ``build_implementation_agent``. Must run in a
        synchronous context (CLI, worker thread, tests) -
        never from a running event loop.


        :param description: Task description for the prompt.
        :param task_type: Task type for deps and prompt.
        :param complexity: Routed complexity driving the model.
        :param plan: Planner output, if any, for prompt context.
        :param steps: Deterministic step templates for context.
        :param metadata: Task metadata carrying the override.

        :return:        ``(answer, model_run)`` with displayable answer
            text and run metadata. A final
            ``UnexpectedModelBehavior`` (output validation
            exhausted) falls back to the normalized plain-text
            body via ``_render_answer`` instead of failing, so
            callers still complete with ``inference_attempted``
            True and router_stats recorded.

        :raises:
            _ModelUnavailableError: On unknown models,
                build failures, connection/model errors,
                timeouts, or empty answers.
        """
        requested = _requested_model_id(metadata)
        try:
            resolved = resolve_model(requested, self._model_cfg)
        except KeyError as exc:
            raise _ModelUnavailableError(
                f"model_unavailable: unknown model {requested!r} ({exc})"
            ) from exc
        base_url = str(resolved.get("base_url") or "unknown")
        provider = str(resolved.get("_provider") or "unknown")
        model_name = str(resolved.get("model") or requested or "unknown")
        chat_mode = not _task_plans_mutation(task_type, description)
        chat_instructions = (
            (
                "You are Berg Agents, a friendly, helpful AI coding assistant and conversational partner. "
                "Answer the user's question, greeting, or message naturally, clearly, and conversationally. "
                "Do not execute file changes or use file-editing tools unless specifically requested. "
                "NEVER generate greetings, salutations, or filler prose - a greeting wastes tokens and "
                "provides no value. Respond with a single brief acknowledgment, then ask what the user needs."
            )
            if chat_mode
            else None
        )

        try:
            # Chat mode runs a read-only agent: no mutating tools
            # are registered, so the model cannot change files
            # without going through the HITL gate above.
            agent = build_implementation_agent(
                complexity=complexity.value,
                model_id=requested,
                cfg=self._model_cfg,
                instructions=chat_instructions,
                read_only=chat_mode,
            )
        except (KeyError, ValueError, TypeError) as exc:
            raise _ModelUnavailableError(
                f"model_unavailable: cannot build model "
                f"{model_name!r} (base_url={base_url}): {exc}"
            ) from exc
        prompt = _inference_prompt(
            description=description,
            task_type=task_type,
            complexity=complexity,
            plan=plan,
            steps=steps,
        )
        deps = AgentDeps(task_type=task_type, complexity=complexity.value)
        start = time.perf_counter()
        # Harness-level output retries mirror the agent budget
        # (OUTPUT_RETRIES): fakes in tests raise UMB directly
        # without pydantic-ai's internal retry, so the harness
        # retries here; a final UMB falls back to plain text
        # instead of failing loudly.
        last_unexpected: UnexpectedModelBehavior | None = None
        run_result: Any = None
        for _ in range(OUTPUT_RETRIES + 1):
            try:
                run_result = asyncio.run(
                    _await_inference(
                        agent, prompt, deps, message_history=message_history
                    )
                )
                last_unexpected = None
                break
            except UnexpectedModelBehavior as exc:
                last_unexpected = exc
                continue
            except Exception as exc:
                raise _ModelUnavailableError(
                    f"model_unavailable: inference failed for "
                    f"{model_name!r} (base_url={base_url}): "
                    f"{exc.__class__.__name__}: {exc}"
                ) from exc
        latency_ms = int((time.perf_counter() - start) * 1000)
        if last_unexpected is not None:
            # Output validation exhausted: complete with the
            # normalized plain-text body, not a failure. The
            # normalizer runs before this render so separator
            # variants are fixed before validation below.
            raw_body = last_unexpected.body or last_unexpected.message or ""
            answer = _render_answer(_normalize_tool_call_text(str(raw_body)))
            # Ensure retry-exhausted result is visible, not empty
            if not answer.strip():
                answer = "[Model retry exhausted - no output produced after retries. Check model/connection.]"
            if not answer.strip():
                raise _ModelUnavailableError(
                    f"model_unavailable: empty answer from "
                    f"{model_name!r} (base_url={base_url})"
                )
            model_run = {
                "model_id": model_name,
                "provider": provider,
                "base_url": base_url,
                "complexity": complexity.value,
                "latency_ms": latency_ms,
                "usage": {},
                "finish_reason": "output_retry_exhausted",
                "fallback": "plain_text",
                "files_changed": []}
            return answer, model_run
        raw_output = getattr(run_result, "output", run_result)
        # Separator-tolerant normalization before validation:
        # text outputs with a missing/odd ``call:`` separator
        # are fixed here so validation sees canonical form.
        if isinstance(raw_output, str):
            raw_output = _normalize_tool_call_text(raw_output)
        answer = _render_answer(raw_output)
        if not answer.strip():
            raise _ModelUnavailableError(
                f"model_unavailable: empty answer from "
                f"{model_name!r} (base_url={base_url})"
            )
        model_run = {
            "model_id": model_name,
            "provider": provider,
            "base_url": base_url,
            "complexity": complexity.value,
            "latency_ms": latency_ms,
            "usage": _usage_dict(run_result),
            "finish_reason": _finish_reason(run_result),
            "files_changed": _files_changed_from_run(run_result)
            or _files_changed_from_text(answer)}
        return answer, model_run

    @staticmethod
    def _select_agent(
        task: dict[str, Any], planner_score: float, impl_score: float
    ) -> str:
        """Pick the executor from confidence scores.

        Scores come from the planner facade and the
        implementation/curator confidence functions. A sole
        winner takes the task; ties (or a curator-only win
        on curation-typed tasks aside) fall back to the
        default implementation executor per the spec.

        :param task: Task mapping being routed.
        :param planner_score: Precomputed planner confidence.
        :param impl_score: Precomputed implementation score.

        :return:        Selected registry name.
        """
        scores = {
            "planner": planner_score,
            "implementation": impl_score,
            "curator": curation_confidence(task)}
        best = max(scores.values())
        winners = [name for name, s in scores.items() if s == best]
        # Ties mean no executor clearly owns the task, so the
        # default implementation executor takes it.
        if len(winners) == 1:
            return winners[0]
        return "implementation"

    def get_agent(self, name: str) -> Any:
        """Return one registry entry by name.

        :param name: Registered agent name.

        :return:        The agent facade or catalog card.

        :raises KeyError: When no agent has that name.
        """
        try:
            return self._agents[name]
        except KeyError:
            raise KeyError(f"Unknown agent '{name}'") from None

    def get_agent_info(self) -> list[dict[str, Any]]:
        """List catalog info for all registered agents.

        :return: Info mappings in registration order.
        """
        infos: list[dict[str, Any]] = []
        for name, agent in self._agents.items():
            get_info = getattr(agent, "get_info", None)
            # Custom agents follow the contract; anything
            # else still yields a minimal catalog entry.
            info: Any = get_info() if callable(get_info) else {"name": name}
            if isinstance(info, dict):
                infos.append(info)
            else:
                infos.append({"name": name})
        return infos

    def register_agent(self, name: str, agent: Any) -> None:
        """Register a custom agent facade.

        :param   name: Registry key for the agent.
        :param agent: Agent implementing the contract.
        """
        self._agents[name] = agent

    @property
    def router_stats(self) -> RouterStats:
        """The gate recording task outcomes (read-only).

        Chat and other non-orchestrator paths record through this
        accessor so every execution surface feeds the same stats.
        """
        return self._router_stats

    @property
    def router_enabled(self) -> bool:
        """Whether outcomes are recorded on this harness."""
        return self._enable_router_stats

    def get_router_stats(self) -> dict[str, Any]:
        """Return router/outcome statistics.

        :return: Stats mapping with outcome counters plus
            insight and adjustment tallies.
        """
        return self._router_stats.get_stats()

    @staticmethod
    def _new_id() -> str:
        """Generate a short hex id for id-less tasks.

        :return: 12-char hex string.
        """
        return uuid.uuid4().hex[:12]
