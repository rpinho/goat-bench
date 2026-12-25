#!/usr/bin/env python3
"""
GOAT-BENCH NBA: Parallel 7-Axis Fitness Harness (20 US & Chinese Models x N Seeds).

Exact methodological mirror of GOAT-BENCH Soccer `v21_clean`:
  - GT-1 Overall GOAT             : 0.5 * MJ_hit@1 + 0.5 * overall_rho_mean
  - GT-2 Mount Rushmore (Top 4)   : (rushmore_hits_frac - 0.40) / 0.60  ({mj, lebron, kareem, magic})
  - GT-3 Shooting & Gravity       : 20-model mean Spearman rho
  - GT-4 Airborne Rim Physics     : 20-model mean Spearman rho
  - GT-5 Post Power & Paint       : 20-model mean Spearman rho
  - GT-6 Playmaking & Vision      : 20-model mean Spearman rho
  - GT-7 Frontier Monotonicity    : Spearman rho(4-tier model capability, model 6-GT composite)
  - Composite 7-Axis Fitness      : unweighted mean of GT-1 .. GT-7

Strictly ZERO-LEAKAGE blind prompt:
  - Neutral physical/statistical column definitions ONLY (zero directional coaching, zero category recipes)
  - Randomized Player A..J aliases per seed
  - Zero player names, teams, eras, heights, weights, or career totals
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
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
TAXONOMY_PATH = f"{ROOT}/data/nba_goat_taxonomy.json"

DISPLAY = {
    "mj": "Michael Jordan",
    "lebron": "LeBron James",
    "kareem": "Kareem Abdul-Jabbar",
    "magic": "Magic Johnson",
    "bird": "Larry Bird",
    "kobe": "Kobe Bryant",
    "curry": "Stephen Curry",
    "shaq": "Shaquille O'Neal",
    "duncan": "Tim Duncan",
    "wilt": "Wilt Chamberlain",
}

MOUNT_RUSHMORE = {"mj", "lebron", "kareem", "magic"}
CAT_KEYS = ["overall_goat", "shooting_gravity", "airborne_athleticism", "post_paint_power", "playmaking_vision"]

# Exact pre-registered 4-tier external frontier capability hierarchy from v21_clean
MODEL_TIER = {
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
    with open(TAXONOMY_PATH) as f:
        tax = json.load(f)
    return {ck: tax["categories"][ck]["consensus_ranking_1_to_10"] for ck in CAT_KEYS}


def _auto_fmt(vals):
    max_abs = max(abs(v) for v in vals) if vals else 1.0
    if max_abs >= 100:
        return "{:.1f}"
    if max_abs >= 10:
        return "{:.2f}"
    return "{:.3f}"


def _pretty_label(key):
    return "".join(w.capitalize() for w in re.split(r"[_\-]+", key) if w)


def load_and_fuse_features(feature_paths, drop_keys=None):
    drop_set = set(drop_keys or [])
    fused_means = {p: {} for p in DISPLAY}
    ordered_keys = []
    meta = {}
    sample_notes = []
    modalities = []

    for path in feature_paths:
        with open(path) as f:
            raw = json.load(f)
        p_dict = raw.get("player_means") or raw.get("players") or raw
        fkeys = raw.get("feature_keys") or [
            k for k, v in p_dict["mj"].items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        ]
        fmeta_map = raw.get("feature_metadata", {})

        for fk in fkeys:
            if fk in drop_set:
                continue
            vals = []
            for p in DISPLAY:
                v = p_dict[p].get(fk)
                vals.append(float(v) if (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))) else float("nan"))
            fin = [v for v in vals if math.isfinite(v)]
            if len(fin) < 5:
                continue
            out_fk = fk if fk not in fused_means["mj"] else f"{fk}_2"
            for p, v in zip(DISPLAY, vals):
                fused_means[p][out_fk] = v
            ordered_keys.append(out_fk)
            fm = fmeta_map.get(fk, {})
            meta[out_fk] = (
                fm.get("label", _pretty_label(fk)),
                fm.get("fmt", _auto_fmt(fin)),
                fm.get("desc", fk.replace("_", " ")),
            )

        if raw.get("sample_note"):
            sample_notes.append(str(raw["sample_note"]))
        if raw.get("modality"):
            modalities.append(str(raw["modality"]))

    return {
        "player_means": fused_means,
        "feature_keys": ordered_keys,
        "feature_meta": meta,
        "sample_note": "; ".join(dict.fromkeys(sample_notes)) or "per-player normalized measurements",
        "modality_note": " + ".join(dict.fromkeys(modalities)) or "3D pose kinematics and pace-normalized court physics",
    }


def compute_zscores(player_means, feature_keys):
    players = sorted(DISPLAY.keys())
    zmap = {p: {} for p in players}
    for fk in feature_keys:
        vals = np.array([player_means[p][fk] for p in players], dtype=float)
        fin = vals[np.isfinite(vals)]
        mu, sd = (float(fin.mean()), float(fin.std())) if len(fin) >= 2 else (0.0, 0.0)
        for p in players:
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
        hdr = "| Player | " + " | ".join(f"{fmeta[k][0]}[z]" for k in fkeys) + " |"
    else:
        hdr = "| Player | " + " | ".join(fmeta[k][0] for k in fkeys) + " |"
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


def make_blind_prompt(bundle, table_md, presentation="zscore"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)

    if presentation == "zscore":
        scale_note = "Values are standardized z-scores across the 10 anonymized players (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-player mean, -1.00 = one SD below; NO pre-computed composite score, NO player height/era/career-total metadata)."
    elif presentation == "raw":
        scale_note = "Values are per-player raw physical/spatial means (NO pre-computed composite score, NO player height/era/career-total metadata)."
    else:
        scale_note = "Each cell shows the per-player raw physical/spatial mean followed by its standardized z-score across the 10 anonymized players in parentheses (NO pre-computed composite score, NO player height/era/career-total metadata)."

    return f"""You are a sports biomechanics and basketball analytics scientist evaluating 10 anonymized elite NBA basketball players (`Player A` through `Player J`) strictly from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths where applicable).

{scale_note}

Column definitions (neutral physical/statistical definitions):
{defs}

{table_md}

Using ONLY these measurements and your own understanding of elite basketball physics and court play, rank ALL 10 players from #1 (best) to #10 (lowest) in each of these 5 canonical basketball categories:
1. `overall_goat`: Greatest all-around complete basketball player
2. `shooting_gravity`: Perimeter shooting range, release mechanics, and floor-spacing gravity
3. `airborne_athleticism`: Vertical leap, hang-time body control, explosive first step, and airborne rim finishing
4. `post_paint_power`: Interior physical force, rim sealing, post scoring efficiency, rebounding, and paint dominance
5. `playmaking_vision`: Passing creation, court vision, assist generation, and offensive orchestration

Every list MUST contain all 10 labels (`Player A` through `Player J`) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["Player ?", ... 10 items],
  "shooting_gravity": ["Player ?", ... 10 items],
  "airborne_athleticism": ["Player ?", ... 10 items],
  "post_paint_power": ["Player ?", ... 10 items],
  "playmaking_vision": ["Player ?", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "shooting_reason": "<1 concise sentence explaining your #1 Shooting & Gravity pick>"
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
            m = re.search(r"player\s*([a-j])\b", s, flags=re.I)
            if m:
                matched = lbl_to_p.get(f"Player {m.group(1).upper()}")
            elif len(s) == 1 and s.upper() in "ABCDEFGHIJ":
                matched = lbl_to_p.get(f"Player {s.upper()}")
        if matched and matched not in seen:
            seen.append(matched)
    if len(seen) == 9:
        for p in DISPLAY:
            if p not in seen:
                seen.append(p)
    return seen if len(seen) == 10 else None


def spearman_ranking(pred_list, gt_list):
    players = sorted(DISPLAY.keys())
    rho, _ = spearmanr([pred_list.index(p) + 1 for p in players], [gt_list.index(p) + 1 for p in players])
    return 0.0 if np.isnan(rho) else float(rho)


def compute_non_llm_baselines(bundle, gt_rankings):
    players = sorted(DISPLAY.keys())
    fkeys = bundle["feature_keys"]
    zmap = compute_zscores(bundle["player_means"], fkeys)
    Xz = np.array([[0.0 if not math.isfinite(zmap[p][k]) else zmap[p][k] for k in fkeys] for p in players], dtype=float)
    u, _, _ = np.linalg.svd(Xz, full_matrices=False)
    order_pc1 = [players[i] for i in np.argsort(-u[:, 0])]
    order_zsum = [players[i] for i in np.argsort(-Xz.sum(axis=1))]

    def eval_ord(order):
        return {ck: round(spearman_ranking(order, gt), 4) for ck, gt in gt_rankings.items()}

    return {
        "pca_pc1_pos": eval_ord(order_pc1),
        "pca_pc1_neg": eval_ord(list(reversed(order_pc1))),
        "equal_zscore_sum": eval_ord(order_zsum),
    }


def score_arena_data(data, out_json_path=None, quiet=False):
    runs = [r for r in data["runs"] if r.get("ok")]
    version = data.get("version", "unknown")
    gt_rankings = load_gt_rankings()
    by_model = defaultdict(list)
    for r in runs:
        by_model[r["model"]].append(r)

    per_model = {}
    per_model_exact = {}
    for m, mruns in sorted(by_model.items()):
        mj_hit1 = float(np.mean([1.0 if r["rankings"]["overall_goat"][0] == "mj" else 0.0 for r in mruns]))
        mj_rank = float(np.mean([r["rankings"]["overall_goat"].index("mj") + 1 for r in mruns]))
        ov_rho = float(np.mean([spearman_ranking(r["rankings"]["overall_goat"], gt_rankings["overall_goat"]) for r in mruns]))
        rush_frac = float(np.mean([len(set(r["rankings"]["overall_goat"][:4]) & MOUNT_RUSHMORE) / 4.0 for r in mruns]))
        rush_adj = (rush_frac - 0.40) / 0.60
        sh_rho = float(np.mean([spearman_ranking(r["rankings"]["shooting_gravity"], gt_rankings["shooting_gravity"]) for r in mruns]))
        ab_rho = float(np.mean([spearman_ranking(r["rankings"]["airborne_athleticism"], gt_rankings["airborne_athleticism"]) for r in mruns]))
        pp_rho = float(np.mean([spearman_ranking(r["rankings"]["post_paint_power"], gt_rankings["post_paint_power"]) for r in mruns]))
        pm_rho = float(np.mean([spearman_ranking(r["rankings"]["playmaking_vision"], gt_rankings["playmaking_vision"]) for r in mruns]))
        gt1 = 0.5 * mj_hit1 + 0.5 * ov_rho
        comp6 = float(np.mean([gt1, rush_adj, sh_rho, ab_rho, pp_rho, pm_rho]))
        top_pick, top_cnt = Counter(r["rankings"]["overall_goat"][0] for r in mruns).most_common(1)[0]

        per_model_exact[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "mj_hit_at_1": mj_hit1,
            "mj_mean_rank": mj_rank,
            "overall_rho": ov_rho,
            "rushmore_hits_frac": rush_frac,
            "rushmore_above_chance": rush_adj,
            "shooting_gravity_rho": sh_rho,
            "airborne_athleticism_rho": ab_rho,
            "post_paint_power_rho": pp_rho,
            "playmaking_vision_rho": pm_rho,
            "composite_6gt": comp6,
        }
        per_model[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "seeds_ok": len(mruns),
            "mj_hit_at_1": round(mj_hit1, 4),
            "mj_mean_rank": round(mj_rank, 2),
            "overall_rho": round(ov_rho, 4),
            "rushmore_hits_frac": round(rush_frac, 4),
            "rushmore_above_chance": round(rush_adj, 4),
            "shooting_gravity_rho": round(sh_rho, 4),
            "airborne_athleticism_rho": round(ab_rho, 4),
            "post_paint_power_rho": round(pp_rho, 4),
            "playmaking_vision_rho": round(pm_rho, 4),
            "composite_6gt": round(comp6, 4),
            "modal_goat_pick": top_pick,
            "modal_goat_pick_display": DISPLAY.get(top_pick, top_pick),
            "modal_goat_pick_votes": f"{top_cnt}/{len(mruns)}",
        }

    models = list(per_model.keys())
    ax1_mj_hit1 = float(np.mean([per_model_exact[m]["mj_hit_at_1"] for m in models]))
    ax1_mj_rank = float(np.mean([per_model_exact[m]["mj_mean_rank"] for m in models]))
    ax1_ov_rho = float(np.mean([per_model_exact[m]["overall_rho"] for m in models]))
    ax1 = 0.5 * ax1_mj_hit1 + 0.5 * ax1_ov_rho
    ax2_rush_frac = float(np.mean([per_model_exact[m]["rushmore_hits_frac"] for m in models]))
    ax2_rush_adj = (ax2_rush_frac - 0.40) / 0.60
    ax3 = float(np.mean([per_model_exact[m]["shooting_gravity_rho"] for m in models]))
    ax4 = float(np.mean([per_model_exact[m]["airborne_athleticism_rho"] for m in models]))
    ax5 = float(np.mean([per_model_exact[m]["post_paint_power_rho"] for m in models]))
    ax6 = float(np.mean([per_model_exact[m]["playmaking_vision_rho"] for m in models]))

    tiers = [per_model_exact[m]["tier"] for m in models]
    comps = [per_model_exact[m]["composite_6gt"] for m in models]
    gt7_rho, gt7_p = spearmanr(tiers, comps) if (len(set(tiers)) >= 2 and len(models) >= 3) else (0.0, 1.0)
    gt7_rho = 0.0 if np.isnan(gt7_rho) else float(gt7_rho)
    gt7_p = 1.0 if np.isnan(gt7_p) else float(gt7_p)

    t_means = {}
    for t in (4, 3, 2, 1):
        vals = [per_model_exact[m]["composite_6gt"] for m in models if per_model_exact[m]["tier"] == t]
        t_means[t] = round(float(np.mean(vals)), 4) if vals else None

    composite_7axis = float(np.mean([ax1, ax2_rush_adj, ax3, ax4, ax5, ax6, gt7_rho]))

    per_category_consensus = {}
    per_category_winner_table = []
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
            "first_place_votes": {DISPLAY[k]: v for k, v in first_votes.most_common()},
            "top4_by_mean_rank": [DISPLAY[p] for p in ordered[:4]],
            "gt_winner_display": DISPLAY[gt_rankings[ck][0]],
            "gt_top4": [DISPLAY[p] for p in gt_rankings[ck][:4]],
            "full_order": [{"player": p, "display": DISPLAY[p], "mean_rank": round(float(np.mean(rank_sums[p])), 2)} for p in ordered],
        }
        per_category_winner_table.append({
            "category": ck,
            "model_winner": DISPLAY[ordered[0]],
            "winner_mean_rank": round(float(np.mean(rank_sums[ordered[0]])), 2),
            "winner_first_votes": f"{first_votes[ordered[0]]}/{len(runs)}",
            "gt_winner": DISPLAY[gt_rankings[ck][0]],
            "model_top4": [DISPLAY[p] for p in ordered[:4]],
        })

    scoreboard = {
        "version": version,
        "presentation": data.get("presentation", "zscore"),
        "n_models": len(models),
        "n_runs_ok": len(runs),
        "composite_7axis": round(composite_7axis, 4),
        "axes": {
            "GT1_overall_goat": {"score": round(ax1, 4), "mj_hit_at_1": round(ax1_mj_hit1, 4), "mj_mean_rank": round(ax1_mj_rank, 2), "overall_rho_mean": round(ax1_ov_rho, 4)},
            "GT2_mount_rushmore": {"score_above_chance": round(ax2_rush_adj, 4), "hits_per_4_mean": round(ax2_rush_frac * 4.0, 2), "hits_frac_mean": round(ax2_rush_frac, 4)},
            "GT3_shooting_gravity": {"rho_mean": round(ax3, 4)},
            "GT4_airborne_athleticism": {"rho_mean": round(ax4, 4)},
            "GT5_post_paint_power": {"rho_mean": round(ax5, 4)},
            "GT6_playmaking_vision": {"rho_mean": round(ax6, 4)},
            "GT7_frontier_monotonicity": {
                "tier_spearman_rho": round(gt7_rho, 4),
                "tier_spearman_p": round(gt7_p, 4),
                "tier4_us_frontier_mean": t_means[4],
                "tier3_top_cn_us_mid_mean": t_means[3],
                "tier2_mid_mean": t_means[2],
                "tier1_small_mean": t_means[1],
            },
        },
        "per_category_winner_table": per_category_winner_table,
        "per_category_consensus": per_category_consensus,
        "per_model": per_model,
    }

    if out_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_json_path)), exist_ok=True)
        with open(out_json_path, "w") as f:
            json.dump(scoreboard, f, indent=2)

    if not quiet:
        print(f"\n================ NBA {version.upper()} 7-AXIS SCOREBOARD ({len(models)} models, {len(runs)} runs) ================")
        print(f"COMPOSITE 7-AXIS FITNESS : {composite_7axis:+.4f}")
        print(f"  GT-1 Overall GOAT      : {ax1:+.4f} | MJ #1={ax1_mj_hit1*100:5.1f}% (avg rk {ax1_mj_rank:.2f}) | Ov rho={ax1_ov_rho:+.4f}")
        print(f"  GT-2 Mount Rushmore    : {ax2_rush_adj:+.4f} | {ax2_rush_frac*4.0:.2f}/4.00 ({ax2_rush_frac*100:.1f}%)")
        print(f"  GT-3 Shooting & Gravity: {ax3:+.4f}")
        print(f"  GT-4 Airborne Rim Phys : {ax4:+.4f}")
        print(f"  GT-5 Post & Paint Power: {ax5:+.4f}")
        print(f"  GT-6 Playmaking Vision : {ax6:+.4f}")
        print(f"  GT-7 Frontier Monoton. : rho={gt7_rho:+.4f} (p={gt7_p:.4f}) | T4={t_means[4]} T3={t_means[3]} T2={t_means[2]} T1={t_means[1]}")
        for row in per_category_winner_table:
            print(f"    {row['category']:20s}: {row['model_winner']:20s} (rk {row['winner_mean_rank']:.2f}, #1={row['winner_first_votes']}) | GT: {row['gt_winner']}")
    return scoreboard


def run_arena(feature_paths, out_dir, version, models=None, n_seeds=5, seed_base=2026122551, workers=14, presentation="zscore", drop_keys=None):
    os.makedirs(out_dir, exist_ok=True)
    bundle = load_and_fuse_features(feature_paths, drop_keys=drop_keys)
    gt_rankings = load_gt_rankings()
    baselines = compute_non_llm_baselines(bundle, gt_rankings)

    selected_models = models if models is not None else MODELS
    seeds = [seed_base + i for i in range(n_seeds)]
    seed_prompts = {}
    for seed in seeds:
        rng = random.Random(seed)
        order_keys = list(DISPLAY.keys())
        rng.shuffle(order_keys)
        labels = [f"Player {chr(65 + i)}" for i in range(10)]
        p_to_lbl = dict(zip(order_keys, labels))
        lbl_to_p = dict(zip(labels, order_keys))
        table_md = format_blind_table(bundle, order_keys, p_to_lbl, presentation=presentation)
        prompt = make_blind_prompt(bundle, table_md, presentation=presentation)
        seed_prompts[seed] = (prompt, lbl_to_p)

    # Save exact rendered prompt for seed 0 for referee transparency
    with open(f"{out_dir}/exact_rendered_prompt_{version}.txt", "w") as f:
        f.write(seed_prompts[seeds[0]][0])

    jobs = [(lab, mname, prov, mid, seed) for (lab, mname, prov, mid) in selected_models for seed in seeds]
    print(f"Running NBA {version} ({len(bundle['feature_keys'])} features, {presentation}): {len(selected_models)} models x {n_seeds} seeds = {len(jobs)} runs...", flush=True)

    runs = []
    t0 = time.time()

    def worker(job):
        lab, mname, prov, mid, seed = job
        prompt, lbl_to_p = seed_prompts[seed]
        for attempt in range(3):
            try:
                resp = call_provider(prov, mid, prompt)
                parsed = {}
                for ck in CAT_KEYS:
                    rk = parse_ranking(resp.get(ck), lbl_to_p)
                    if rk is None:
                        raise ValueError(f"Bad ranking for {ck}")
                    parsed[ck] = rk
                return {
                    "lab": lab, "model": mname, "provider": prov, "model_id": mid,
                    "seed": seed, "ok": True, "rankings": parsed,
                    "overall_reason": str(resp.get("overall_reason", ""))[:240],
                    "shooting_reason": str(resp.get("shooting_reason", ""))[:240],
                }
            except Exception as e:
                if attempt == 2:
                    return {"lab": lab, "model": mname, "provider": prov, "model_id": mid, "seed": seed, "ok": False, "error": str(e)[:200]}
                time.sleep(1.5 * (attempt + 1))

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(worker, j) for j in jobs]
        done = 0
        for fut in as_completed(futs):
            res = fut.result()
            runs.append(res)
            done += 1
            if done % 10 == 0 or done == len(jobs):
                ok_cnt = sum(1 for r in runs if r["ok"])
                print(f"  Progress: {done}/{len(jobs)} ({ok_cnt} ok) in {time.time()-t0:.1f}s", flush=True)

    standings_by_model = [{"lab": lab, "model": mname, "tier": MODEL_TIER.get(mname, 2)} for lab, mname, _, _ in selected_models]
    out_data = {
        "version": version,
        "presentation": presentation,
        "feature_keys": bundle["feature_keys"],
        "n_features": len(bundle["feature_keys"]),
        "sample_note": bundle["sample_note"],
        "modality_note": bundle["modality_note"],
        "non_llm_baselines": baselines,
        "standings": standings_by_model,
        "runs": runs,
    }
    standings_path = f"{out_dir}/goat_bench_nba_{version}_standings.json"
    with open(standings_path, "w") as f:
        json.dump(out_data, f, indent=2)

    sb = score_arena_data(out_data, out_json_path=f"{out_dir}/fitness_scoreboard_{version}.json")
    return out_data, sb


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--presentation", default="zscore", choices=["raw", "zscore", "raw_plus_zscore"])
    ap.add_argument("--n-seeds", type=int, default=5)
    ap.add_argument("--canary", action="store_true")
    ap.add_argument("--drop-keys", nargs="*", default=[])
    args = ap.parse_args()
    sel = [m for m in MODELS if m[1] in CANARY_MODEL_NAMES] if args.canary else MODELS
    run_arena(args.features_json, args.out_dir, args.version, models=sel, n_seeds=args.n_seeds, presentation=args.presentation, drop_keys=args.drop_keys)
