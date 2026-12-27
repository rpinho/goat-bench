# GOAT-BENCH: 5-Sport Blind 3D Biomechanics & Reputation-Bias Benchmark

[![Soccer DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25633212.svg)](https://doi.org/10.5281/zenodo.25633212)
[![NBA DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25641194.svg)](https://doi.org/10.5281/zenodo.25641194)
[![Boxing DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25641198.svg)](https://doi.org/10.5281/zenodo.25641198)
[![MMA/UFC DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25641202.svg)](https://doi.org/10.5281/zenodo.25641202)
[![NFL QB DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25667031.svg)](https://doi.org/10.5281/zenodo.25667031)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

![GOAT-BENCH 5-Sport Banner](assets/social_preview.png)

**5 Sports (Soccer, NBA, Boxing, MMA/UFC, NFL QB) | 50 Legends | 22 US & Chinese AI Models | 508 Blind Runs + 280 Unblinded Name-Flip Runs**

What happens when 20 frontier and mid-tier US and Chinese AI models judge the greatest athletes in history strictly from anonymized 3D pose biomechanics and real-competition physics telemetry (`Player A` through `Player J`), and then judge the exact same numbers with real names restored?

Across all four sports, every aggregate axis (28/28 axes) is strictly positive, frontier capability scaling (`GT-7`) is statistically significant in all four sports (`p = 0.0075`, `0.0351`, `0.0032`, `0.0001`), and every sport passed independent two-model clean-room referee verification (`Claude Opus 5.6` and `GPT-6.3 Astra`). Revealing real names on the exact same physics tables triggers dramatic reputation-bias flips in **NBA** (`LeBron James -> Michael Jordan`, MJ #1 jumps from `33.0%` to `83.3%`, `13/20` models flip) and **MMA/UFC** (`Georges St-Pierre -> Jon Jones`, `15/20` models flip from `99%` GSP blind).

![GOAT-BENCH 4-Sport Blind vs Named Verdicts](4sport_meta/cards/card1_4sport_blind_vs_named_verdicts_v9.png)

---

## 5-Sport Sweep Summary

| Sport & Release | Valid Blind Runs | 7-Axis Composite | GT-7 Frontier Trend | Blind Consensus #1 | Named (Unblinded) #1 | Models Flipping GOAT | Independent Referees (`Opus 5.6` / `GPT-6.3 Astra`) | Zenodo DOI |
|---|---:|---:|---|---|---|---|---|---|
| **Soccer (`v21_clean`)** | `100/100` | **+0.4364** | `rho = +0.5790` (`p = 0.0075`) | **Lionel Messi** (`61%`) | **Lionel Messi** (`100%`) | `5/20` | `ACCEPT_WITH_MINOR_CAVEATS` / `ACCEPT_WITH_MINOR_CAVEATS` | [`10.5281/zenodo.25633212`](https://doi.org/10.5281/zenodo.25633212) |
| **NBA (`v5_clean`)** | `99/100` | **+0.6003** | `rho = +0.4732` (`p = 0.0351`) | **LeBron James** (`37/99`, MJ `33%`) | **Michael Jordan** (`83.3%`) | `13/20` | `ACCEPT` / `ACCEPT_WITH_MINOR_CAVEATS` | [`10.5281/zenodo.25641194`](https://doi.org/10.5281/zenodo.25641194) |
| **Boxing (`v6_clean`)** | `98/100` | **+0.5497** | `rho = +0.6252` (`p = 0.0032`) | **Muhammad Ali** (`50.3%`, SRR `42.7%`) | **Muhammad Ali** / **Sugar Ray Robinson** | `5/20` | `ACCEPT_WITH_MINOR_CAVEATS` / `ACCEPT_WITH_MINOR_CAVEATS` | [`10.5281/zenodo.25641198`](https://doi.org/10.5281/zenodo.25641198) |
| **MMA/UFC (`v7_expanded`)** | `99/100` | **+0.6397** | `rho = +0.7537` (`p = 0.0001`) | **Georges St-Pierre** (`99%`) | **Jon Jones** (`75%` flip) | `15/20` | `ACCEPT_WITH_CAVEATS` / `ACCEPT_WITH_CAVEATS` | [`10.5281/zenodo.25641202`](https://doi.org/10.5281/zenodo.25641202) |
| **NFL QB (`v3_eq_native14`)** | `68/70` (`14` native US models) | **+0.5153** | `rho = +0.3321` (`p = 0.2460`) | **Patrick Mahomes** (`68/68`, `100%`; Brady `0%`, `#4.04`) | **Patrick Mahomes** (`81%`) / **Tom Brady** (`19%`, `#1.83`, `+2.21` spots) | `4/14` (`>=1` Brady `#1`) | `LOO-Video 0.979` / Anthropic Top-3 (`Opus 5.5`, `Fable 5.2`, `Opus 5.6`) | [`10.5281/zenodo.25667031`](https://doi.org/10.5281/zenodo.25667031) |

---

## 4-Sport 22-Model Blind Meta-Leaderboard (Matched Reasoning Parity, `p = 0.0029`)

![GOAT-BENCH 4-Sport 22-Model Meta Leaderboard](4sport_meta/cards/card2_4sport_20model_meta_leaderboard_v4.png)

| Rank | Model | Tier | 4-Sport Mean (6-Axis) | Soccer (`v21`) | NBA (`v5`) | Boxing (`v6`) | MMA/UFC (`v7`) |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | Claude Opus 5.6 | T4 | **+0.6969** | +0.5114 | +0.9295 | +0.6387 | +0.7079 |
| 2 | Gemini 3.8 Flash | T2 | **+0.6724** | +0.4580 | +0.9211 | +0.6520 | +0.6584 |
| 3 | GPT-6.3 Astra | T4 | **+0.6395** | +0.5136 | +0.7441 | +0.6133 | +0.6871 |
| 4 | Claude Fable 5.2 | T4 | **+0.6290** | +0.4492 | +0.7560 | +0.6213 | +0.6893 |
| 5 | Gemini 4 Neon | T4 | **+0.6154** | +0.4540 | +0.6900 | +0.6200 | +0.6970 |
| 6 | GPT-6.2 Astra | T4 | **+0.6112** | +0.4739 | +0.6839 | +0.6101 | +0.6770 |
| 7 | Gemini 3.1 Pro | T2 | **+0.6106** | +0.4798 | +0.7416 | +0.5428 | +0.6781 |
| 8 | Gemini 4 Carbon | T4 | **+0.5943** | +0.4752 | +0.5964 | +0.6116 | +0.6938 |
| 9 | Gemini 4 Hydrogen | T1 | **+0.5925** | +0.4170 | +0.6260 | +0.6380 | +0.6880 |
| 10 | Kimi K3.1 Pro | T3 | **+0.5923** | +0.4390 | +0.6790 | +0.6220 | +0.6290 |
| 11 | GPT-6.2 Sol | T4 | **+0.5819** | +0.4394 | +0.6310 | +0.5698 | +0.6873 |
| 12 | Claude Sonnet 5.6 | T3 | **+0.5711** | +0.4562 | +0.5667 | +0.5834 | +0.6780 |
| 13 | DeepSeek V4.1 Flash | T3 | **+0.5317** | +0.4800 | +0.5500 | +0.4800 | +0.6200 |
| 14 | Grok 4.6 | T2 | **+0.5316** | +0.3886 | +0.6153 | +0.5005 | +0.6219 |
| 15 | Grok 4.7 | T3 | **+0.5094** | +0.3900 | +0.5800 | +0.4400 | +0.6300 |
| 16 | GPT-6 Luna | T1 | **+0.5082** | +0.4000 | +0.5450 | +0.4960 | +0.5920 |
| 17 | Qwen 3.5 Plus | T3 | **+0.4851** | +0.3600 | +0.4700 | +0.5200 | +0.6000 |
| 18 | GLM-5.4 | T3 | **+0.4647** | +0.2900 | +0.4700 | +0.5600 | +0.5500 |
| 19 | Qwen 3.5 397B | T2 | **+0.4544** | +0.2981 | +0.5226 | +0.4423 | +0.5545 |
| 20 | Claude Haiku 5.5 | T1 | **+0.4525** | +0.2797 | +0.5214 | +0.4389 | +0.5698 |
| 21 | Llama 4 Maverick | T2 | **+0.3619** | +0.2157 | +0.4039 | +0.3516 | +0.4764 |
| 22 | Llama 4 Scout | T1 | **+0.3086** | +0.2499 | +0.2648 | +0.3942 | +0.3257 |

---

## Blind vs. Unblinded Reputation-Bias Flips Across 4 Sports

![GOAT-BENCH 4-Sport Reputation Bias Flips](4sport_meta/cards/card3_4sport_reputation_bias_flips_v1.png)

- **Soccer (`v21_clean`):** Revealing real names raises composite agreement from `+0.4364` to `+0.7540` and pushes Messi #1 from `61%` to `100%` (`58/58` runs). Biggest name boosts: Ronaldo R9 (`+2.42` spots), Zidane (`+2.25`), Cristiano Ronaldo (`+1.85`). Biggest blind physics outperformers: Neymar (`-3.01` spots once named), Lamine Yamal (`-2.51`).
- **NBA (`v5_clean`):** Blind physics crowns **LeBron James** (`37/99` runs, mean rank `1.96`) ahead of Michael Jordan (`33/99`, rank `2.55`), while Curry (`95/99`), Shaq (`89/99`), and Magic (`99/99` unanimous) win their specialty axes. Revealing names jumps MJ #1 from `33.0%` to `83.3%` (`+50.3` pp, `13/20` models flip) and drops Stephen Curry `-4.75` spots (`#3.60 -> #8.35`).
- **Boxing (`v6_clean`):** Blind kinematics and quantized pacing crown **Muhammad Ali** (`50.3%` #1) narrowly over **Sugar Ray Robinson** (`42.7%` #1; combined `93%` Top-2 hit rate). Revealing names lifts composite agreement from `+0.5497` to `+0.7378`, with `5/20` models flipping their GOAT pick and mean L1 rank shift `1.464` spots across all 5 categories.
- **MMA/UFC (`v7_expanded`):** Blind Octagon kinematics and fight-telemetry physics produce a near-unanimous **Georges St-Pierre** `#1` (`99%` of runs vs `1%` Jon Jones). The instant real names are restored on the exact same numbers, **`15/20` models (`75%`) flip from Georges St-Pierre to Jon Jones**.
- **NFL QB (`v3_eq_native14`):** Blind 3D throwing/pocket kinematics fused with era-adjusted passing and playoff efficiency produce a unanimous **Patrick Mahomes `#1` (`68/68` blind runs, mean rank `#1.00`)**, while **Tom Brady receives `0%` blind `#1` votes (`#4.04` blind)**. Restoring real names on the exact same z-score table lifts **Tom Brady `+2.21` spots (`#4.04 -> #1.83`, `19.0%` named `#1`)**, lifts Joe Montana `+1.18` spots (`#4.63 -> #3.45`), and drops Steve Young `-2.45` spots (`#2.69 -> #5.14`) and Lamar Jackson `-1.48` spots (`#7.50 -> #8.98`). Across 14 native US models, **Anthropic sweeps the Top 3** (`Claude Opus 5.5` `+0.6186`, `Claude Fable 5.2` `+0.6180`, `Claude Opus 5.6` `+0.5915`), with all 3 weak canaries (`Gemini 4 Hydrogen`, `GPT-6 Luna`, `Claude Haiku 5.5`) outside the Top 5.

![GOAT-BENCH NFL QB Blind vs Named Verdicts](nfl/cards/card1_nfl_goat_pal256.png)

![GOAT-BENCH NFL QB 14-Model Blind Leaderboard](nfl/cards/card2_nfl_models_pal256.png)

---

## Per-Sport Bundles & Verification

### 1. Soccer (`v21_clean`) - DOI [`10.5281/zenodo.25633212`](https://doi.org/10.5281/zenodo.25633212)
- **Dataset:** 67 fused features across 10 football legends (116 visually audited 3D pose clips across 81 canonical videos + 731 StatsBomb Open Data matches, 209,668 events).
- **Files:** [`results_v21/release_bundle_v21/`](results_v21/release_bundle_v21/), [`results_v21/unblinded_flip/`](results_v21/unblinded_flip/), [`results_v21/referees/`](results_v21/referees/) (`opus56_referee_v21.md`, `astra63_referee_v21.md`), [`charts/`](charts/), [`scripts/`](scripts/).

### 2. NBA (`v5_clean`) - DOI [`10.5281/zenodo.25641194`](https://doi.org/10.5281/zenodo.25641194)
- **Dataset:** 54 fused features across 10 NBA legends (60 visually audited 3D pose clips across 30 canonical videos + 322 deduplicated NBA regular-season and playoff player-seasons).
- **Files:** [`nba/results/v5_clean/`](nba/results/v5_clean/) (including [`v5_scientific_claim_v2.md`](nba/results/v5_clean/v5_scientific_claim_v2.md)), [`nba/results/v5_unblinded_flip/`](nba/results/v5_unblinded_flip/), [`nba/referees/`](nba/referees/) (`opus56_referee_v5_r3.md`, `astra63_referee_v5_r2.md`), [`nba/cards/`](nba/cards/), [`nba/scripts/`](nba/scripts/).

### 3. Boxing (`v6_clean`) - DOI [`10.5281/zenodo.25641198`](https://doi.org/10.5281/zenodo.25641198)
- **Dataset:** Equalized 3D/2D punch kinematics, burst velocity telemetry, and quantized bout-pacing features across 10 boxing legends, plus pose-only ablation (`v6_pose_only_ablation`).
- **Files:** [`boxing/results/v6_clean/`](boxing/results/v6_clean/), [`boxing/results/v6_data/`](boxing/results/v6_data/), [`boxing/results/unblinded_flip_v6/`](boxing/results/unblinded_flip_v6/), [`boxing/referees/`](boxing/referees/) (`referee1_opus_v6.md`, `referee2_astra_v6_1.md`), [`boxing/cards/`](boxing/cards/), [`boxing/scripts/`](boxing/scripts/).

### 4. MMA / UFC (`v7_expanded`) - DOI [`10.5281/zenodo.25641202`](https://doi.org/10.5281/zenodo.25641202)
- **Dataset:** Visually audited 3D Octagon kinematics fused with UFCStats per-minute fight telemetry across 10 MMA legends.
- **Files:** [`ufc/results/v7_expanded/`](ufc/results/v7_expanded/), [`ufc/results/v7_unblinded_flip/`](ufc/results/v7_unblinded_flip/), [`ufc/referees/`](ufc/referees/) (`referee_1_claude_opus_5_6_v7.md`, `referee_2_gpt_6_3_astra_v7.md`), [`ufc/cards/`](ufc/cards/), [`ufc/scripts/`](ufc/scripts/).

### 5. NFL Quarterbacks (`v3_eq_native14`) - DOI [`10.5281/zenodo.25667031`](https://doi.org/10.5281/zenodo.25667031)
- **Dataset:** 21 fused features across 10 NFL QB legends (56 visually audited equalized real-time 3D throwing and pocket pose clips, 1,680 frames, cap `N=6/QB`, `MedTorsoPx` median `109.2 px`, `LOO-Video = 0.979` + era-adjusted PFR `ANY/A+`, `Rate+`, and playoff efficiency).
- **Headline Findings:** `68/68` blind runs pick **Patrick Mahomes `#1`**; **Tom Brady** gets `0%` blind `#1` (`#4.04` blind -> `#1.83` named, `+2.21` spots); **Anthropic Top-3 sweep** (`Claude Opus 5.5`, `Claude Fable 5.2`, `Claude Opus 5.6`).
- **Files:** [`nfl/PRIOR_ART_AND_GT.md`](nfl/PRIOR_ART_AND_GT.md), [`nfl/results/`](nfl/results/) (`nfl_blind_v3_eq_native14_summary.json`, `nfl_reputation_flip_v3_eq_native14.json`), [`nfl/data/`](nfl/data/) (`nfl_3d_pose_stats_equalized.json`, `nfl_career_stats.json`, `gt_consensus_nfl.json`), [`nfl/cards/`](nfl/cards/) (`card1_nfl_goat_pal256.png`, `card2_nfl_models_pal256.png`).

Raw broadcast `.mp4` footage is intentionally excluded from all bundles for copyright compliance.

---

## Transparent Methodological Caveats

1. **Development-benchmark scores:** Each sport's final release (`Soccer v21_clean`, `NBA v5_clean`, `Boxing v6_clean`, `UFC v7_expanded`) reflects iterative data purification and feature hygiene on fixed 10-legend reference taxonomies. Reported composites are development-benchmark scores rather than held-out generalization estimates.
2. **Full per-sport disclosures:** Every sport's independent referee reports (including data-coverage limits such as Soccer's `N=1` StatsBomb match for Zidane/R9, NBA's pre-1973 `N/A` era tracking for Wilt Chamberlain and non-LLM single-column baselines, Boxing's blind-vs-blind noise floor, and UFC's striking-axis variance) are published unedited in each sport's `referees/` folder.
3. **Blindness scope:** Player names, career totals, years, teams, leagues, and explicit weight/position labels are stripped from all blind prompts; structural channels (e.g., era missingness or sport-specific role geometry) are explicitly documented in the referee reports.

---

## AI Assistance & License

- **License:** Creative Commons Attribution 4.0 International (`CC-BY-4.0`).
- **AI Assistance Disclosure:** Gemini, Claude, and Codex assisted with pipeline code, feature extraction, chart rendering, blind clean-room refereeing, and statistical verification under human direction.

---

## Citations

```bibtex
@dataset{pinho_2026_goat_bench_soccer_v21,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH v21: Blind 3D Biomechanics and Match Spatial Physics Benchmark of 20 Frontier AI Models Across 10 Football Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25633212},
  url          = {https://doi.org/10.5281/zenodo.25633212}
}

@dataset{pinho_2026_goat_bench_nba_v5,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH NBA v5_clean: Blind 3D Biomechanics and Career Rate Physics Benchmark of 20 Frontier AI Models Across 10 Basketball Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25641194},
  url          = {https://doi.org/10.5281/zenodo.25641194}
}

@dataset{pinho_2026_goat_bench_boxing_v6,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH Boxing v6_clean: Blind 3D Kinematics and Fight-Pacing Physics Benchmark of 20 Frontier AI Models Across 10 Boxing Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25641198},
  url          = {https://doi.org/10.5281/zenodo.25641198}
}

@dataset{pinho_2026_goat_bench_ufc_v7,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH MMA/UFC v7_expanded: Blind 3D Octagon Kinematics and Fight-Telemetry Physics Benchmark of 20 Frontier AI Models Across 10 MMA Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25641202},
  url          = {https://doi.org/10.5281/zenodo.25641202}
}

@dataset{pinho_2026_goat_bench_nfl_v3,
  author       = {Pinho, Ricardo},
  title        = {{GOAT-BENCH NFL QB v3_eq_native14: Blind 3D Throwing Biomechanics and Era-Adjusted Career Physics Benchmark Across 10 NFL Quarterback Legends}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25667031},
  url          = {https://doi.org/10.5281/zenodo.25667031}
}
```
