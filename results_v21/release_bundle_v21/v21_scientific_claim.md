# GOAT-BENCH v21_clean: Scientific Claim & Full Methodological Disclosure

## 1. Headline Result (Development-Benchmark Score & Key Caveats)
Across **100/100** valid blind evaluations (20 LLMs x 5 randomized alias seeds `2026122521` to `2026122525`) over a 67-feature fused physics dataset covering 10 anonymized elite football attackers, **GOAT-BENCH v21_clean** achieves a 7-axis composite agreement score of **+0.4364** against the benchmark's specified domain-consensus reference rankings, with all 7 aggregate axes strictly positive.

> **Essential disclosures alongside the headline:**
> 1. **Development-benchmark score:** `v21_clean` is the result of iterative dataset and feature refinement (`v16 -> v18 -> v19 -> v20 -> v21`) evaluated on the same 10-player reference rankings. `+0.4364` is therefore a development-benchmark score rather than a held-out generalization estimate.
> 2. **Single-match StatsBomb coverage for Zidane and R9 (`N = 1` match):** Both Zinedine Zidane (`257` events, `0` non-penalty shots) and Ronaldo Nazário (`87` events, `1` non-penalty shot) appear in only **one** StatsBomb Open Data match (the exact same match: `68319`, Real Madrid vs Barcelona, 2005-11-19). Post-hoc sensitivity excluding both players over the remaining 8 players raises Overall `rho` from `+0.4085` to **`+0.6255`**, Magic & Flair from `+0.3297` to **`+0.6040`**, Close Dribbling from `+0.6941` to **`+0.7148`**, and Speed & Power from `+0.0844` to **`+0.0924`** (Ice-Cold Control shifts from `+0.4627` to `+0.4186`).
> 3. **100% visual purification:** Every one of the 151 `v16` pose clips across all 10 legends was visually inspected on 10 high-resolution contact sheets (`v21_100pct_visual_audit_ledger.json`). **35 wrong-player, duplicate, or split-screen artifact clips were purged**, leaving **116 visually verified target-legend clips across 81 canonical source videos** (`6` for Pelé to `15` for CR7/R9).

| Axis | Metric | v21_clean (Full Precision) | Notes / Uncertainty |
|---|---|---:|---|
| **GT-1 Overall GOAT** | `0.5 * Messi@1 + 0.5 * Overall rho` | **+0.5092** | Messi #1 in `61/100` runs (mean rank `1.57`); mean overall `rho = +0.4085` |
| **GT-2 Mount Rushmore** | Chance-adjusted Top-4 overlap | **+0.3958** | `2.55/4.00` (`63.7%` vs `40.0%` random baseline) |
| **GT-3 Magic & Flair** | Mean Spearman `rho` | **+0.3297** | Consensus #1: Ronaldinho (`51/100`, matches reference #1) |
| **GT-4 Close Dribbling** | Mean Spearman `rho` | **+0.6941** | Consensus #1: Lionel Messi (`81/100`, matches reference #1) |
| **GT-5 Speed & Power** | Mean Spearman `rho` | **+0.0844** | Weakest axis; consensus #1 Maradona (`83/100`), Mbappé `0/100`; event-derived carry-speed proxies only |
| **GT-6 Ice-Cold Control** | Mean Spearman `rho` | **+0.4627** | Consensus #1: Lionel Messi (`76/100`), reference #1: Zinedine Zidane (`21/100`) |
| **GT-7 Frontier Trend** | Spearman `rho` (tier vs 6-axis mean) | **+0.5790** | 4-tier schema (`p = 0.0075`, T4 `+0.4766` > T3 `+0.4244` > T2 `+0.3456` > T1 `+0.3292`). Under legacy 3-tier schema: `rho = +0.4748` (`p = 0.0344`, statistically significant at `p < 0.05` under both schemas) |
| **Composite (7-axis)** | Unweighted mean of GT-1..GT-7 | **+0.4364** | `100/100` valid runs; all 5 first-place vote tables sum to `100/100` |

## 2. Fused Input Corpus & End-to-End Auditable Provenance
1. **3D Pose & Kinematics (`v21_pose_clean.json`, 18 features):** Scored on the unequalized, 100%-visually-audited corpus of **`116` clips across `81` canonical source videos** (`6` Pelé, `8` Maradona, `10` Lamine Yamal, `11` Messi, `11` Zidane, `12` Mbappé, `14` Ronaldinho, `14` Neymar, `15` CR7, `15` R9).
   - **Full per-clip reproducibility (`v21_per_clip_features.json`):** The complete `116 x 18` per-clip feature matrix is included so any referee can independently recompute every player mean, z-score, clip-level ANOVA (`10/18` `p < 0.05`, `6/18` BH-FDR), and canonical `source_video`-level ANOVA (`8/18` `p < 0.05`, **`7/18` BH-FDR**).
   - **100% visual adjudication (`v21_100pct_visual_audit_ledger.json`):** Documents all 35 purged clips (4 Messi, 1 Pelé duplicate, 3 Maradona, 1 CR7, 5 Zidane, 2 Ronaldinho, 1 Neymar, 9 Mbappé, 9 Lamine Yamal) and certifies `0` remaining VLM shirt-name conflicts, `0` jersey-number conflicts, and `0` skeleton-off-target failures among the 116 retained clips. Because distant or vintage frames still lack readable jersey numbers, this certifies visual + VLM adjudication rather than 100% forensic facial proof on every frame.
2. **Spatial & Event Physics (`anonymous_spatial_event_physics_v21_neutral.json`, 49 features):** Extracted from StatsBomb Open Data (`commit 4b73468fc5b0f1950f9f66fada70ad3a4f9327cb`) across **`731` unique matches** (`1,011` player-match appearances, **`209,668` total player events**; full match-ID manifest in `statsbomb_731_match_ids.json`). All 49 column definitions in `exact_rendered_prompt_v21.txt` are strictly descriptive geometric/statistical definitions with zero interpretive sprint/vision/dominance framing.

## 3. Blindness Scope & Identity Leakage Disclosure
We do **not** claim "zero identity leakage." Our empirically supported claim is:
- **No direct identity leakage in the 67-feature schema or rendered prompts:** All 67 features exclude career totals, match counts, minutes, years, eras, teams, leagues, nationalities, heights, weights, and explicit position labels. `exact_rendered_prompt_v21.txt` accurately states the corpus sizes (`116` clips across `81` videos; `731` StatsBomb matches), shuffles player aliases (`Player A`..`Player J`) per seed, and displays Zidane's 10 undefined non-penalty shot metrics as `N/A`.
- **Disclosed structural channels:** Zidane (`N = 1` match) is uniquely missing 10 shot features; Zidane and R9 (`N = 1` match each) hold `22/28` (`78.6%`) of event `|z| >= 2` outliers; vintage-era players (Pelé `6` clips / `3` videos, Maradona `8` clips / `8` videos) show concentrated pose extremes that may combine biomechanics with archival footage differences.
- **Identity recovery was not directly tested:** We did not run an explicit re-identification probe asking models to name the anonymized players; therefore we do not claim that indirect re-identification is impossible. Future public reuse requires fresh private seeds and withheld player keys.

## 4. Non-LLM Baselines & Methodological Caveats
- **Honest side-by-side baseline comparison** (bold marks the highest value in each row; note that PCA PC1 sign is arbitrary and choosing the better sign per category post-hoc is optimistic):

| Category | 20-Model LLM Mean `rho` | Equal Z-Score Sum `rho` | PCA PC1 (+) `rho` | PCA PC1 (-) `rho` |
|---|---:|---:|---:|---:|
| Overall GOAT | **+0.4085** | +0.3818 | +0.3576 | -0.3576 |
| Close Dribbling | +0.6941 | **+0.7576** | +0.2970 | -0.2970 |
| Magic & Flair | +0.3297 | +0.2121 | -0.4545 | **+0.4545** |
| Speed & Power | +0.0844 | +0.0182 | **+0.1879** | -0.1879 |
| Ice-Cold Control | **+0.4627** | +0.2000 | -0.0424 | +0.0424 |

- **Event-derived carry-speed proxies (no GPS/optical sprint speed):** `GT-5` uses event-derived on-ball carry displacement/duration (`>= 10 yd`, `>= 0.4 s`, capped at `12 yd/s`) and shot flight rates, NOT optical or GPS peak running velocity.
- **Subjective reference rankings & tier schema:** Full 1-to-10 reference rankings, replication summaries, and both the v21 4-tier schema (`rho = +0.5790`, `p = 0.0075`) and legacy 3-tier schema (`rho = +0.4748`, `p = 0.0344`) are published in `ground_truth_rankings_full_v21.json`. Because the 4-tier hierarchy was introduced in v21, its `p`-value should be interpreted cautiously alongside the legacy 3-tier result (which is also significant at `p < 0.05` on the purified `v21_clean` data).
