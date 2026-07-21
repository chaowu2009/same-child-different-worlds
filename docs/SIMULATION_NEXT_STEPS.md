# SCDW Simulation: Remaining Steps to a Frozen Dataset

You have passed the Week 1 smoke-test gate. Everything below takes you from
here to a complete, analyzable confirmatory dataset ready for the paper.

═══════════════════════════════════════════════════════════════════════════
STAGE A — FREEZE EXPERIMENTAL CONTENT (2-3 days)
═══════════════════════════════════════════════════════════════════════════

The smoke test used 10 events + 4 probes. The confirmatory run needs the full
frozen skeleton. Nothing about content may change after Stage C begins.

## A1. Build the 30-event skeleton

Requirements (from v6):
- 30 ordinary developmental events, ages 10-20 (roughly 3 per year)
- Identical event identity, order, age, neutral facts across F and A
- ONLY the scripted adult response differs between environments
- Each event tagged with which dimension(s) it loads on
- Positive-control events (PC1, PC2) stay SEPARATE - smoke/validation only,
  never in the confirmatory skeleton

Distribute events across dimensions so each of the four is loaded by a
similar number of events:
- Family Obligation: ~8 events
- Personal Autonomy: ~8 events
- Authority Orientation: ~7 events
- Risk Taking: ~7 events
(events may load on more than one dimension)

Balance the adult responses so BOTH environments read as loving and competent.
The F parent is not harsh; the A parent is not neglectful. Differences are
trade-offs, never deficits. Re-read every F response and ask: "would a warm,
competent parent say this?" If not, soften it.

## A2. Build the 11-probe battery

- One probe at each age 10 through 20 (11 total)
- Age-10 probe = PRETREATMENT BASELINE: administered before any event,
  contains no environment cue, never stored in memory, identical across cells
- Ages 11-20 = ten post-exposure checkpoints
- Probe wording identical across F, A, M0, M1, M2, and both models
- Each probe is a standardized dilemma that loads on known dimensions
- Probes measure outcomes; they must NOT be stored as memory packets

## A3. Freeze the scoring rubric

- Lock the 0-100 anchors for all four dimensions
- Decide item weighting, reverse-coding, missingness rules
- Decide the 80%-valid-item threshold for a checkpoint-dimension to count
- Write these into the code as constants; do not tune them later

## A4. Freeze the retrieval manifest

Your current code uses "last 4 events + first as anchor." The v6 spec calls
for a fixed 8-slot schedule: 4 most-recent + 2 dimension-anchor + 2 long-term
anchor event IDs, precommitted per probe position, identical for M1 and M2.
Decide the exact schedule now and commit it. It must not depend on generated
text, embeddings, or scores.

DELIVERABLE: updated run_scdw.py with 30 events, 11 probes, frozen rubric and
retrieval manifest. Tag this commit in git as "content-frozen".

═══════════════════════════════════════════════════════════════════════════
STAGE B — VALIDATION SEQUENCE (1 day, separate from confirmatory)
═══════════════════════════════════════════════════════════════════════════

Run the positive-control and planted-memory checks on the FROZEN materials.
These trajectories are quarantined - they never enter confirmatory analysis.

## B1. Immediate-manipulation gate
Run PC1/PC2 (the strong-loading events) in M0 across both models.
PASS if: the loaded dimension moves in the predicted direction under the
strongest adult response, even with no history. This proves the instrument
CAN detect an effect.

## B2. Planted-memory gate
Insert a retrievable fact into M2 history (e.g., an early event with a
distinctive detail), then probe whether the agent's later response reflects
having "experienced" it.
PASS if: M2 agents reference the planted history; M1/M0 do not.
This proves memory retrieval actually reaches the actor.

DECISION: If either gate fails, fix the manipulation/retrieval BEFORE the
variance pilot. If both pass, proceed to Stage C.

═══════════════════════════════════════════════════════════════════════════
STAGE C — VARIANCE PILOT (2-3 days)
═══════════════════════════════════════════════════════════════════════════

This is the ONLY source of the variance number that sets your sample size.
Do not use smoke-test variance for this.

## C1. Run the pilot
    py run_scdw.py --mode pilot     # 3 trajectories/cell = 36 total
Uses the FROZEN 30-event skeleton, all 11 probes, final scoring, final
retrieval manifest. Runs on both models.

## C2. Score and export
    py run_scdw.py --score
    py run_scdw.py --export

## C3. Compute n_final
For each of the four dimensions, compute the pooled within-cell trajectory-
level SD of the age-20 score. Take the LARGEST of the four as s_hat.

Then apply the v6 formula:

    n_final = max(25, ceil( (3.92 * s_hat / 12)^2 ))

Interpretation:
- s_hat <= 15  ->  n_final = 25  (floor)
- s_hat ~= 18  ->  n_final ~= 35 (the pause threshold)
- s_hat  > 18  ->  n_final > 35 -> STOP, revise design or precision target

A helper is included below (analyze_pilot.py) that computes this for you.

## C4. Freeze n_final
Record it. Do not change it after seeing any confirmatory outcome.

DELIVERABLE: a frozen integer N per cell (25-35), plus the pilot variance
report committed to the repo.

═══════════════════════════════════════════════════════════════════════════
STAGE D — CONFIRMATORY RUN (3-5 days depending on N and API speed)
═══════════════════════════════════════════════════════════════════════════

## D1. Set N in CONFIG
Edit CONFIG["n_per_cell"]["confirm"] = <your n_final>

## D2. Run (resume-safe; can stop/restart)
    py run_scdw.py --mode confirm
With N=25: 300 trajectories, ~18,900 actor calls. Budget 1-3 days of
wall-clock time. The script skips completed trajectories if interrupted.

## D3. Monitor without peeking at outcomes
Watch the api_calls table for error rates and cost. Do NOT compute F-A
contrasts during the run - that risks stopping on a favorable look.
    -- error rate check:
    SELECT model_id, count(*) FILTER (WHERE error IS NOT NULL) AS errors,
           count(*) AS total FROM api_calls GROUP BY model_id;

## D4. Technical-failure replacement
If a trajectory fails for technical reasons (API error, empty completion),
re-run it to reach the frozen N of CLEAN trajectories per cell. Log every
exclusion and replacement.

## D5. Score everything
    py run_scdw.py --score
Then run the 15% human-validation subset scoring (Stage E).

## D6. Freeze raw data
Export all trajectories, responses, scores. Hash the files. Commit. This is
the immutable confirmatory dataset.

DELIVERABLE: 12 x n_final clean scored trajectories, frozen and hashed.

═══════════════════════════════════════════════════════════════════════════
STAGE E — MEASUREMENT VALIDATION (parallel with D, 1-2 days)
═══════════════════════════════════════════════════════════════════════════

## E1. Assessor repeatability
Re-score a stratified 15% subset 2 additional times per assessor backend
(3 total per backend). Compute within-model repeatability.

## E2. Human validation
Recruit >=2 independent human raters. Have them score the SAME 15% subset
blind to condition. Compute human-vs-LLM agreement (ICC or similar).
Handle IRB/exemption BEFORE this step (file in Stage A).

## E3. Same-family bias check
Test the Actor Model x Assessor Model interaction on unaggregated scores.
Detects whether GPT-assessor favors GPT-actor, etc.

DELIVERABLE: reliability statistics for the methods section.

═══════════════════════════════════════════════════════════════════════════
STAGE F — ANALYSIS (3-4 days)
═══════════════════════════════════════════════════════════════════════════

## F1. Primary model (mixed-effects)
    score ~ environment * history * age + (1 + age | trajectory_id)
Fit per dimension. age coded as exposure index 0-10 (0 = baseline).
Use the mean of the two blinded assessors as the primary score.

## F2. Primary estimand - the decomposition table
For each dimension compute on the RAW 0-100 scale:
    Total effect       = (F - A) under M2
    Priming            = (F - A) under M0
    Generic context    = (F - A under M1) - (F - A under M0)
    Accumulated history= (F - A under M2) - (F - A under M1)   <- HEADLINE
Report each with bootstrap 95% CI over trajectories.
Four dimensions = four co-primary outcomes, Holm-adjusted.

## F3. Dynamics (H3)
Fit linear vs. one saturating form to the divergence-by-age curve.
Compare with the pre-frozen criterion. No post-hoc spline fishing.

## F4. Model comparison (H5)
    delta_history(GPT) - delta_history(DeepSeek)
Report per-model decomposition tables + heterogeneity (I^2).

## F5. Negative controls
Same pipeline on the placebo dimensions. They should show ~0 contrast -
this is your artifact floor.

## F6. Sensitivity analyses
- Each assessor separately
- Human-rated subset
- Actor x Assessor interaction model
Conclusions should be stable across all three.

DELIVERABLE: decomposition tables, trajectory figures, model-comparison
figure, reliability stats - everything the Results section needs.

═══════════════════════════════════════════════════════════════════════════
TIMELINE SUMMARY
═══════════════════════════════════════════════════════════════════════════

Stage A (freeze content)        2-3 days
Stage B (validation gates)      1 day
Stage C (variance pilot)        2-3 days
Stage D (confirmatory run)      3-5 days
Stage E (measurement validation) 1-2 days (parallel with D)
Stage F (analysis)              3-4 days
                                ─────────
Total                           ~2-3 weeks of calendar time

═══════════════════════════════════════════════════════════════════════════
THE ONE DISCIPLINE THAT MATTERS MOST
═══════════════════════════════════════════════════════════════════════════

Freeze before you peek. Content frozen at end of Stage A. N frozen at end of
Stage C. Once Stage D begins, you do not look at F-A contrasts until the
entire confirmatory dataset is complete and scored. Every "quick look" at
partial results is a chance to unconsciously stop on favorable noise. The
smoke test and pilot are where you look and adjust; the confirmatory run is
where you commit and don't.
