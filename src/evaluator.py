"""Evaluate recommendation quality and identify limitations."""

from statistics import mean


QUALITY_THRESHOLD = 0.65


def evaluate_recommendations(plan, recommendations, songs):
    """Measure how closely recommendations match the user's preferences."""

    if not recommendations:
        return {
            "passed": False,
            "quality": 0.0,
            "metrics": {},
            "warnings": ["No recommendations available."]
        }

    selected = [song for song, _, _ in recommendations]

    # Evaluate categorical preference matches.
    genre_match = mean(
        song["genre"].casefold() == plan["genre"].casefold()
        for song in selected
    )

    mood_match = mean(
        song["mood"].casefold() == plan["mood"].casefold()
        for song in selected
    )

    # Evaluate numerical preference matches.
    energy_match = mean(
        1 - abs(song["energy"] - plan["energy"])
        for song in selected
    )

    instrumental_match = mean(
        1 - abs(
            song["instrumentalness"]
            - plan["target_instrumentalness"]
        )
        for song in selected
    )

    metrics = {
        "genre_match": genre_match,
        "mood_match": mood_match,
        "energy_match": energy_match,
        "instrumental_match": instrumental_match
    }

    # Use the same evaluation weights for every scoring strategy.
    quality = (
        0.20 * genre_match
        + 0.25 * mood_match
        + 0.30 * energy_match
        + 0.25 * instrumental_match
    )

    warnings = []

    available_genres = {
        song["genre"].casefold() for song in songs
    }

    available_moods = {
        song["mood"].casefold() for song in songs
    }

    if plan["genre"].casefold() not in available_genres:
        warnings.append("Requested genre is unavailable in the catalog.")

    if plan["mood"].casefold() not in available_moods:
        warnings.append("Requested mood is unavailable in the catalog.")

    if energy_match < 0.70:
        warnings.append("Recommendations differ from the target energy.")

    if instrumental_match < 0.70:
        warnings.append(
            "Recommendations differ from the target instrumentalness."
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