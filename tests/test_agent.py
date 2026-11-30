"""Test the reliability of the Gemini-powered recommendation agent."""

from pathlib import Path

import pytest

from src.agent import run_agent
from src.interpreter import validate_plan
from src.evaluator import evaluate_recommendations
from src.recommender import load_songs, recommend_songs


ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def songs():
    """Load the existing music catalog."""
    return load_songs(ROOT / "data" / "songs.csv")


@pytest.fixture
def study_plan():
    """Simulate a Gemini response for studying."""
    return {
        "genre": "ambient",
        "mood": "relaxed",
        "energy": 0.2,
        "target_popularity": 50,
        "preferred_decade": 2020,
        "target_duration": 210,
        "target_instrumentalness": 0.9,
        "preferred_tags": ["calm", "focused"],
        "mode": "classic",
        "reason": "Recommend calm instrumental study music.",
        "valid_request": True,
        "explicit_preferences": [
            "energy", "instrumentalness"
        ],
        "unsupported_requirements": []
    }


@pytest.fixture
def workout_plan():
    """Simulate a Gemini response for workout music."""
    return {
        "genre": "rock",
        "mood": "intense",
        "energy": 0.9,
        "target_popularity": 50,
        "preferred_decade": 2020,
        "target_duration": 210,
        "target_instrumentalness": 0.2,
        "preferred_tags": ["driven", "aggressive"],
        "mode": "energy-focused",
        "reason": "Prioritize intense, high-energy rock.",
        "valid_request": True,
        "explicit_preferences": [
            "genre", "mood", "energy"
        ],
        "unsupported_requirements": []
    }


def test_valid_plan(study_plan):
    """Accept a correctly structured recommendation plan."""
    assert validate_plan(study_plan) == study_plan


def test_missing_plan_field(study_plan):
    """Reject an incomplete Gemini response."""
    del study_plan["energy"]

    with pytest.raises(ValueError):
        validate_plan(study_plan)


@pytest.mark.parametrize("energy", [-0.1, 1.1, float("nan")])
def test_invalid_energy(study_plan, energy):
    """Reject invalid numerical preferences."""
    study_plan["energy"] = energy

    with pytest.raises(ValueError):
        validate_plan(study_plan)


def test_invalid_strategy(study_plan):
    """Reject a nonexistent scoring strategy."""
    study_plan["mode"] = "unknown"

    with pytest.raises(ValueError):
        validate_plan(study_plan)


def test_unrelated_request(study_plan):
    """Reject requests classified as unrelated to music."""
    study_plan["valid_request"] = False

    with pytest.raises(ValueError):
        validate_plan(study_plan)


def test_unknown_explicit_preference(study_plan):
    """Reject unsupported scoring feature names."""
    study_plan["explicit_preferences"] = ["unknown_feature"]

    with pytest.raises(ValueError):
        validate_plan(study_plan)


@pytest.mark.parametrize("request_text", ["", "   ", "x" * 501])
def test_invalid_request(songs, request_text):
    """Reject invalid input before calling Gemini."""
    with pytest.raises(ValueError):
        run_agent(request_text, songs)


def test_empty_catalog(study_plan):
    """Handle an empty music catalog safely."""
    with pytest.raises(ValueError):
        run_agent(
            "Study music",
            [],
            interpreter=lambda request, songs: study_plan
        )


@pytest.mark.parametrize("k", [0, -1, 21])
def test_invalid_recommendation_count(songs, k):
    """Reject invalid recommendation counts."""
    with pytest.raises(ValueError):
        run_agent("Study music", songs, k=k)


def test_strategy_refinement(songs, study_plan):
    """Verify that the agent can improve a failed initial strategy."""
    result = run_agent(
        "Calm instrumental music for studying",
        songs,
        interpreter=lambda request, songs: study_plan
    )

    assert result["evaluation"]["passed"]
    assert result["initial_mode"] == "classic"
    assert result["final_mode"] != "classic"
    assert 1 < result["attempts"] <= 4

    assert any(
        trace["stage"] == "REFINE"
        for trace in result["traces"]
    )


def test_adaptive_recommendation_count(songs, workout_plan):
    """Return fewer songs when a full list is unsuitable."""
    result = run_agent(
        "Intense high-energy rock",
        songs,
        interpreter=lambda request, songs: workout_plan
    )

    assert result["evaluation"]["passed"]
    assert 1 <= len(result["recommendations"]) < 5

    for song, _, _ in result["recommendations"]:
        assert song["genre"] == "rock"
        assert song["mood"] == "intense"


def test_unsupported_requirement(songs, study_plan):
    """Disclose requirements that cannot be verified."""
    study_plan["unsupported_requirements"] = [
        "Bengali cultural origin"
    ]

    result = run_agent(
        "Bengali study music",
        songs,
        interpreter=lambda request, songs: study_plan
    )

    assert not result["evaluation"]["passed"]

    assert any(
        "Bengali cultural origin" in warning
        for warning in result["evaluation"]["warnings"]
    )

    assert result["attempts"] <= 4


def test_catalog_grounding(songs, study_plan):
    """Ensure recommendations come from the existing catalog."""
    result = run_agent(
        "Study music",
        songs,
        interpreter=lambda request, songs: study_plan
    )

    catalog_ids = {song["id"] for song in songs}

    for song, score, explanation in result["recommendations"]:
        assert song["id"] in catalog_ids
        assert 0 <= score <= 1
        assert explanation.strip()


def test_single_interpreter_call(songs, workout_plan):
    """Ensure refinement does not consume additional API calls."""
    calls = []

    def mock_interpreter(request, catalog):
        calls.append(request)
        return workout_plan

    run_agent(
        "Intense rock music",
        songs,
        interpreter=mock_interpreter
    )

    assert len(calls) == 1


def test_empty_recommendations(songs, study_plan):
    """Ensure the evaluator handles empty results."""
    evaluation = evaluate_recommendations(
        study_plan, [], songs
    )

    assert not evaluation["passed"]
    assert evaluation["quality"] == 0
    assert evaluation["warnings"]


def test_exact_decade_requirement(songs, study_plan):
    """Detect mismatches for explicitly requested decades."""
    study_plan["preferred_decade"] = 1980
    study_plan["explicit_preferences"] = ["release_decade"]

    recommendations = recommend_songs(
        study_plan, songs, k=5, mode="genre-first"
    )

    evaluation = evaluate_recommendations(
        study_plan, recommendations, songs
    )

    assert not evaluation["passed"]
    assert evaluation["metrics"]["exact_decade_match"] < 1


def test_deterministic_recommendations(songs, study_plan):
    """Verify reproducibility when the interpreted plan is fixed."""
    first = run_agent(
        "Study music",
        songs,
        interpreter=lambda request, songs: study_plan
    )

    second = run_agent(
        "Study music",
        songs,
        interpreter=lambda request, songs: study_plan
    )

    assert first == second