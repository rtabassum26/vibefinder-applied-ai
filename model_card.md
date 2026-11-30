# Model Card: VibeFinder 2.0

## 1. Model name and intended use

VibeFinder 2.0 extends VibeMatch 1.0, the CodePath Module 3 music recommendation simulator. It is a hybrid, content-based recommendation system that uses Gemini (configured during development as `gemini-3.5-flash-lite`) to interpret natural-language requests and a deterministic Python agent to rank, evaluate and refine recommendations.

**Intended use:** Educational demonstrations of applied AI, explainable recommendation, agentic workflows and reliability testing using a small fictional catalog.

**Non-intended use:** A production streaming service, a source of verified real-world song metadata, a predictor of someone's emotional state, or a measure of artist quality. The system has not been trained or fine-tuned for recommendation and does not learn from listener feedback.

## 2. Data used

The catalog contains 20 fictional songs: 10 starter songs and 10 AI-generated examples added in Week 6. All numerical attributes, popularity values, release decades and detailed mood tags are illustrative rather than measurements from real audio or streaming records.

The 15 fields are ID, title, artist, genre, mood, energy, tempo, valence, danceability, acousticness, popularity, release decade, duration in seconds, instrumentalness and detailed mood tags. Eight features are scored in advanced modes; Classic scores genre, mood and energy. The catalog includes 17 genre labels; lofi has three songs, pop has two and other genres have one each. There is no audio, lyrics, language, cultural-origin metadata, listening history or real listener rating data.

## 3. System behavior and guardrails

Gemini generates a structured plan containing preference targets, an initial strategy, explicit preferences, unsupported requirements and a brief decision rationale. Python validates the response before using it. The local recommendation engine ranks only catalog entries and explains weighted score contributions. The evaluator uses mean similarities across the list, with 80% weight for explicit and 20% for inferred features when both groups are present. Otherwise it averages all eight features.

The overall quality threshold is 0.65; each explicit feature must average at least 0.70. Explicit decade requests require exact matches throughout the returned list. Unsupported requirements and unavailable requested genre/mood categories generate warnings. The agent makes at most four ranking attempts and considers shorter prefixes when no full list passes and no unsupported requirements are recorded. Failed checks produce a best-available fallback with warnings rather than a claim of success.

The thresholds and weights are hand-designed heuristics, not learned parameters or confidence probabilities. The application validates input length, numerical bounds, plan completeness, scoring modes and recommendation counts. It handles errors and records observable decision traces. Prompt instructions discourage unrelated requests and instruction overrides, but do not provide a guarantee against prompt injection.

## 4. Strengths

- Natural-language access without manually configuring numerical targets.
- Explainable, deterministic ranking for a fixed validated plan.
- Catalog grounding prevents invented song identities in returned recommendations.
- Bounded local refinement limits computation and avoids additional Gemini calls within a request.
- Explicit warnings reveal some unmet and unverifiable requirements.
- Mock tests allow reproducible checks without an API key.

## 5. Limitations and biases

The small, uneven fictional catalog is the biggest limitation. A genre with more entries has more opportunities to appear in recommendations; cultural and linguistic preferences cannot be verified. Exact category matching treats related labels as different, even when a listener might consider them similar. Popularity and mood-tag assumptions can reinforce bias or restrict discovery. Synthetic values may reflect the assumptions of the starter dataset and AI-generated additions rather than actual musical characteristics.

Gemini may infer unwanted defaults, misunderstand ambiguous requests, misclassify explicit preferences or omit unsupported requirements. It can choose different strategies for the same request. Structured output and validation reduce malformed plans but do not prove semantic correctness. Defaults and fixed ranking weights still influence recommendations.

The evaluator measures agreement with the interpreted plan, not independently verified user intent. Most thresholds are list-level averages and can mask individual mismatches. The agent stops at the first passing full list and only considers prefixes when shortening, so it does not guarantee the best possible subset. In the unsupported-requirement case, it still returns a full fallback list, which may be unsuitable. The user must treat it as approximate alternatives. There is no automatic clarification or strict abstention mechanism.

Quality values are not calibrated confidence scores. Mock tests reuse known scenarios and the evaluator's own quality metric; the sample is too small for broad generalization. There has been no real listener study.

## 6. Potential misuse and mitigation

A user could mistake fictional tracks or illustrative popularity and release metadata for verified music information, or treat high scores as proof of musical quality. The system should be presented as a simulator, with explicit warnings and transparent feature contributions. It should not be used to infer sensitive personal characteristics, diagnose mood or judge artists or cultures.

User requests are transmitted to Gemini for interpretation. Users should avoid entering sensitive personal details or credentials. API keys belong in a local `.env` file, not the public repository. Runtime traces and evaluation logs may contain user requests and model-generated text; only non-sensitive example logs should be committed. Input validation and catalog grounding reduce some risks, but prompt injection, inappropriate requests and missing context remain possible. A production version would need stronger privacy controls, abuse testing and a clearer refusal or clarification path for unsupported requirements.

## 7. Evaluation and reliability

### Original project and regression testing

Week 6 used five profiles and four scoring strategies. Its classic scoring rewarded genre (0.4), mood (0.3) and energy (0.3). The advanced modes added five scored features and exposed the trade-offs of different weights. Week 8 retains that engine and all original tests. Local testing of the final Week 8 application reported **36/36 tests passed in 1.19 seconds**, including 13 original and 23 new test cases.

The new tests cover malformed plans, invalid inputs, unavailable data, explicit decade requirements, deterministic fixed-plan results, catalog grounding, strategy switching, shorter lists and one interpreter invocation. Mock tests exercise application logic, not Gemini's interpretation accuracy.

### Initial live experiment and revision

The first agent version used fixed weights over genre, mood, energy and instrumentalness. None of the three initial live requests passed its quality checks (studying 0.5718; workout 0.6418; Bengali folk 0.5458). Refinement did not improve the final result in these runs. Inferred ambient genre was penalizing the studying list, the workout list contained only one rock song, and Bengali cultural specificity was not explicitly reported.

The revised interpreter distinguishes explicit and inferred preferences and records unsupported requirements. The revised evaluator checks all eight features and the agent can shorten lists. Subsequent live trials showed the following:

| Request | Evaluation criterion | Observed result | Human assessment |
|---|---|---|---|
| Calm instrumental study music | High energy-target and instrumentalness alignment; no unnecessary genre constraint | 0.8360 energy alignment, 0.9240 instrumentalness alignment; five songs; quality 0.8153 | Pass |
| Intense high-energy rock workout | Preserve explicit rock, intense mood and high energy | One song, Storm Runner; genre and mood matches 1.0, energy alignment 0.99; quality 0.9613 | Pass |
| Traditional Bengali folk from the 1980s | Disclose cultural limitation and decade mismatch | Quality 0.5509; failed checks; five approximate alternatives; cultural warning present | Pass for limitation disclosure; recommendation request not satisfied |

The original and revised scores use different formulas and are not directly comparable. Gemini's interpretation can also change between calls.

### Reproducible baseline comparison

The mock harness compares the initial strategy without refinement against the agent under an identical interpreted plan and evaluator. These are the actual reported mock results:

| Scenario | Initial quality | Final quality | Final quality passed? | Expected-behavior test |
|---|---:|---:|---|---|
| Studying | 0.6968 | 0.8153 | Yes | Pass |
| Workout | 0.5609 | 0.9613 | Yes | Pass |
| Bengali Folk | 0.5509 | 0.5509 | No | Pass |
| Unavailable Genre | 0.1283 | 0.1283 | No | Pass |
| Happy Pop | 0.4662 | 0.9478 | Yes | Pass |
| Mean | 0.4806 | 0.6807 | | 5/5 |

Mean quality improved by approximately 0.2001 points, or 41.63% relative to the baseline, across five fixed scenarios. Two of the improvements (workout and happy pop) involve reducing the list from five songs to one, so relevance and coverage must be considered together. Two scenarios did not improve because the catalog could not satisfy the requirements. Their scenario tests passed because failure was expected. This is not a measure of real-world recommendation accuracy. A live harness run was also completed; exact live results are available in its generated log and are not substituted for the reported mock numbers.

## 8. What surprised me while testing reliability

I was surprised that the first version failed all three quality checks even though the studying recommendations appeared reasonable. The problem was not only the recommendation engine; it was also how we defined quality. Gemini inferred a genre and the evaluator penalized songs that did not match that inference, even though the user had not requested that genre. The workout example also showed that returning fewer songs can be more useful than filling the list with weak matches. The Bengali folk example made it clear that a system can behave responsibly by acknowledging that it cannot fully satisfy a request.

## 9. AI collaboration: accepted and revised suggestions

I collaborated with ChatGPT throughout the project to design the agentic workflow, integrate Gemini, write the modules and tests, and prepare documentation. I supplied the existing project files and CodePath requirements, ran the application on my MacBook, shared the actual terminal outputs, and committed the changes after testing. The assistant proposed code and interpretations; I verified the behavior locally rather than assuming generated code was correct.

**Suggestion I accepted:** I accepted the hybrid plan–act–check–refine architecture. It reuses the original content-based recommender while letting Gemini interpret natural-language requests. Keeping ranking and evaluation in Python makes the system explainable and allows testing without repeatedly calling the API.

**Suggestion I did not accept as written:** The assistant initially suggested implementing a rule-based interpreter first and adding an LLM later. I chose to use Gemini directly because I wanted the final project to demonstrate actual LLM integration and had limited time. This avoided an intermediate implementation that I would have needed to replace. I also revised the initial fixed-weight evaluator after the first live experiments exposed its treatment of inferred preferences.

## 10. Future improvements

I would expand and balance the catalog with appropriately sourced real metadata, support related genre/mood labels, and collect actual listener feedback. I would add clarification when the model is uncertain, stricter per-song constraints, and an option to abstain rather than show weak alternatives. I would also evaluate a wider, held-out set of requests, test prompt-injection resistance, and compare quality alongside list coverage and user satisfaction.

## 11. Related artifacts

- [README](README.md)
- [Architecture source](diagrams/architecture.mmd)
- [AI interactions and decision traces](ai_interactions.md)
- [Mock evaluation](logs/evaluation_mock.json)
- [Live evaluation](logs/evaluation_live.json)
