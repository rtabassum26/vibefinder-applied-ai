# AI Interactions Log — VibeFinder 2.0

CodePath AI110 · Week 8 · Applied AI System

This log documents development collaboration and the observable runtime decision traces supporting the agentic workflow stretch feature. Runtime traces record selected strategies, tool actions, quality checks, refinement and final decisions; they are not hidden model chain-of-thought.

## 1. Agentic Workflow Enhancement

### What task did I give the AI assistant?

I asked ChatGPT to help extend my Module 3 / Week 6 Music Recommender Simulation (VibeMatch 1.0) into a complete applied AI system. I provided the CodePath instructions and the six existing source, data and test files. I wanted natural-language music requests, automated strategy selection, evaluation and refinement while preserving the original project functionality.

### Prompts used

Selected prompts from the development conversation:

> i have decided that we are going to enhance the music recommender simulation project.

> i want to directly work on gemini api. and i like the direction of the project you're proposing so lets start directly from there without wasting time and redoing stuff cause i dont have more than an hour

> let me know if the model is working fine or if we need to make any adjustments. after that i will push the code onto github

### What did the assistant generate or change?

The assistant proposed the hybrid architecture and provided complete Python modules and subsequent revisions:

| Component | Development work |
|---|---|
| `src/interpreter.py` | Gemini integration, structured JSON plans, validation, explicit preferences and unsupported requirements |
| `src/agent.py` | Plan–act–check–refine orchestration, alternative strategies, adaptive list size and decision traces |
| `src/evaluator.py` | Preference-aware list quality and warnings |
| `src/main.py` | Natural-language CLI, error handling, optional logging and preserved profile mode |
| `tests/test_agent.py` | 23 new automated test cases using fixed interpreter responses |
| `evaluate.py` | Five predefined scenarios, mock/live modes and single-pass comparison |
| `diagrams/architecture.mmd` | System architecture including data flow and testing |

The existing `recommender.py`, `scoring_modes.py`, `songs.csv` and original tests were retained. The original Strategy pattern enables different weight policies without duplicating the recommendation logic.

### What did I verify or change manually?

I set up Git, the repository, VS Code, a virtual environment and Gemini credentials on my MacBook. I verified the API and interpreter, ran three initial live requests, and supplied their output for review. I ran the revised workflow on the same requests, checked warnings and recommendation lists, and reran the original tests before committing changes. Finally I ran the expanded pytest suite and both evaluation harness modes, and prepared the Mermaid architecture diagram.

All 36 automated tests passed in 1.19 seconds. The mock evaluation passed all five expected-behavior checks. The live harness was also run and produced broadly similar behavior; its exact output is recorded separately in the live JSON log. ChatGPT did not execute my local API calls or push code to my repository.

### Accepted and revised suggestions

I accepted the hybrid architecture that lets Gemini interpret requests but keeps actual song ranking and verification in Python. This preserves explainability and catalog grounding. I chose not to implement the proposed intermediate rule-based interpreter because I wanted direct Gemini integration and did not want to duplicate implementation work. After testing, the initial fixed evaluator was revised to distinguish explicit and inferred preferences, report unsupported requirements and allow shorter lists.

## 2. Runtime Agent Decision Traces

### Committed structured log references

- [Mock evaluation and decision traces](logs/evaluation_mock.json)
- [Live Gemini evaluation and decision traces](logs/evaluation_live.json)

Each evaluation result includes the request, selected modes, attempt count, returned song titles, baseline and final quality, warnings and a `traces` array recording observable system actions. Reproduce these files with `python evaluate.py` and `python evaluate.py --live`.

The following excerpts are taken from the live manual development tests after the reliability revision.

### Trace A — Strategy switching for studying

Request: `I need calm instrumental music for studying.`

```text
[PLAN] Interpreting the listening request.
[PLAN] Selected strategy: classic
[PLAN] The user is looking for calm instrumental music suitable for studying.
[PLAN] Explicit preferences: ['energy', 'instrumentalness']
[ACT] Generating recommendations using classic.
[CHECK] Quality score: 0.6968
[CHECK] Insufficient match for explicit preference: instrumentalness (0.62).
[REFINE] Quality checks failed. Trying another strategy.
[ACT] Generating recommendations using genre-first.
[CHECK] Quality score: 0.8153
[CHECK] Recommendation quality checks passed.
[FINAL] Final strategy: genre-first
```

Outcome: five recommendations, quality 0.8153, two ranking attempts. The agent switched strategies based on the evaluator's instrumentalness warning.

### Trace B — Adaptive recommendation count for workout music

Request: `Recommend intense high-energy rock music for my workout.`

```text
[PLAN] Selected strategy: energy-focused
[PLAN] Explicit preferences: ['genre', 'mood', 'energy']
[ACT] Generating recommendations using energy-focused.
[CHECK] Quality score: 0.5609
[CHECK] Insufficient match for explicit preference: genre (0.20).
[CHECK] Insufficient match for explicit preference: mood (0.40).
[CHECK] Recommendations fall below the quality threshold.
[REFINE] Quality checks failed. Trying another strategy.
[ACT] Generating recommendations using classic.
[CHECK] Quality score: 0.5578
[CHECK] Insufficient match for explicit preference: genre (0.20).
[CHECK] Insufficient match for explicit preference: mood (0.40).
[CHECK] Recommendations fall below the quality threshold.
[REFINE] Quality checks failed. Trying another strategy.
[ACT] Generating recommendations using genre-first.
[CHECK] Quality score: 0.5513
[CHECK] Insufficient match for explicit preference: genre (0.20).
[CHECK] Insufficient match for explicit preference: mood (0.40).
[CHECK] Recommendations fall below the quality threshold.
[REFINE] Quality checks failed. Trying another strategy.
[ACT] Generating recommendations using mood-first.
[CHECK] Quality score: 0.5513
[CHECK] Insufficient match for explicit preference: genre (0.20).
[CHECK] Insufficient match for explicit preference: mood (0.40).
[CHECK] Recommendations fall below the quality threshold.
[REFINE] Testing shorter recommendation lists.
[REFINE] Found a satisfactory list of 1 songs.
[FINAL] Final strategy: energy-focused
[FINAL] Returning 1 of 5 requested songs to avoid padding the list with unsuitable tracks.
```

Outcome: Storm Runner by Voltline, quality 0.9613, four ranking attempts. The shorter list passed checks and matched the requested genre and mood exactly.

### Trace C — Unsupported cultural requirement

Request: `I want traditional Bengali folk music from the 1980s.`

```text
[PLAN] Selected strategy: genre-first
[PLAN] Explicit preferences: ['genre', 'release_decade']
[PLAN] Unsupported requirement: Bengali cultural origin
[ACT] Generating recommendations using genre-first.
[CHECK] Quality score: 0.5509
[CHECK] Catalog cannot verify: Bengali cultural origin.
[CHECK] Insufficient match for explicit preference: genre (0.20).
[CHECK] Not all recommendations match the requested decade.
[CHECK] Recommendations fall below the quality threshold.
```

The remaining strategies were evaluated, with quality 0.5046 for Classic and 0.5509 for each of Mood-First and Energy-Focused. None passed. The final trace was:

```text
[FINAL] Final strategy: genre-first
[FINAL] Returning best available recommendations with warnings.
```

Outcome: five fallback tracks, quality 0.5509, four ranking attempts. The agent disclosed the missing cultural metadata and did not claim the tracks satisfied the request. The fallback is a remaining limitation, not a verified Bengali folk playlist.

## 3. Test Harness / Evaluation Script Enhancement

The evaluation script executes five predefined scenarios using mock or live plans. It compares the same interpreted preferences under the initial strategy and the adaptive agent, prints a summary and writes machine-readable JSON. Appropriate failure is counted as expected behavior when the catalog cannot satisfy a request.

```bash
python -m pytest -v
python evaluate.py
python evaluate.py --live
```

Verified mock results: 5/5 scenario checks passed, mean baseline quality 0.48063187301587307, mean agent quality 0.6807314285714287. The mock comparison measures internal heuristic alignment, not real listener satisfaction; shorter lists are allowed. See [model_card.md](model_card.md) for the responsible-AI reflection and limitations.
