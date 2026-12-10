"""Optional. Step 5, automated: ADK optimize (GEPA) proposes the next reservation instruction.

It only proposes: evaluate its instruction as the next version, like v2.

Run: uv run python optimize.py
"""
import asyncio
import json

from agentplatform import types
from google.adk.optimization.data_types import UnstructuredSamplingResult
from google.adk.optimization.gepa_root_agent_prompt_optimizer import (
    GEPARootAgentPromptOptimizer,
    GEPARootAgentPromptOptimizerConfig,
)
from google.adk.optimization.sampler import Sampler

from evaluation.config import MODEL_NAME, OPTIMIZER_MAX_METRIC_CALLS, client
from evaluation.metrics import booking_confirmation_metric, efficiency_metric, safe_switch_metric
from evaluation.reports import drop_empty_events, load_eval_dataset
from restaurant_agent.agent import build_restaurant_agent, today


class ReservationSpecialistSampler(Sampler[UnstructuredSamplingResult]):
    """Scores candidate reservation_specialist instructions for the ADK optimizer.

    ADK's optimizers only rewrite the instruction of the agent they are given. The optimizer
    gets the reservation_specialist, and this sampler puts each candidate instruction back into
    the full restaurant agent, runs the frozen scenarios with the user simulator, and scores
    the conversations with the metrics.
    """

    def __init__(self, scenarios_df, metrics, train_fraction=0.6):
        self._scenarios_df = scenarios_df.reset_index(drop=True)
        self._metrics = metrics
        ids = [str(i) for i in range(len(self._scenarios_df))]
        split = max(1, int(len(ids) * train_fraction))
        self._train_ids, self._validation_ids = ids[:split], ids[split:]

    def get_train_example_ids(self):
        return self._train_ids

    def get_validation_example_ids(self):
        return self._validation_ids

    async def sample_and_score(self, candidate, example_set="validation", batch=None, capture_full_eval_data=False):
        batch = batch or (self._train_ids if example_set == "train" else self._validation_ids)
        # The SDK calls are synchronous, so run them outside the event loop the optimizer uses
        return await asyncio.to_thread(self._score, candidate.instruction, batch, capture_full_eval_data)

    def _score(self, instruction, batch, capture_full_eval_data):
        agent = build_restaurant_agent(reservation_instruction=instruction)
        scenarios = self._scenarios_df.iloc[[int(uid) for uid in batch]].reset_index(drop=True)
        traces = client.evals.run_inference(
            agent=agent,
            src=types.EvaluationDataset(eval_dataset_df=scenarios),
            config={"user_simulator_config": {"model_name": MODEL_NAME, "max_turn": 6}},
        )
        traces.eval_dataset_df["agent_data"] = traces.eval_dataset_df["agent_data"].apply(drop_empty_events)
        result = client.evals.evaluate(dataset=traces, metrics=self._metrics, config={"evaluation_service_qps": 5.0})

        scores, data = {}, {}
        for case in result.eval_case_results:
            uid = batch[case.eval_case_index]
            metric_results = case.response_candidate_results[0].metric_results
            valid = [m.score for m in metric_results.values() if m.score is not None]
            scores[uid] = sum(valid) / len(valid) if valid else 0.0
            if capture_full_eval_data:
                # The judges' feedback tells the optimizer what to change in the instruction
                feedback = {}
                for name, m in metric_results.items():
                    failed_checks = [
                        v.evaluated_rubric.content.property.description
                        for v in (m.rubric_verdicts or [])
                        if not v.verdict and v.evaluated_rubric and v.evaluated_rubric.content and v.evaluated_rubric.content.property
                    ]
                    feedback[name] = {"score": m.score, "explanation": m.explanation, "failed_checks": failed_checks}
                data[uid] = json.loads(json.dumps({
                    "scenario": scenarios.iloc[case.eval_case_index]["starting_prompt"],
                    "conversation": traces.eval_dataset_df.iloc[case.eval_case_index]["agent_data"],
                    "feedback": feedback,
                }, default=str))
        return UnstructuredSamplingResult(scores=scores, data=data or None)


sampler = ReservationSpecialistSampler(
    load_eval_dataset().eval_dataset_df,
    metrics=[
        types.RubricMetric.MULTI_TURN_TASK_SUCCESS,
        types.RubricMetric.MULTI_TURN_TOOL_USE_QUALITY,
        booking_confirmation_metric,
        safe_switch_metric,
        efficiency_metric,
    ],
)
optimizer = GEPARootAgentPromptOptimizer(
    config=GEPARootAgentPromptOptimizerConfig(
        optimizer_model=MODEL_NAME,
        max_metric_calls=OPTIMIZER_MAX_METRIC_CALLS,
        reflection_minibatch_size=min(3, len(sampler.get_train_example_ids())),
    )
)
# Optimize on top of the best version so far: the reservation_specialist of v2
seed_agent = build_restaurant_agent("v2").sub_agents[1]
optimizer_result = asyncio.run(optimizer.optimize(initial_agent=seed_agent, sampler=sampler))

# The results include the current instruction; separate it from the new candidates
seed_instruction = seed_agent.instruction
seed_scores = [a.overall_score for a in optimizer_result.optimized_agents if a.optimized_agent.instruction == seed_instruction]
seed_score = seed_scores[0] if seed_scores else None
candidates = sorted(
    (a for a in optimizer_result.optimized_agents if a.optimized_agent.instruction != seed_instruction),
    key=lambda a: a.overall_score or 0,
    reverse=True,
)
print(f"Current (v2) reservation instruction validation score: {seed_score if seed_score is not None else 'n/a'}")
if not candidates:
    print("The optimizer didn't produce a new instruction. Try a larger OPTIMIZER_MAX_METRIC_CALLS.")
else:
    best = candidates[0]
    proposed_instruction = best.optimized_agent.instruction.replace(today(), "{today}")
    if seed_score is None or (best.overall_score or 0) > seed_score:
        print(f"Proposed reservation instruction (validation score {best.overall_score:.3f}). Review it, then evaluate it as the next version, the same way as v2:\n")
    else:
        print(f"No instruction scored higher than the current one. This alternative scored the same ({best.overall_score:.3f}), so it isn't an improvement on these scenarios:\n")
    print(proposed_instruction)
