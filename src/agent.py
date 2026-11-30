"""Coordinate planning, recommendation, evaluation and refinement."""

import logging

from .interpreter import interpret_request, validate_plan
from .recommender import recommend_songs
from .evaluator import evaluate_recommendations
from .scoring_modes import SCORING_MODES


logger = logging.getLogger(__name__)


def run_agent(request, songs, k=5, interpreter=None):
    """Execute a bounded recommendation and refinement workflow."""

    if type(k) is not int or not 1 <= k <= 20:
        raise ValueError("Recommendation count must be between 1 and 20.")

    if not isinstance(request, str) or not request.strip():
        raise ValueError("Listening request cannot be empty.")

    if len(request) > 500:
        raise ValueError("Listening request exceeds 500 characters.")

    if not songs:
        raise ValueError("The song catalog is empty.")

    if interpreter is None:
        interpreter = interpret_request

    traces = []

    def record(stage, message):
        """Record an observable decision or action."""
        traces.append({
            "stage": stage,
            "message": message
        })
        logger.info("%s: %s", stage, message)

    # Step 1: Interpret the request and generate a plan.
    record("PLAN", "Interpreting the listening request.")

    plan = validate_plan(interpreter(request, songs))

    initial_mode = plan["mode"]

    record("PLAN", f"Selected strategy: {initial_mode}")
    record("PLAN", plan["reason"])

    # Try Gemini's selected strategy first.
    modes = [initial_mode] + [
        mode for mode in SCORING_MODES
        if mode != initial_mode
    ]

    best_result = None
    attempts = 0

    # Step 2: Execute and evaluate the recommendation plan.
    for mode in modes:
        attempts += 1

        record("ACT", f"Generating recommendations using {mode}.")

        recommendations = recommend_songs(
            plan, songs, k=k, mode=mode
        )

        evaluation = evaluate_recommendations(
            plan, recommendations, songs
        )

        record(
            "CHECK",
            f"Quality score: {evaluation['quality']:.4f}"
        )

        for warning in evaluation["warnings"]:
            record("CHECK", warning)

        candidate = {
            "mode": mode,
            "recommendations": recommendations,
            "evaluation": evaluation
        }

        # Prefer passing results, followed by higher quality.
        if best_result is None or (
            evaluation["passed"],
            evaluation["quality"]
        ) > (
            best_result["evaluation"]["passed"],
            best_result["evaluation"]["quality"]
        ):
            best_result = candidate

        # Stop once a satisfactory result is found.
        if evaluation["passed"]:
            record("CHECK", "Recommendation quality checks passed.")
            break

        # Step 3: Refine by trying another scoring strategy.
        if attempts < len(modes):
            record(
                "REFINE",
                "Quality checks failed. Trying an alternative strategy."
            )

    # Step 4: Return the best available result.
    record(
        "FINAL",
        f"Final strategy: {best_result['mode']}"
    )

    if not best_result["evaluation"]["passed"]:
        record(
            "FINAL",
            "Returning best available recommendations with warnings."
        )

    return {
        "request": request,
        "plan": plan,
        "initial_mode": initial_mode,
        "final_mode": best_result["mode"],
        "attempts": attempts,
        "recommendations": best_result["recommendations"],
        "evaluation": best_result["evaluation"],
        "traces": traces
    }