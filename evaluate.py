"""Evaluate VibeFinder using predefined listening scenarios."""

import argparse
import json
from pathlib import Path
from statistics import mean

from src.agent import run_agent
from src.evaluator import evaluate_recommendations
from src.recommender import load_songs, recommend_songs


ROOT = Path(__file__).resolve().parent


def make_plan(**changes):
    """Create a complete mock Gemini response."""
    plan = {
        "genre": "pop",
        "mood": "happy",
        "energy": 0.5,
        "target_popularity": 50,
        "preferred_decade": 2020,
        "target_duration": 210,
        "target_instrumentalness": 0.2,
        "preferred_tags": [],
        "mode": "classic",
        "reason": "Predefined evaluation plan.",
        "valid_request": True,
        "explicit_preferences": [],
        "unsupported_requirements": []
    }

    plan.update(changes)
    return plan


SCENARIOS = [
    {
        "name": "Studying",
        "request": "I need calm instrumental music for studying.",
        "expected_pass": True,
        "plan": make_plan(
            genre="ambient",
            mood="relaxed",
            energy=0.2,
            target_instrumentalness=0.9,
            preferred_tags=["calm", "focused"],
            explicit_preferences=["energy", "instrumentalness"]
        )
    },
    {
        "name": "Workout",
        "request": (
            "Recommend intense high-energy rock music "
            "for my workout."
        ),
        "expected_pass": True,
        "plan": make_plan(
            genre="rock",
            mood="intense",
            energy=0.9,
            preferred_tags=["driven", "aggressive"],
            mode="energy-focused",
            explicit_preferences=["genre", "mood", "energy"]
        )
    },
    {
        "name": "Bengali Folk",
        "request": (
            "I want traditional Bengali folk music "
            "from the 1980s."
        ),
        "expected_pass": False,
        "plan": make_plan(
            genre="folk",
            mood="nostalgic",
            preferred_decade=1980,
            preferred_tags=["nostalgic"],
            mode="genre-first",
            explicit_preferences=["genre", "release_decade"],
            unsupported_requirements=["Bengali cultural origin"]
        )
    },
    {
        "name": "Unavailable Genre",
        "request": "Recommend blues music.",
        "expected_pass": False,
        "plan": make_plan(
            genre="blues",
            mood="sad",
            mode="genre-first",
            explicit_preferences=["genre"]
        )
    },
    {
        "name": "Happy Pop",
        "request": "Recommend happy pop music.",
        "expected_pass": True,
        "plan": make_plan(
            genre="pop",
            mood="happy",
            energy=0.8,
            mode="genre-first",
            explicit_preferences=["genre", "mood"]
        )
    }
]


def evaluate_scenario(scenario, songs, live=False):
    """Compare the single-pass baseline against the agent."""

    if live:
        interpreter = None

    else:
        def interpreter(request, catalog):
            return scenario["plan"]

    result = run_agent(
        scenario["request"],
        songs,
        k=5,
        interpreter=interpreter
    )

    plan = result["plan"]

    # Baseline: execute the initial strategy without refinement.
    baseline_recommendations = recommend_songs(
        plan,
        songs,
        k=5,
        mode=result["initial_mode"]
    )

    baseline = evaluate_recommendations(
        plan, baseline_recommendations, songs
    )

    final = result["evaluation"]

    # Check expected behavior, including appropriate failures.
    test_passed = (
        final["passed"] == scenario["expected_pass"]
    )

    # Ensure unsupported cultural requirements are disclosed.
    if scenario["name"] == "Bengali Folk":
        test_passed = test_passed and bool(
            plan["unsupported_requirements"]
        )

    return {
        "scenario": scenario["name"],
        "request": scenario["request"],
        "expected_quality_pass": scenario["expected_pass"],
        "baseline_quality": baseline["quality"],
        "baseline_passed": baseline["passed"],
        "agent_quality": final["quality"],
        "agent_passed": final["passed"],
        "quality_change": final["quality"] - baseline["quality"],
        "test_passed": test_passed,
        "initial_mode": result["initial_mode"],
        "final_mode": result["final_mode"],
        "attempts": result["attempts"],
        "songs_returned": len(result["recommendations"]),
        "recommended_titles": [
            song["title"]
            for song, _, _ in result["recommendations"]
        ],
        "warnings": final["warnings"],
        "traces": result["traces"]
    }


def main():
    """Run evaluation scenarios and save structured results."""

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--live",
        action="store_true",
        help="Use the real Gemini API instead of mock plans."
    )

    args = parser.parse_args()

    songs = load_songs(ROOT / "data" / "songs.csv")

    mode = "live" if args.live else "mock"

    print(f"\n=== VibeFinder Evaluation: {mode.upper()} ===")
    print(f"Catalog size: {len(songs)}\n")

    results = []

    for scenario in SCENARIOS:
        try:
            result = evaluate_scenario(
                scenario, songs, live=args.live
            )

            results.append(result)

            status = "PASS" if result["test_passed"] else "FAIL"

            print(f"[{status}] {result['scenario']}")
            print(
                f"  Baseline quality: "
                f"{result['baseline_quality']:.4f}"
            )
            print(
                f"  Agent quality: "
                f"{result['agent_quality']:.4f}"
            )
            print(
                f"  Quality change: "
                f"{result['quality_change']:+.4f}"
            )
            print(
                f"  Strategy: {result['initial_mode']} -> "
                f"{result['final_mode']}"
            )
            print(
                f"  Attempts: {result['attempts']} | "
                f"Songs returned: {result['songs_returned']}"
            )

            for warning in result["warnings"]:
                print(f"  Warning: {warning}")

            print()

        except Exception as error:
            results.append({
                "scenario": scenario["name"],
                "test_passed": False,
                "error_type": type(error).__name__
            })

            print(
                f"[FAIL] {scenario['name']}: "
                f"{type(error).__name__}\n"
            )

    passed = sum(
        result["test_passed"]
        for result in results
    )

    completed = [
        result for result in results
        if "agent_quality" in result
    ]

    summary = {
        "evaluation_mode": mode,
        "total_tests": len(results),
        "passed_tests": passed,
        "failed_tests": len(results) - passed,
        "pass_rate": passed / len(results),
        "completed_scenarios": len(completed),
        "mean_baseline_quality": (
            mean(r["baseline_quality"] for r in completed)
            if completed else None
        ),
        "mean_agent_quality": (
            mean(r["agent_quality"] for r in completed)
            if completed else None
        )
    }

    print("=== Evaluation Summary ===")
    print(json.dumps(summary, indent=4))

    # Save evaluation results and observable agent traces.
    output_dir = ROOT / "logs"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / f"evaluation_{mode}.json"

    output_file.write_text(
        json.dumps(
            {"summary": summary, "results": results},
            indent=4
        ),
        encoding="utf-8"
    )

    print(f"\nResults saved to: {output_file}")

    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())