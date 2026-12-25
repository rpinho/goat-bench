# GOAT-BENCH v21_clean

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25633212.svg)](https://doi.org/10.5281/zenodo.25633212)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

**Blind 3D Biomechanics and Match Spatial Physics Benchmark of 20 Frontier AI Models Across 10 Football Legends**

Across **100/100** valid blind evaluations (20 frontier and mid-tier AI models x 5 randomized alias seeds `2026122521` to `2026122525`) over a 67-feature fused physics dataset covering 10 anonymized football attackers, **GOAT-BENCH v21_clean** achieves a 7-axis composite agreement score of **+0.4364**, with all 7 aggregate axes strictly positive.

Working strictly from anonymized 3D pose kinematics (**116 visually audited clips across 81 canonical source videos**, 18 features) and StatsBomb Open Data spatial event physics (**731 unique matches, 1,011 appearances, 209,668 events**, 49 features), **15 of 20 AI models** crowned **Lionel Messi** as Overall GOAT (61/100 runs, mean rank 1.57), **4** crowned **Pele**, and **1** crowned **Diego Maradona**.

![GOAT-BENCH v21 Winners and GOAT Votes](charts/card1_v21_winners_and_goat_votes.png)

---

## Independent Blind Referee Verification

Both independent clean-room referees audited all 12 release bundle files from scratch in Python without relying on the original evaluation scripts and reproduced every reported metric to rounding precision:

- **Claude Opus 5.6** ([`results_v21/referees/opus56_referee_v21.md`](results_v21/referees/opus56_referee_v21.md)): `VERDICT: ACCEPT_WITH_MINOR_CAVEATS` (180/180 pose means, 108/108 ANOVA F/p/q values, 670/670 prompt cells, all 7 axes and composite `+0.4364` reproduced).
- **GPT-6.3 Astra** ([`results_v21/referees/astra63_referee_v21.md`](results_v21/referees/astra63_referee_v21.md)): `Recommendation: Accept with minor caveats` (180/180 pose means, 108/108 ANOVA values, 670/670 prompt cells, 500/500 valid rankings, 15/15 non-LLM baselines, and composite `+0.4364` reproduced).

---

## Headline 7-Axis Results (`v21_clean`)

| Axis | Metric | v21_clean | Notes |
|---|---|---:|---|
| **GT-1 Overall GOAT** | `0.5 * Messi@1 + 0.5 * Overall rho` | **+0.5092** | Messi #1 in `61/100` runs (mean rank `1.57`); mean overall `rho = +0.4085` |
| **GT-2 Mount Rushmore** | Chance-adjusted Top-4 overlap | **+0.3958** | `2.55/4.00` (`63.75%` vs `40.0%` random baseline) |
| **GT-3 Magic & Flair** | Mean Spearman `rho` | **+0.3297** | Consensus #1: Ronaldinho (`51/100`, matches reference #1) |
| **GT-4 Close Dribbling** | Mean Spearman `rho` | **+0.6941** | Consensus #1: Lionel Messi (`81/100`, matches reference #1) |
| **GT-5 Speed & Power** | Mean Spearman `rho` | **+0.0844** | Weakest axis; consensus #1 Maradona (`83/100`), Mbappe `0/100`; event-derived carry-speed proxies only |
| **GT-6 Ice-Cold Control** | Mean Spearman `rho` | **+0.4627** | Consensus #1: Lionel Messi (`76/100`), reference #1: Zinedine Zidane (`21/100`) |
| **GT-7 Frontier Trend** | Spearman `rho` (tier vs 6-axis mean) | **+0.5790** | 4-tier schema (`p = 0.0075`, T4 `+0.4766` > T3 `+0.4244` > T2 `+0.3456` > T1 `+0.3292`); legacy 3-tier schema `rho = +0.4748` (`p = 0.0344`) |
| **Composite (7-axis)** | Unweighted mean of GT-1..GT-7 | **+0.4364** | `100/100` valid runs; legacy 3-tier composite `+0.4215`; 6-axis mean `+0.4126` |

---

## 20-Model Blind Arena Leaderboard

![GOAT-BENCH v21 20-Model Arena Leaderboard](charts/card2_v21_20model_arena_leaderboard.png)

| Rank | Model | Tier | 6-Axis Mean | Overall `rho` | Messi@1 | Rushmore | Magic & Flair | Close Dribbling | Speed & Power | Ice-Cold Control | Modal GOAT Pick |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | GPT-6.3 Astra | T4 | +0.5136 | +0.4764 | 80% | 2.60/4 | +0.4279 | +0.7770 | +0.2388 | +0.5830 | Lionel Messi (4/5) |
| 2 | Claude Opus 5.6 | T4 | +0.5114 | +0.4618 | 100% | 2.80/4 | +0.2824 | +0.7915 | +0.2291 | +0.5345 | Lionel Messi (5/5) |
| 3 | Gemini 3.1 Pro | T2 | +0.4798 | +0.4594 | 80% | 2.60/4 | +0.5539 | +0.6897 | +0.0424 | +0.5467 | Lionel Messi (4/5) |
| 4 | Gemini 4 Carbon | T4 | +0.4752 | +0.5152 | 40% | 2.80/4 | +0.3648 | +0.7867 | +0.2073 | +0.5345 | Pele (3/5) |
| 5 | GPT-6.2 Astra | T4 | +0.4739 | +0.4982 | 60% | 2.40/4 | +0.4206 | +0.7527 | +0.1661 | +0.6218 | Lionel Messi (3/5) |
| 6 | Gemini 4 Neon | T4 | +0.4737 | +0.4158 | 100% | 2.40/4 | +0.3067 | +0.7697 | +0.1588 | +0.5661 | Lionel Messi (5/5) |
| 7 | Gemini 3.8 Flash | T1 | +0.4580 | +0.4545 | 80% | 2.60/4 | +0.4012 | +0.7600 | +0.0982 | +0.4448 | Lionel Messi (4/5) |
| 8 | Grok 4.7 | T3 | +0.4577 | +0.4230 | 100% | 2.80/4 | +0.4255 | +0.6024 | -0.0012 | +0.5079 | Lionel Messi (5/5) |
| 9 | Claude Sonnet 5.6 | T3 | +0.4562 | +0.4933 | 60% | 2.40/4 | +0.2097 | +0.7988 | +0.2267 | +0.6218 | Lionel Messi (3/5) |
| 10 | Qwen 3.5 Plus | T3 | +0.4493 | +0.4570 | 100% | 3.00/4 | +0.2873 | +0.7333 | -0.0133 | +0.3770 | Lionel Messi (5/5) |
| 11 | Claude Fable 5.2 | T4 | +0.4492 | +0.5006 | 20% | 2.80/4 | +0.1442 | +0.7988 | +0.2558 | +0.6461 | Pele (4/5) |
| 12 | Kimi K3.1 Pro | T3 | +0.4412 | +0.4061 | 80% | 2.80/4 | +0.3697 | +0.6800 | -0.0473 | +0.5418 | Lionel Messi (4/5) |
| 13 | DeepSeek V4.1 Flash | T3 | +0.4400 | +0.4255 | 60% | 2.40/4 | +0.4061 | +0.6921 | +0.1006 | +0.5952 | Lionel Messi (3/5) |
| 14 | GPT-6.2 Sol | T4 | +0.4394 | +0.4352 | 60% | 2.20/4 | +0.4255 | +0.7382 | +0.1273 | +0.5782 | Lionel Messi (3/5) |
| 15 | Grok 4.6 | T2 | +0.3886 | +0.3552 | 60% | 2.00/4 | +0.4012 | +0.7430 | -0.0206 | +0.5636 | Lionel Messi (3/5) |
| 16 | GLM-5.4 | T3 | +0.3021 | +0.3479 | 40% | 2.40/4 | +0.2970 | +0.6461 | -0.0182 | +0.1806 | Lionel Messi (2/5) |
| 17 | Qwen 3.5 397B | T2 | +0.2981 | +0.3285 | 40% | 2.40/4 | +0.2945 | +0.6073 | -0.2606 | +0.4497 | Pele (3/5) |
| 18 | Claude Haiku 5.5 | T1 | +0.2797 | +0.2170 | 0% | 2.40/4 | +0.1442 | +0.6679 | -0.0448 | +0.4691 | Pele (5/5) |
| 19 | Llama 4 Scout | T1 | +0.2499 | +0.3236 | 20% | 3.00/4 | +0.0521 | +0.4982 | +0.0327 | +0.0715 | Diego Maradona (2/5) |
| 20 | Llama 4 Maverick | T2 | +0.2157 | +0.1758 | 40% | 2.20/4 | +0.3794 | +0.3479 | +0.2097 | -0.1806 | Lionel Messi (2/5) |

---

## Blind vs. Unblinded Name-Flip Experiment

When the exact same 67-feature physics table is shown with real player names attached (`58` unblinded runs across all 20 models, [`results_v21/unblinded_flip/blind_vs_unblinded_summary.json`](results_v21/unblinded_flip/blind_vs_unblinded_summary.json)), models jump from `+0.4364` to `+0.7540` composite agreement and switch to **100% unanimous Lionel Messi #1** (`58/58` runs, vs `61/100` blind).

![GOAT-BENCH v21 Blind vs Unblinded Flip](charts/card3_v21_blind_vs_unblinded_flip.png)

- **Biggest name-recognition boosts (Overall GOAT rank, blind -> unblinded):** Ronaldo R9 (`8.99 -> 6.57`, `+2.42` spots), Zinedine Zidane (`9.67 -> 7.42`, `+2.25` spots), Cristiano Ronaldo (`5.93 -> 4.08`, `+1.85` spots), Diego Maradona (`4.58 -> 3.23`, `+1.35` spots).
- **Biggest blind physics outperformers (drop once names are revealed):** Neymar (`3.94 -> 6.95`, `-3.01` spots), Lamine Yamal (`7.14 -> 9.65`, `-2.51` spots), Ronaldinho (`4.50 -> 6.35`, `-1.85` spots), Kylian Mbappe (`6.06 -> 7.50`, `-1.44` spots).
- **Frontier separation collapses when unblinded:** Frontier tier monotonicity (`GT-7`) drops from significant (`rho = +0.5790, p = 0.0075`) blind to non-significant (`rho = +0.3731, p = 0.1052`) unblinded, showing that blind physics reasoning separates model capability far better than memorized reputation.

---

## Transparent Methodological Caveats

1. **Development-benchmark score:** `v21_clean` is the result of iterative dataset purification (`v16 -> v18 -> v19 -> v20 -> v21`) evaluated on the same 10-player reference rankings. `+0.4364` is a development-benchmark score, not a held-out generalization estimate.
2. **Single-match StatsBomb coverage for Zidane and R9 (`N = 1` match):** Both Zinedine Zidane (`257` events, `0` non-penalty shots) and Ronaldo Nazario (`87` events, `1` non-penalty shot) appear in only **one** StatsBomb Open Data match (`68319`, Real Madrid vs Barcelona, 2005-11-19). Post-hoc sensitivity excluding both players over the remaining 8 legends raises Overall `rho` from `+0.4085` to **`+0.6255`**, Magic & Flair from `+0.3297` to **`+0.6040`**, and Close Dribbling from `+0.6941` to **`+0.7148`**.
3. **100% visual audit scope:** All 151 `v16` pose clips were visually inspected on contact sheets (`v21_100pct_visual_audit_ledger.json`), purging 35 wrong-player, duplicate, or split-screen clips to retain 116 clips across 81 canonical source videos. As both referees noted, 49/116 retained clips lack a readable shirt name or jersey number due to distance or archival quality, and two CR7 clips (`ronaldo_v12_1_s10`, `_s11`) overlap in time; dropping either leaves BH-FDR clip-level and video-level significance unchanged (`6/18` clip FDR, `7/18` video FDR).
4. **Event-derived carry-speed proxies:** `GT-5` (Speed & Power) uses event-derived on-ball carry displacement/duration proxies rather than optical or GPS sprint tracking.
5. **Blindness scope:** All 67 features exclude player names, career totals, years, teams, leagues, and explicit position labels, though structural channels remain (Zidane's 10 `N/A` shot metrics, the prompt header noting `1 to 602` matches across the corpus, pitch-location geometry, and two column names retaining the word `Explosive`). Explicit re-identification probing was not run.

---

## Repository Contents

- `results_v21/release_bundle_v21/`: Complete auditable release bundle (12 files), including per-clip features (`v21_per_clip_features.json`), clip/video manifest (`v21_clip_video_manifest.json`), StatsBomb 731 match IDs (`statsbomb_731_match_ids.json`), exact rendered prompt (`exact_rendered_prompt_v21.txt`), full scoreboard (`fitness_scoreboard_v21_clean.json`), arena standings (`goat_bench_v21_clean_arena_standings.json`), and full claim document (`v21_scientific_claim.md`).
- `results_v21/unblinded_flip/blind_vs_unblinded_summary.json`: Full blind vs. unblinded flip results across all 20 models.
- `results_v21/referees/`: Unedited independent clean-room referee reports (`opus56_referee_v21.md`, `astra63_referee_v21.md`).
- `charts/`: Publication-ready summary cards (`card1`, `card2`, `card3`).
- `scripts/`: Evaluation harness (`80_goat_bench_7axis_harness.py`) and chart renderers (`89_render_v21_x_cards.py`, `90_render_v21_house_leaderboard.py`, `92_render_v21_card3_flip.py`).

Raw broadcast `.mp4` footage is intentionally excluded for copyright compliance.

---

## AI Assistance & License

- **License:** Creative Commons Attribution 4.0 International (`CC-BY-4.0`).
- **AI Assistance Disclosure:** Gemini, Claude, and Codex assisted with pipeline code, feature extraction, chart rendering, blind clean-room refereeing, and statistical verification under human direction.

## Citation

If you use the GOAT-BENCH v21_clean dataset, prompts, or evaluation harness, please cite:

```bibtex
@dataset{pinho_2026_goat_bench_v21,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH v21: Blind 3D Biomechanics and Match Spatial Physics Benchmark of 20 Frontier AI Models Across 10 Football Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25633212},
  url          = {https://doi.org/10.5281/zenodo.25633212}
}
```

- **Version DOI:** `https://doi.org/10.5281/zenodo.25633212`
- **Concept DOI (all versions):** `https://doi.org/10.5281/zenodo.25633211`
