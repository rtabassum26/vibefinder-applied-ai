"""Evaluate recommendations against explicit and inferred preferences."""

from statistics import mean

from .recommender import feature_matches
from .scoring_modes import FEATURES


QUALITY_THRESHOLD = 0.65
EXPLICIT_THRESHOLD = 0.70


def evaluate_recommendations(plan, recommendations, songs):
    """Measure alignment and identify unmet requirements."""

    if not recommendations:
        return {
            "passed": False,
            "quality": 0.0,
            "metrics": {},
            "warnings": ["No recommendations available."]
        }

    selected = [song for song, _, _ in recommendations]

    explicit = set(plan["explicit_preferences"])

    inferred = set(FEATURES) - explicit

    # Reuse the original feature similarity calculations.
    matches = [
        feature_matches(plan, song, advanced=True)
        for song in selected
    ]

    metrics = {
        feature: mean(match[feature] for match in matches)
        for feature in FEATURES
    }

    # Explicit user requirements receive greater importance.
    if explicit and inferred:
        quality = (
            0.80 * mean(metrics[f] for f in sorted(explicit))
            + 0.20 * mean(metrics[f] for f in sorted(inferred))
        )

    else:
        quality = mean(metrics.values())

    warnings = []

    # Identify requirements the dataset cannot verify.
    for requirement in plan["unsupported_requirements"]:
        warnings.append(
            f"Catalog cannot verify: {requirement}."
        )

    # Identify unavailable explicitly requested categories.
    for feature in ("genre", "mood"):
        available = {
            song[feature].strip().casefold()
            for song in songs
        }

        if (
            feature in explicit
            and plan[feature].strip().casefold() not in available
        ):
            warnings.append(
                f"Requested {feature} is unavailable in the catalog."
            )

    # Independently validate each explicit preference.
    for feature in sorted(explicit):
        if metrics[feature] < EXPLICIT_THRESHOLD:
            warnings.append(
                f"Insufficient match for explicit preference: "
                f"{feature} ({metrics[feature]:.2f})."
            )

    # A specifically requested decade requires an exact match.
    if "release_decade" in explicit:
        exact_decade_match = mean(
            song["release_decade"] == plan["preferred_decade"]
            for song in selected
        )

        metrics["exact_decade_match"] = exact_decade_match

        if exact_decade_match < 1.0:
            warnings.append(
                "Not all recommendations match the requested decade."
            )

    if quality < QUALITY_THRESHOLD:
        warnings.append(
            "Recommendations fall below the quality threshold."
        )

    return {
        "passed": quality >= QUALITY_THRESHOLD and not warnings,
        "quality": quality,
        "metrics": metrics,
        "warnings": warnings
    }