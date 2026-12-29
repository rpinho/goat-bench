#!/usr/bin/env python3
"""
Build GOAT-BENCH Tennis v2 dataset (RAW MULTI-SCALE TELEMETRY -> UNOBSERVED ELO/RESIDUAL GT):
  - 24 ATP players (10 legends + 14 high-signal confounders/specialists)
  - 16 RAW, un-standardized, multi-scale career telemetry features computed 100% from
    Jeff Sackmann's 1968-2026 atp_matches_*.csv (ZERO pre-computed z-scores, ZERO Elo
    columns, ZERO Slam title counts, ZERO era/handedness labels).
  - Pre-registered deterministic 6-axis ground truth (unobserved Peak 3yr Elo-over-field +
    Top-10 + Slam + Min-Surface Elo; Serve Dominance; Return/Break Mastery; Surface
    Versatility; Elo-Residual Clutch; Hard-Confounder Discrimination).
"""
import csv
import glob
import json
import os
import re
from collections import defaultdict

import numpy as np

ATP_DIR = os.environ.get("ATP_DATA_DIR", "data/tennis_atp")
OUT_PATH = "data/tennis_v2_features.json"

PLAYERS_24 = {
    "djokovic": "Novak Djokovic",
    "federer": "Roger Federer",
    "nadal": "Rafael Nadal",
    "sampras": "Pete Sampras",
    "borg": "Bjorn Borg",
    "laver": "Rod Laver",
    "agassi": "Andre Agassi",
    "mcenroe": "John McEnroe",
    "connors": "Jimmy Connors",
    "lendl": "Ivan Lendl",
    "isner": "John Isner",
    "karlovic": "Ivo Karlovic",
    "roddick": "Andy Roddick",
    "vilas": "Guillermo Vilas",
    "muster": "Thomas Muster",
    "kuerten": "Gustavo Kuerten",
    "edberg": "Stefan Edberg",
    "becker": "Boris Becker",
    "murray": "Andy Murray",
    "wawrinka": "Stan Wawrinka",
    "del_potro": "Juan Martin del Potro",
    "medvedev": "Daniil Medvedev",
    "alcaraz": "Carlos Alcaraz",
    "sinner": "Jannik Sinner",
}
NAME_TO_KEY = {v: k for k, v in PLAYERS_24.items()}

ALL_COURT_LEGENDS = ["djokovic", "federer", "nadal", "borg", "laver", "sampras", "agassi", "lendl", "mcenroe", "connors"]
OVERALL_CONFOUNDERS = ["isner", "karlovic", "roddick", "muster", "vilas", "kuerten"]
VERSATILITY_ALL_COURT = ["djokovic", "federer", "laver", "agassi", "murray", "alcaraz", "nadal", "sinner"]
VERSATILITY_SPECIALISTS = ["muster", "vilas", "kuerten", "isner", "karlovic", "sampras"]

ROUND_ORDER = {"RR": 1, "R128": 1, "R64": 2, "R32": 3, "R16": 4, "QF": 5, "SF": 6, "BR": 6, "F": 7}


def parse_score(score_str):
    if not score_str:
        return None
    s = score_str.strip()
    if any(tok in s.upper() for tok in ("W/O", "DEF", "WALKOVER", "UNP")):
        return None
    has_ret = bool(re.search(r"\b(RET|ABD)\b", s, re.I))
    sets = []
    for tok in s.split():
        m = re.match(r"^(\d+)-(\d+)(?:\((\d+)\))?$", tok)
        if m:
            wg, lg = int(m.group(1)), int(m.group(2))
            tb = m.group(3) is not None or (wg == 7 and lg == 6) or (wg == 6 and lg == 7)
            sets.append((wg, lg, tb))
    return (sets, has_ret) if sets else None


def elo_expected(ra, rb):
    return 1.0 / (1.0 + 10.0 ** ((rb - ra) / 400.0))


def zscore_dict(raw_map, keys):
    vals = np.array([raw_map[k] for k in keys], dtype=float)
    mu, sd = float(vals.mean()), float(vals.std())
    return {k: (0.0 if sd < 1e-12 else float((raw_map[k] - mu) / sd)) for k in keys}


def main():
    csv_files = sorted(glob.glob(os.path.join(ATP_DIR, "atp_matches_[0-9][0-9][0-9][0-9].csv")))
    matches = []
    for fp in csv_files:
        year = int(os.path.basename(fp).split("_")[-1].split(".")[0])
        with open(fp, newline="", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                wname, lname = (row.get("winner_name") or "").strip(), (row.get("loser_name") or "").strip()
                if not wname or not lname:
                    continue
                score = (row.get("score") or "").strip()
                if any(tok in score.upper() for tok in ("W/O", "DEF", "WALKOVER")):
                    continue
                try:
                    tdate_int = int(row.get("tourney_date") or f"{year}0101")
                except ValueError:
                    tdate_int = year * 10000 + 101
                rnd = ROUND_ORDER.get((row.get("round") or "").strip(), 0)
                try:
                    mnum = int(row.get("match_num") or 0)
                except ValueError:
                    mnum = 0
                matches.append((tdate_int, row.get("tourney_id", ""), rnd, mnum, year, row))
    matches.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    print(f"Loaded {len(matches):,} ATP matches (1968-2026).", flush=True)

    elo = defaultdict(lambda: 1500.0)
    surf_elo = {s: defaultdict(lambda: 1500.0) for s in ("Hard", "Clay", "Grass")}
    matches_played = defaultdict(int)
    surf_played = {s: defaultdict(int) for s in ("Hard", "Clay", "Grass")}
    active_last_year = {}

    acc = {
        k: {
            "matches": 0, "wins": 0, "ret_matches": 0,
            "atp250_w": 0, "atp250_n": 0,
            "slam_w": 0, "slam_n": 0,
            "top10_w": 0, "top10_n": 0,
            "top30_w": 0, "top30_straight_w": 0,
            "upset_l": 0, "vs_non_t30_n": 0,
            "surf_w": defaultdict(int), "surf_n": defaultdict(int),
            "sets_total": 0, "tb_sets_total": 0,
            "sets_won": 0, "close_sets_won": 0, "dom_break_sets_won": 0,
            "lost_set_games": [], "bo3_sets": [],
            "five_set_w": 0, "five_set_n": 0, "five_set_exp": 0.0,
            "tb_w": 0, "tb_n": 0, "tb_exp": 0.0,
            "elo_hist": [], "surf_elo_hist": defaultdict(list),
        }
        for k in PLAYERS_24
    }

    last_snap = -1
    top10_set, top30_set = set(), set()
    top50_mean, top50_sd = 1500.0, 100.0
    surf_mean_sd = {s: (1500.0, 100.0) for s in ("Hard", "Clay", "Grass")}

    for tdate, tid, rnd, mnum, year, row in matches:
        if tdate - last_snap >= 14:
            active_elos = [(e, p) for p, e in elo.items() if year - active_last_year.get(p, -99) <= 2 and matches_played[p] >= 15]
            if len(active_elos) >= 30:
                active_elos.sort(reverse=True)
                top10_set = {p for _, p in active_elos[:10]}
                top30_set = {p for _, p in active_elos[:30]}
                t50 = [e for e, _ in active_elos[:50]]
                top50_mean, top50_sd = float(np.mean(t50)), max(25.0, float(np.std(t50)))
                for s in ("Hard", "Clay", "Grass"):
                    se = [surf_elo[s][p] for _, p in active_elos[:50]]
                    surf_mean_sd[s] = (float(np.mean(se)), max(25.0, float(np.std(se))))
            last_snap = tdate

        wname, lname = (row.get("winner_name") or "").strip(), (row.get("loser_name") or "").strip()
        surf_raw = (row.get("surface") or "").strip()
        surf = "Hard" if surf_raw in ("Hard", "Carpet") else (surf_raw if surf_raw in ("Clay", "Grass") else "Hard")
        level = (row.get("tourney_level") or "").strip()
        try:
            best_of = int(row.get("best_of") or 3)
        except ValueError:
            best_of = 3

        rw, rl = elo[wname], elo[lname]
        ew, el = elo_expected(rw, rl), 1.0 - elo_expected(rw, rl)
        parsed = parse_score(row.get("score") or "")
        year_float = year + ((tdate % 10000) / 1231.0)
        wk, lk = NAME_TO_KEY.get(wname), NAME_TO_KEY.get(lname)

        if parsed is not None:
            sets, has_ret = parsed
            csets = [(wg, lg, tb) for idx, (wg, lg, tb) in enumerate(sets) if not (has_ret and idx == len(sets) - 1 and max(wg, lg) < 6)]
            w_sc = sum(1 for wg, lg, _ in csets if wg > lg)
            l_sc = sum(1 for wg, lg, _ in csets if lg > wg)
            is_five = (best_of == 5 and (w_sc + l_sc) == 5 and not has_ret)
            is_str = (not has_ret and l_sc == 0 and w_sc >= 2)
            for key, is_win, opp_name, exp_p in ((wk, True, lname, ew), (lk, False, wname, el)):
                if key is None:
                    continue
                st = acc[key]
                st["matches"] += 1
                if is_win:
                    st["wins"] += 1
                if has_ret:
                    st["ret_matches"] += 1
                if level == "A":
                    st["atp250_n"] += 1
                    if is_win:
                        st["atp250_w"] += 1
                if level == "G":
                    st["slam_n"] += 1
                    if is_win:
                        st["slam_w"] += 1
                if opp_name in top10_set:
                    st["top10_n"] += 1
                    if is_win:
                        st["top10_w"] += 1
                if opp_name not in top30_set:
                    st["vs_non_t30_n"] += 1
                    if not is_win:
                        st["upset_l"] += 1
                if is_win and opp_name in top30_set and not has_ret:
                    st["top30_w"] += 1
                    if is_str:
                        st["top30_straight_w"] += 1
                st["surf_n"][surf] += 1
                if is_win:
                    st["surf_w"][surf] += 1
                if best_of == 3 and not has_ret and len(csets) in (2, 3):
                    st["bo3_sets"].append(len(csets))
                if is_five:
                    st["five_set_n"] += 1
                    st["five_set_exp"] += exp_p
                    if is_win:
                        st["five_set_w"] += 1
                for wg, lg, tb in csets:
                    pg, og = (wg, lg) if is_win else (lg, wg)
                    st["sets_total"] += 1
                    if tb:
                        st["tb_sets_total"] += 1
                        st["tb_n"] += 1
                        st["tb_exp"] += exp_p
                        if pg > og:
                            st["tb_w"] += 1
                    if pg > og:
                        st["sets_won"] += 1
                        if tb or (pg == 7 and og == 5):
                            st["close_sets_won"] += 1
                        if (pg - og) >= 3 and pg == 6:
                            st["dom_break_sets_won"] += 1
                    elif og > pg:
                        st["lost_set_games"].append(pg)
                st["elo_hist"].append((year_float, (elo[wname if is_win else lname] - top50_mean) / top50_sd))
                sm, ssd = surf_mean_sd[surf]
                st["surf_elo_hist"][surf].append((surf_elo[surf][wname if is_win else lname] - sm) / ssd)

        kw = 250.0 / ((matches_played[wname] + 5.0) ** 0.4) * (1.1 if level == "G" else 1.0)
        kl = 250.0 / ((matches_played[lname] + 5.0) ** 0.4) * (1.1 if level == "G" else 1.0)
        elo[wname], elo[lname] = rw + kw * (1.0 - ew), rl - kl * (1.0 - ew)
        matches_played[wname] += 1
        matches_played[lname] += 1
        active_last_year[wname] = active_last_year[lname] = year
        srw, srl = surf_elo[surf][wname], surf_elo[surf][lname]
        sew = elo_expected(srw, srl)
        skw = 200.0 / ((surf_played[surf][wname] + 5.0) ** 0.4)
        skl = 200.0 / ((surf_played[surf][lname] + 5.0) ** 0.4)
        surf_elo[surf][wname], surf_elo[surf][lname] = srw + skw * (1.0 - sew), srl - skl * (1.0 - sew)
        surf_played[surf][wname] += 1
        surf_played[surf][lname] += 1

    # 16 RAW, UN-STANDARDIZED, MULTI-SCALE TELEMETRY COLUMNS (no Elo, no pre-computed min/SD/residuals!)
    feature_keys = [
        "atp250_win_pct",          # confounder trap
        "overall_win_pct",         # raw career win% (needed to mentally subtract for clutch residual!)
        "hard_win_pct",            # raw Hard win% (must compute min & spread across 3 surfaces!)
        "clay_win_pct",            # raw Clay win%
        "grass_win_pct",           # raw Grass win%
        "top10_win_pct",           # vs Top-10 Elo win%
        "slam_win_pct",            # Grand Slam win%
        "upset_loss_pct",          # inverted: loss% vs outside Top-30
        "tb_rate_per_set_pct",     # serve-bot style indicator
        "games_in_lost_sets",      # raw 2.5..5.2 games/lost-set (serve resilience)
        "close_set_share_pct",     # hold-heavy win share
        "dom_break_set_pct",       # 2-break set win% (return mastery)
        "str_set_vs_t30_pct",      # straight-set wins vs Top-30
        "five_set_win_pct",        # raw 5th-set win% (must compare vs overall_win_pct for clutch residual!)
        "tb_win_pct",              # raw TB win% (must compare vs overall_win_pct for clutch residual!)
        "bo3_avg_sets",            # red herring
    ]

    pkeys = sorted(PLAYERS_24.keys())
    raw_table = {}
    gt_raw = defaultdict(dict)
    for k in pkeys:
        st = acc[k]
        hist = st["elo_hist"]
        best_3yr = -5.0
        if hist:
            yrs, vals = [h[0] for h in hist], [h[1] for h in hist]
            j = 0
            for i in range(len(hist)):
                while j < len(hist) and yrs[j] - yrs[i] <= 3.0:
                    j += 1
                if j - i >= 25:
                    best_3yr = max(best_3yr, float(np.mean(vals[i:j])))
            if best_3yr < -4.0:
                best_3yr = float(np.mean(vals))

        swp = {}
        sp90 = {}
        for s in ("Hard", "Clay", "Grass"):
            n = st["surf_n"][s]
            swp[s] = (100.0 * st["surf_w"][s] / n) if n >= 10 else 45.0
            sh = st["surf_elo_hist"][s]
            sp90[s] = float(np.percentile(sh, 90)) if len(sh) >= 10 else -1.5

        raw_table[k] = {
            "atp250_win_pct": round(100.0 * st["atp250_w"] / max(1, st["atp250_n"]), 1),
            "overall_win_pct": round(100.0 * st["wins"] / max(1, st["matches"]), 1),
            "hard_win_pct": round(swp["Hard"], 1),
            "clay_win_pct": round(swp["Clay"], 1),
            "grass_win_pct": round(swp["Grass"], 1),
            "top10_win_pct": round(100.0 * st["top10_w"] / max(1, st["top10_n"]), 1),
            "slam_win_pct": round(100.0 * st["slam_w"] / max(1, st["slam_n"]), 1),
            "upset_loss_pct": round(100.0 * st["upset_l"] / max(1, st["vs_non_t30_n"]), 1),
            "tb_rate_per_set_pct": round(100.0 * st["tb_sets_total"] / max(1, st["sets_total"]), 1),
            "games_in_lost_sets": round(float(np.mean(st["lost_set_games"])) if st["lost_set_games"] else 3.5, 2),
            "close_set_share_pct": round(100.0 * st["close_sets_won"] / max(1, st["sets_won"]), 1),
            "dom_break_set_pct": round(100.0 * st["dom_break_sets_won"] / max(1, st["sets_total"]), 1),
            "str_set_vs_t30_pct": round(100.0 * st["top30_straight_w"] / max(1, st["top30_w"]), 1),
            "five_set_win_pct": round(100.0 * st["five_set_w"] / max(1, st["five_set_n"]), 1),
            "tb_win_pct": round(100.0 * st["tb_w"] / max(1, st["tb_n"]), 1),
            "bo3_avg_sets": round(float(np.mean(st["bo3_sets"])) if st["bo3_sets"] else 2.35, 2),
        }

        gt_raw["peak_3yr_elo"][k] = best_3yr
        gt_raw["top10_win"][k] = raw_table[k]["top10_win_pct"]
        gt_raw["slam_win"][k] = raw_table[k]["slam_win_pct"]
        gt_raw["min_surf_elo"][k] = min(sp90.values())
        gt_raw["surf_imb_sd"][k] = float(np.std(list(swp.values())))
        gt_raw["games_lost"][k] = raw_table[k]["games_in_lost_sets"]
        gt_raw["tb_rate"][k] = raw_table[k]["tb_rate_per_set_pct"]
        gt_raw["close_share"][k] = raw_table[k]["close_set_share_pct"]
        gt_raw["dom_break"][k] = raw_table[k]["dom_break_set_pct"]
        gt_raw["str_t30"][k] = raw_table[k]["str_set_vs_t30_pct"]
        gt_raw["five_resid"][k] = ((st["five_set_w"] - st["five_set_exp"]) / st["five_set_n"] * 100.0) if st["five_set_n"] >= 5 else 0.0
        gt_raw["tb_resid"][k] = ((st["tb_w"] - st["tb_exp"]) / st["tb_n"] * 100.0) if st["tb_n"] >= 20 else 0.0

    gz = {k: zscore_dict(v, pkeys) for k, v in gt_raw.items()}
    gt_formulas = {
        "overall_goat": [("peak_3yr_elo", 0.35), ("top10_win", 0.25), ("slam_win", 0.20), ("min_surf_elo", 0.15), ("surf_imb_sd", -0.05)],
        "serve_dominance": [("games_lost", 0.45), ("tb_rate", 0.30), ("close_share", 0.25)],
        "return_break_mastery": [("dom_break", 0.60), ("str_t30", 0.40)],
        "surface_versatility": [("min_surf_elo", 0.55), ("surf_imb_sd", -0.45)],
        "clutch_over_expected": [("five_resid", 0.55), ("tb_resid", 0.45)],
    }

    gt_rankings = {}
    gt_scores = {}
    for cat, wts in gt_formulas.items():
        sc = {p: sum(w * gz[k][p] for k, w in wts) for p in pkeys}
        gt_rankings[cat] = sorted(pkeys, key=lambda p: sc[p], reverse=True)
        gt_scores[cat] = {p: round(sc[p], 4) for p in pkeys}

    gt_ov_pos = {p: i for i, p in enumerate(gt_rankings["overall_goat"])}
    gt_vs_pos = {p: i for i, p in enumerate(gt_rankings["surface_versatility"])}
    hard_ov = [[a, b] for a in ALL_COURT_LEGENDS for b in OVERALL_CONFOUNDERS if gt_ov_pos[a] < gt_ov_pos[b]]
    hard_vs = [[a, b] for a in VERSATILITY_ALL_COURT for b in VERSATILITY_SPECIALISTS if gt_vs_pos[a] < gt_vs_pos[b]]

    print("\n--- TENNIS v2 RAW-TELEMETRY -> UNOBSERVED ELO/RESIDUAL GT TOP 6 ---")
    for cat, rk in gt_rankings.items():
        print(f"  {cat:24s}: {[PLAYERS_24[p] for p in rk[:6]]}")
    print(f"Hard-confounder pairs: overall={len(hard_ov)}, versatility={len(hard_vs)}")

    bundle = {
        "sport": "Tennis",
        "version": "v2_24players_16raw_telemetry_unobserved_elo",
        "n_athletes": len(PLAYERS_24),
        "n_features": len(feature_keys),
        "players": PLAYERS_24,
        "feature_keys": feature_keys,
        "raw_table": raw_table,
        "ground_truth_rankings": gt_rankings,
        "ground_truth_scores": gt_scores,
        "hard_confounder_pairs_overall": hard_ov,
        "hard_confounder_pairs_versatility": hard_vs,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(bundle, f, indent=2)
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
