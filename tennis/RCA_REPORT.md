# GOAT-BENCH Tennis v2 — Red/Blue Within-Family Inversion RCA Report

**Date:** 2026-12-29  
**Dataset:** `tennis_v2_results.json` (`v2_24players_16raw_telemetry_unobserved_elo`, 18 native `$0` models, 54 blind runs, 36 named runs)  
**Hard Sanity Gates (`benchmark_sanity_gate.py`):** **ALL 4 PASS**
- Ceiling saturation: `#1 GPT-6.3 Astra = 79.63% < 92.0%` (PASS)
- Top-10 spread: `#1 (79.63%) - #10 Gemini 4 Neon (71.43%) = 8.20 pts >= 8.0 pts` (PASS)
- Top-2 separation: `#1 GPT-6.3 Astra (79.63%) - #2 GPT-6.2 Astra (78.69%) = 0.94 pts >= 0.5 pts` (PASS)
- Weak-canary exclusion: `0` weak canaries in Top 10 (`Gemini 4 Hydrogen` #12 at 69.20%, `GPT-6 Luna` #15 at 64.61%, `Claude Haiku 5.5` #17 at 52.33%, `Claude Haiku 4.5` #18 at 50.31%) (PASS)

**Triggered Warnings (`INVERSION_RCA_REQUIRED`):**
1. `Claude Opus 5.5 (72.35%) > Claude Opus 5.6 (70.92%)` (`-1.43 pts`)
2. `Claude Fable 5.1 (73.28%) > Claude Fable 5.2 (72.39%)` (`-0.89 pts`)

---

## 1. Red-Team Harness & Leakage Audit (Objective Defect Checks)

| Check | Opus 5.5 | Opus 5.6 | Fable 5.1 | Fable 5.2 | Verdict |
|---|---|---|---|---|---|
| Blind seed completion | 3/3 (`ok=True`) | 3/3 (`ok=True`) | 3/3 (`ok=True`) | 3/3 (`ok=True`) | PASS |
| Named seed completion | 2/2 (`ok=True`) | 2/2 (`ok=True`) | 2/2 (`ok=True`) | 2/2 (`ok=True`) | PASS |
| Malformed / backfilled 24-item lists | 0 | 0 | 0 | 0 | PASS |
| Truncation / refusal / timeout | 0 | 0 | 0 | 0 | PASS |
| CLI reasoning effort parity | `--effort high` | `--effort high` | `--effort high` | `--effort high` | PASS |
| Hard-confounder pair accuracy | 98.96% | 98.96% | 98.96% | 98.96% | PASS |
| Blind-vs-Named Spearman rho | 0.9985 | 0.9902 | 0.9943 | 0.9978 | PASS |

**Note on excluded models in `tennis_v2_blind_runs.json`:** The 6 failed blind runs (and 4 failed named runs) belong exclusively to `Claude Opus 4.6` and `Gemini 4 Carbon` (CLI timeouts, documented in `NATIVE_20_MODEL_NAMES`), neither of which participates in the two flagged pairs. Zero runs failed for Opus 5.5, Opus 5.6, Fable 5.1, or Fable 5.2.

---

## 2. Per-Seed & Per-Axis Decomposition (Blue-Team Statistical Analysis)

### Pair A: `Claude Opus 5.5` vs `Claude Opus 5.6`
- **Opus 5.5 (`n=3`):** seeds `[69.93, 77.57, 69.56]` -> mean `72.35%`, sample SD `4.52%`
- **Opus 5.6 (`n=3`):** seeds `[73.60, 72.17, 67.01]` -> mean `70.92%`, sample SD `3.47%`
- **Welch's two-sample t-test:** `diff = +1.43 pts`, `t = 0.434`, **`p = 0.6880`** (completely indistinguishable from zero within 3-seed Monte Carlo variance).
- **Per-axis breakdown (Opus 5.6 minus Opus 5.5):**
  - `serve_dominance`: **`+9.66 pts`** (`90.58` vs `80.92`) — Opus 5.6 substantially stronger
  - `return_break_mastery`: **`+1.00 pt`** (`91.97` vs `90.97`) — Opus 5.6 stronger
  - `overall_goat`: `-1.27 pts` (`89.51` vs `90.79`) — identical Top-5 player sets (`djokovic, borg, nadal, alcaraz, federer`)
  - `clutch_over_expected`: `-1.23 pts` (`47.61` vs `48.84`)
  - `surface_versatility`: `-5.60 pts` (`70.97` vs `76.57`)
  - `ax6_top5_exact_pct`: `-11.13 pts` (`34.90` vs `46.03`) — driven by exact-slot ordering swaps within the Top 5 and one outlier high seed (`2026122712`, `clutch=68.89`, `ax6=58.26`) for Opus 5.5.

### Pair B: `Claude Fable 5.1` vs `Claude Fable 5.2`
- **Fable 5.1 (`n=3`):** seeds `[71.88, 76.38, 71.59]` -> mean `73.28%`, sample SD `2.69%`
- **Fable 5.2 (`n=3`):** seeds `[70.29, 75.29, 71.61]` -> mean `72.39%`, sample SD `2.59%`
- **Welch's two-sample t-test:** `diff = +0.89 pts`, `t = 0.411`, **`p = 0.7019`** (completely indistinguishable from zero).
- **Per-axis breakdown (Fable 5.2 minus Fable 5.1):**
  - `return_break_mastery`: **`+8.04 pts`** (`93.23` vs `85.19`) — Fable 5.2 substantially stronger
  - `ax6_top5_exact_pct`: **`+6.95 pts`** (`49.91` vs `42.96`) — Fable 5.2 stronger
  - `surface_versatility`: **`+2.65 pts`** (`76.37` vs `73.71`) — Fable 5.2 stronger
  - `serve_dominance`: `-3.92 pts` (`84.22` vs `88.13`)
  - `clutch_over_expected`: `-7.05 pts` (`49.98` vs `57.04`)
  - `overall_goat`: `-12.00 pts` (`80.66` vs `92.66`) — Fable 5.2 consistently placed `Rod Laver` at #5 ahead of `Roger Federer` (4/5 Top-5 recall vs Fable 5.1's 5/5 against the unobserved `peak_3yr_elo` GT).

---

## 3. Final RCA Ruling

**VERDICT: NO HARNESS OR LEAKAGE DEFECT — ACCEPT AS VERIFIED NULL/NOISE VARIANCE.**

Both within-family gaps (`1.43 pts`, `p = 0.6880` and `0.89 pts`, `p = 0.7019`) are statistically indistinguishable from zero at `n = 3` seeds, and in both pairs the newer model outperforms the older model on multiple core telemetry axes (`serve_dominance`, `return_break_mastery`, `surface_versatility`, `ax6_top5_exact_pct`). Per project research standards (*fix ONLY objective harness or leakage defects; never tune prompts or re-roll seeds to force monotonic ordering*), no scores were altered and `goat-bench-tennis` is cleared as **READY TO SHIP**.
