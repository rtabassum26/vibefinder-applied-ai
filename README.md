# VibeFinder 2.0 — Adaptive AI Music Recommender

A Python command-line application that turns everyday listening requests into explainable, catalog-grounded music recommendations. Gemini interprets the request and selects a ranking strategy; a deterministic recommendation engine ranks songs, evaluates their suitability, and adapts the results when necessary.

> CodePath AI110 · Week 8 · Show What You Know: Applied AI System

## Original project and evolution

This project extends **VibeMatch 1.0: Music Recommender Simulation**, the Module 3 / Week 6 project. The original content-based recommender ranked 20 fictional songs against manually defined taste profiles, using four scoring modes and explanations for each feature contribution. Week 8 adds natural-language interpretation, an agentic plan–act–check–refine workflow, preference-aware guardrails, and reproducible baseline comparisons while retaining the original scoring engine and CLI.

## Features

- Natural-language listening requests interpreted by Gemini into a validated JSON plan.
- Automatic selection among Classic, Genre-First, Mood-First and Energy-Focused ranking strategies.
- Catalog-grounded, explainable recommendations: Gemini does not generate song identities.
- Preference-aware evaluation, unsupported-requirement warnings, and bounded strategy switching.
- Adaptive list size when a shorter list passes checks that a full list fails.
- Observable decision traces, optional runtime logging, automated tests, and mock/live evaluation modes.
- Backward-compatible manual profile mode that does not require an API call.

## Architecture

![VibeFinder system architecture](assets/architecture.png)

[Mermaid architecture source](diagrams/architecture.mmd)

The CLI validates the request and sends it to the Gemini interpreter along with available catalog categories. The structured response is validated before the existing ranking engine scores the local songs. A Python evaluator checks the ranked list against the interpreted preferences. If necessary, the agent tries alternative strategies and then shorter prefixes of the ranked lists. The final output includes recommendations, explanations, quality metrics, warnings and a decision trace for human review. Automated tests and an evaluation harness independently exercise the application workflow.

| Component | Responsibility |
|---|---|
| `src/main.py` | CLI, original profile mode, AI output and error handling |
| `src/interpreter.py` | Gemini request interpretation, structured output and validation |
| `src/agent.py` | Planning, execution, evaluation, bounded refinement and traces |
| `src/recommender.py` | CSV loading, feature similarities, scoring and deterministic ranking |
| `src/scoring_modes.py` | Strategy registry and normalized feature weights |
| `src/evaluator.py` | Preference-aware quality checks and warnings |
| `data/songs.csv` | Local catalog of 20 fictional songs |
| `tests/` | Original regression tests and new agent tests |
| `evaluate.py` | Mock/live scenarios and single-pass baseline comparison |
| `logs/` | Structured evaluation results and agent traces |

## Getting started

### 1. Set up Python

Clone or download this repository, open its root directory in a terminal, and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, use `python -m venv .venv` and `.\.venv\Scripts\Activate.ps1` instead of the first two commands.

The project was tested on macOS with Python 3.15.2 and pytest 9.2.0. The AI workflow uses `google-genai` and `python-dotenv`; the original scoring logic uses the Python standard library.

### 2. Configure Gemini

Create an API key through [Google AI Studio](https://aistudio.google.com/apikey). Create a `.env` file at the project root:

```dotenv
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Use a Gemini model available to your API account that supports structured JSON responses. The model above was used during development. Never commit the real key; `.env` is ignored by Git. Internet access and a valid API key are required for live requests, but not for manual-profile execution or mock evaluation.

### 3. Run the application

```bash
python -m src.main --request "I need calm instrumental music for studying."
python -m src.main --request "Recommend intense high-energy rock music for my workout." --top-k 5
python -m src.main --request "Recommend happy pop music." --verbose
```

`--top-k` accepts 1–20 and defaults to five; the agent may return fewer when refinement finds a satisfactory shorter list. `--verbose` enables runtime logging. Without `--request`, the original profile workflow remains available:

```bash
python -m src.main --mode genre-first --profile "High-Energy Pop"
python -m src.main --mode classic
python -m src.main --help
```

## How the AI works

### 1. Interpret and plan

Gemini converts the request into eight supported preference targets, a scoring mode, a short planning rationale, an explicit-preference list and an unsupported-requirements list. The interpreter checks required fields, types, ranges, scoring-mode names and valid-request status. Empty requests, requests exceeding 500 characters and empty catalogs are rejected.

### 2. Rank and explain

The retained content-based engine computes feature similarities and weighted contributions, then sorts by descending score with ascending song ID as a tie-breaker.

| Feature | Classic | Genre-first | Mood-first | Energy-focused |
|---|---:|---:|---:|---:|
| Genre | 0.40 | 0.30 | 0.10 | 0.10 |
| Mood | 0.30 | 0.15 | 0.30 | 0.10 |
| Energy | 0.30 | 0.15 | 0.15 | 0.40 |
| Popularity | 0 | 0.08 | 0.05 | 0.07 |
| Release decade | 0 | 0.07 | 0.05 | 0.06 |
| Duration | 0 | 0.07 | 0.05 | 0.07 |
| Instrumentalness | 0 | 0.08 | 0.10 | 0.10 |
| Detailed mood tags | 0 | 0.10 | 0.20 | 0.10 |

Categorical features use exact normalized label matching. Numerical features reward closeness to the target, and mood tags use Jaccard overlap. Each strategy's weights sum to one. The catalog has 15 fields; tempo, valence, danceability and acousticness are retained but not scored. The original Strategy pattern avoids duplicated ranking code.

### 3. Evaluate and refine

The evaluator averages each feature's similarity over the returned songs. When both explicit and inferred features exist, the list quality is:

```text
quality = 0.80 * mean(explicit similarities)
        + 0.20 * mean(inferred similarities)
```

Otherwise, the evaluator averages all eight features. A result passes only if quality is at least 0.65 and no warnings are present. Explicit features must individually average at least 0.70; an explicitly requested decade must match every returned song exactly. Unsupported requirements and unavailable explicit genre/mood labels are flagged.

If checks fail, the agent tries up to four ranking strategies (including the initial strategy). If no full list passes and there are no unsupported requirements, it evaluates shorter prefixes, preferring the longest passing list and then the highest quality. If nothing passes, the best available full list is returned with warnings. Only one Gemini interpretation call is needed per request; all ranking and refinement are local. The `attempts` count measures ranking operations, not every shorter-list evaluation.

## Sample interactions

The following are condensed excerpts of actual live development runs, not guaranteed outputs for future Gemini calls. Individual song scores and list quality scores are different measures.

### Example 1 — Studying

**Input:** `I need calm instrumental music for studying.`

```text
Explicit preferences: energy, instrumentalness
Initial strategy: classic
Final strategy: genre-first
Attempts: 2

1. Spacewalk Thoughts by Orbit Bloom    0.686800
2. Coffee Shop Stories by Slow Stereo  0.528300
3. Focus Flow by LoRoom                0.472267
4. Midnight Coding by LoRoom           0.465467
5. Library Rain by Paper Lanterns      0.420400

Quality score: 0.8153
Quality checks passed: True
Energy alignment: 0.8360
Instrumentalness alignment: 0.9240
```

The initial Classic list failed the instrumentalness check (0.62). The agent switched strategies and returned five songs that passed the list-level checks.

### Example 2 — Workout

**Input:** `Recommend intense high-energy rock music for my workout.`

```text
Explicit preferences: genre, mood, energy
Initial strategy: energy-focused
Final strategy: energy-focused
Attempts: 4

1. Storm Runner by Voltline    0.920400

Quality score: 0.9613
Quality checks passed: True
Genre match: 1.0000
Mood match: 1.0000
Energy alignment: 0.9900
[REFINE] Found a satisfactory list of 1 songs.
[FINAL] Returning 1 of 5 requested songs to avoid padding the list with unsuitable tracks.
```

None of the full lists passed. Returning one suitable track improved alignment at the cost of list size.

### Example 3 — Unsupported cultural requirement

**Input:** `I want traditional Bengali folk music from the 1980s.`

```text
Explicit preferences: genre, release_decade
Unsupported requirements: Bengali cultural origin
Initial strategy: genre-first
Final strategy: genre-first
Attempts: 4
Top fallback: Golden Porch by Willow Creek    0.879467
Quality score: 0.5509
Quality checks passed: False
Warnings:
- Catalog cannot verify: Bengali cultural origin.
- Insufficient match for explicit preference: genre (0.20).
- Not all recommendations match the requested decade.
- Recommendations fall below the quality threshold.
```

Five approximate alternatives were returned, not verified Bengali folk tracks. The warnings are essential to interpreting this result.

## Reliability and evaluation

Run the tests and evaluation from the repository root:

```bash
python -m pytest -v
python evaluate.py
python evaluate.py --live
```

**Local test result:** 36/36 passed in 1.19 seconds (13 retained regression tests and 23 new agent test cases). The tests cover validation, catalog grounding, deterministic fixed-plan execution, strategy refinement, shorter lists, unsupported requirements, exact decade checks and a single interpreter invocation.

The mock harness uses fixed Gemini-style plans. The live harness uses actual Gemini responses and requires five interpretation calls. Both compare the initial single-pass strategy against the agent using the same plan and quality formula. Results are saved to `logs/evaluation_mock.json` and `logs/evaluation_live.json` respectively.

### Verified mock results

| Scenario | Baseline quality | Agent quality | Returned / requested | Final quality check | Scenario test |
|---|---:|---:|---:|---|---|
| Studying | 0.6968 | 0.8153 | 5/5 | Pass | Pass |
| Workout | 0.5609 | 0.9613 | 1/5 | Pass | Pass |
| Bengali Folk | 0.5509 | 0.5509 | 5/5 | Fail | Pass (expected limitation) |
| Unavailable Genre | 0.1283 | 0.1283 | 5/5 | Fail | Pass (expected limitation) |
| Happy Pop | 0.4662 | 0.9478 | 1/5 | Pass | Pass |
| **Mean** | **0.4806** | **0.6807** | | | **5/5** |

Mean heuristic quality increased by approximately 0.2001 points (41.63% relative) across these five fixed scenarios. Three improved; two remained unchanged and appropriately failed the quality checks. A passing scenario test means expected behavior, not necessarily a passing recommendation. The comparison favors the evaluator's own objective and allows shorter lists, so it is not independent evidence of real listener satisfaction. Live evaluation was also run; see the saved live log for its exact results rather than treating mock metrics as live metrics.

## Design decisions and trade-offs

- **Hybrid architecture:** Gemini handles language understanding; local Python owns song identities, ranking and checks. This avoids asking an LLM to invent tracks and makes fixed-plan behavior testable.
- **Preference-aware validation:** The first version used fixed evaluation weights and treated inferred genre/mood as equally important. Testing exposed this weakness, so explicit requirements now receive greater weight.
- **Bounded refinement:** Switching strategies and checking shorter prefixes is inexpensive and avoids repeated model calls, but does not guarantee an optimal subset or globally best strategy.
- **Transparent fallback:** Unsupported requirements trigger warnings, although the application still presents approximate alternatives. Users must read the warnings before relying on results.
- **Small synthetic dataset:** The original 20 fictional songs are reproducible but do not represent real listening behavior or cultural coverage.

## Reflection

This project taught me that successful AI integration is not just about producing a response. A useful system also needs validation, independent checks, meaningful failure handling and evidence that its behavior is reproducible. Comparing the initial strategy with the refined output helped me see when an agent adds value and when the dataset itself is the limiting factor.

## Additional documentation

- [Model card and responsible-AI reflection](model_card.md)
- [AI collaboration and agent decision traces](ai_interactions.md)
- [Mock evaluation log](logs/evaluation_mock.json)
- [Live evaluation log](logs/evaluation_live.json)
