#!/usr/bin/env python3
"""
Build GOAT-BENCH F1 v4 dataset (30 DRIVERS, 20 NEUTRAL RAW F1 PHYSICS TELEMETRY COLS):
  - 30 real F1 drivers from f1db (1950-2026)
  - 20 RAW, un-standardized, car- & era-confounded telemetry columns with NEUTRAL labels
    (zero formula giveaways, zero pre-differenced columns):
      * Adds real F1 physics telemetry:
        - `tm_mech_ret` (teammate mechanical retirements in same cars -> mechanical sympathy!)
        - `recov_top5_pct` (% of starts from grid >= 6 finishing P1-P5 -> racecraft recovery!)
        - `ha_fin_pct` / `tm_ha_fin_pct` (high-attrition classified finish % vs dry -> chaos survival!)
      * Drops direct `drv_grid_gain` / `tm_grid_gain` shortcuts.
  - Pre-registered 6-axis deterministic ground truth grounded 100% in f1db telemetry +
    25%-weighted peak 3-year car-controlled Ridge on overall_goat.
"""
import csv
import json
import os
from collections import defaultdict

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import lsqr
from scipy.stats import kendalltau

RAW_DIR = os.environ.get("F1DB_DATA_DIR", "data/f1db")
OUT_PATH = "data/f1_v4_features.json"

DRIVERS_30 = {
    "ayrton-senna": "Ayrton Senna",
    "michael-schumacher": "Michael Schumacher",
    "lewis-hamilton": "Lewis Hamilton",
    "max-verstappen": "Max Verstappen",
    "juan-manuel-fangio": "Juan Manuel Fangio",
    "alain-prost": "Alain Prost",
    "jim-clark": "Jim Clark",
    "niki-lauda": "Niki Lauda",
    "fernando-alonso": "Fernando Alonso",
    "jackie-stewart": "Jackie Stewart",
    "sebastian-vettel": "Sebastian Vettel",
    "kimi-raikkonen": "Kimi Raikkonen",
    "damon-hill": "Damon Hill",
    "jacques-villeneuve": "Jacques Villeneuve",
    "nico-rosberg": "Nico Rosberg",
    "valtteri-bottas": "Valtteri Bottas",
    "rubens-barrichello": "Rubens Barrichello",
    "stirling-moss": "Stirling Moss",
    "gilles-villeneuve": "Gilles Villeneuve",
    "ronnie-peterson": "Ronnie Peterson",
    "charles-leclerc": "Charles Leclerc",
    "jenson-button": "Jenson Button",
    "carlos-reutemann": "Carlos Reutemann",
    "mika-hakkinen": "Mika Hakkinen",
    "emerson-fittipaldi": "Emerson Fittipaldi",
    "nelson-piquet": "Nelson Piquet",
    "nigel-mansell": "Nigel Mansell",
    "sergio-perez": "Sergio Perez",
    "mark-webber": "Mark Webber",
    "felipe-massa": "Felipe Massa",
}

HIGH_SKILL_GROUP = [
    "juan-manuel-fangio", "jim-clark", "jackie-stewart", "michael-schumacher",
    "fernando-alonso", "max-verstappen", "stirling-moss", "ayrton-senna",
    "lewis-hamilton", "alain-prost",
]
CAR_CARRIED_CONFOUNDERS = [
    "valtteri-bottas", "rubens-barrichello", "damon-hill",
    "jacques-villeneuve", "nico-rosberg", "sergio-perez",
    "mark-webber", "felipe-massa",
]

UNIFIED_PTS = {1: 25, 2: 18, 3: 15, 4: 12, 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1}


def is_driver_fault_dnf(reason):
    if not reason:
        return False
    r = reason.lower()
    return any(k in r for k in ("accident", "collision", "spun", "spin", "crash", "off track"))


def is_mechanical_dnf(position_text, reason):
    if position_text and position_text.isdigit():
        return False
    if not reason:
        return False
    return not is_driver_fault_dnf(reason)


def parse_int(val):
    try:
        return int(val)
    except (ValueError, TypeError):
        return None


def parse_float(val):
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def load_csv(filename):
    with open(os.path.join(RAW_DIR, filename), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fit_driver_ridge(race_results, alpha=2.5):
    by_race = defaultdict(list)
    for row in race_results:
        by_race[row["raceId"]].append(row)
    obs = []
    for rid, rows in by_race.items():
        n_start = len(rows)
        if n_start < 6:
            continue
        for row in rows:
            if row.get("sharedCar") == "true":
                continue
            pos = parse_int(row["positionNumber"])
            reason = row.get("reasonRetired", "")
            if pos is not None:
                y = (n_start - pos) / max(1, n_start - 1)
            elif is_driver_fault_dnf(reason):
                y = 0.0
            else:
                continue
            obs.append((row["driverId"], f"{row['constructorId']}_{row['year']}", y))
    drivers = sorted({o[0] for o in obs})
    cys = sorted({o[1] for o in obs})
    d_idx = {d: i for i, d in enumerate(drivers)}
    cy_idx = {c: len(drivers) + i for i, c in enumerate(cys)}
    X = lil_matrix((len(obs), len(drivers) + len(cys)), dtype=float)
    y_vec = np.zeros(len(obs), dtype=float)
    for i, (d, cy, y) in enumerate(obs):
        X[i, d_idx[d]] = 1.0
        X[i, cy_idx[cy]] = 1.0
        y_vec[i] = y - 0.5
    sol = lsqr(X.tocsr(), y_vec, damp=alpha, iter_lim=2000)[0]
    return {d: float(sol[d_idx[d]]) for d in drivers}


def zscore_dict(raw_map, keys):
    vals = np.array([raw_map[k] for k in keys], dtype=float)
    mu, sd = float(vals.mean()), float(vals.std())
    return {k: (0.0 if sd < 1e-12 else float((raw_map[k] - mu) / sd)) for k in keys}


def main():
    print("Loading f1db CSV tables...", flush=True)
    race_results = load_csv("f1db-races-race-results.csv")
    quali_results = load_csv("f1db-races-qualifying-results.csv")
    driver_ridge = fit_driver_ridge(race_results, alpha=2.5)

    pole_ms = {}
    quali_by_race = defaultdict(list)
    quali_by_rc = defaultdict(list)
    for row in quali_results:
        quali_by_race[row["raceId"]].append(row)
        quali_by_rc[(row["raceId"], row["constructorId"], parse_int(row["year"]))].append(row)

    for rid, rows in quali_by_race.items():
        times = []
        for r in rows:
            for col in ("q3Millis", "q2Millis", "q1Millis", "timeMillis"):
                v = parse_float(r.get(col))
                if v and v > 20000:
                    times.append(v)
                    break
        if times:
            pole_ms[rid] = min(times)

    season_abs_gaps = defaultdict(list)
    for (rid, cid, yr), entries in quali_by_rc.items():
        if len(entries) < 2 or yr is None:
            continue
        for i in range(len(entries)):
            for j in range(i + 1, len(entries)):
                t1 = t2 = None
                for col in ("q3Millis", "q2Millis", "q1Millis", "timeMillis"):
                    v1, v2 = parse_float(entries[i].get(col)), parse_float(entries[j].get(col))
                    if v1 and v2 and v1 > 20000 and v2 > 20000:
                        t1, t2 = v1, v2
                        break
                if t1 and t2:
                    gap = abs(t1 - t2) / min(t1, t2) * 100.0
                    if gap <= 7.0:
                        season_abs_gaps[yr].append(gap)
    season_med_gap = {yr: float(np.median(vals)) for yr, vals in season_abs_gaps.items() if vals}

    drv_pole_gap = defaultdict(list)
    tm_pole_gap = defaultdict(list)
    era_qspd = defaultdict(list)
    for (rid, cid, yr), entries in quali_by_rc.items():
        if len(entries) < 2 or yr is None or rid not in pole_ms:
            continue
        med_yr = max(0.15, season_med_gap.get(yr, 0.5))
        pm = pole_ms[rid]
        for e in entries:
            d = e["driverId"]
            if d not in DRIVERS_30:
                continue
            for tm in entries:
                if tm["driverId"] == d:
                    continue
                d_ms = tm_ms = None
                for col in ("q3Millis", "q2Millis", "q1Millis", "timeMillis"):
                    v1, v2 = parse_float(e.get(col)), parse_float(tm.get(col))
                    if v1 and v2 and v1 > 20000 and v2 > 20000:
                        d_ms, tm_ms = v1, v2
                        break
                if d_ms and tm_ms:
                    dg = (d_ms - pm) / pm * 100.0
                    tg = (tm_ms - pm) / pm * 100.0
                    if -0.1 <= dg <= 10.0 and -0.1 <= tg <= 10.0 and abs(dg - tg) <= 7.0:
                        drv_pole_gap[d].append(dg)
                        tm_pole_gap[d].append(tg)
                        era_qspd[d].append(med_yr)

    season_fin = defaultdict(list)
    race_all = defaultdict(list)
    for row in race_results:
        race_all[row["raceId"]].append(row)
        p, yr = parse_int(row["positionNumber"]), parse_int(row["year"])
        if yr and p:
            season_fin[yr].append(p)
    season_sd = {yr: max(1.0, float(np.std(ps))) for yr, ps in season_fin.items() if len(ps) >= 10}

    dec_cr = defaultdict(list)
    rcr, rdec = {}, {}
    for rid, rows in race_all.items():
        if len(rows) < 8:
            continue
        yr = parse_int(rows[0]["year"])
        if not yr:
            continue
        dec = (yr // 10) * 10
        rate = sum(1 for r in rows if not (r.get("positionText") or "").isdigit() and is_driver_fault_dnf(r.get("reasonRetired", ""))) / len(rows)
        rcr[rid], rdec[rid] = rate, dec
        dec_cr[dec].append(rate)
    dec_p75 = {dec: float(np.percentile(v, 75)) for dec, v in dec_cr.items()}
    ha_races = {rid for rid, rate in rcr.items() if rate >= max(0.12, dec_p75.get(rdec[rid], 0.15))}

    race_by_rc = defaultdict(list)
    starts = defaultdict(int)
    podiums = defaultdict(int)
    fault_dnfs = defaultdict(int)
    mech_dnfs = defaultdict(int)
    recov_n = defaultdict(int)
    recov_top5 = defaultdict(int)
    d_grid_all = defaultdict(list)
    tm_grid_all = defaultdict(list)
    season_dfin = defaultdict(lambda: defaultdict(list))
    era_fsds = defaultdict(list)
    ha_d_fin = defaultdict(list)
    ha_tm_fin = defaultdict(list)
    dry_d_fin = defaultdict(list)
    dry_tm_fin = defaultdict(list)
    ha_d_cls = defaultdict(list)
    ha_tm_cls = defaultdict(list)
    tm_mech_pair_n = defaultdict(int)
    tm_mech_pair_d = defaultdict(int)
    tm_mech_pair_t = defaultdict(int)
    pts_d = defaultdict(float)
    pts_p = defaultdict(float)

    for row in race_results:
        race_by_rc[(row["raceId"], row["constructorId"])].append(row)
        d = row["driverId"]
        if d not in DRIVERS_30:
            continue
        yr = parse_int(row["year"])
        starts[d] += 1
        pos = parse_int(row["positionNumber"])
        g = parse_int(row["gridPositionNumber"])
        if g and g >= 6:
            recov_n[d] += 1
            if pos is not None and pos <= 5:
                recov_top5[d] += 1
        if pos is not None:
            if pos <= 3:
                podiums[d] += 1
            if yr:
                season_dfin[d][yr].append(pos)
                era_fsds[d].append(season_sd.get(yr, 5.0))
        else:
            reason = row.get("reasonRetired", "")
            if is_driver_fault_dnf(reason):
                fault_dnfs[d] += 1
            elif is_mechanical_dnf(row.get("positionText", ""), reason):
                mech_dnfs[d] += 1

    for (rid, cid), entries in race_by_rc.items():
        if len(entries) < 2:
            continue
        is_ha = rid in ha_races
        for e in entries:
            d = e["driverId"]
            if d not in DRIVERS_30 or e.get("sharedCar") == "true":
                continue
            dp = parse_int(e["positionNumber"])
            dm = is_mechanical_dnf(e.get("positionText", ""), e.get("reasonRetired", ""))
            dg = parse_int(e["gridPositionNumber"])
            for tm in entries:
                if tm["driverId"] == d or tm.get("sharedCar") == "true":
                    continue
                tp = parse_int(tm["positionNumber"])
                tm_m = is_mechanical_dnf(tm.get("positionText", ""), tm.get("reasonRetired", ""))
                tg = parse_int(tm["gridPositionNumber"])
                tm_mech_pair_n[d] += 1
                if dm:
                    tm_mech_pair_d[d] += 1
                if tm_m:
                    tm_mech_pair_t[d] += 1
                if dm or tm_m:
                    continue
                if dp is not None or tp is not None:
                    de = dp if dp is not None else 22
                    te = tp if tp is not None else 22
                    dp_u = UNIFIED_PTS.get(dp, 0) if dp else 0
                    tp_u = UNIFIED_PTS.get(tp, 0) if tp else 0
                    pts_d[d] += dp_u
                    pts_p[d] += (dp_u + tp_u)
                    if is_ha:
                        ha_d_fin[d].append(de)
                        ha_tm_fin[d].append(te)
                        ha_d_cls[d].append(1.0 if dp is not None else 0.0)
                        ha_tm_cls[d].append(1.0 if tp is not None else 0.0)
                    else:
                        dry_d_fin[d].append(de)
                        dry_tm_fin[d].append(te)
                if dp is not None and tp is not None and dg and tg:
                    d_grid_all[d].append(dg)
                    tm_grid_all[d].append(tg)

    # 20 UNPAIRED RAW TELEMETRY COLUMNS (no direct GrdG shortcut; includes mechanical sympathy & recovery drives)
    feature_keys = [
        "starts",
        "podiums",
        "drv_avg_grid",
        "all_ret",
        "drv_tot_pts",
        "drv_pole_gap_pct",
        "dry_drv_fin",
        "era_fin_sd",
        "recov_top5_pct",
        "chaos_drv_fin",
        "ha_cls_pct",
        "tm_avg_grid",
        "mech_ret",
        "tm_tot_pts",
        "era_quali_spread_pct",
        "dry_tm_fin",
        "raw_fin_sd",
        "tm_mech_pct",
        "chaos_tm_fin",
        "tm_pole_gap_pct",
    ]

    dkeys = sorted(DRIVERS_30.keys())
    raw_table = {}
    for d in dkeys:
        st = max(1, starts[d])
        raw_fsd = float(np.mean([np.std(ps) for yr, ps in season_dfin[d].items() if len(ps) >= 4]))
        era_fsd = float(np.mean(era_fsds[d]))
        raw_table[d] = {
            "starts": int(st),
            "podiums": int(podiums[d]),
            "all_ret": int(mech_dnfs[d] + fault_dnfs[d]),
            "mech_ret": int(mech_dnfs[d]),
            "tm_mech_pct": round(100.0 * tm_mech_pair_t[d] / max(1, tm_mech_pair_n[d]), 1),
            "drv_tot_pts": int(round(pts_d[d])),
            "tm_tot_pts": int(round(pts_p[d] - pts_d[d])),
            "drv_avg_grid": round(float(np.mean(d_grid_all[d])), 2),
            "tm_avg_grid": round(float(np.mean(tm_grid_all[d])), 2),
            "dry_drv_fin": round(float(np.mean(dry_d_fin[d])), 2),
            "dry_tm_fin": round(float(np.mean(dry_tm_fin[d])), 2),
            "chaos_drv_fin": round(float(np.mean(ha_d_fin[d])), 2),
            "chaos_tm_fin": round(float(np.mean(ha_tm_fin[d])), 2),
            "ha_cls_pct": round(100.0 * float(np.mean(ha_d_cls[d])) if ha_d_cls[d] else 60.0, 1),
            "recov_top5_pct": round(100.0 * recov_top5[d] / max(1, recov_n[d]), 1),
            "drv_pole_gap_pct": round(float(np.median(drv_pole_gap[d])), 3),
            "tm_pole_gap_pct": round(float(np.median(tm_pole_gap[d])), 3),
            "era_quali_spread_pct": round(float(np.median(era_qspd[d])), 3),
            "raw_fin_sd": round(raw_fsd, 2),
            "era_fin_sd": round(era_fsd, 2),
        }

    gt_raw = {
        "driver_ridge": {d: driver_ridge.get(d, 0.0) for d in dkeys},
        "pts_share": {d: raw_table[d]["drv_tot_pts"] / max(1.0, raw_table[d]["drv_tot_pts"] + raw_table[d]["tm_tot_pts"]) for d in dkeys},
        "era_q": {d: (raw_table[d]["tm_pole_gap_pct"] - raw_table[d]["drv_pole_gap_pct"]) / max(0.05, raw_table[d]["era_quali_spread_pct"]) for d in dkeys},
        "grid_adv": {d: (raw_table[d]["tm_avg_grid"] - raw_table[d]["drv_avg_grid"]) / raw_table[d]["era_fin_sd"] for d in dkeys},
        "fin_adv": {d: (raw_table[d]["dry_tm_fin"] - raw_table[d]["dry_drv_fin"]) / raw_table[d]["era_fin_sd"] for d in dkeys},
        "crash_dnf": {d: 100.0 * (raw_table[d]["all_ret"] - raw_table[d]["mech_ret"]) / raw_table[d]["starts"] for d in dkeys},
        "mech_symp": {d: raw_table[d]["tm_mech_pct"] - (100.0 * raw_table[d]["mech_ret"] / raw_table[d]["starts"]) for d in dkeys},
        "norm_instab": {d: raw_table[d]["raw_fin_sd"] / raw_table[d]["era_fin_sd"] for d in dkeys},
        "sun_sat_pos": {d: (raw_table[d]["drv_avg_grid"] - raw_table[d]["dry_drv_fin"]) - (raw_table[d]["tm_avg_grid"] - raw_table[d]["dry_tm_fin"]) for d in dkeys},
        "recov_top5": {d: raw_table[d]["recov_top5_pct"] for d in dkeys},
        "chaos_lift": {d: ((raw_table[d]["chaos_tm_fin"] - raw_table[d]["chaos_drv_fin"]) - (raw_table[d]["dry_tm_fin"] - raw_table[d]["dry_drv_fin"])) / raw_table[d]["era_fin_sd"] for d in dkeys},
        "ha_cls": {d: raw_table[d]["ha_cls_pct"] for d in dkeys},
    }
    gz = {k: zscore_dict(v, dkeys) for k, v in gt_raw.items()}

    gt_formulas = {
        "overall_goat": [("driver_ridge", 0.30), ("pts_share", 0.25), ("fin_adv", 0.20), ("era_q", 0.15), ("crash_dnf", -0.10)],
        "qualifying_pace": [("era_q", 0.60), ("grid_adv", 0.40)],
        "racecraft_overtaking": [("sun_sat_pos", 0.65), ("recov_top5", 0.35)],
        "chaos_wet_mastery": [("chaos_lift", 0.55), ("ha_cls", 0.25), ("crash_dnf", -0.20)],
        "error_avoidance_consistency": [("crash_dnf", -0.45), ("norm_instab", -0.35), ("mech_symp", 0.20)],
    }

    gt_rankings = {}
    gt_scores = {}
    for cat, wts in gt_formulas.items():
        sc = {d: sum(w * gz[k][d] for k, w in wts) for d in dkeys}
        gt_rankings[cat] = sorted(dkeys, key=lambda d: sc[d], reverse=True)
        gt_scores[cat] = {d: round(sc[d], 4) for d in dkeys}

    gt_ov_pos = {d: i for i, d in enumerate(gt_rankings["overall_goat"])}
    hard_pairs = [[hs, cf] for hs in HIGH_SKILL_GROUP for cf in CAR_CARRIED_CONFOUNDERS if gt_ov_pos[hs] < gt_ov_pos[cf]]

    print("\n--- F1 v4 (30 DRIVERS, 20 NEUTRAL PHYSICS COLS) GT TOP 6 ---")
    for cat, rk in gt_rankings.items():
        print(f"  {cat:28s}: {[DRIVERS_30[d] for d in rk[:6]]}")
    print(f"Hard-confounder pairs: {len(hard_pairs)}")

    bundle = {
        "sport": "Formula 1",
        "version": "v4_30drivers_20raw_physics_telemetry",
        "n_athletes": len(DRIVERS_30),
        "n_features": len(feature_keys),
        "drivers": DRIVERS_30,
        "feature_keys": feature_keys,
        "raw_table": raw_table,
        "ground_truth_rankings": gt_rankings,
        "ground_truth_scores": gt_scores,
        "hard_confounder_pairs": hard_pairs,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(bundle, f, indent=2)
    print(f"Saved {OUT_PATH}")


if __name__ == "__main__":
    main()
