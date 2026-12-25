# Referee report: GOAT-BENCH MMA / UFC (v7_expanded)

**Scope:** I recomputed what the dossier and the printed prompt allow. I did not have the raw runs, video clips, reference rankings or code, so items marked "as reported" are not independently verified.

## 1. Statistical integrity: passes, with a baseline problem

**Reproduced**
- **Runs:** per-model seeds sum to 98 of 100, and DeepSeek V4.1 Flash accounts for both missing runs (3/5). All five category vote sums are 98.
- **Composite:** the 7-axis mean is 0.6382. The GT-1 and GT-2 formulas and the 4-tier means all reproduce.
- **4-tier monotonicity:** rho = 0.7458, p = 0.00016 (permutation p ≈ 0.0003). Tier means rise in order: 0.518, 0.583, 0.615, 0.690. The worst leave-one-model-out p is 0.0006.
- **3-tier monotonicity:** rho = 0.5443, p = 0.013. Tier means are 0.518, 0.621, 0.679. This result is fragile: dropping either Llama 4 Scout alone or both Llama models moves p to about 0.04.
- **Top-tier ordering:** tier-4 models hold ranks 1–6 and 9. Gemini 3.1 Pro (tier 2) and Claude Sonnet 5.6 (tier 3) rank above GPT-6.2 Astra (tier 4), so the ordering is strong but not strict.

**Concerns**
- **Baselines beat the LLM mean on four of five categories.** The study's expected caveat names only overall GOAT, which understates this.

| Category | LLM mean rho | Best listed baseline | LLM ahead? |
|---|---:|---:|---|
| Overall GOAT | 0.7549 | 0.7818 (equal z-sum) | No |
| Grappling | 0.8653 | 0.7818 (PC1+) | **Yes** |
| Striking precision | 0.1194 | 0.697 (PC1−) | No |
| Knockout power | 0.6005 | 0.8303 (PC1−) | No |
| Fight IQ | 0.7047 | 0.8424 (equal z-sum) | No |

- PC1's sign is chosen after the fact, so the striking and knockout comparisons favour the baseline. The equal z-sum has no such freedom, and it still wins on overall GOAT and fight IQ.
- **GT-1 is lenient.** Hit@1 counts either Jones or GSP, and the split is 0.01 versus 0.99. Scoring Jones only would cut GT-1 from 0.877 to about 0.382, and the composite from 0.638 to about 0.567.
- **GT-7 is not a task skill.** It is a cross-model correlation averaged into the composite. The six-axis mean without it is 0.620.
- **The two tier schemes are not nested.** Grok 4.7 is tier 3 of 4 but tier 3 of 3, while three tier-4 models are only tier 2 of 3. The assignment rule needs to be stated and shown to predate the scores.
- **Effective sample size is small.** All category correlations rest on 10 fighters, where two-sided p < 0.05 needs |rho| of about 0.65. The 98 runs are repeated reads of one table, not independent evidence.

## 2. Identity leakage: no direct leak found

- I read the whole prompt: header, 50 definitions, 10 × 50 table, instructions and schema. It contains no fighter names, nicknames, dates, opponents, weight classes, physical measurements or records.
- The table is complete, and its columns are correctly standardized (mean ≈ 0, SD ≈ 1).
- **Indirect re-identification remains possible.** Distinctive knockdown, takedown and leg-kick profiles could let a model guess identities. The dossier reports no probe asking models to name the fighters.
- The blind-to-unblinded shift is partial evidence against recall. GSP takes 97 of 98 blind first-place votes, Jones takes 42 of 60 unblinded, and 15 of 20 models flip.
- **One prompt statement is inaccurate.** It claims "NO pre-computed composite score", but `DualBal` and `DistAccXDef` are engineered products. It should say "no overall composite score".
- Twenty feature pairs correlate above |r| = 0.9, so there are far fewer than 50 independent signals, and the equal z-sum implicitly overweights the duplicated ones.

## 3. Visual audit: adequate, modest signal

- Counts reconcile: 114 kept + 258 purged = 372. Per-fighter clips sum to 114 (range 10–12), and videos sum to 46 (range 3–7).
- As reported, 8/18 pose features pass ANOVA at p < 0.05 and 6/18 pass BH-FDR. **Twelve of 18 pose features therefore do not reliably separate fighters after correction**, yet all 18 are in the prompt.
- Clips from the same video are not independent, so clip-level ANOVA p-values are probably too optimistic. A video-level or mixed-effects test is needed.
- Mean leave-one-video-out rho is strong at 0.9753, but the worst feature falls to 0.5636.
- The 69% purge rate calls for published exclusion criteria, and for confirmation that reviewers did not see downstream scores.
- Camera angle, era and opponent may be confounded with fighter identity. Monocular pose depth is also approximate.

## 4. Caveats that must be disclosed

1. v1→v7 was developed against the same 10-fighter reference set. The scores are development-set results, with no held-out validation.
2. The equal z-score sum beats the LLM mean on overall GOAT **and fight IQ**. PC1− also beats it on striking and knockout power.
3. GT-4 striking precision (rho = 0.1194) is effectively a null result. "All 7 positive" must not be presented as success on all seven axes.
4. The reference rankings are subjective MMA consensus, not objective ground truth.
5. GT-1 accepts either Jones or GSP, and blind models almost never choose Jones.
6. Twelve of 18 pose features fail FDR, and clips are clustered within videos.
7. Indirect re-identification was not tested, based on the dossier.
8. The 3-tier trend depends noticeably on the weakest models.

**Claims not supported:** that LLMs generally outperform simple baselines, that the benchmark generalizes beyond these 10 fighters, or that it establishes who the true GOAT is.

## Decision

The reported arithmetic is sound, the 4-tier trend is robust, and I found no direct identity leak. The weaknesses limit interpretation but do not invalidate the study as a development benchmark. Acceptance is conditional on disclosing the caveats above, especially the full baseline comparison.

VERDICT: ACCEPT_WITH_CAVEATS