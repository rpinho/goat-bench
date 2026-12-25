# Referee report: GOAT-BENCH v21_clean

**Bottom line:** every number in `v21_scientific_claim.md` that can be recomputed from the package reproduces, and I found no typos. The caveats below concern how strong the evidence is, not the arithmetic. The most important one is that the "0 VLM conflicts" certification carries almost no weight.

I recomputed with my own scripts and did not modify the bundle.

## 1. Numerical reproducibility

| Check | Result |
|---|---|
| Clips and videos | 116 unique clips and 81 videos (81 distinct MD5s); per-player counts match in all files ✅ |
| Player means (180) | Maximum deviation 5e-5, which is rounding ✅ |
| Clip-level ANOVA | 10/18 at `p < 0.05`, 6/18 after BH-FDR ✅ |
| Video-level ANOVA (`n = 81`) | 8/18 at `p < 0.05`, **7/18** after BH-FDR ✅ |
| ANOVA tables | All `F`, `p`, `q`, η² and Kruskal values match to rounding ✅ |
| Ledger | 151 = 116 kept + 35 purged; purge reasons match the manifest; per-player purge counts match the claim ✅ |
| Retained-clip conflicts | 0 number, 0 skeleton; all 21 readable shirt names match the target player ✅ |
| Prompt table | 660/660 numeric cells match exactly, plus 10 Zidane `N/A` cells ✅ |
| Prompt definitions | All 67 present and in order; the 49 event definitions match the JSON; no player, team or league names ✅ |
| StatsBomb manifest | 731 unique matches, 1,011 appearances; Zidane = R9 = `[68319]` (2005-11-19) ✅ |
| StatsBomb events | Per-player totals sum to 209,668; Zidane 257, R9 87 ✅ |
| Outliers | Zidane 11 + R9 11 = 22 of 28 event `\|z\| >= 2` ✅ |
| Runs | 100 unique model × seed pairs; all 500 rankings are valid permutations ✅ |
| First-place votes | All 5 tables match and sum to 100 ✅ |
| Baselines | All 15 correlations match ✅ |

**Axes**

| Axis | Recomputed | Claimed |
|---|---:|---:|
| GT-1 | 0.50924 | 0.5092 |
| GT-2 | 0.39583 | 0.3958 |
| GT-3 | 0.32970 | 0.3297 |
| GT-4 | 0.69406 | 0.6941 |
| GT-5 | 0.08436 | 0.0844 |
| GT-6 | 0.46267 | 0.4627 |
| GT-7, 4-tier | 0.57896 (`p = 0.00748`) | 0.5790 (`p = 0.0075`) |
| GT-7, legacy 3-tier | 0.47479 (`p = 0.0344`) | 0.4748 (`p = 0.0344`) |
| **Composite** | **0.43640** | **0.4364** |

- **Tier means:** all four match. My permutation tests gave similar GT-7 p-values, about 0.009 (4-tier) and 0.035 (3-tier).
- **8-player sensitivity:** 0.6255, 0.6040, 0.7148, 0.0924 and 0.4186 all match.
- **Alias check:** player labels cited in the models' reasons map to one consistent player per seed in all five seeds. No reason names a real player.

## 2. Disclosure audit

These required disclosures are present and accurate:
- Development-benchmark tuning (`v16 -> v21`) and the `N = 1` status of Zidane and R9, both in Section 1.
- The post-hoc 4-tier schema alongside the legacy 3-tier result.
- Carry-speed proxies rather than GPS or optical speed.
- Baseline bolding, which is correct in all five rows, including the three where a baseline beats the LLMs.
- "Identity recovery was not directly tested."
- No local paths or credit notes in the claim document.

## 3. Caveats

1. **The VLM conflict flags have no demonstrated detection power.**
   - All 151 `v16` clips, including all 35 later purged, were recorded as `pass = True` and `number_conflict = False`.
   - That includes clips where the VLM itself read `CASADO`, `OLMO` and `LAUTARO` on supposed Lamine Yamal clips. "0 conflicts" was therefore already true of the flags before the purge.
   - Purity rests on the contact-sheet review, and those sheets are not in the bundle.
   - 49 of the 116 retained clips (42%) have neither a readable number nor a readable name. Six of those come from videos that also produced a purged clip.
   - The claim's "not 100% forensic" wording is honest, but it should state these facts.

2. **Some column names are not neutral.** The definitions are, but models also see `ExplosiveSprintCarriesPer90`, `ExplosiveLongCarryRate` and `PassVisionReachP90Yd`. "Explosive" also appears in the `speed_power` task wording. The neutrality claim should be limited to definitions, or the columns renamed.

3. **The prompt header leaks some structure.** It gives "1 to 602 matches per player", while the claim says the features exclude match counts. That is literally true, but the range hints at who is in the pool. Pitch-location features also act as position proxies. Neither is listed among the disclosed channels.

4. **The composite depends on the new tier schema.** With legacy GT-7 it is **+0.4215**, and without GT-7 it is **+0.4126**. Only the GT-7 change is disclosed, not its effect on the headline.

5. **Uncertainty is understated.**
   - The table has a "Notes / Uncertainty" column but no intervals.
   - Resampling models gives GT-5 a 95% interval of about [0.02, 0.14], and 7 of 20 models score at or below zero.
   - All runs share the same 10 players, so "strictly positive" on GT-5 is not evidence of real signal.
   - GT-7 also treats models from the same lab as independent.

6. **Two CR7 clips probably overlap.** `ronaldo_v12_1_s10` and `_s11` start 1.52 s apart and are 50 frames long, so they overlap at 25 or 30 fps. Dropping either reduces the clip-level count from 10/18 to 8/18. The FDR count (6/18) and both video-level counts do not change.

**Not verifiable from this package:**
- The video frames and contact sheets.
- The raw StatsBomb events behind the 49 event features.
- The raw LLM responses, and the prompts for the other four seeds.
- The second set of reference rankings behind the 0.95–0.99 agreement figures.

## 4. Verdict

The release is numerically sound and candid about its main limitations. None of the caveats changes a reported number or overturns the claim, which is limited to a development-benchmark score. I recommend text edits for caveats 1–5 and a check of the clip pair in caveat 6 before publication.

VERDICT: ACCEPT_WITH_MINOR_CAVEATS
