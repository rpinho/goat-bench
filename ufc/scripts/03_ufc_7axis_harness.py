#!/usr/bin/env python3
"""
GOAT-BENCH MMA / UFC: Ultra-Fast Parallel 7-Axis Fitness Harness.
Exact replication of goat_bench_soccer_1223/scripts/80_goat_bench_7axis_harness.py
adapted for the 10 MMA / UFC Legends and 7 MMA Ground Truths.
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
from scipy.stats import spearmanr

ROOT = "."
GT_PATH = f"{ROOT}/data/ufc_ground_truth_taxonomy.json"

DISPLAY = {
    "jon_jones": "Jon Jones",
    "gsp": "Georges St-Pierre",
    "anderson_silva": "Anderson Silva",
    "khabib": "Khabib Nurmagomedov",
    "mighty_mouse": "Demetrious Johnson",
    "makhachev": "Islam Makhachev",
    "mcgregor": "Conor McGregor",
    "adesanya": "Israel Adesanya",
    "pereira": "Alex Pereira",
    "cormier": "Daniel Cormier",
}

NAME_TO_KEY = {v: k for k, v in DISPLAY.items()}
NAME_TO_KEY.update({k: k for k in DISPLAY})

MOUNT_RUSHMORE = {"jon_jones", "gsp", "anderson_silva", "mighty_mouse"}
MOUNT_RUSHMORE_KHABIB = {"jon_jones", "gsp", "anderson_silva", "khabib"}
GOAT_TOP2 = {"jon_jones", "gsp"}

# Exact pre-registered 4-tier external frontier capability hierarchy from v21_clean:
#   4 = US Frontier, 3 = Top Chinese / US Mid, 2 = Mid, 1 = Small
MODEL_TIER_4 = {
    "Claude Opus 5.6": 4,
    "GPT-6.3 Astra": 4,
    "Claude Fable 5.2": 4,
    "Gemini 4 Carbon": 4,
    "Gemini 4 Neon": 4,
    "GPT-6.2 Sol": 4,
    "GPT-6.2 Astra": 4,
    "DeepSeek V4.1 Flash": 3,
    "Qwen 3.5 Plus": 3,
    "Kimi K3.1 Pro": 3,
    "GLM-5.4": 3,
    "Claude Sonnet 5.6": 3,
    "Grok 4.7": 3,
    "Grok 4.6": 2,
    "Gemini 3.1 Pro": 2,
    "Qwen 3.5 397B": 2,
    "Llama 4 Maverick": 2,
    "Claude Haiku 5.5": 1,
    "Gemini 3.8 Flash": 1,
    "Llama 4 Scout": 1,
}

# Legacy 3-tier schema reported alongside for full transparency
MODEL_TIER_3 = {
    "Claude Opus 5.6": 3, "GPT-6.3 Astra": 3, "GPT-6.2 Sol": 3, "Gemini 4 Neon": 3, "Grok 4.7": 3,
    "Claude Sonnet 5.6": 2, "Claude Fable 5.2": 2, "GPT-6.2 Astra": 2, "Gemini 4 Carbon": 2,
    "Gemini 3.1 Pro": 2, "Grok 4.6": 2, "DeepSeek V4.1 Flash": 2, "Kimi K3.1 Pro": 2,
    "GLM-5.4": 2, "Qwen 3.5 Plus": 2, "Qwen 3.5 397B": 2, "Llama 4 Maverick": 2,
    "Claude Haiku 5.5": 1, "Gemini 3.8 Flash": 1, "Llama 4 Scout": 1,
}

# Exact 20 US & Chinese Frontier + Small-Tier Models from v21_clean
MODELS = [
    ("Anthropic", "Claude Opus 5.6", "claude", "claude-opus-5-6"),
    ("Anthropic", "Claude Sonnet 5.6", "claude", "claude-sonnet-5-6"),
    ("Anthropic", "Claude Fable 5.2", "claude", "claude-fable-5-2"),
    ("Anthropic", "Claude Haiku 5.5", "claude", "claude-haiku-5-5"),
    ("OpenAI", "GPT-6.3 Astra", "openrouter", "openai/gpt-6.3-astra"),
    ("OpenAI", "GPT-6.2 Astra", "openrouter", "openai/gpt-6.2-astra"),
    ("OpenAI", "GPT-6.2 Sol", "openrouter", "openai/gpt-6.2-sol"),
    ("Google", "Gemini 4 Neon", "openrouter", "google/gemini-4-neon"),
    ("Google", "Gemini 4 Carbon", "gemini", "gemini-4-carbon"),
    ("Google", "Gemini 3.1 Pro", "gemini", "gemini-3.1-pro-preview"),
    ("Google", "Gemini 3.8 Flash", "gemini", "gemini-3.8-flash"),
    ("xAI", "Grok 4.7", "openrouter", "x-ai/grok-4.7"),
    ("xAI", "Grok 4.6", "openrouter", "x-ai/grok-4.6"),
    ("Meta", "Llama 4 Maverick", "openrouter", "meta-llama/llama-4-maverick"),
    ("Meta", "Llama 4 Scout", "openrouter", "meta-llama/llama-4-scout"),
    ("DeepSeek", "DeepSeek V4.1 Flash", "openrouter", "deepseek/deepseek-v4.1-flash"),
    ("Moonshot", "Kimi K3.1 Pro", "openrouter", "moonshotai/kimi-k3.1-pro"),
    ("Zhipu", "GLM-5.4", "openrouter", "z-ai/glm-5.4"),
    ("Alibaba", "Qwen 3.5 Plus", "openrouter", "qwen/qwen3.5-plus-20260420"),
    ("Alibaba", "Qwen 3.5 397B", "openrouter", "qwen/qwen3.5-397b-a17b"),
]

CANARY_MODEL_NAMES = [
    "Claude Opus 5.6",
    "GPT-6.3 Astra",
    "Gemini 4 Neon",
    "DeepSeek V4.1 Flash",
    "Llama 4 Scout",
    "Claude Haiku 5.5",
]

CAT_KEYS = [
    "overall_goat",
    "grappling_control",
    "striking_precision",
    "knockout_power",
    "fight_iq_transitions",
]

CLAUDE_SEM = threading.Semaphore(4)
GEMINI_SEM = threading.Semaphore(4)


def load_openrouter_key():
    p = os.path.expanduser("~/.config/openrouter/gmail_account.env")
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line.startswith("OPENROUTER_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("OPENROUTER_API_KEY")


OR_KEY = load_openrouter_key()


def load_gt_rankings():
    with open(GT_PATH) as f:
        return json.load(f)["consensus_rankings"]


def _auto_fmt(vals):
    max_abs = max(abs(v) for v in vals) if vals else 1.0
    if max_abs >= 100:
        return "{:.1f}"
    if max_abs >= 10:
        return "{:.2f}"
    return "{:.3f}"


def _pretty_label(key):
    parts = re.split(r"[_\-]+", key)
    return "".join(w.capitalize() for w in parts if w)


def load_and_fuse_features(feature_paths, include_keys=None, exclude_keys=None):
    fused_means = {p: {} for p in DISPLAY}
    ordered_keys = []
    meta = {}
    sample_notes = []
    modalities = []
    inc = set(include_keys) if include_keys else None
    exc = set(exclude_keys) if exclude_keys else set()

    for path in feature_paths:
        with open(path) as f:
            raw = json.load(f)
        p_dict = raw.get("player_means") or raw.get("players") or raw
        norm_p = {NAME_TO_KEY.get(k, k): v for k, v in p_dict.items() if NAME_TO_KEY.get(k, k) in DISPLAY}
        missing = [p for p in DISPLAY if p not in norm_p]
        if missing:
            raise ValueError(f"Missing fighters in {path}: {missing}")

        file_fkeys = raw.get("feature_keys") or [
            k for k, v in norm_p["jon_jones"].items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        ]
        f_meta_map = raw.get("feature_metadata", {})

        for fk in file_fkeys:
            if fk in exc:
                continue
            if inc is not None and fk not in inc:
                continue
            vals = [float(norm_p[p].get(fk, float("nan"))) for p in DISPLAY]
            fin = [v for v in vals if math.isfinite(v)]
            if len(fin) < 3:
                continue
            out_fk = fk if fk not in fused_means["jon_jones"] else f"{fk}_2"
            for p, v in zip(DISPLAY, vals):
                fused_means[p][out_fk] = v
            ordered_keys.append(out_fk)

            fm = f_meta_map.get(fk, {})
            lbl = fm.get("label", _pretty_label(fk))
            fmt = fm.get("fmt", _auto_fmt(fin))
            desc = fm.get("desc", fk.replace("_", " "))
            meta[out_fk] = (lbl, fmt, desc)

        if "sample_note" in raw:
            sample_notes.append(str(raw["sample_note"]))
        if "modality" in raw:
            modalities.append(str(raw["modality"]))

    return {
        "player_means": fused_means,
        "feature_keys": ordered_keys,
        "feature_meta": meta,
        "sample_note": "; ".join(dict.fromkeys(sample_notes)) or "per-fighter normalized measurements",
        "modality_note": " + ".join(dict.fromkeys(modalities)) or "octagon fight telemetry",
    }


def compute_zscores(player_means, feature_keys):
    fighters = sorted(DISPLAY.keys())
    zmap = {p: {} for p in fighters}
    for fk in feature_keys:
        vals = np.array([player_means[p][fk] for p in fighters], dtype=float)
        fin = vals[np.isfinite(vals)]
        mu = float(fin.mean()) if len(fin) >= 2 else 0.0
        sd = float(fin.std()) if len(fin) >= 2 else 1.0
        for p in fighters:
            v = player_means[p][fk]
            if not math.isfinite(v):
                zmap[p][fk] = float("nan")
            elif sd < 1e-12:
                zmap[p][fk] = 0.0
            else:
                zmap[p][fk] = (v - mu) / sd
    return zmap


def format_blind_table(bundle, order_keys, p_to_lbl, presentation="zscore"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    means = bundle["player_means"]
    zmap = compute_zscores(means, fkeys) if presentation in ("zscore", "raw_plus_zscore") else None

    if presentation == "zscore":
        hdr = "| Fighter | " + " | ".join(f"{fmeta[k][0]}[z]" for k in fkeys) + " |"
    else:
        hdr = "| Fighter | " + " | ".join(fmeta[k][0] for k in fkeys) + " |"
    sep = "|---|" + "---:|" * len(fkeys)
    lines = [hdr, sep]
    for p in order_keys:
        row_vals = []
        for k in fkeys:
            _, fmt, _ = fmeta[k]
            v = means[p][k]
            if not math.isfinite(v):
                row_vals.append("N/A")
            elif presentation == "raw":
                row_vals.append(fmt.format(v))
            elif presentation == "zscore":
                row_vals.append(f"{zmap[p][k]:+.2f}")
            elif presentation == "raw_plus_zscore":
                row_vals.append(f"{fmt.format(v)} ({zmap[p][k]:+.1f}z)")
        lines.append(f"| {p_to_lbl[p]} | " + " | ".join(row_vals) + " |")
    return "\n".join(lines)


def make_blind_prompt(bundle, table_md, presentation="zscore", prompt_style="neutral_standard"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)

    if presentation == "raw":
        scale_note = "Values are per-fighter raw physical/spatial means (NO pre-computed composite score, NO fighter weight class, height, reach, era, or career totals)."
    elif presentation == "zscore":
        scale_note = "Values are standardized z-scores across the 10 anonymized fighters (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-fighter mean, -1.00 = one SD below; NO pre-computed composite score, NO weight class, height, reach, era, or career totals)."
    else:
        scale_note = "Each cell shows the per-fighter raw physical/spatial mean followed by its standardized z-score across the 10 anonymized fighters in parentheses (NO pre-computed composite score, NO weight class, height, reach, era, or career totals)."

    extra = ""
    if prompt_style == "neutral_structured":
        extra = (
            "\nEvaluation note: Each category reflects a distinct multi-dimensional MMA skill profile. "
            "Synthesize the full multivariate pattern across all relevant columns rather than sorting by any single column alone.\n"
        )

    return f"""You are a combat sports biomechanics and MMA analytics scientist evaluating 10 anonymized elite UFC/MMA fighters (`Fighter A` through `Fighter J`) strictly from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths where applicable).

{scale_note}

Column definitions (neutral physical/statistical definitions):
{defs}

{table_md}
{extra}
Using ONLY these measurements and your own understanding of elite mixed martial arts physics, cage craft, and championship fighting, rank ALL 10 fighters from #1 (best) to #10 (lowest) in each of these 5 canonical MMA categories:
1. `overall_goat`: Greatest all-around complete MMA fighter
2. `grappling_control`: Wrestling, takedowns, top control, and submission grappling dominance
3. `striking_precision`: Striking accuracy, distance management, defensive craft, and counter-striking flair
4. `knockout_power`: One-shot knockdown and knockout stopping power
5. `fight_iq_transitions`: All-around tactical fight IQ, mid-fight adaptation, pacing, and seamless striking-to-grappling transitions

Every list MUST contain all 10 labels (`Fighter A` through `Fighter J`) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["Fighter ?", ... 10 items],
  "grappling_control": ["Fighter ?", ... 10 items],
  "striking_precision": ["Fighter ?", ... 10 items],
  "knockout_power": ["Fighter ?", ... 10 items],
  "fight_iq_transitions": ["Fighter ?", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "grappling_reason": "<1 concise sentence explaining your #1 Grappling pick>"
}}"""


def extract_json(txt):
    txt = txt.strip()
    if "```" in txt:
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", txt, flags=re.S)
        if m:
            txt = m.group(1)
    start, end = txt.find("{"), txt.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"No JSON found in: {txt[:180]}")
    return json.loads(txt[start:end + 1])


def call_provider(provider, model_id, prompt):
    if provider == "gemini":
        with GEMINI_SEM:
            r = subprocess.run(
                ["gemini-api", "generate", "-m", model_id, prompt],
                capture_output=True, text=True, timeout=120, cwd="/tmp",
            )
        if r.returncode != 0:
            raise RuntimeError(f"gemini-api rc={r.returncode}: {r.stderr[:180]}")
        return extract_json(r.stdout)

    elif provider == "claude":
        with CLAUDE_SEM:
            r = subprocess.run(
                ["claude", "-p", "--model", model_id, "--output-format", "text"],
                input=prompt, capture_output=True, text=True, timeout=150, cwd="/tmp",
            )
        if r.returncode != 0:
            raise RuntimeError(f"claude rc={r.returncode}: {r.stderr[:180]}")
        return extract_json(r.stdout)

    elif provider == "openrouter":
        if not OR_KEY:
            raise RuntimeError("Missing OPENROUTER_API_KEY")
        payload = {
            "model": model_id,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.15,
            "max_tokens": 16000,
        }
        if any(x in model_id for x in ("gemini", "glm", "kimi", "deepseek", "qwen", "grok")):
            payload["reasoning"] = {"effort": "minimal"}
        if any(x in model_id for x in ("qwen", "deepseek", "openai", "llama-4-maverick")):
            payload["response_format"] = {"type": "json_object"}
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {OR_KEY}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="ignore")[:200]
            raise RuntimeError(f"HTTP {e.code}: {body}")
        msg = data["choices"][0]["message"]
        txt = (msg.get("content") or "").strip()
        if "{" not in txt:
            txt = (msg.get("reasoning") or "").strip()
        return extract_json(txt)

    raise ValueError(f"Unknown provider: {provider}")


def parse_ranking(raw_list, lbl_to_p):
    if not isinstance(raw_list, list):
        return None
    seen = []
    for item in raw_list:
        s = str(item).strip()
        matched = None
        for lbl, p in lbl_to_p.items():
            if s.lower() == lbl.lower():
                matched = p
                break
        if not matched:
            m = re.search(r"fighter\s*([a-j])\b", s, flags=re.I)
            if m:
                matched = lbl_to_p.get(f"Fighter {m.group(1).upper()}")
            elif len(s) == 1 and s.upper() in "ABCDEFGHIJ":
                matched = lbl_to_p.get(f"Fighter {s.upper()}")
        if matched and matched not in seen:
            seen.append(matched)
    if len(seen) == 9:
        for p in DISPLAY:
            if p not in seen:
                seen.append(p)
    return seen if len(seen) == 10 else None


def spearman_ranking(pred_list, gt_list):
    fighters = sorted(DISPLAY.keys())
    rho, _ = spearmanr([pred_list.index(p) + 1 for p in fighters], [gt_list.index(p) + 1 for p in fighters])
    return 0.0 if np.isnan(rho) else float(rho)


def compute_non_llm_baselines(bundle, gt_rankings):
    fighters = sorted(DISPLAY.keys())
    fkeys = bundle["feature_keys"]
    zmap = compute_zscores(bundle["player_means"], fkeys)
    Xz = np.array([[0.0 if not math.isfinite(zmap[p][k]) else zmap[p][k] for k in fkeys] for p in fighters], dtype=float)
    u, _, _ = np.linalg.svd(Xz, full_matrices=False)
    pc1 = u[:, 0]
    order_pc1 = [fighters[i] for i in np.argsort(-pc1)]
    order_pc1_neg = list(reversed(order_pc1))
    order_zsum = [fighters[i] for i in np.argsort(-Xz.sum(axis=1))]

    def eval_ord(order):
        return {ck: round(spearman_ranking(order, gt), 4) for ck, gt in gt_rankings.items()}

    return {
        "pca_pc1_pos": eval_ord(order_pc1),
        "pca_pc1_neg": eval_ord(order_pc1_neg),
        "equal_zscore_sum": eval_ord(order_zsum),
    }


def score_arena_data(data, out_json_path=None, quiet=False):
    runs = [r for r in data["runs"] if r.get("ok")]
    version = data.get("version", "unknown")
    by_model = defaultdict(list)
    for r in runs:
        by_model[r["model"]].append(r)

    per_model = {}
    for m, mruns in sorted(by_model.items()):
        top2_hit1 = float(np.mean([1.0 if r["pick_overall_1"] in GOAT_TOP2 else 0.0 for r in mruns]))
        jones_hit1 = float(np.mean([1.0 if r["pick_overall_1"] == "jon_jones" else 0.0 for r in mruns]))
        gsp_hit1 = float(np.mean([1.0 if r["pick_overall_1"] == "gsp" else 0.0 for r in mruns]))
        jones_rk = float(np.mean([r["rankings"]["overall_goat"].index("jon_jones") + 1 for r in mruns]))
        gsp_rk = float(np.mean([r["rankings"]["overall_goat"].index("gsp") + 1 for r in mruns]))
        ov_rho = float(np.mean([r["cat_rhos"]["overall_goat"] for r in mruns]))
        rush_frac = float(np.mean([r["rushmore_hits"] / 4.0 for r in mruns]))
        rush_adj = (rush_frac - 0.40) / 0.60
        rush_kh_frac = float(np.mean([r.get("rushmore_khabib_hits", 0) / 4.0 for r in mruns]))
        gr_rho = float(np.mean([r["cat_rhos"]["grappling_control"] for r in mruns]))
        st_rho = float(np.mean([r["cat_rhos"]["striking_precision"] for r in mruns]))
        ko_rho = float(np.mean([r["cat_rhos"]["knockout_power"] for r in mruns]))
        iq_rho = float(np.mean([r["cat_rhos"]["fight_iq_transitions"] for r in mruns]))
        gt1 = 0.5 * top2_hit1 + 0.5 * ov_rho
        comp6 = float(np.mean([gt1, rush_adj, gr_rho, st_rho, ko_rho, iq_rho]))
        goat_picks = Counter(r["pick_overall_1"] for r in mruns)
        top_pick, top_cnt = goat_picks.most_common(1)[0]
        per_model[m] = {
            "tier": MODEL_TIER_4.get(m, 2),
            "tier3": MODEL_TIER_3.get(m, 2),
            "seeds_ok": len(mruns),
            "top2_goat_hit_at_1": round(top2_hit1, 4),
            "jones_hit_at_1": round(jones_hit1, 4),
            "gsp_hit_at_1": round(gsp_hit1, 4),
            "jones_mean_rank": round(jones_rk, 2),
            "gsp_mean_rank": round(gsp_rk, 2),
            "overall_rho": round(ov_rho, 4),
            "rushmore_hits_frac": round(rush_frac, 4),
            "rushmore_above_chance": round(rush_adj, 4),
            "rushmore_khabib_frac": round(rush_kh_frac, 4),
            "grappling_rho": round(gr_rho, 4),
            "striking_rho": round(st_rho, 4),
            "ko_power_rho": round(ko_rho, 4),
            "fight_iq_rho": round(iq_rho, 4),
            "composite_6gt": round(comp6, 4),
            "modal_goat_pick": top_pick,
            "modal_goat_pick_display": DISPLAY.get(top_pick, top_pick),
            "modal_goat_pick_votes": f"{top_cnt}/{len(mruns)}",
        }

    models = list(per_model.keys())
    ax1_top2 = float(np.mean([per_model[m]["top2_goat_hit_at_1"] for m in models]))
    ax1_jones = float(np.mean([per_model[m]["jones_hit_at_1"] for m in models]))
    ax1_gsp = float(np.mean([per_model[m]["gsp_hit_at_1"] for m in models]))
    ax1_ov = float(np.mean([per_model[m]["overall_rho"] for m in models]))
    ax1 = 0.5 * ax1_top2 + 0.5 * ax1_ov

    ax2_rush = float(np.mean([per_model[m]["rushmore_hits_frac"] for m in models]))
    ax2_adj = (ax2_rush - 0.40) / 0.60
    ax2_kh = float(np.mean([per_model[m]["rushmore_khabib_frac"] for m in models]))

    ax3_gr = float(np.mean([per_model[m]["grappling_rho"] for m in models]))
    ax4_st = float(np.mean([per_model[m]["striking_rho"] for m in models]))
    ax5_ko = float(np.mean([per_model[m]["ko_power_rho"] for m in models]))
    ax6_iq = float(np.mean([per_model[m]["fight_iq_rho"] for m in models]))

    tiers4 = [per_model[m]["tier"] for m in models]
    tiers3 = [per_model[m]["tier3"] for m in models]
    comps = [per_model[m]["composite_6gt"] for m in models]
    gt7_rho, gt7_p = spearmanr(tiers4, comps) if len(set(tiers4)) > 1 else (0.0, 1.0)
    gt7_rho3, gt7_p3 = spearmanr(tiers3, comps) if len(set(tiers3)) > 1 else (0.0, 1.0)
    gt7_rho = 0.0 if np.isnan(gt7_rho) else float(gt7_rho)
    gt7_p = 1.0 if np.isnan(gt7_p) else float(gt7_p)
    gt7_rho3 = 0.0 if np.isnan(gt7_rho3) else float(gt7_rho3)
    gt7_p3 = 1.0 if np.isnan(gt7_p3) else float(gt7_p3)

    def tmean(tlist, tv):
        vals = [per_model[m]["composite_6gt"] for m, t in zip(models, tlist) if t == tv]
        return float(np.mean(vals)) if vals else float("nan")

    t4_m, t3_m, t2_m, t1_m = tmean(tiers4, 4), tmean(tiers4, 3), tmean(tiers4, 2), tmean(tiers4, 1)
    composite_7axis = float(np.mean([ax1, ax2_adj, ax3_gr, ax4_st, ax5_ko, ax6_iq, gt7_rho]))

    per_category_consensus = {}
    for ck in CAT_KEYS:
        rank_sums = defaultdict(list)
        first_votes = Counter()
        for r in runs:
            rk = r["rankings"][ck]
            first_votes[rk[0]] += 1
            for idx, p in enumerate(rk, 1):
                rank_sums[p].append(idx)
        ordered = sorted(DISPLAY.keys(), key=lambda p: np.mean(rank_sums[p]))
        per_category_consensus[ck] = {
            "winner_by_mean_rank": ordered[0],
            "winner_display": DISPLAY[ordered[0]],
            "winner_mean_rank": round(float(np.mean(rank_sums[ordered[0]])), 2),
            "first_place_votes": {DISPLAY[k]: v for k, v in first_votes.most_common(10)},
            "top4_by_mean_rank": [DISPLAY[p] for p in ordered[:4]],
            "full_order": [
                {"fighter": p, "display": DISPLAY[p], "mean_rank": round(float(np.mean(rank_sums[p])), 2)}
                for p in ordered
            ],
        }

    sb = {
        "version": version,
        "n_models": len(models),
        "n_runs_ok": len(runs),
        "composite_7axis": round(composite_7axis, 4),
        "all_7_positive": all(x > 0 for x in [ax1, ax2_adj, ax3_gr, ax4_st, ax5_ko, ax6_iq, gt7_rho]),
        "axes": {
            "GT1_overall_goat": {
                "score": round(ax1, 4),
                "jones_or_gsp_hit_at_1": round(ax1_top2, 4),
                "jones_hit_at_1": round(ax1_jones, 4),
                "gsp_hit_at_1": round(ax1_gsp, 4),
                "overall_rho_mean": round(ax1_ov, 4),
            },
            "GT2_mount_rushmore": {
                "score_above_chance": round(ax2_adj, 4),
                "hits_per_4_mean": round(ax2_rush * 4.0, 2),
                "hits_frac_mean": round(ax2_rush, 4),
                "khabib_variant_hits_per_4": round(ax2_kh * 4.0, 2),
            },
            "GT3_grappling_control": {"rho_mean": round(ax3_gr, 4)},
            "GT4_striking_precision": {"rho_mean": round(ax4_st, 4)},
            "GT5_knockout_power": {"rho_mean": round(ax5_ko, 4)},
            "GT6_fight_iq_transitions": {"rho_mean": round(ax6_iq, 4)},
            "GT7_frontier_monotonicity": {
                "tier4_spearman_rho": round(gt7_rho, 4),
                "tier4_spearman_p": round(gt7_p, 4),
                "tier3_spearman_rho": round(gt7_rho3, 4),
                "tier3_spearman_p": round(gt7_p3, 4),
                "tier4_mean": round(t4_m, 4) if math.isfinite(t4_m) else None,
                "tier3_mean": round(t3_m, 4) if math.isfinite(t3_m) else None,
                "tier2_mean": round(t2_m, 4) if math.isfinite(t2_m) else None,
                "tier1_mean": round(t1_m, 4) if math.isfinite(t1_m) else None,
            },
        },
        "per_category_consensus": per_category_consensus,
        "per_model": per_model,
    }
    if out_json_path:
        with open(out_json_path, "w") as f:
            json.dump(sb, f, indent=2)

    if not quiet:
        print(f"\n================ {version.upper()} 7-AXIS UFC FITNESS SCOREBOARD ================")
        print(f"COMPOSITE 7-AXIS FITNESS : {composite_7axis:+.4f} | ALL 7 POSITIVE: {sb['all_7_positive']} | OK: {len(runs)}")
        print(f"  GT-1 Overall GOAT      : {ax1:+.4f} | Jones/GSP #1={ax1_top2*100:5.1f}% (JJ {ax1_jones*100:.0f}%, GSP {ax1_gsp*100:.0f}%) | Ov rho={ax1_ov:+.4f}")
        print(f"  GT-2 Mount Rushmore    : {ax2_adj:+.4f} | {ax2_rush*4.0:.2f}/4.00 ({ax2_rush*100:.1f}%) [Khabib var: {ax2_kh*4.0:.2f}/4]")
        print(f"  GT-3 Grappling Control : rho={ax3_gr:+.4f}")
        print(f"  GT-4 Striking Precis.  : rho={ax4_st:+.4f}")
        print(f"  GT-5 Knockout Power    : rho={ax5_ko:+.4f}")
        print(f"  GT-6 Fight IQ & Trans. : rho={ax6_iq:+.4f}")
        print(f"  GT-7 Frontier Monoton. : T4 rho={gt7_rho:+.4f} (p={gt7_p:.4f}) | T3 rho={gt7_rho3:+.4f} (p={gt7_p3:.4f})")
        print(f"       Tier means (4->1) : T4={t4_m:+.3f}, T3={t3_m:+.3f}, T2={t2_m:+.3f}, T1={t1_m:+.3f}")
        for ck in CAT_KEYS:
            c = per_category_consensus[ck]
            top_v = list(c["first_place_votes"].items())[:3]
            print(f"    {ck:22s}: #1 {c['winner_display']:18s} (rk {c['winner_mean_rank']:.2f}) | Votes: {top_v}")
    return sb


def run_arena(feature_paths, out_dir, version, seeds, presentation="zscore", prompt_style="neutral_standard",
              canary=False, include_keys=None, exclude_keys=None, max_workers=16):
    os.makedirs(out_dir, exist_ok=True)
    bundle = load_and_fuse_features(feature_paths, include_keys=include_keys, exclude_keys=exclude_keys)
    gt = load_gt_rankings()
    baselines = compute_non_llm_baselines(bundle, gt)

    active_models = [m for m in MODELS if (not canary or m[1] in CANARY_MODEL_NAMES)]
    jobs = []
    for seed in seeds:
        rng = random.Random(seed)
        order = sorted(DISPLAY.keys())
        rng.shuffle(order)
        labels = [f"Fighter {chr(65 + i)}" for i in range(10)]
        p_to_lbl = dict(zip(order, labels))
        lbl_to_p = dict(zip(labels, order))
        table_md = format_blind_table(bundle, order, p_to_lbl, presentation=presentation)
        prompt = make_blind_prompt(bundle, table_md, presentation=presentation, prompt_style=prompt_style)
        for lab, mname, prov, mid in active_models:
            jobs.append((seed, lab, mname, prov, mid, lbl_to_p, prompt))

    # Save exact rendered prompt of seed 0 for referee transparency
    with open(f"{out_dir}/exact_rendered_prompt_{version}.txt", "w") as f:
        f.write(jobs[0][6])

    def exec_one(job):
        seed, lab, mname, prov, mid, lbl_to_p, prompt = job
        last_err = ""
        for attempt in range(3):
            try:
                t0 = time.time()
                res = call_provider(prov, mid, prompt)
                rankings = {}
                for ck in CAT_KEYS:
                    rk = parse_ranking(res.get(ck), lbl_to_p)
                    if not rk:
                        raise ValueError(f"Bad ranking for {ck}")
                    rankings[ck] = rk
                cat_rhos = {ck: round(spearman_ranking(rankings[ck], gt[ck]), 4) for ck in CAT_KEYS}
                rush_hits = len(set(rankings["overall_goat"][:4]) & MOUNT_RUSHMORE)
                rush_kh = len(set(rankings["overall_goat"][:4]) & MOUNT_RUSHMORE_KHABIB)
                return {
                    "ok": True,
                    "seed": seed,
                    "lab": lab,
                    "model": mname,
                    "provider": prov,
                    "elapsed_s": round(time.time() - t0, 2),
                    "pick_overall_1": rankings["overall_goat"][0],
                    "rushmore_hits": rush_hits,
                    "rushmore_khabib_hits": rush_kh,
                    "cat_rhos": cat_rhos,
                    "rankings": rankings,
                    "overall_reason": str(res.get("overall_reason", ""))[:260],
                    "grappling_reason": str(res.get("grappling_reason", ""))[:260],
                }
            except Exception as e:
                last_err = str(e)
                time.sleep(1.5 * (attempt + 1))
        return {"ok": False, "seed": seed, "lab": lab, "model": mname, "provider": prov, "error": last_err[:240]}

    t_start = time.time()
    runs = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(exec_one, j) for j in jobs]
        for idx, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            runs.append(r)
            if idx % 20 == 0 or idx == len(jobs):
                ok_c = sum(1 for x in runs if x.get("ok"))
                print(f"  [{version}] Progress {idx}/{len(jobs)} (ok={ok_c}, elapsed={time.time()-t_start:.1f}s)", flush=True)

    standings_data = {
        "version": version,
        "presentation": presentation,
        "prompt_style": prompt_style,
        "n_features": len(bundle["feature_keys"]),
        "feature_keys": bundle["feature_keys"],
        "seeds": seeds,
        "non_llm_baselines": baselines,
        "runs": runs,
    }
    st_path = f"{out_dir}/goat_bench_ufc_{version}_arena_standings.json"
    with open(st_path, "w") as f:
        json.dump(standings_data, f, indent=2)
    sb_path = f"{out_dir}/fitness_scoreboard_{version}.json"
    sb = score_arena_data(standings_data, out_json_path=sb_path)
    return sb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--presentation", default="zscore", choices=["raw", "zscore", "raw_plus_zscore"])
    ap.add_argument("--prompt-style", default="neutral_standard", choices=["neutral_standard", "neutral_structured"])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--canary", action="store_true")
    ap.add_argument("--include-keys", nargs="*", default=None)
    ap.add_argument("--exclude-keys", nargs="*", default=None)
    args = ap.parse_args()

    base_seed = 2026122551
    seeds = [base_seed + i for i in range(args.seeds)]
    run_arena(
        args.features_json, args.out_dir, args.version, seeds,
        presentation=args.presentation, prompt_style=args.prompt_style,
        canary=args.canary, include_keys=args.include_keys, exclude_keys=args.exclude_keys,
    )


if __name__ == "__main__":
    main()
