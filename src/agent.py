"""Coordinate planning, recommendation, evaluation and refinement."""

import logging

from .interpreter import interpret_request, validate_plan
from .recommender import recommend_songs
from .evaluator import evaluate_recommendations
from .scoring_modes import SCORING_MODES


logger = logging.getLogger(__name__)


def run_agent(request, songs, k=5, interpreter=None):
    """Execute an adaptive, bounded recommendation workflow."""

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
        """Record an observable system decision."""
        traces.append({
            "stage": stage,
            "message": message
        })
        logger.info("%s: %s", stage, message)

    # PLAN: Interpret the user's request.
    record("PLAN", "Interpreting the listening request.")

    plan = validate_plan(interpreter(request, songs))

    initial_mode = plan["mode"]

    record("PLAN", f"Selected strategy: {initial_mode}")
    record("PLAN", plan["reason"])

    record(
        "PLAN",
        f"Explicit preferences: {plan['explicit_preferences']}"
    )

    for requirement in plan["unsupported_requirements"]:
        record("PLAN", f"Unsupported requirement: {requirement}")

    modes = [initial_mode] + [
        mode for mode in SCORING_MODES
        if mode != initial_mode
    ]

    best_result = None
    candidates = []
    attempts = 0

    # ACT and CHECK: Generate and evaluate recommendations.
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

        candidates.append(candidate)

        if best_result is None or (
            evaluation["passed"],
            evaluation["quality"]
        ) > (
            best_result["evaluation"]["passed"],
            best_result["evaluation"]["quality"]
        ):
            best_result = candidate

        if evaluation["passed"]:
            record("CHECK", "Recommendation quality checks passed.")
            break

        if attempts < len(modes):
            record(
                "REFINE",
                "Quality checks failed. Trying another strategy."
            )

    # REFINE: Consider shorter lists when full lists fail.
    if (
        not best_result["evaluation"]["passed"]
        and not plan["unsupported_requirements"]
    ):
        record(
            "REFINE",
            "Testing shorter recommendation lists."
        )

        maximum_size = max(
            len(candidate["recommendations"])
            for candidate in candidates
        )

        for size in range(maximum_size - 1, 0, -1):
            passing_candidates = []

            for candidate in candidates:
                shortened = candidate["recommendations"][:size]

                evaluation = evaluate_recommendations(
                    plan, shortened, songs
                )

                if evaluation["passed"]:
                    passing_candidates.append({
                        "mode": candidate["mode"],
                        "recommendations": shortened,
                        "evaluation": evaluation
                    })

            if passing_candidates:
                best_result = max(
                    passing_candidates,
                    key=lambda item: item["evaluation"]["quality"]
                )

                record(
                    "REFINE",
                    f"Found a satisfactory list of {size} songs."
                )

                break

    # FINAL: Report the selected result and its limitations.
    record("FINAL", f"Final strategy: {best_result['mode']}")

    returned_count = len(best_result["recommendations"])

    if returned_count < k:
        record(
            "FINAL",
            f"Returning {returned_count} of {k} requested songs "
            "to avoid padding the list with unsuitable tracks."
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