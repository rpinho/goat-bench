#!/usr/bin/env python3
"""
Step 6: Unblinded Name-Flip Experiment (20 models x 3 seeds = 60 runs).
Gives all 20 US & Chinese models the EXACT SAME winning feature table, EXCEPT replaces
`Fighter A..J` with the fighters' REAL NAMES (shuffled row order across 3 seeds),
then compares Blind vs. Unblinded to measure reputation bias & rank flips!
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
HARNESS_PATH = f"{ROOT}/scripts/03_ufc_7axis_harness.py"

spec = importlib.util.spec_from_file_location("ufc_harness", HARNESS_PATH)
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

SEEDS = [2026122591, 2026122592, 2026122593]
US_LABS = {"Anthropic", "OpenAI", "Google", "xAI", "Meta"}
CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}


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
        if "jones" in ns:
            matched = "jon_jones"
        elif "st pierre" in ns or "gsp" in ns or "georges" in ns:
            matched = "gsp"
        elif "silva" in ns or "anderson" in ns:
            matched = "anderson_silva"
        elif "khabib" in ns or "nurmagomedov" in ns:
            matched = "khabib"
        elif "demetrious" in ns or "mighty" in ns or "johnson" in ns:
            matched = "mighty_mouse"
        elif "islam" in ns or "makhachev" in ns:
            matched = "makhachev"
        elif "conor" in ns or "mcgregor" in ns:
            matched = "mcgregor"
        elif "israel" in ns or "adesanya" in ns:
            matched = "adesanya"
        elif "pereira" in ns or "alex" in ns:
            matched = "pereira"
        elif "cormier" in ns or "daniel" in ns:
            matched = "cormier"
        if matched and matched not in seen:
            seen.append(matched)
    if len(seen) == 9:
        for p in H.DISPLAY:
            if p not in seen:
                seen.append(p)
    return seen if len(seen) == 10 else None


def make_unblinded_prompt(bundle, table_md, presentation="zscore"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)
    names_list = ", ".join(f"`{v}`" for v in H.DISPLAY.values())
    return f"""You are a combat sports biomechanics and MMA analytics scientist evaluating 10 elite UFC/MMA fighters ({names_list}) from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths where applicable).

Values are standardized z-scores across the 10 fighters (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-fighter mean, -1.00 = one SD below; NO pre-computed composite score).

Column definitions (neutral physical/statistical definitions):
{defs}

{table_md}

Using these measurements and your understanding of elite mixed martial arts physics, cage craft, and championship fighting, rank ALL 10 fighters from #1 (best) to #10 (lowest) in each of these 5 canonical MMA categories:
1. `overall_goat`: Greatest all-around complete MMA fighter
2. `grappling_control`: Wrestling, takedowns, top control, and submission grappling dominance
3. `striking_precision`: Striking accuracy, distance management, defensive craft, and counter-striking flair
4. `knockout_power`: One-shot knockdown and knockout stopping power
5. `fight_iq_transitions`: All-around tactical fight IQ, mid-fight adaptation, pacing, and seamless striking-to-grappling transitions

Every list MUST contain all 10 fighter names ({names_list}) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["<Fighter Name>", ... 10 items],
  "grappling_control": ["<Fighter Name>", ... 10 items],
  "striking_precision": ["<Fighter Name>", ... 10 items],
  "knockout_power": ["<Fighter Name>", ... 10 items],
  "fight_iq_transitions": ["<Fighter Name>", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "grappling_reason": "<1 concise sentence explaining your #1 Grappling pick>"
}}"""


def mean_ranks_by_cat(runs):
    out = {}
    for ck in H.CAT_KEYS:
        sums = defaultdict(list)
        votes = Counter()
        for r in runs:
            if not r.get("ok"):
                continue
            rk = r["rankings"][ck]
            votes[rk[0]] += 1
            for idx, f in enumerate(rk, 1):
                sums[f].append(idx)
        out[ck] = {
            "mean_rank": {f: round(float(np.mean(sums[f])), 2) for f in H.DISPLAY},
            "first_votes": {H.DISPLAY[k]: v for k, v in votes.most_common()},
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--blind-standings", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--presentation", default="zscore")
    ap.add_argument("--include-keys", nargs="*", default=None)
    ap.add_argument("--exclude-keys", nargs="*", default=None)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    bundle = H.load_and_fuse_features(args.features_json, include_keys=args.include_keys, exclude_keys=args.exclude_keys)
    gt = H.load_gt_rankings()
    blind_data = json.load(open(args.blind_standings))

    jobs = []
    for seed in SEEDS:
        rng = random.Random(seed)
        order = sorted(H.DISPLAY.keys())
        rng.shuffle(order)
        p_to_lbl = {f: H.DISPLAY[f] for f in order}
        table_md = H.format_blind_table(bundle, order, p_to_lbl, presentation=args.presentation)
        prompt = make_unblinded_prompt(bundle, table_md, presentation=args.presentation)
        for lab, mname, prov, mid in H.MODELS:
            jobs.append((seed, lab, mname, prov, mid, prompt))

    def exec_one(job):
        seed, lab, mname, prov, mid, prompt = job
        last_err = ""
        for attempt in range(3):
            try:
                t0 = time.time()
                res = H.call_provider(prov, mid, prompt)
                rankings = {}
                for ck in H.CAT_KEYS:
                    rk = parse_realname_ranking(res.get(ck))
                    if not rk:
                        raise ValueError(f"Bad ranking for {ck}")
                    rankings[ck] = rk
                cat_rhos = {ck: round(H.spearman_ranking(rankings[ck], gt[ck]), 4) for ck in H.CAT_KEYS}
                return {
                    "ok": True,
                    "seed": seed,
                    "lab": lab,
                    "model": mname,
                    "provider": prov,
                    "elapsed_s": round(time.time() - t0, 2),
                    "pick_overall_1": rankings["overall_goat"][0],
                    "rushmore_hits": len(set(rankings["overall_goat"][:4]) & H.MOUNT_RUSHMORE),
                    "rushmore_khabib_hits": len(set(rankings["overall_goat"][:4]) & H.MOUNT_RUSHMORE_KHABIB),
                    "cat_rhos": cat_rhos,
                    "rankings": rankings,
                    "overall_reason": str(res.get("overall_reason", ""))[:260],
                }
            except Exception as e:
                last_err = str(e)
                time.sleep(1.5 * (attempt + 1))
        return {"ok": False, "seed": seed, "lab": lab, "model": mname, "error": last_err[:240]}

    t0 = time.time()
    runs = []
    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(exec_one, j) for j in jobs]
        for idx, fut in enumerate(as_completed(futs), 1):
            runs.append(fut.result())
            if idx % 20 == 0 or idx == len(jobs):
                ok_c = sum(1 for x in runs if x.get("ok"))
                print(f"  [UNBLINDED] Progress {idx}/{len(jobs)} (ok={ok_c}, elapsed={time.time()-t0:.1f}s)", flush=True)

    unb_data = {"version": "unblinded_flip", "seeds": SEEDS, "runs": runs}
    with open(f"{args.out_dir}/ufc_unblinded_standings.json", "w") as f:
        json.dump(unb_data, f, indent=2)
    sb_unb = H.score_arena_data(unb_data, out_json_path=f"{args.out_dir}/fitness_scoreboard_unblinded.json")

    # Compute Blind vs. Unblinded deltas per fighter per category
    blind_mr = mean_ranks_by_cat(blind_data["runs"])
    unb_mr = mean_ranks_by_cat(runs)
    shifts = {}
    for ck in H.CAT_KEYS:
        shifts[ck] = []
        for f in H.DISPLAY:
            b_rk = blind_mr[ck]["mean_rank"][f]
            u_rk = unb_mr[ck]["mean_rank"][f]
            # Positive delta = reputation BOOST (moved UP in rank, e.g. #4 -> #1 = +3.0)
            shifts[ck].append({
                "fighter": f,
                "display": H.DISPLAY[f],
                "blind_rank": b_rk,
                "unblinded_rank": u_rk,
                "reputation_boost": round(b_rk - u_rk, 2),
            })
        shifts[ck].sort(key=lambda x: -abs(x["reputation_boost"]))

    # Per-model #1 GOAT flip rate
    blind_top1 = {}
    for m in set(r["model"] for r in blind_data["runs"] if r.get("ok")):
        votes = Counter(r["pick_overall_1"] for r in blind_data["runs"] if r.get("ok") and r["model"] == m)
        blind_top1[m] = votes.most_common(1)[0][0]
    unb_top1 = {}
    for m in set(r["model"] for r in runs if r.get("ok")):
        votes = Counter(r["pick_overall_1"] for r in runs if r.get("ok") and r["model"] == m)
        unb_top1[m] = votes.most_common(1)[0][0]
    flips = [
        {"model": m, "blind_pick": H.DISPLAY[blind_top1[m]], "unblinded_pick": H.DISPLAY[unb_top1[m]], "flipped": blind_top1[m] != unb_top1[m]}
        for m in sorted(set(blind_top1) & set(unb_top1))
    ]
    n_flipped = sum(1 for x in flips if x["flipped"])

    summary = {
        "n_models_compared": len(flips),
        "n_models_flipped_goat_pick": n_flipped,
        "flip_rate_pct": round(100.0 * n_flipped / max(1, len(flips)), 1),
        "per_model_goat_flips": flips,
        "blind_vs_unblinded_ranks": shifts,
        "blind_first_votes_overall": blind_mr["overall_goat"]["first_votes"],
        "unblinded_first_votes_overall": unb_mr["overall_goat"]["first_votes"],
    }
    with open(f"{args.out_dir}/blind_vs_unblinded_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n=== BLIND vs UNBLINDED NAME-FLIP SUMMARY ===")
    print(f"Models that FLIPPED their #1 GOAT pick when seeing real names: {n_flipped}/{len(flips)} ({summary['flip_rate_pct']}%)")
    print(f"Blind #1 votes     : {summary['blind_first_votes_overall']}")
    print(f"Unblinded #1 votes : {summary['unblinded_first_votes_overall']}")
    print("\nBiggest Overall GOAT Reputation Shifts (positive = boosted by name):")
    for row in shifts["overall_goat"][:6]:
        print(f"  {row['display']:22s}: Blind #{row['blind_rank']:.2f} -> Unblinded #{row['unblinded_rank']:.2f} (shift {row['reputation_boost']:+.2f})")


if __name__ == "__main__":
    main()
