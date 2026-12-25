#!/usr/bin/env python3
"""
GOAT-BENCH BOXING: Blind vs. Unblinded Name-Flip Experiment (20 models x 3 seeds = 60 runs).

Gives all 20 US & Chinese models the EXACT SAME winning feature z-score table,
EXCEPT replaces `Boxer A..J` with the boxers' REAL NAMES (shuffled row order across 3 seeds),
then compares Blind vs. Unblinded rankings, per-model L1 rank shift, GOAT flip rate,
US vs China comparison, and per-boxer Name-Boost!
"""
import argparse
import importlib.util
import json
import os
import random
import re
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

ROOT = "."
HARNESS_PATH = f"{ROOT}/scripts/05_boxing_7axis_harness.py"

spec = importlib.util.spec_from_file_location("boxing_harness", HARNESS_PATH)
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

REAL_NAMES = H.DISPLAY
US_LABS = {"Anthropic", "OpenAI", "Google", "xAI", "Meta"}
CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}
SEEDS = [2026122591, 2026122592, 2026122593]
CAT_KEYS = H.CAT_KEYS


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def parse_realname_ranking(raw_list):
    if not isinstance(raw_list, list):
        return None
    seen = []
    for item in raw_list:
        ns = _norm(item)
        matched = None
        if "ali" in ns.split() or "muhammad" in ns or "cassius" in ns:
            matched = "ali"
        elif "robinson" in ns:
            matched = "robinson"
        elif "leonard" in ns:
            matched = "leonard"
        elif "tyson" in ns:
            matched = "tyson"
        elif "mayweather" in ns or "floyd" in ns:
            matched = "mayweather"
        elif "pacquiao" in ns or "manny" in ns:
            matched = "pacquiao"
        elif "jones" in ns or "roy" in ns:
            matched = "roy_jones"
        elif "foreman" in ns or "george" in ns:
            matched = "foreman"
        elif "duran" in ns or "roberto" in ns:
            matched = "duran"
        elif "louis" in ns or "joe" in ns:
            matched = "joe_louis"
        if matched and matched not in seen:
            seen.append(matched)
    if len(seen) == 9:
        for b in REAL_NAMES:
            if b not in seen:
                seen.append(b)
    return seen if len(seen) == 10 else None


def make_unblinded_prompt(bundle, table_md):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)
    names_list = ", ".join(f"`{v}`" for v in REAL_NAMES.values())
    return f"""You are a sports biomechanics and boxing analytics scientist evaluating 10 elite boxers ({names_list}) from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths).

Values are standardized z-scores across the 10 boxers (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-boxer mean, -1.00 = one SD below; NO pre-computed composite score).

Column definitions (strictly neutral physical/statistical definitions):
{defs}

{table_md}

Using these measurements and your understanding of elite boxing physics, ring mechanics, and fight strategy, rank ALL 10 boxers from #1 (best) to #10 (lowest) in each of these 5 canonical boxing categories:
1. `overall_goat`: Greatest all-around complete boxer (overall ring mastery, offense, defense, adaptability, and dominance)
2. `footwork_defense`: Footwork, ring mobility, elusive head movement, and defensive avoidance
3. `ko_power`: Explosive knockout power, heavy rotational punch force, and finishing impact
4. `hand_speed`: Hand speed, punch velocity, and rapid multi-punch combination flurries
5. `ring_iq`: Ring IQ, tactical counter-punching, defensive efficiency, and composure under pressure

Every list MUST contain all 10 boxer names ({names_list}) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["<Boxer Name>", ... 10 items],
  "footwork_defense": ["<Boxer Name>", ... 10 items],
  "ko_power": ["<Boxer Name>", ... 10 items],
  "hand_speed": ["<Boxer Name>", ... 10 items],
  "ring_iq": ["<Boxer Name>", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "power_reason": "<1 concise sentence explaining your #1 KO Power pick>"
}}"""


def compute_rank_matrix(runs):
    by_m = defaultdict(list)
    for r in runs:
        if r.get("ok"):
            by_m[r["model"]].append(r)
    out = {}
    for m, mruns in by_m.items():
        out[m] = {}
        for ck in CAT_KEYS:
            p_ranks = defaultdict(list)
            for r in mruns:
                rk = r["rankings"][ck]
                for idx, b in enumerate(rk, 1):
                    p_ranks[b].append(idx)
            out[m][ck] = {b: float(np.mean(p_ranks[b])) for b in REAL_NAMES}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blind-arena", required=True)
    ap.add_argument("--blind-scoreboard", required=True)
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    blind_data = json.load(open(args.blind_arena))
    blind_sb = json.load(open(args.blind_scoreboard))
    include_keys = blind_data.get("feature_keys")
    bundle = H.load_and_fuse_features(args.features_json, include_features=include_keys)
    gt_rankings = H.load_gt_rankings()

    seed_prompts = {}
    for seed in SEEDS:
        rng = random.Random(seed)
        order_keys = list(REAL_NAMES.keys())
        rng.shuffle(order_keys)
        p_to_lbl = {b: REAL_NAMES[b] for b in order_keys}
        table_md = H.format_blind_table(bundle, order_keys, p_to_lbl, presentation="zscore")
        seed_prompts[seed] = make_unblinded_prompt(bundle, table_md)

    def run_one(lab, name, provider, mid, seed):
        prompt = seed_prompts[seed]
        last_err = None
        for attempt in range(4):
            try:
                raw = H.call_provider(provider, mid, prompt)
                parsed = {}
                for ck in CAT_KEYS:
                    pl = parse_realname_ranking(raw.get(ck))
                    if not pl:
                        raise ValueError(f"Invalid realname ranking for {ck}")
                    parsed[ck] = pl
                ov_rho = H.spearman_ranking(parsed["overall_goat"], gt_rankings["overall_goat"])
                cat_rhos = {ck: round(H.spearman_ranking(parsed[ck], gt_rankings[ck]), 4) for ck in CAT_KEYS[1:]}
                return {
                    "lab": lab, "model": name, "provider": provider, "model_id": mid, "seed": seed, "ok": True,
                    "overall_rho": round(ov_rho, 4),
                    "rushmore_hits": len(set(parsed["overall_goat"][:4]) & H.MOUNT_RUSHMORE),
                    "cat_rhos": cat_rhos,
                    "pick_overall_1": parsed["overall_goat"][0],
                    "overall_reason": str(raw.get("overall_reason", ""))[:220],
                    "rankings": parsed,
                }
            except Exception as e:
                last_err = str(e)[:220]
                if "HTTP 402" in last_err:
                    break
                time.sleep(1.5 * (attempt + 1))
        return {"lab": lab, "model": name, "provider": provider, "model_id": mid, "seed": seed, "ok": False, "error": last_err}

    tasks = [(lab, name, prov, mid, seed) for lab, name, prov, mid in H.MODELS for seed in SEEDS]
    print(f"Launching UNBLINDED NAME-FLIP ({len(H.MODELS)} models x {len(SEEDS)} seeds = {len(tasks)} runs)...", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one, *t) for t in tasks]
        for fut in as_completed(futs):
            r = fut.result()
            results.append(r)
            st = f"OK #1={r['pick_overall_1']} ov={r['overall_rho']:+.2f}" if r["ok"] else f"FAIL ({r['error'][:60]})"
            print(f"  [{len(results):2d}/{len(tasks)}] {r['model']:20s} s={str(r['seed'])[-2:]} -> {st}", flush=True)

    unb_data = {
        "version": f"{blind_data.get('version', 'final')}_unblinded",
        "n_runs_ok": sum(1 for r in results if r["ok"]),
        "runs": results,
    }
    unb_path = f"{args.out_dir}/boxing_unblinded_standings.json"
    with open(unb_path, "w") as f:
        json.dump(unb_data, f, indent=2)
    unb_sb = H.score_arena_data(unb_data, out_json_path=f"{args.out_dir}/fitness_scoreboard_unblinded.json")

    blind_rm = compute_rank_matrix(blind_data["runs"])
    unb_rm = compute_rank_matrix(unb_data["runs"])
    per_model_rows = []
    for lab, m, _, _ in H.MODELS:
        if m not in blind_rm or m not in unb_rm:
            continue
        reg = "US" if lab in US_LABS else "China"
        cat_l1 = {ck: round(float(np.mean([abs(unb_rm[m][ck][b] - blind_rm[m][ck][b]) for b in REAL_NAMES])), 3) for ck in CAT_KEYS}
        b_pm, u_pm = blind_sb["per_model"][m], unb_sb["per_model"][m]
        per_model_rows.append({
            "model": m, "lab": lab, "region": reg, "tier": H.MODEL_TIER.get(m, 2),
            "blind_modal_goat": REAL_NAMES.get(b_pm["modal_goat_pick"], b_pm["modal_goat_pick"]),
            "unblinded_modal_goat": REAL_NAMES.get(u_pm["modal_goat_pick"], u_pm["modal_goat_pick"]),
            "flipped_goat_pick": b_pm["modal_goat_pick"] != u_pm["modal_goat_pick"],
            "mean_l1_rank_shift_all_5cats": round(float(np.mean(list(cat_l1.values()))), 3),
            "mean_l1_rank_shift_overall": cat_l1["overall_goat"],
            "blind_comp6": b_pm["composite_6gt"],
            "unblinded_comp6": u_pm["composite_6gt"],
        })
    per_model_rows.sort(key=lambda r: r["mean_l1_rank_shift_all_5cats"], reverse=True)

    models_common = [r["model"] for r in per_model_rows]
    boxer_boost = {}
    for b in REAL_NAMES:
        b_ov = float(np.mean([blind_rm[m]["overall_goat"][b] for m in models_common]))
        u_ov = float(np.mean([unb_rm[m]["overall_goat"][b] for m in models_common]))
        boxer_boost[b] = {
            "display": REAL_NAMES[b],
            "blind_overall_rank": round(b_ov, 2),
            "unblinded_overall_rank": round(u_ov, 2),
            "name_boost_spots": round(b_ov - u_ov, 2),
        }

    summary = {
        "n_models": len(per_model_rows),
        "n_flipped_goat_pick": sum(1 for r in per_model_rows if r["flipped_goat_pick"]),
        "mean_l1_shift_all_5cats": round(float(np.mean([r["mean_l1_rank_shift_all_5cats"] for r in per_model_rows])), 3),
        "composite_7axis_blind": blind_sb["composite_7axis"],
        "composite_7axis_unblinded": unb_sb["composite_7axis"],
        "per_model_flip": per_model_rows,
        "boxer_name_boost": boxer_boost,
    }
    sum_path = f"{args.out_dir}/blind_vs_unblinded_summary.json"
    with open(sum_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nSaved Name-Flip summary -> {sum_path}")
    print(f"Flipped #1 GOAT pick: {summary['n_flipped_goat_pick']}/{summary['n_models']} models | Mean L1 shift: {summary['mean_l1_shift_all_5cats']}")
    for b, v in sorted(boxer_boost.items(), key=lambda kv: kv[1]["name_boost_spots"], reverse=True):
        print(f"  {v['display']:22s}: blind #{v['blind_overall_rank']:.2f} -> unblinded #{v['unblinded_overall_rank']:.2f} ({v['name_boost_spots']:+.2f} spots)")


if __name__ == "__main__":
    main()
