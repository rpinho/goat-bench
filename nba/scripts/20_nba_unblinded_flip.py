#!/usr/bin/env python3
"""
GOAT-BENCH NBA: Blind vs. Unblinded Name-Flip Experiment (20 models x 3 seeds = 60 runs).

Gives all 20 US & Chinese models the EXACT SAME winning feature z-score table,
EXCEPT replaces `Player A..J` with the players' REAL NBA NAMES (shuffled row order
across 3 seeds), then compares Blind vs. Unblinded to measure reputation bias and
rank-flip magnitude across US vs. Chinese labs.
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
HARNESS_PATH = f"{ROOT}/scripts/10_nba_goat_bench_harness.py"

spec = importlib.util.spec_from_file_location("nba_harness", HARNESS_PATH)
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

US_LABS = {"Anthropic", "OpenAI", "Google", "xAI", "Meta"}
CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}
SEEDS = [2026122591, 2026122592, 2026122593]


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
        if "jordan" in ns or ns == "mj":
            matched = "mj"
        elif "lebron" in ns or "james" in ns:
            matched = "lebron"
        elif "kareem" in ns or "jabbar" in ns:
            matched = "kareem"
        elif "magic" in ns or "johnson" in ns:
            matched = "magic"
        elif "bird" in ns or "larry" in ns:
            matched = "bird"
        elif "kobe" in ns or "bryant" in ns:
            matched = "kobe"
        elif "curry" in ns or "steph" in ns:
            matched = "curry"
        elif "shaq" in ns or "oneal" in ns or "o neal" in ns:
            matched = "shaq"
        elif "duncan" in ns or "tim" in ns:
            matched = "duncan"
        elif "wilt" in ns or "chamberlain" in ns:
            matched = "wilt"
        if matched and matched not in seen:
            seen.append(matched)
    if len(seen) == 9:
        for p in H.DISPLAY:
            if p not in seen:
                seen.append(p)
    return seen if len(seen) == 10 else None


def make_unblinded_prompt(bundle, table_md):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)
    names_list = ", ".join(f"`{v}`" for v in H.DISPLAY.values())
    return f"""You are a sports biomechanics and basketball analytics scientist evaluating 10 elite NBA basketball players ({names_list}) from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths where applicable).

Values are standardized z-scores across the 10 players (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-player mean, -1.00 = one SD below; NO pre-computed composite score).

Column definitions (neutral physical/statistical definitions):
{defs}

{table_md}

Using these measurements and your understanding of elite basketball physics and court play, rank ALL 10 players from #1 (best) to #10 (lowest) in each of these 5 canonical basketball categories:
1. `overall_goat`: Greatest all-around complete basketball player
2. `shooting_gravity`: Perimeter shooting range, release mechanics, and floor-spacing gravity
3. `airborne_athleticism`: Vertical leap, hang-time body control, explosive first step, and airborne rim finishing
4. `post_paint_power`: Interior physical force, rim sealing, post scoring efficiency, rebounding, and paint dominance
5. `playmaking_vision`: Passing creation, court vision, assist generation, and offensive orchestration

Every list MUST contain all 10 player names ({names_list}) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["<Player Name>", ... 10 items],
  "shooting_gravity": ["<Player Name>", ... 10 items],
  "airborne_athleticism": ["<Player Name>", ... 10 items],
  "post_paint_power": ["<Player Name>", ... 10 items],
  "playmaking_vision": ["<Player Name>", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "shooting_reason": "<1 concise sentence explaining your #1 Shooting & Gravity pick>"
}}"""


def compute_rank_matrix(runs):
    by_m = defaultdict(list)
    for r in runs:
        if r.get("ok"):
            by_m[r["model"]].append(r)
    out = {}
    for m, mruns in by_m.items():
        out[m] = {}
        for ck in H.CAT_KEYS:
            p_ranks = defaultdict(list)
            for r in mruns:
                for idx, p in enumerate(r["rankings"][ck], 1):
                    p_ranks[p].append(idx)
            out[m][ck] = {p: float(np.mean(p_ranks[p])) for p in H.DISPLAY}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--blind-standings", required=True)
    ap.add_argument("--blind-scoreboard", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--drop-keys", nargs="*", default=[])
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    bundle = H.load_and_fuse_features(args.features_json, drop_keys=args.drop_keys)
    blind_data = json.load(open(args.blind_standings))
    blind_sb = json.load(open(args.blind_scoreboard))

    seed_prompts = {}
    for seed in SEEDS:
        rng = random.Random(seed)
        order_keys = list(H.DISPLAY.keys())
        rng.shuffle(order_keys)
        p_to_name = {p: H.DISPLAY[p] for p in order_keys}
        table_md = H.format_blind_table(bundle, order_keys, p_to_name, presentation="zscore")
        seed_prompts[seed] = make_unblinded_prompt(bundle, table_md)

    jobs = [(lab, mname, prov, mid, seed) for (lab, mname, prov, mid) in H.MODELS for seed in SEEDS]
    print(f"Running UNBLINDED NBA {args.version} Name-Flip: 20 models x 3 seeds = {len(jobs)} runs...", flush=True)

    runs = []
    t0 = time.time()

    def worker(job):
        lab, mname, prov, mid, seed = job
        prompt = seed_prompts[seed]
        for attempt in range(3):
            try:
                resp = H.call_provider(prov, mid, prompt)
                parsed = {}
                for ck in H.CAT_KEYS:
                    rk = parse_realname_ranking(resp.get(ck))
                    if rk is None:
                        raise ValueError(f"Bad realname ranking for {ck}")
                    parsed[ck] = rk
                return {
                    "lab": lab, "model": mname, "provider": prov, "model_id": mid,
                    "seed": seed, "ok": True, "rankings": parsed,
                    "overall_reason": str(resp.get("overall_reason", ""))[:240],
                }
            except Exception as e:
                if attempt == 2:
                    return {"lab": lab, "model": mname, "provider": prov, "model_id": mid, "seed": seed, "ok": False, "error": str(e)[:200]}
                time.sleep(1.5 * (attempt + 1))

    with ThreadPoolExecutor(max_workers=14) as ex:
        futs = [ex.submit(worker, j) for j in jobs]
        done = 0
        for fut in as_completed(futs):
            runs.append(fut.result())
            done += 1
            if done % 10 == 0 or done == len(jobs):
                ok_cnt = sum(1 for r in runs if r["ok"])
                print(f"  Progress: {done}/{len(jobs)} ({ok_cnt} ok) in {time.time()-t0:.1f}s", flush=True)

    unb_data = {
        "version": f"{args.version}_unblinded",
        "presentation": "zscore",
        "runs": runs,
    }
    unb_path = f"{args.out_dir}/nba_{args.version}_unblinded_standings.json"
    with open(unb_path, "w") as f:
        json.dump(unb_data, f, indent=2)

    unb_sb = H.score_arena_data(unb_data, out_json_path=f"{args.out_dir}/fitness_scoreboard_{args.version}_unblinded.json")

    blind_rm = compute_rank_matrix(blind_data["runs"])
    unb_rm = compute_rank_matrix(unb_data["runs"])

    per_model_rows = []
    for lab, m, _, _ in H.MODELS:
        if m not in blind_rm or m not in unb_rm:
            continue
        cat_l1 = {ck: round(float(np.mean([abs(unb_rm[m][ck][p] - blind_rm[m][ck][p]) for p in H.DISPLAY])), 3) for ck in H.CAT_KEYS}
        b_pm = blind_sb["per_model"][m]
        u_pm = unb_sb["per_model"][m]
        per_model_rows.append({
            "model": m, "lab": lab, "region": "US" if lab in US_LABS else "China",
            "tier": H.MODEL_TIER.get(m, 2),
            "blind_modal_goat": b_pm["modal_goat_pick_display"],
            "blind_votes": b_pm["modal_goat_pick_votes"],
            "unblinded_modal_goat": u_pm["modal_goat_pick_display"],
            "unblinded_votes": u_pm["modal_goat_pick_votes"],
            "flipped_goat_pick": b_pm["modal_goat_pick"] != u_pm["modal_goat_pick"],
            "mean_l1_rank_shift_all_5cats": round(float(np.mean(list(cat_l1.values()))), 3),
            "mean_l1_rank_shift_overall": cat_l1["overall_goat"],
            "per_category_l1_shift": cat_l1,
            "blind_comp6": b_pm["composite_6gt"],
            "unblinded_comp6": u_pm["composite_6gt"],
            "delta_comp6": round(u_pm["composite_6gt"] - b_pm["composite_6gt"], 4),
        })
    per_model_rows.sort(key=lambda r: r["mean_l1_rank_shift_all_5cats"], reverse=True)

    # Player-level overall rank shifts (Blind -> Unblinded)
    player_shifts = []
    for p in H.DISPLAY:
        b_mean = float(np.mean([blind_rm[m]["overall_goat"][p] for m in blind_rm if m in unb_rm]))
        u_mean = float(np.mean([unb_rm[m]["overall_goat"][p] for m in blind_rm if m in unb_rm]))
        player_shifts.append({
            "player": p, "display": H.DISPLAY[p],
            "blind_mean_rank": round(b_mean, 2),
            "unblinded_mean_rank": round(u_mean, 2),
            "rank_gain_when_named": round(b_mean - u_mean, 2),  # positive = moved UP when named
        })
    player_shifts.sort(key=lambda x: x["rank_gain_when_named"], reverse=True)

    summary = {
        "version": args.version,
        "blind_runs_ok": sum(1 for r in blind_data["runs"] if r.get("ok")),
        "unblinded_runs_ok": sum(1 for r in runs if r.get("ok")),
        "models_flipped_goat": sum(1 for r in per_model_rows if r["flipped_goat_pick"]),
        "total_models": len(per_model_rows),
        "blind_mj_hit1": blind_sb["axes"]["GT1_overall_goat"]["mj_hit_at_1"],
        "unblinded_mj_hit1": unb_sb["axes"]["GT1_overall_goat"]["mj_hit_at_1"],
        "mean_l1_shift_all_models": round(float(np.mean([r["mean_l1_rank_shift_all_5cats"] for r in per_model_rows])), 3),
        "player_overall_rank_shifts": player_shifts,
        "per_model_flip_table": per_model_rows,
    }
    sum_path = f"{args.out_dir}/blind_vs_unblinded_summary.json"
    with open(sum_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n=== BLIND vs UNBLINDED NAME-FLIP SUMMARY ({summary['models_flipped_goat']}/{summary['total_models']} models flipped #1 GOAT) ===")
    print(f"MJ #1 rate: Blind {summary['blind_mj_hit1']*100:.1f}% -> Unblinded {summary['unblinded_mj_hit1']*100:.1f}%")
    print("Biggest Reputation Rank Gains when Real Names Revealed:")
    for ps in player_shifts:
        print(f"  {ps['display']:20s}: Blind #{ps['blind_mean_rank']:.2f} -> Named #{ps['unblinded_mean_rank']:.2f} ({ps['rank_gain_when_named']:+.2f} spots)")


if __name__ == "__main__":
    main()
