# Independent clean-room referee report — GOAT-BENCH v21_clean

**Recommendation: Accept with minor caveats.**

I independently audited all 12 supplied release files using Python 3, without relying on the original evaluation scripts or external data. The principal numerical results reproduce, including the headline seven-axis composite of **+0.4364**.

I found one percentage-rounding error, residual interpretive terminology in the supposedly neutral prompt, and several limitations on independent verification. None changes the recomputed headline score.

## 1. Numerical reproducibility

| Audit item | Independent result | Status |
|---|---:|---|
| Original v16 clips | 151 | PASS |
| Retained clips | 116 | PASS |
| Purged clips | 35 | PASS |
| Canonical source videos | 81 | PASS |
| Per-clip feature values | 2,088 | PASS |
| Recomputed pose means | 180/180 | PASS |
| Clip-level ANOVA, p < 0.05 | 10/18 | PASS |
| Clip-level BH-FDR, q < 0.05 | 6/18 | PASS |
| Video-level ANOVA, p < 0.05 | 8/18 | PASS |
| Video-level BH-FDR, q < 0.05 | 7/18 | PASS |
| Rendered prompt cells | 670/670 | PASS |
| Zidane N/A cells | 10 | PASS |
| Unique StatsBomb matches | 731 | PASS |
| Player-match appearances | 1,011 | PASS |
| Reported player events | 209,668 | PASS¹ |
| Valid arena rankings | 500/500 | PASS |
| Seven aggregate axes | 7/7 | PASS |
| Non-LLM baseline correlations | 15/15 | PASS |
| Eight-player sensitivity correlations | 5/5 | PASS |
| First-place vote distributions | 5/5 | PASS |
| Both GT-7 tier schemas | 2/2 | PASS |

¹ Recomputed from the per-player event totals in `open_data_audit_v18.json`. Individual event records are absent from the release.

### 1.1 Complete independent ANOVA recomputation

I calculated one-way ANOVA directly from the per-clip matrix, using degrees of freedom (9, 106) at clip level and (9, 71) after averaging clips within each canonical source video. I independently calculated F-distribution probabilities and applied Benjamini–Hochberg correction separately to each family of 18 tests.

| Feature | F clip | p clip | q clip | F video | p video | q video |
|---|---:|---:|---:|---:|---:|---:|
| WristElev | 4.9047 | .000017 | .000304 | 3.4731 | .001334 | .024008 |
| ElbowElev | 3.5101 | .000776 | .005392 | 2.4821 | .015893 | .040867 |
| ArmSpan | 1.9733 | .049496 | .088643 | 1.4188 | .196590 | .294886 |
| HeadUp | 3.1337 | .002194 | .007900 | 2.1008 | .040593 | .091333 |
| ShRoll | 2.7726 | .005912 | .017737 | 2.7805 | .007548 | .029441 |
| AxialTwist | .8112 | .606911 | .639839 | 1.0483 | .411350 | .435547 |
| CurvTrunk | 1.1204 | .354948 | .425938 | 1.3074 | .248592 | .344204 |
| TrunkLean | 1.6427 | .112427 | .168641 | 1.6985 | .105372 | .189670 |
| ArmLegVel | 1.1526 | .333092 | .425938 | 1.2056 | .305408 | .345531 |
| Surge | 2.1401 | .032178 | .072400 | 2.5578 | .013163 | .039488 |
| HipYaw | .9028 | .525747 | .591465 | .9620 | .478519 | .478519 |
| FootBurst | 2.2484 | .024218 | .062275 | 2.7484 | .008178 | .029441 |
| KneeExt | 3.3530 | .001198 | .005392 | 3.1435 | .003040 | .027359 |
| Cadence | .7749 | .639839 | .639839 | 1.2027 | .307138 | .345531 |
| StepAmp | 1.9379 | .054171 | .088643 | 1.4736 | .174586 | .285685 |
| FootBias | 1.2478 | .274296 | .379795 | 1.2374 | .286678 | .345531 |
| BallProx | 2.0036 | .045811 | .088643 | 1.7103 | .102550 | .189670 |
| DefPress | 3.3875 | .001089 | .005392 | 2.7999 | .007188 | .029441 |

**All 108 F, p and q entries match at published precision.** I additionally reproduced all 18 clip-level eta-squared values and all 36 Kruskal–Wallis H and p entries.

### 1.2 Visual audit ledger

The ledger contains 261 candidate records, of which exactly 151 belong to the original v16 corpus.

| Player | Retained | Purged | Videos |
|---|---:|---:|---:|
| Messi | 11 | 4 | 10 |
| Pelé | 6 | 1 | 3 |
| Maradona | 8 | 3 | 8 |
| Cristiano Ronaldo | 15 | 1 | 11 |
| Zidane | 11 | 5 | 6 |
| Ronaldo Nazário | 15 | 0 | 8 |
| Ronaldinho | 14 | 2 | 10 |
| Neymar | 14 | 1 | 10 |
| Mbappé | 12 | 9 | 8 |
| Lamine Yamal | 10 | 9 | 7 |
| **Total** | **116** | **35** | **81** |

All retained identifiers match the feature matrix and manifest. All 35 purge reasons agree across files. The 81 source filenames correspond one-to-one with 81 recorded video hashes.

| Retained-clip check | Result |
|---|---:|
| Readable shirt-name conflicts | 0 |
| Recorded jersey-number conflicts | 0 |
| Recorded off-target skeletons | 0 |
| Unreadable shirt names | 95 |
| Unreadable jersey numbers | 49 |
| Both name and number unreadable | 49 |

**Important qualification.** All 35 subsequently purged clips also passed the original recorded VLM pass, number-conflict and skeleton checks. This demonstrates why the additional visual review was necessary.

The contact sheets and underlying footage are absent. I can certify the ledger's internal consistency, but cannot independently certify every retained player's visual identity.

## 2. Prompt, anonymity and provenance

### 2.1 Exact rendered prompt

The supplied seed `2026122521` reproduces the alias permutation. All 67 column definitions and table columns align with the feature data.

- **660/660 numerical cells match exactly** at the displayed two-decimal precision.
- **10/10 missing cells match**, exclusively belonging to Zidane's undefined shot statistics.
- All 49 event-feature definitions match the event JSON.
- The stated 116 clips, 81 videos, 731 matches, 209,668 events and coverage ranges are correct.
- The no-optical/GPS qualification is present.
- No explicit player names, teams, career totals, player-specific match counts or direct identifying metadata appear in the rendered table.

One reproducibility detail should be documented. Exact prompt reconstruction requires rounding player pose means to four decimals before population-standardizing each feature. Using the unrounded means changes three displayed cells. I reproduced all 180 stored pose means using sequential floating-point summation followed by four-decimal rounding.

### 2.2 Residual interpretive terminology — minor failure

The absolute neutrality claim in `v21_scientific_claim.md`, line 26, is too strong.

Two conspicuous examples remain in `exact_rendered_prompt_v21.txt`:

| Line | Existing column | Suggested neutral replacement |
|---|---|---|
| 32 | `ExplosiveSprintCarriesPer90` | `Carries15YdAt6YdPerSPer90` |
| 57 | `PassVisionReachP90Yd` | `CompletedPassLengthP90Yd` |

`ExplosiveLongCarryRate` and `UnforcedErrorRatePer100` also contain interpretation beyond the underlying measurements.

The accompanying definitions are substantially descriptive. Nevertheless, the column names themselves are visible to the models and can prime sprint or vision judgments. I cannot certify **zero interpretive framing**.

Renaming these features in a future prompt would constitute a changed experimental condition. The existing results should remain associated with the exact prompt actually evaluated.

### 2.3 Structural identity leakage

The disclosed structural outlier calculation reproduces exactly.

| Player | Event features with \|z\| ≥ 2 |
|---|---:|
| Zidane | 11 |
| Ronaldo Nazário | 11 |
| Cristiano Ronaldo | 3 |
| Pelé | 2 |
| Maradona | 1 |
| **Total** | **28** |

Zidane and R9 account for **22/28 = 78.57%**, correctly reported as 78.6%.

The explicit statement that identity recovery was never directly tested is scientifically appropriate. Direct identifiers are absent from the supplied prompt, while indirect re-identification remains plausible.

### 2.4 StatsBomb provenance

I independently reconstructed the union of all ten player match-ID lists and checked the reverse mapping against every match entry.

| Check | Result |
|---|---:|
| Unique match IDs | 731 |
| Player-match appearances | 1,011 |
| Sum of player event counts | 209,668 |
| Zidane match IDs | `[68319]` |
| R9 match IDs | `[68319]` |
| Zidane events | 257 |
| R9 events | 87 |
| Implied non-penalty shots | 0 and 1 |

The shared match metadata agrees with the claim document, including Real Madrid versus Barcelona on 2005-11-19. The recorded source commit agrees across provenance files.

The release supports aggregate provenance verification. Independent validation of the event extraction, shot classifications and source-repository completeness would require the underlying event files.

## 3. Arena and scoreboard recomputation

I reconstructed the scores directly from the decoded ranking arrays and reference rankings, ignoring cached correlations during calculation.

All 20 model identifiers have exactly five successful runs covering seeds `2026122521` through `2026122525`. Every one of the 500 category rankings is a complete permutation of the ten players.

All 200 supplied winner explanations containing player aliases agree with the corresponding decoded winners under the reconstructed seed permutations.

### 3.1 Seven-axis results

| Axis | Independent calculation | Published | Status |
|---|---:|---:|---|
| GT-1 Overall GOAT | +0.509242424 | +0.5092 | PASS |
| GT-2 Mount Rushmore | +0.395833333 | +0.3958 | PASS |
| GT-3 Magic & Flair | +0.329696970 | +0.3297 | PASS |
| GT-4 Close Dribbling | +0.694060606 | +0.6941 | PASS |
| GT-5 Speed & Power | +0.084363636 | +0.0844 | PASS |
| GT-6 Ice-Cold Control | +0.462666667 | +0.4627 | PASS |
| GT-7 Frontier Trend | +0.578962685 | +0.5790 | PASS |
| **Composite** | **+0.436403760** | **+0.4364** | **PASS** |

Messi's overall first-place frequency is 61/100, his mean rank is 1.57, and mean overall Spearman correlation is +0.408484848.

All seven aggregate axes are strictly positive.

### 3.2 Exhaustive first-place distributions

| Player | Overall | Dribbling | Flair | Speed | Control |
|---|---:|---:|---:|---:|---:|
| Messi | 61 | 81 | 8 | 0 | 76 |
| Pelé | 27 | 1 | 1 | 0 | 0 |
| Maradona | 5 | 11 | 32 | 83 | 0 |
| Cristiano Ronaldo | 1 | 1 | 0 | 13 | 1 |
| Ronaldo Nazário | 0 | 0 | 8 | 0 | 0 |
| Zidane | 0 | 0 | 0 | 0 | 21 |
| Ronaldinho | 6 | 4 | 51 | 1 | 2 |
| Neymar | 0 | 2 | 0 | 1 | 0 |
| Mbappé | 0 | 0 | 0 | 0 | 0 |
| Lamine Yamal | 0 | 0 | 0 | 2 | 0 |
| **Total** | **100** | **100** | **100** | **100** | **100** |

All five published vote dictionaries match, including their complete sets of nonzero entries. All 50 category-specific mean ranks and the consensus ordering also reproduce.

### 3.3 Non-LLM baselines

I independently constructed equal-weight standardized-feature sums and calculated the first principal component using power iteration on the standardized player matrix, assigning zero to missing standardized values. PCA orientation is arbitrary, so both signs were evaluated.

| Category | LLM mean | Equal Z | PC1 (+) | PC1 (−) |
|---|---:|---:|---:|---:|
| Overall GOAT | **+.4085** | +.3818 | +.3576 | −.3576 |
| Close Dribbling | +.6941 | **+.7576** | +.2970 | −.2970 |
| Magic & Flair | +.3297 | +.2121 | −.4545 | **+.4545** |
| Speed & Power | +.0844 | +.0182 | **+.1879** | −.1879 |
| Ice-Cold Control | **+.4627** | +.2000 | −.0424 | +.0424 |

**All 15 baseline correlations reproduce. All five bolded winners are correct.**

The disclosure concerning optimistic post-hoc PCA sign selection is appropriate. The LLM mean leads two of the five comparisons.

### 3.4 Eight-player post-hoc sensitivity

I removed Zidane and R9 from each existing prediction and its corresponding reference ordering, then recomputed ranks over eight players.

| Category | Original 10 | Remaining 8 | Change |
|---|---:|---:|---:|
| Overall | +.4085 | +.6255 | +.2170 |
| Dribbling | +.6941 | +.7148 | +.0207 |
| Magic & Flair | +.3297 | +.6040 | +.2744 |
| Speed & Power | +.0844 | +.0924 | +.0080 |
| Ice-Cold Control | +.4627 | +.4186 | −.0441 |

All five sensitivity results reproduce. The distinction between retrospective reranking and a fresh eight-player experiment is correctly recorded in the scoreboard.

### 3.5 GT-7 frontier analysis

I recomputed each model's six-axis composite, assigned both published tier mappings, and calculated Spearman correlation with average ranks for ties.

| Schema | Independent ρ | Published p | Independent asymptotic p | Exact permutation p |
|---|---:|---:|---:|---:|
| v21 four-tier | +.578963 | .0075 | .007478 | .008655 |
| Legacy three-tier | +.474787 | .0344 | .034400 | .035218 |

The exact two-sided permutation calculations preserve the tier sizes and account for tied tier ranks. Both remain below 0.05 under the exchangeability assumption.

| Tier | Models | Recomputed six-axis mean |
|---|---:|---:|
| T4 | 7 | +.476638 |
| T3 | 6 | +.424419 |
| T2 | 4 | +.345556 |
| T1 | 3 | +.329226 |

The monotonic ordering and all published tier means reproduce.

Substituting the legacy GT-7 correlation into the seven-axis composite gives **+0.4215**.

The reported significance is nominal. Post-hoc tier selection, related model families and shared evaluation conditions limit a confirmatory interpretation. The published caveat is valuable, though the claim document should explicitly label these p-values as exploratory.

## 4. Scientific claim audit

I checked the numerical statements throughout `v21_scientific_claim.md` against the independent calculations and supporting file contents.

| Disclosure or claim | Assessment |
|---|---|
| Development-benchmark tuning history disclosed prominently | PASS |
| Single-match Zidane and R9 coverage in Section 1 | PASS |
| Headline score and all seven axes | PASS |
| Clip counts, purge breakdown and ANOVA counts | PASS |
| StatsBomb counts and shared-match metadata | PASS |
| All five sensitivity results | PASS |
| Baseline values and bolding | PASS |
| Structural outlier concentration | PASS |
| Four-tier versus legacy three-tier disclosure | PASS |
| Event-derived carry-speed limitation | PASS |
| Identity recovery explicitly untested | PASS |
| No local paths or internal credit notes in claim document | PASS |
| Strictly neutral prompt terminology | **MINOR FAILURE** |
| Zero numerical formatting errors | **MINOR FAILURE** |

### Corrections recommended before publication

**1. Correct the GT-2 percentage, line 14.**

There are exactly 255 successful overlaps across 400 possible positions.

\[
\frac{255}{400}\times100=63.75\%.
\]

The document reports `63.7%`. Conventional decimal rounding to one place gives **63.8%**. Reporting **63.75%** avoids ambiguity entirely. The GT-2 score itself is correct.

**2. Replace “Full Precision” in the results-table heading.**

The displayed numbers are rounded to four decimal places. The scoreboard also stores rounded aggregate values. The underlying rankings permit higher-precision reconstruction.

I found six model-category means in the arena standings that differ by 0.0001 from direct full-precision recomputation because the standings average previously rounded run correlations. Twelve cached run-level category averages exhibit the same intermediate-rounding effect. The final seven-axis scoreboard reproduces correctly from the original ranking arrays.

**3. Narrow the absolute neutrality claim.**

The event definitions are predominantly geometric and statistical, but the remaining sprint and vision labels prevent certification of complete interpretive neutrality.

**4. Clarify the scope of reproducibility.**

The supplied package establishes reproducibility from released feature values and decoded rankings onward. The following upstream claims remain independently unverified within this clean room:

- Visual identity adjudication against the original footage and ten contact sheets.
- Pose extraction from source video frames.
- Event extraction from the original StatsBomb event records.
- Independent replication-worker correlations, because the second worker's complete rankings are absent.
- Original provider responses and complete rendered prompts for the other four seeds.

The claim document itself contains no local filesystem paths or internal credit notes. The broader package does contain a `/tmp` execution-directory field in the arena JSON and worker identifiers in the reference-ranking disclosure.

## 5. Scientific assessment

The release supports the following central scientific conclusion:

> On this iteratively refined ten-player development benchmark, 100 valid model evaluations achieve a reproducible seven-axis agreement score of +0.4364 against the published subjective reference rankings.

The evidence also establishes weak Speed & Power agreement, substantial sensitivity to sparse event coverage, and mixed performance against simple statistical baselines.

The strongest remaining scientific limitation is construct validity. Reproducible agreement with subjective reference rankings does not establish accurate measurement of underlying football ability, successful identity concealment, or generalization to unseen players. The document already acknowledges much of this distinction.

The remaining defects are sufficiently limited to warrant acceptance with minor caveats. I found no material arithmetic error invalidating the headline result, ANOVA conclusions, baseline comparisons or tier-correlation calculations.

VERDICT: ACCEPT_WITH_MINOR_CAVEATS