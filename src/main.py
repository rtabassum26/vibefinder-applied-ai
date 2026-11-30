"""VibeFinder: an adaptive and explainable music recommendation system."""

import argparse
import logging
from pathlib import Path

from .recommender import load_songs, recommend_songs
from .scoring_modes import SCORING_MODES
from .agent import run_agent


DEFAULT_MODE = "genre-first"

PROFILES = {
    "High-Energy Pop": {
        "genre": "pop", "mood": "happy", "energy": 0.80,
        "target_popularity": 85, "preferred_decade": 2020,
        "target_duration": 210, "target_instrumentalness": 0.05,
        "preferred_tags": ("euphoric", "bright"),
    },
    "Chill Lofi": {
        "genre": "lofi", "mood": "chill", "energy": 0.40,
        "target_popularity": 35, "preferred_decade": 2020,
        "target_duration": 210, "target_instrumentalness": 0.95,
        "preferred_tags": ("calm", "focused", "cozy"),
    },
    "Deep Intense Rock": {
        "genre": "rock", "mood": "intense", "energy": 0.95,
        "target_popularity": 60, "preferred_decade": 2010,
        "target_duration": 250, "target_instrumentalness": 0.05,
        "preferred_tags": ("aggressive", "driven"),
    },
    "Edge Case: Sad High-Energy Pop": {
        "genre": "pop", "mood": "sad", "energy": 0.90,
        "target_popularity": 60, "preferred_decade": 2010,
        "target_duration": 240, "target_instrumentalness": 0.05,
        "preferred_tags": ("heartbroken", "reflective", "lonely"),
    },
    "Edge Case: Unknown Labels and Zero Energy": {
        "genre": "blues", "mood": "dreamy", "energy": 0.00,
        "target_popularity": 30, "preferred_decade": 1990,
        "target_duration": 270, "target_instrumentalness": 0.90,
        "preferred_tags": ("dreamy", "calm"),
    },
}


def print_recommendations(name, prefs, songs, mode):
    """Run the original recommendation workflow."""

    results = recommend_songs(prefs, songs, k=5, mode=mode)

    print(f"=== {name} | mode={mode} ===")
    print(f"User preferences: {prefs}")
    print(f"\nTop {len(results)} recommendations:")

    for rank, (song, score, explanation) in enumerate(results, start=1):
        print(f"\n{rank}. {song['title']} by {song['artist']}")
        print(f"   Score: {score:.6f}")
        print("   Reasons:")

        for reason in explanation.split("; "):
            print(f"   - {reason}")

    print()


def print_agent_results(result):
    """Display the AI-generated plan and evaluated recommendations."""

    plan = result["plan"]

    print("\n=== VibeFinder 2.0: AI Recommendations ===")
    print(f"\nRequest: {result['request']}")

    print("\nInterpreted preferences:")

    for key, value in plan.items():
        if key not in ("mode", "reason", "valid_request"):
            print(f"  {key}: {value}")

    print(f"\nPlanning rationale: {plan['reason']}")
    print(f"Initial strategy: {result['initial_mode']}")
    print(f"Final strategy: {result['final_mode']}")
    print(f"Attempts: {result['attempts']}")

    print("\nRecommended songs:")

    for rank, (song, score, explanation) in enumerate(
        result["recommendations"], start=1
    ):
        print(f"\n{rank}. {song['title']} by {song['artist']}")
        print(f"   Score: {score:.6f}")
        print("   Reasons:")

        for reason in explanation.split("; "):
            print(f"   - {reason}")

    evaluation = result["evaluation"]

    print("\n=== Reliability Evaluation ===")
    print(f"Quality score: {evaluation['quality']:.4f}")
    print(f"Quality checks passed: {evaluation['passed']}")

    for metric, value in evaluation["metrics"].items():
        print(f"  {metric}: {value:.4f}")

    if evaluation["warnings"]:
        print("\nWarnings:")

        for warning in evaluation["warnings"]:
            print(f"  - {warning}")

    print("\n=== Agent Decision Trace ===")

    for trace in result["traces"]:
        print(f"[{trace['stage']}] {trace['message']}")


def main():
    """Run either the original or Gemini-powered workflow."""

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--mode",
        choices=tuple(SCORING_MODES),
        default=DEFAULT_MODE
    )

    parser.add_argument(
        "--profile",
        choices=("all", *PROFILES),
        default="all"
    )

    parser.add_argument(
        "--request",
        type=str,
        help="Natural-language music recommendation request."
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of AI recommendations."
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable runtime logging."
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s"
    )

    csv_path = (
        Path(__file__).resolve().parent.parent
        / "data" / "songs.csv"
    )

    try:
        songs = load_songs(csv_path)

        print(f"Loaded songs: {len(songs)}\n")

        # New Gemini-powered recommendation workflow.
        if args.request is not None:
            result = run_agent(
                args.request,
                songs,
                k=args.top_k
            )

            print_agent_results(result)
            return

        # Preserve the original Week 6 workflow.
        profiles = (
            PROFILES if args.profile == "all"
            else {args.profile: PROFILES[args.profile]}
        )

        for name, prefs in profiles.items():
            print_recommendations(
                name, prefs, songs, args.mode
            )

    except ValueError as error:
        parser.exit(1, f"Error: {error}\n")

    except Exception as error:
        if args.verbose:
            logger = logging.getLogger(__name__)
            logger.error(
                "Application failure: %s",
                type(error).__name__
            )

        parser.exit(
            1,
            "Error: Unable to complete the recommendation request. "
            "Check your API configuration, network and dataset.\n"
        )


if __name__ == "__main__":
    main()