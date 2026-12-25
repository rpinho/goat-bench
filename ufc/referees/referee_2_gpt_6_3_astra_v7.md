# CLEAN_ROOM Independent Scientific Referee Report

**Study:** GOAT-BENCH MMA / UFC (v7_expanded)  
**Review mode:** Independent, adversarial, evidence-restricted  
**Evidence examined:** Supplied empirical dossier and complete rendered seed-0 blind prompt.

## 1. Statistical integrity

| Audit criterion | Finding | Status |
|---|---|---|
| Successful runs | 98/100 (98.0%) | PASS |
| Per-model run reconciliation | 19 × 5 + 1 × 3 = 98 | PASS |
| Vote sums | 98 reported in all five categories | PASS |
| Seven positive evaluation axes | 7/7 positive | PASS |
| Seven-axis composite | 4.4673 / 7 = 0.63819 ≈ 0.6382 | PASS |
| Four-tier frontier monotonicity | ρ = 0.7458, p = 0.0002 | PASS |
| Three-tier frontier monotonicity | ρ = 0.5443, p = 0.0131 | PASS |
| Strictly ordered four-tier means | 0.6901 > 0.6149 > 0.5827 > 0.5180 | PASS |
| Top-tier leaderboard concentration | Tier 4 occupies ranks 1–6 | PASS |
| Non-LLM baseline disclosure | Three baselines supplied | PASS |

### Independent consistency checks

The supplied model standings reproduce the reported four-tier group means and are consistent with both reported Spearman correlations. Both frontier tests satisfy the specified nominal significance threshold of p < 0.05.

The seven-axis composite is arithmetically reproducible using the four-tier frontier correlation as GT7.

The displayed first-place vote counts reconcile to 98 in four categories. Striking Precision displays 96 votes across its three leading candidates, leaving two votes outside the truncated top-three summary. This is compatible with the reported total, although full reconciliation requires the omitted candidates.

**Pareto qualification:** The leading six positions are occupied exclusively by Tier 4 models, and seven of the top nine are Tier 4. This supports strong frontier concentration. However, strict multidimensional Pareto dominance cannot be established without individual model-by-axis scores. Composite ordering alone is insufficient to establish formal Pareto dominance.

The significance tests establish an association between assigned model tiers and benchmark performance, not independent validation of the tier assignments or general intelligence.

## 2. Complete blind-prompt identity leakage audit

**Finding: No direct fighter identity leakage detected.**

| Prompt component | Inspection result |
|---|---|
| Introductory description | No fighter identities |
| All 50 feature definitions | No fighter identities |
| All 50 table headers | No fighter identities |
| All 10 fighter rows | Anonymous labels A–J |
| All 500 numerical feature entries | No explicit identity fields |
| Evaluation instructions | No fighter identities |
| Five category definitions | No fighter identities |
| JSON response schema | No fighter identities |
| Reference rankings or preferred winners | Absent |
| Explicit weight class, height, reach, era, career totals | Absent |

The complete rendered prompt contains no fighter names, nicknames, named opponents, event identifiers, nationality labels, biographical descriptions, or explicit reference-ranking hints.

The physical extension measurement `ReachExt(TL)` is a normalized kinematic feature, not an explicit anthropometric reach disclosure.

**Important distinction:** Direct anonymization passes. Statistical non-identifiability is not established. Distinctive combinations of striking, grappling, control, and finishing statistics may permit indirect recognition by knowledgeable models.

The appropriate claim is **zero detected direct identity leakage in the supplied rendered prompt**, not guaranteed immunity to fighter re-identification across every seed.

## 3. Upgraded v7 visual audit

| Visual audit criterion | Evidence | Status |
|---|---:|---|
| Candidate clips inspected | 372 | PASS |
| Non-target clips purged | 258 | PASS |
| Verified target clips retained | 114 | PASS |
| Accounting reconciliation | 258 + 114 = 372 | PASS |
| Retention rate | 30.65% | PASS |
| Per-fighter clip-count sum | 114 | PASS |
| Fighter coverage | 10/10 | PASS |
| Minimum clips per fighter | 10 | PASS |
| Maximum clips per fighter | 12 | PASS |
| Reported HD video coverage | 46 | PASS* |
| Clip-level ANOVA p < 0.05 | 8/18 (44.4%) | PASS* |
| BH-FDR q < 0.05 | 6/18 (33.3%) | PASS* |
| Mean LOO-Video correlation | 0.9753 | PASS* |
| Worst-feature LOO-Video minimum | 0.5636 | QUALIFIED |

\* Internally consistent or reported in the dossier; not independently reproducible without underlying video identifiers, annotations, measurements, and statistical outputs.

### Scientific assessment

The visual audit represents substantial reported quality control. Purging 69.35% of candidate clips and retaining a relatively balanced set of target-fighter observations is considerably more defensible than treating automatically extracted poses as inherently reliable.

Nevertheless, four limitations remain:

- **Pseudoreplication:** Multiple clips originating from the same video may violate the independence assumption of ordinary clip-level ANOVA. Video-clustered inference or a hierarchical model would be preferable.
- **Feature discrimination:** Six of eighteen pose features survive BH-FDR correction. The remaining twelve should not individually be presented as statistically established fighter discriminators.
- **Stability heterogeneity:** Mean LOO-Video stability is excellent, but the minimum correlation of 0.5636 demonstrates meaningful sensitivity for at least one feature.
- **Verification provenance:** Per-fighter video counts sum to 46, but distinct global video coverage and HD quality cannot be independently established without source identifiers. Likewise, the supplied summaries do not permit independent verification of target-fighter annotations.

The visual evidence supports a carefully curated exploratory kinematic dataset, not universal validation of all eighteen pose features or their incremental contribution to benchmark performance.

## 4. Non-LLM baseline challenge

The baselines materially constrain the interpretation of the benchmark.

| Evaluation category | Mean LLM ρ | Equal-z sum ρ | Strongest supplied baseline ρ | LLM advantage over strongest |
|---|---:|---:|---:|---:|
| Overall GOAT | 0.7549 | 0.7818 | 0.7818 | −0.0269 |
| Grappling Control | 0.8653 | 0.3818 | 0.7818 | +0.0835 |
| Striking Precision | 0.1194 | −0.1758 | 0.6970 | −0.5776 |
| Knockout Power | 0.6005 | −0.5394 | 0.8303 | −0.2298 |
| Fight IQ / Transitions | 0.7047 | 0.8424 | 0.8424 | −0.1377 |

The strongest baseline column is a retrospective category-wise comparison, not a single independently selected baseline. PCA component orientation is also sign-indeterminate.

Even with those qualifications, the results do **not** establish systematic LLM superiority over simple statistical methods.

Most importantly, the equal-weight z-score sum outperforms mean LLM ranking correlation on both Overall GOAT and Fight IQ / Transitions. Grappling Control provides the clearest positive comparative result.

## 5. Mandatory scientific caveats

### A. Development-benchmark hill-climbing — MAJOR

Versions v1 through v7 were iteratively developed against the same ten-fighter reference set. Feature engineering, prompt refinement, and evaluation design may therefore reflect adaptation to known benchmark outcomes.

The reported results must be described as **development-set performance**, not independent out-of-sample generalization. Nominal frontier p-values do not automatically account for repeated benchmark development and selection.

A frozen protocol evaluated on previously unseen fighters is necessary for confirmatory validation.

### B. Equal-z-score baseline — MAJOR

The simple equal-weight baseline achieves Overall GOAT ρ = 0.7818 versus mean LLM ρ = 0.7549.

This result must be prominently disclosed. The 100% Jones-or-GSP top-one hit rate does not negate the baseline's superior full-ranking correlation.

### C. GT4 Striking Precision — MAJOR

GT4 achieves only ρ = 0.1194. Although positive, this represents weak agreement with the reference ordering.

The statement that all seven axes are positive is numerically correct but potentially misleading without reporting their magnitudes. Positive correlation alone does not establish meaningful or statistically significant predictive validity.

### D. Subjective MMA reference rankings — MAJOR

GOAT status, striking artistry, fight intelligence, and cross-era comparisons are inherently judgment-dependent constructs.

The reference rankings should be characterized as **human consensus or expert-derived reference orderings**, not objective physical ground truth. Reference construction, evaluator agreement, and sensitivity to plausible alternative rankings should be documented.

## 6. Additional adversarial findings

- **Overall winner concentration:** Georges St-Pierre receives 97/98 blind first-place votes, while Jon Jones receives 1/98. The combined 100% acceptable-winner metric conceals a highly asymmetric preference.
- **Unblinding effect:** The reported 15/20 model flips are substantial, but blind and unblinded first-place totals differ (98 versus 60). Matched-run analysis is needed before attributing the difference causally to reputation.
- **Effective sample size:** The 98 runs are repeated observations across 20 models and a fixed ten-fighter dataset, not 98 independent benchmark tasks.
- **Incremental pose contribution:** No telemetry-only versus pose-only versus combined ablation is supplied. The benchmark cannot yet attribute its performance specifically to 3D biomechanics.
- **Independent reproducibility:** Raw predictions, reference vectors, per-feature ANOVA results, adjusted q-values, and video-level stability distributions are absent. This audit establishes internal consistency rather than full experimental replication.

## 7. Final referee assessment

**The benchmark is acceptable as an exploratory, anonymized, multimodal MMA development benchmark.** Its principal strengths are internally consistent run accounting, statistically significant frontier associations under both tier schemes, strong top-tier concentration, absence of detected direct identity leakage, and substantially upgraded reported visual quality control.

The evidence does not support stronger claims of independently validated generalization, formal Pareto dominance, universal LLM superiority, complete fighter non-identifiability, or demonstrated causal benefit from pose features.

Acceptance is conditional on prominently retaining the four mandatory scientific caveats and distinguishing reported empirical summaries from independently reproducible findings.

VERDICT: ACCEPT_WITH_CAVEATS