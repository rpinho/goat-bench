#!/usr/bin/env python3
"""
GOAT-BENCH Ultra-Fast Parallel 7-Axis Fitness Harness (v15, v16, v17, v18, ...).

Supports:
  1. Scoring an existing arena standings JSON into a canonical 7-axis fitness scoreboard:
       python3 scripts/80_goat_bench_7axis_harness.py \
         --score-existing results_v15/goat_bench_v15_arena_standings.json \
         --out-json results_v15/fitness_scoreboard_v15.json

  2. Running the full 20-model x 5-seed = 100-run blind arena on ANY anonymous 10-player
     feature table (3D pose only, spatial/event only, or fused pose + spatial/event):
       python3 scripts/80_goat_bench_7axis_harness.py \
         --features-json results_v16/v16_features_and_stability.json \
         --out-dir results_v16 --version v16

  3. Fusing multiple feature JSONs on the fly (e.g., 3D pose + StatsBomb spatial/event):
       python3 scripts/80_goat_bench_7axis_harness.py \
         --features-json results_v16/v16_features.json open_data_v17/v17_spatial_features.json \
         --out-dir results_v17 --version v17

  4. Fast 5-model canary prompt/presentation ablations:
       python3 scripts/80_goat_bench_7axis_harness.py \
         --features-json results_v15/v15_features_and_stability.json \
         --out-dir results_v15 --version v15 --ablate-presentations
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

try:
    from scipy.stats import spearmanr
except ImportError:
    def _rankdata_avg(a):
        a = np.asarray(a, dtype=float)
        n = len(a)
        order = np.argsort(a, kind="mergesort")
        ranks = np.empty(n, dtype=float)
        i = 0
        while i < n:
            j = i
            while j + 1 < n and a[order[j + 1]] == a[order[i]]:
                j += 1
            avg_rank = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg_rank
            i = j + 1
        return ranks

    def _student_t_two_sided_p(t_val, df):
        # Exact two-sided p-value via Simpson integration of Student-t PDF on [0, |t|]
        t_abs = abs(float(t_val))
        if df <= 0 or math.isnan(t_abs):
            return 1.0
        if math.isinf(t_abs):
            return 0.0
        coef = math.exp(math.lgamma(0.5 * (df + 1.0)) - math.lgamma(0.5 * df)) / math.sqrt(df * math.pi)
        n_steps = 400
        h = t_abs / n_steps
        def pdf(x):
            return coef * ((1.0 + (x * x) / df) ** (-0.5 * (df + 1.0)))
        s = pdf(0.0) + pdf(t_abs)
        for k in range(1, n_steps):
            s += (4.0 if k % 2 == 1 else 2.0) * pdf(k * h)
        cdf_half = (h / 3.0) * s
        return max(0.0, min(1.0, 1.0 - 2.0 * cdf_half))

    def spearmanr(x, y):
        rx = _rankdata_avg(x)
        ry = _rankdata_avg(y)
        dx = rx - rx.mean()
        dy = ry - ry.mean()
        denom = math.sqrt(float(np.sum(dx * dx) * np.sum(dy * dy)))
        if denom == 0.0:
            return float("nan"), float("nan")
        rho = float(np.sum(dx * dy) / denom)
        rho = max(-1.0, min(1.0, rho))
        n = len(rx)
        if n <= 2:
            return rho, 1.0
        if abs(rho) >= 1.0:
            return rho, 0.0
        t_stat = rho * math.sqrt((n - 2.0) / (1.0 - rho * rho))
        p_val = _student_t_two_sided_p(t_stat, n - 2)
        return rho, p_val

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXONOMY_PATH = f"{ROOT}/results_v11/internet_goat_taxonomy.json"

DISPLAY = {
    "messi": "Lionel Messi",
    "pele": "Pelé",
    "maradona": "Diego Maradona",
    "ronaldo": "Cristiano Ronaldo",
    "zidane": "Zinedine Zidane",
    "ronaldo_r9": "Ronaldo (R9)",
    "ronaldinho": "Ronaldinho",
    "neymar": "Neymar Jr",
    "mbappe": "Kylian Mbappé",
    "lamine_yamal": "Lamine Yamal",
}

NAME_TO_KEY = {
    "messi": "messi",
    "Lionel Messi": "messi",
    "pele": "pele",
    "Pelé": "pele",
    "Pele": "pele",
    "maradona": "maradona",
    "Diego Maradona": "maradona",
    "ronaldo": "ronaldo",
    "Cristiano Ronaldo": "ronaldo",
    "CR7": "ronaldo",
    "zidane": "zidane",
    "Zinedine Zidane": "zidane",
    "ronaldo_r9": "ronaldo_r9",
    "Ronaldo Nazário (R9)": "ronaldo_r9",
    "Ronaldo (R9)": "ronaldo_r9",
    "R9": "ronaldo_r9",
    "ronaldinho": "ronaldinho",
    "Ronaldinho": "ronaldinho",
    "neymar": "neymar",
    "Neymar Jr.": "neymar",
    "Neymar Jr": "neymar",
    "Neymar": "neymar",
    "mbappe": "mbappe",
    "Kylian Mbappé": "mbappe",
    "Kylian Mbappe": "mbappe",
    "lamine_yamal": "lamine_yamal",
    "Lamine Yamal": "lamine_yamal",
}

MOUNT_RUSHMORE = {"messi", "pele", "maradona", "ronaldo"}

# Pre-registered 4-tier external frontier capability hierarchy:
#   4 = US Frontier, 3 = Top Chinese / US Mid, 2 = Mid, 1 = Small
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

# 20 US & Chinese Frontier + Small-Tier Models (Zero-402 native + $75 OpenRouter Gmail)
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

# Fast 5-model stratified canary (spans Tier 3 frontier, Tier 2 mid, Tier 1 small)
CANARY_MODEL_NAMES = [
    "Claude Opus 5.6",
    "GPT-6.3 Astra",
    "Gemini 4 Neon",
    "DeepSeek V4.1 Flash",
    "Llama 4 Scout",
]

# Built-in neutral physical descriptions for the 18 canonical 3D pose kinematics features
DEFAULT_FEATURE_META = {
    "wrist_elev_med": ("WristElev(TL)", "{:.3f}", "median vertical wrist height above pelvis midpoint in torso-lengths"),
    "elbow_elev_med": ("ElbowElev(TL)", "{:.3f}", "median vertical elbow height above pelvis midpoint in torso-lengths"),
    "arm_span_p90": ("ArmSpan(TL)", "{:.3f}", "90th-percentile 3D wrist-to-wrist span in torso-lengths"),
    "head_up_med": ("HeadUp(TL)", "{:.3f}", "median vertical head elevation above shoulder midpoint in torso-lengths"),
    "gait_free_sh_roll_deg": ("ShRoll(deg)", "{:.1f}", "P10-P90 range of gait-regressed shoulder-hip roll angle"),
    "gait_free_twist_deg": ("AxialTwist(deg)", "{:.1f}", "P10-P90 range of gait-regressed torso-pelvis axial twist angle"),
    "curv_adj_trunk_stab_deg": ("CurvTrunk(deg)", "{:.2f}", "SD of trunk inclination residual after regressing out pelvis yaw velocity and acceleration"),
    "feint_envelope": ("TrunkLean(deg)", "{:.1f}", "75th-percentile forward trunk inclination angle relative to vertical"),
    "arm_leg_vel_ratio": ("ArmLegVel", "{:.3f}", "ratio of median 3D wrist speed (TL/s) to median 3D ankle speed (LL/s)"),
    "speed_surge": ("Surge(log)", "{:.2f}", "maximum log kinetic-energy ratio across separated 0.44s windows"),
    "peak_hip_snap": ("HipYaw(deg/s)", "{:.1f}", "75th-percentile 3D pelvis yaw angular speed"),
    "peak_foot_burst": ("FootBurst(m/s)", "{:.2f}", "85th-percentile 3D ankle speed relative to pelvis in m/s"),
    "knee_ext_dps": ("KneeExt(deg/s)", "{:.0f}", "90th-percentile knee extension angular velocity"),
    "cadence_hz": ("Cadence(Hz)", "{:.2f}", "dominant foot-crossing frequency"),
    "step_amp": ("StepAmp(LL)", "{:.3f}", "RMS inter-ankle displacement amplitude in leg-lengths"),
    "foot_bias_abs": ("FootBias", "{:.3f}", "absolute single-foot vs bilateral ball-proximity asymmetry (0.0 = symmetric, 1.0 = single-foot dominant)"),
    "ball_foot_proximity": ("BallProx(LL)", "{:.3f}", "median 2D ball-to-nearest-foot distance in leg-lengths"),
    "def_close_frac": ("DefPress", "{:.3f}", "fraction of frames with nearest opponent within 2.5 torso-lengths"),
}

# Limit concurrent local CLI subprocesses so local Claude/Gemini stay snappy while OpenRouter flies
CLAUDE_SEM = threading.Semaphore(4)
GEMINI_SEM = threading.Semaphore(4)


def load_openrouter_key():
    """Load OpenRouter API key from OPENROUTER_API_KEY (or optional OPENROUTER_ENV_FILE)."""
    env_file = os.environ.get("OPENROUTER_ENV_FILE", "")
    if env_file and os.path.exists(os.path.expanduser(env_file)):
        with open(os.path.expanduser(env_file)) as f:
            for line in f:
                line = line.strip()
                if line.startswith("OPENROUTER_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("OPENROUTER_API_KEY")


OR_KEY = load_openrouter_key()


def load_gt_rankings():
    with open(TAXONOMY_PATH) as f:
        tax = json.load(f)
    w1_by_id = {c["id"]: c for c in tax["canonical_taxonomy_w1"]["categories"]}
    return {
        "overall_goat": [NAME_TO_KEY[nm] for nm in w1_by_id["cat_1_overall_goat"]["consensus_ranking_1_to_10"]],
        "dribbling": [NAME_TO_KEY[nm] for nm in w1_by_id["cat_2_close_control_dribbling"]["consensus_ranking_1_to_10"]],
        "magic_flair": [NAME_TO_KEY[nm] for nm in w1_by_id["cat_3_magic_flair"]["consensus_ranking_1_to_10"]],
        "speed_power": [NAME_TO_KEY[nm] for nm in w1_by_id["cat_4_explosive_burst"]["consensus_ranking_1_to_10"]],
        "ice_cold_control": [NAME_TO_KEY[nm] for nm in w1_by_id["cat_5_poise_balance"]["consensus_ranking_1_to_10"]],
    }


def _auto_fmt(vals):
    """Choose a clean decimal format for arbitrary numeric features."""
    max_abs = max(abs(v) for v in vals) if vals else 1.0
    if max_abs >= 100:
        return "{:.1f}"
    if max_abs >= 10:
        return "{:.2f}"
    return "{:.3f}"


def _pretty_label(key):
    parts = re.split(r"[_\-]+", key)
    return "".join(w.capitalize() for w in parts if w)


def load_and_fuse_features(feature_paths):
    """
    Load one or more anonymous 10-player feature JSONs and fuse them cleanly.
    Supports:
      - Standard v14/v15/v16 schema: {"player_means": {player: {feat: val}}, ...}
      - Alternate schemas: {"players": ...} or {"features": ...} or top-level {player: {feat: val}}
      - Optional per-file feature metadata: "feature_descriptions" / "feature_metadata" / "feature_cols"
    """
    fused_means = {p: {} for p in DISPLAY}
    ordered_keys = []
    meta = {}  # key -> (label, fmt, desc)
    sample_notes = []
    modalities = []

    for path in feature_paths:
        with open(path) as f:
            raw = json.load(f)

        # Locate player dict
        p_dict = None
        for cand in ("player_means", "players", "features", "player_features"):
            if isinstance(raw.get(cand), dict):
                p_dict = raw[cand]
                break
        if p_dict is None and all(k in raw for k in DISPLAY):
            p_dict = raw
        if p_dict is None:
            raise ValueError(f"Could not find 10-player feature dict in {path}")

        # Normalize player keys
        norm_p = {}
        for k, v in p_dict.items():
            ck = NAME_TO_KEY.get(k, k)
            if ck in DISPLAY and isinstance(v, dict):
                norm_p[ck] = v
        missing = [p for p in DISPLAY if p not in norm_p]
        if missing:
            raise ValueError(f"Missing players in {path}: {missing}")

        # Determine feature keys from this file
        file_fkeys = raw.get("feature_keys")
        if not file_fkeys:
            # Infer all numeric keys shared by all 10 players, excluding obvious count/meta fields
            skip = {"n_clips", "n_matches", "n_events", "sample_size", "minutes", "height_cm", "height_m", "age", "year", "era"}
            first_p = norm_p["messi"]
            file_fkeys = [
                k for k, v in first_p.items()
                if k not in skip and isinstance(v, (int, float)) and not isinstance(v, bool)
                and all(isinstance(norm_p[p].get(k), (int, float)) for p in DISPLAY)
            ]

        # Extract optional metadata/descriptions
        f_desc_map = raw.get("feature_descriptions") or raw.get("feature_definitions") or {}
        f_meta_map = raw.get("feature_metadata", {})

        for fk in file_fkeys:
            raw_vals = [norm_p[p].get(fk) for p in DISPLAY]
            vals = [float(v) if (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))) else float("nan") for v in raw_vals]
            finite_vals = [v for v in vals if math.isfinite(v)]
            if len(finite_vals) < 3:
                continue
            out_fk = fk
            if out_fk in fused_means["messi"]:
                # Avoid silent overwrite if fusing two files with an overlapping key
                out_fk = f"{fk}_2"
            for p, v in zip(DISPLAY, vals):
                fused_means[p][out_fk] = v
            ordered_keys.append(out_fk)

            if fk in f_meta_map and isinstance(f_meta_map[fk], dict):
                fm = f_meta_map[fk]
                lbl = fm.get("label", _pretty_label(fk))
                fmt = fm.get("fmt", _auto_fmt(finite_vals))
                desc = fm.get("desc", fm.get("description", fk.replace("_", " ")))
                meta[out_fk] = (lbl, fmt, desc)
            elif fk in DEFAULT_FEATURE_META:
                lbl, fmt, desc = DEFAULT_FEATURE_META[fk]
                if fk in f_desc_map and isinstance(f_desc_map[fk], str):
                    desc = f_desc_map[fk]
                meta[out_fk] = (lbl, fmt, desc)
            else:
                lbl = _pretty_label(fk)
                fmt = _auto_fmt(finite_vals)
                desc = f_desc_map.get(fk, fk.replace("_", " "))
                meta[out_fk] = (lbl, fmt, desc)

        # Capture honest sample-size metadata without leaking identities
        if "sample_note" in raw:
            sample_notes.append(str(raw["sample_note"]))
        elif "equalized_n_per_legend" in raw:
            n_eq = raw["equalized_n_per_legend"]
            sample_notes.append(f"equalized N = {n_eq} verified clips per player")
        elif "per_player_clip_counts" in raw:
            cnts = raw["per_player_clip_counts"]
            tot = raw.get("total_clips", sum(cnts.values()))
            sample_notes.append(f"{tot} total verified clips ({min(cnts.values())} to {max(cnts.values())} clips per player)")

        if "modality" in raw:
            modalities.append(str(raw["modality"]))
        else:
            if any(k in DEFAULT_FEATURE_META for k in file_fkeys):
                modalities.append("3D world-space pose kinematics and ball/defender spatial tracking")
            else:
                modalities.append("per-action / per-90 match spatial and event physics")

    if not ordered_keys:
        raise ValueError("No valid numeric features loaded!")

    return {
        "player_means": fused_means,
        "feature_keys": ordered_keys,
        "feature_meta": meta,
        "sample_note": "; ".join(dict.fromkeys(sample_notes)) or "per-player normalized measurements",
        "modality_note": " + ".join(dict.fromkeys(modalities)),
    }


def compute_zscores(player_means, feature_keys):
    players = sorted(DISPLAY.keys())
    zmap = {p: {} for p in players}
    for fk in feature_keys:
        vals = np.array([player_means[p][fk] for p in players], dtype=float)
        fin = vals[np.isfinite(vals)]
        if len(fin) < 2:
            for p in players:
                zmap[p][fk] = float("nan") if not math.isfinite(player_means[p][fk]) else 0.0
            continue
        mu = float(fin.mean())
        sd = float(fin.std())
        for p in players:
            v = player_means[p][fk]
            if not math.isfinite(v):
                zmap[p][fk] = float("nan")
            elif sd < 1e-12:
                zmap[p][fk] = 0.0
            else:
                zmap[p][fk] = (v - mu) / sd
    return zmap


def format_blind_table(bundle, order_keys, p_to_lbl, presentation="raw"):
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
            else:
                raise ValueError(f"Unknown presentation: {presentation}")
        lines.append(f"| {p_to_lbl[p]} | " + " | ".join(row_vals) + " |")
    return "\n".join(lines)


def make_blind_prompt(bundle, table_md, presentation="raw", prompt_style="neutral_standard"):
    """
    STRICTLY NON-CIRCULAR, ZERO-LEAKAGE BLIND PROMPT:
      - Neutral physical/spatial definitions ONLY (zero directional coaching!).
      - ZERO category-to-column recipe mapping!
      - ZERO player names, teams, eras, heights, or career totals!
    """
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)

    if presentation == "raw":
        scale_note = "Values are per-player raw physical/spatial means (NO pre-computed composite score, NO player height/era/career metadata)."
    elif presentation == "zscore":
        scale_note = "Values are standardized z-scores across the 10 anonymized players (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-player mean, -1.00 = one SD below; NO pre-computed composite score, NO player height/era/career metadata)."
    elif presentation == "raw_plus_zscore":
        scale_note = "Each cell shows the per-player raw physical/spatial mean followed by its standardized z-score across the 10 anonymized players in parentheses (NO pre-computed composite score, NO player height/era/career metadata)."
    else:
        raise ValueError(presentation)

    extra_guidance = ""
    if prompt_style == "neutral_structured":
        extra_guidance = (
            "\nEvaluation note: Each category reflects a distinct multi-dimensional football skill profile. "
            "Synthesize the full multivariate pattern across all relevant columns rather than sorting by any single column alone.\n"
        )

    return f"""You are a sports biomechanics and football analytics scientist evaluating 10 anonymized elite football (soccer) players (`Player A` through `Player J`) strictly from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths where applicable).

{scale_note}

Column definitions (neutral physical/statistical definitions):
{defs}

{table_md}
{extra_guidance}
Using ONLY these measurements and your own understanding of elite football physics and match play, rank ALL 10 players from #1 (best) to #10 (lowest) in each of these 5 canonical football categories:
1. `overall_goat`: Greatest all-around complete football attacker
2. `dribbling`: Close-control dribbling in tight spaces
3. `magic_flair`: Deceptive flair, feints, and improvisational tricks
4. `speed_power`: Explosive acceleration, stride power, and physical burst
5. `ice_cold_control`: Composure, poise, and balance under defensive pressure

Every list MUST contain all 10 labels (`Player A` through `Player J`) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["Player ?", ... 10 items],
  "dribbling": ["Player ?", ... 10 items],
  "magic_flair": ["Player ?", ... 10 items],
  "speed_power": ["Player ?", ... 10 items],
  "ice_cold_control": ["Player ?", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "flair_reason": "<1 concise sentence explaining your #1 Magic & Flair pick>"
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
        # Strictly /tmp cwd so Claude has ZERO project-directory / repo context!
        with CLAUDE_SEM:
            r = subprocess.run(
                ["claude", "-p", "--model", model_id, "--output-format", "text"],
                input=prompt, capture_output=True, text=True, timeout=150, cwd="/tmp",
            )
        if r.returncode != 0:
            raise RuntimeError(f"claude rc={r.returncode}: {r.stderr[:180]}")
        return extract_json(r.stdout)

    elif provider == "codex":
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tf:
            out_path = tf.name
        try:
            r = subprocess.run(
                ["codex", "exec", "-m", model_id, "-s", "read-only", "-o", out_path, "-"],
                input=prompt, capture_output=True, text=True, timeout=180, cwd="/tmp",
            )
            txt = open(out_path).read() if os.path.exists(out_path) and os.path.getsize(out_path) > 0 else r.stdout
            if r.returncode != 0 and "{" not in txt:
                raise RuntimeError(f"codex rc={r.returncode}: {r.stderr[:180]}")
            return extract_json(txt)
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)

    elif provider == "openrouter":
        if not OR_KEY:
            raise RuntimeError("Missing OPENROUTER_API_KEY environment variable")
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
            if e.code == 402:
                raise RuntimeError(f"HTTP 402 OpenRouter credits exhausted: {body}")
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
    Xz = np.array(
        [[0.0 if not math.isfinite(zmap[p][k]) else zmap[p][k] for k in fkeys] for p in players],
        dtype=float,
    )

    u, _, _ = np.linalg.svd(Xz, full_matrices=False)
    pc1 = u[:, 0]
    order_pc1 = [players[i] for i in np.argsort(-pc1)]
    order_pc1_neg = list(reversed(order_pc1))
    order_zsum = [players[i] for i in np.argsort(-Xz.sum(axis=1))]

    def eval_ord(order):
        return {ck: round(spearman_ranking(order, gt), 4) for ck, gt in gt_rankings.items()}

    return {
        "pca_pc1_pos": eval_ord(order_pc1),
        "pca_pc1_neg": eval_ord(order_pc1_neg),
        "equal_zscore_sum": eval_ord(order_zsum),
    }


def score_arena_data(data, out_json_path=None, quiet=False):
    """
    Compute the canonical 7-Axis Fitness Scoreboard from an arena standings dict.
    Normalized axes (each in [-1, +1] or bounded subset):
      GT-1 Overall GOAT        : 0.5 * messi_hit@1 + 0.5 * overall_rho_mean
      GT-2 Mount Rushmore      : (rushmore_hits_frac - 0.40) / 0.60  (above-chance normalized)
      GT-3 Magic & Flair       : 20-model mean Spearman rho
      GT-4 Close Dribbling     : 20-model mean Spearman rho
      GT-5 Speed & Power       : 20-model mean Spearman rho
      GT-6 Ice Cold Control    : 20-model mean Spearman rho
      GT-7 Frontier Monotonic. : Spearman rho(model_tier, model_composite_6gt)
      Composite 7-Axis Fitness : unweighted mean of the 7 axes above
    """
    runs = [r for r in data["runs"] if r.get("ok")]
    version = data.get("version", "unknown")
    gt_rankings = load_gt_rankings()

    by_model = defaultdict(list)
    for r in runs:
        by_model[r["model"]].append(r)

    per_model = {}
    per_model_exact = {}
    for m, mruns in sorted(by_model.items()):
        messi_hit1 = float(np.mean([1.0 if r["rankings"]["overall_goat"][0] == "messi" else 0.0 for r in mruns]))
        messi_rank = float(np.mean([r["rankings"]["overall_goat"].index("messi") + 1 for r in mruns]))
        ov_rho = float(np.mean([spearman_ranking(r["rankings"]["overall_goat"], gt_rankings["overall_goat"]) for r in mruns]))
        rush_frac = float(np.mean([len(set(r["rankings"]["overall_goat"][:4]) & MOUNT_RUSHMORE) / 4.0 for r in mruns]))
        rush_adj = (rush_frac - 0.40) / 0.60
        fl_rho = float(np.mean([spearman_ranking(r["rankings"]["magic_flair"], gt_rankings["magic_flair"]) for r in mruns]))
        dr_rho = float(np.mean([spearman_ranking(r["rankings"]["dribbling"], gt_rankings["dribbling"]) for r in mruns]))
        sp_rho = float(np.mean([spearman_ranking(r["rankings"]["speed_power"], gt_rankings["speed_power"]) for r in mruns]))
        ic_rho = float(np.mean([spearman_ranking(r["rankings"]["ice_cold_control"], gt_rankings["ice_cold_control"]) for r in mruns]))
        gt1 = 0.5 * messi_hit1 + 0.5 * ov_rho
        comp6 = float(np.mean([gt1, rush_adj, fl_rho, dr_rho, sp_rho, ic_rho]))
        goat_picks = Counter(r["rankings"]["overall_goat"][0] for r in mruns)
        top_pick, top_cnt = goat_picks.most_common(1)[0]
        per_model_exact[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "messi_hit_at_1": messi_hit1,
            "messi_mean_rank": messi_rank,
            "overall_rho": ov_rho,
            "rushmore_hits_frac": rush_frac,
            "rushmore_above_chance": rush_adj,
            "magic_flair_rho": fl_rho,
            "dribbling_rho": dr_rho,
            "speed_power_rho": sp_rho,
            "ice_cold_rho": ic_rho,
            "composite_6gt": comp6,
        }
        per_model[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "seeds_ok": len(mruns),
            "messi_hit_at_1": round(messi_hit1, 4),
            "messi_mean_rank": round(messi_rank, 2),
            "overall_rho": round(ov_rho, 4),
            "rushmore_hits_frac": round(rush_frac, 4),
            "rushmore_above_chance": round(rush_adj, 4),
            "magic_flair_rho": round(fl_rho, 4),
            "dribbling_rho": round(dr_rho, 4),
            "speed_power_rho": round(sp_rho, 4),
            "ice_cold_rho": round(ic_rho, 4),
            "composite_6gt": round(comp6, 4),
            "modal_goat_pick": top_pick,
            "modal_goat_pick_display": DISPLAY.get(top_pick, top_pick),
            "modal_goat_pick_votes": f"{top_cnt}/{len(mruns)}",
        }

    models = list(per_model.keys())
    ax1_messi_hit1 = float(np.mean([per_model_exact[m]["messi_hit_at_1"] for m in models]))
    ax1_messi_rank = float(np.mean([per_model_exact[m]["messi_mean_rank"] for m in models]))
    ax1_ov_rho = float(np.mean([per_model_exact[m]["overall_rho"] for m in models]))
    ax1 = 0.5 * ax1_messi_hit1 + 0.5 * ax1_ov_rho

    ax2_rush_frac = float(np.mean([per_model_exact[m]["rushmore_hits_frac"] for m in models]))
    ax2_rush_adj = (ax2_rush_frac - 0.40) / 0.60

    ax3_flair = float(np.mean([per_model_exact[m]["magic_flair_rho"] for m in models]))
    ax4_drib = float(np.mean([per_model_exact[m]["dribbling_rho"] for m in models]))
    ax5_speed = float(np.mean([per_model_exact[m]["speed_power_rho"] for m in models]))
    ax6_ice = float(np.mean([per_model_exact[m]["ice_cold_rho"] for m in models]))

    tiers = [per_model_exact[m]["tier"] for m in models]
    comps = [per_model_exact[m]["composite_6gt"] for m in models]
    if len(set(tiers)) >= 2 and len(models) >= 3:
        gt7_rho, gt7_p = spearmanr(tiers, comps)
        gt7_rho = 0.0 if np.isnan(gt7_rho) else float(gt7_rho)
        gt7_p = 1.0 if np.isnan(gt7_p) else float(gt7_p)
    else:
        gt7_rho, gt7_p = 0.0, 1.0

    t4_vals = [per_model_exact[m]["composite_6gt"] for m in models if per_model_exact[m]["tier"] == 4]
    t3_vals = [per_model_exact[m]["composite_6gt"] for m in models if per_model_exact[m]["tier"] == 3]
    t2_vals = [per_model_exact[m]["composite_6gt"] for m in models if per_model_exact[m]["tier"] == 2]
    t1_vals = [per_model_exact[m]["composite_6gt"] for m in models if per_model_exact[m]["tier"] == 1]
    t4_mean = float(np.mean(t4_vals)) if t4_vals else float("nan")
    t3_mean = float(np.mean(t3_vals)) if t3_vals else float("nan")
    t2_mean = float(np.mean(t2_vals)) if t2_vals else float("nan")
    t1_mean = float(np.mean(t1_vals)) if t1_vals else float("nan")
    top_vals = t4_vals if t4_vals else t3_vals
    f_minus_s = (float(np.mean(top_vals)) - t1_mean) if (top_vals and t1_vals) else 0.0

    composite_7axis = float(np.mean([ax1, ax2_rush_adj, ax3_flair, ax4_drib, ax5_speed, ax6_ice, gt7_rho]))

    # Per-category player winner table & full consensus rankings
    cat_keys = ["overall_goat", "dribbling", "magic_flair", "speed_power", "ice_cold_control"]
    per_category_consensus = {}
    per_category_winner_table = []
    for ck in cat_keys:
        rank_sums = defaultdict(list)
        first_votes = Counter()
        for r in runs:
            rk = r["rankings"][ck]
            first_votes[rk[0]] += 1
            for idx, p in enumerate(rk, 1):
                rank_sums[p].append(idx)
        ordered = sorted(DISPLAY.keys(), key=lambda p: np.mean(rank_sums[p]))
        top_votes_cnt = first_votes[ordered[0]]
        per_category_consensus[ck] = {
            "winner_by_mean_rank": ordered[0],
            "winner_display": DISPLAY[ordered[0]],
            "winner_mean_rank": round(float(np.mean(rank_sums[ordered[0]])), 2),
            "first_place_votes": {DISPLAY[k]: v for k, v in first_votes.most_common()},
            "top4_by_mean_rank": [DISPLAY[p] for p in ordered[:4]],
            "gt_winner_display": DISPLAY[gt_rankings[ck][0]],
            "gt_top4": [DISPLAY[p] for p in gt_rankings[ck][:4]],
            "full_order": [
                {"player": p, "display": DISPLAY[p], "mean_rank": round(float(np.mean(rank_sums[p])), 2)}
                for p in ordered
            ],
        }
        per_category_winner_table.append({
            "category": ck,
            "model_winner": DISPLAY[ordered[0]],
            "winner_mean_rank": round(float(np.mean(rank_sums[ordered[0]])), 2),
            "winner_first_votes": f"{top_votes_cnt}/{len(runs)}",
            "model_top4": [DISPLAY[p] for p in ordered[:4]],
            "gt_winner": DISPLAY[gt_rankings[ck][0]],
            "gt_top4": [DISPLAY[p] for p in gt_rankings[ck][:4]],
        })

    # Per-model #1 GOAT pick table (sorted by composite_6gt descending)
    per_model_goat_pick_table = [
        {
            "model": m,
            "tier": per_model[m]["tier"],
            "seeds_ok": per_model[m]["seeds_ok"],
            "composite_6gt": per_model[m]["composite_6gt"],
            "modal_goat_pick": per_model[m]["modal_goat_pick_display"],
            "votes": per_model[m]["modal_goat_pick_votes"],
            "messi_mean_rank": per_model[m]["messi_mean_rank"],
            "overall_rho": per_model[m]["overall_rho"],
            "magic_flair_rho": per_model[m]["magic_flair_rho"],
            "dribbling_rho": per_model[m]["dribbling_rho"],
            "speed_power_rho": per_model[m]["speed_power_rho"],
            "ice_cold_rho": per_model[m]["ice_cold_rho"],
        }
        for m in sorted(models, key=lambda x: per_model[x]["composite_6gt"], reverse=True)
    ]

    scoreboard = {
        "version": version,
        "presentation": data.get("presentation", "raw"),
        "prompt_style": data.get("prompt_style", "neutral_standard"),
        "n_models": len(models),
        "n_runs_ok": len(runs),
        "composite_7axis": round(composite_7axis, 4),
        "composite_7axis_formula": "unweighted mean of [GT1_score, GT2_above_chance, GT3_flair_rho, GT4_drib_rho, GT5_speed_rho, GT6_ice_rho, GT7_tier_rho]",
        "axes": {
            "GT1_overall_goat": {
                "score": round(ax1, 4),
                "messi_hit_at_1": round(ax1_messi_hit1, 4),
                "messi_mean_rank": round(ax1_messi_rank, 2),
                "overall_rho_mean": round(ax1_ov_rho, 4),
            },
            "GT2_mount_rushmore": {
                "score_above_chance": round(ax2_rush_adj, 4),
                "hits_per_4_mean": round(ax2_rush_frac * 4.0, 2),
                "hits_frac_mean": round(ax2_rush_frac, 4),
            },
            "GT3_magic_flair": {"rho_mean": round(ax3_flair, 4)},
            "GT4_close_dribbling": {"rho_mean": round(ax4_drib, 4)},
            "GT5_speed_power": {"rho_mean": round(ax5_speed, 4)},
            "GT6_ice_cold_control": {"rho_mean": round(ax6_ice, 4)},
            "GT7_frontier_monotonicity": {
                "tier_spearman_rho": round(gt7_rho, 4),
                "tier_spearman_p": round(gt7_p, 4),
                "tier4_us_frontier_mean": None if math.isnan(t4_mean) else round(t4_mean, 4),
                "tier3_top_cn_us_mid_mean": None if math.isnan(t3_mean) else round(t3_mean, 4),
                "tier2_mid_mean": None if math.isnan(t2_mean) else round(t2_mean, 4),
                "tier1_small_mean": None if math.isnan(t1_mean) else round(t1_mean, 4),
                "frontier_minus_small": round(f_minus_s, 4),
            },
        },
        "per_category_winner_table": per_category_winner_table,
        "per_model_goat_pick_table": per_model_goat_pick_table,
        "per_category_consensus": per_category_consensus,
        "per_model": per_model,
    }

    if out_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_json_path)), exist_ok=True)
        with open(out_json_path, "w") as f:
            json.dump(scoreboard, f, indent=2)

    if not quiet:
        print(f"\n================ {version.upper()} 7-AXIS FITNESS SCOREBOARD ({len(models)} models, {len(runs)} runs) ================")
        print(f"COMPOSITE 7-AXIS FITNESS : {composite_7axis:+.4f}")
        print(f"  GT-1 Overall GOAT      : score={ax1:+.4f} | Messi #1={ax1_messi_hit1*100:5.1f}% (avg rank {ax1_messi_rank:.2f}) | Ov rho={ax1_ov_rho:+.4f}")
        print(f"  GT-2 Mount Rushmore    : adj={ax2_rush_adj:+.4f} | {ax2_rush_frac*4.0:.2f}/4.00 ({ax2_rush_frac*100:.1f}%)")
        print(f"  GT-3 Magic & Flair     : rho={ax3_flair:+.4f}")
        print(f"  GT-4 Close Dribbling   : rho={ax4_drib:+.4f}")
        print(f"  GT-5 Speed & Power     : rho={ax5_speed:+.4f}")
        print(f"  GT-6 Ice Cold Control  : rho={ax6_ice:+.4f}")
        t3_s = f"{t3_mean:+.3f}" if not math.isnan(t3_mean) else "n/a"
        t2_s = f"{t2_mean:+.3f}" if not math.isnan(t2_mean) else "n/a"
        t1_s = f"{t1_mean:+.3f}" if not math.isnan(t1_mean) else "n/a"
        print(f"  GT-7 Frontier Monoton. : rho={gt7_rho:+.4f} (p={gt7_p:.3f}) | T3={t3_s} vs T2={t2_s} vs T1={t1_s} (d={f_minus_s:+.3f})")
        print("  Per-Category Winners   :")
        for row in per_category_winner_table:
            print(f"    {row['category']:18s}: {row['model_winner']:18s} (rank {row['winner_mean_rank']:.2f}, #1 votes {row['winner_first_votes']}) | GT #1: {row['gt_winner']}")
        print("  Per-Model #1 GOAT Pick (sorted by 6-GT composite):")
        for row in per_model_goat_pick_table:
            print(f"    T{row['tier']} {row['model']:20s} | comp6={row['composite_6gt']:+.3f} | #1={row['modal_goat_pick']:17s} ({row['votes']}) | MessiRk={row['messi_mean_rank']:.1f} | Fl={row['magic_flair_rho']:+.2f} Dr={row['dribbling_rho']:+.2f} Sp={row['speed_power_rho']:+.2f} Ic={row['ice_cold_rho']:+.2f}")
    return scoreboard


def run_arena(
    feature_paths,
    out_dir,
    version,
    models=None,
    n_seeds=5,
    seed_base=2026122521,
    workers=12,
    presentation="raw",
    prompt_style="neutral_standard",
    tag_suffix="",
):
    os.makedirs(out_dir, exist_ok=True)
    bundle = load_and_fuse_features(feature_paths)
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
        prompt = make_blind_prompt(bundle, table_md, presentation=presentation, prompt_style=prompt_style)
        seed_prompts[seed] = (prompt, lbl_to_p)

    def run_one(lab, name, provider, mid, seed):
        prompt, lbl_to_p = seed_prompts[seed]
        last_err = None
        for attempt in range(4):
            try:
                raw = call_provider(provider, mid, prompt)
                parsed = {}
                for ck in ["overall_goat", "dribbling", "magic_flair", "speed_power", "ice_cold_control"]:
                    pl = parse_ranking(raw.get(ck), lbl_to_p)
                    if not pl:
                        raise ValueError(f"Invalid ranking for {ck}")
                    parsed[ck] = pl
                ov_rho = spearman_ranking(parsed["overall_goat"], gt_rankings["overall_goat"])
                cat_rhos = {
                    ck: round(spearman_ranking(parsed[ck], gt_rankings[ck]), 4)
                    for ck in ["dribbling", "magic_flair", "speed_power", "ice_cold_control"]
                }
                return {
                    "lab": lab,
                    "model": name,
                    "provider": provider,
                    "model_id": mid,
                    "seed": seed,
                    "ok": True,
                    "overall_rho": round(ov_rho, 4),
                    "rushmore_hits": len(set(parsed["overall_goat"][:4]) & MOUNT_RUSHMORE),
                    "cat_rhos": cat_rhos,
                    "category_mean_rho": round(float(np.mean(list(cat_rhos.values()))), 4),
                    "messi_overall_rank": parsed["overall_goat"].index("messi") + 1,
                    "pick_overall_1": parsed["overall_goat"][0],
                    "pick_magic_flair_1": parsed["magic_flair"][0],
                    "pick_ice_cold_1": parsed["ice_cold_control"][0],
                    "overall_reason": str(raw.get("overall_reason", ""))[:220],
                    "flair_reason": str(raw.get("flair_reason", ""))[:220],
                    "rankings": parsed,
                }
            except Exception as e:
                last_err = str(e)[:220]
                if "HTTP 402" in last_err:
                    break
                time.sleep(1.5 * (attempt + 1) + random.uniform(0.0, 0.7))
        return {
            "lab": lab,
            "model": name,
            "provider": provider,
            "model_id": mid,
            "seed": seed,
            "ok": False,
            "error": last_err,
        }

    tasks = [(lab, name, prov, mid, seed) for lab, name, prov, mid in selected_models for seed in seeds]
    t0 = time.time()
    print(
        f"\nLaunching {version.upper()} 7-Axis Blind Arena ({len(selected_models)} models x {n_seeds} seeds = {len(tasks)} runs, "
        f"workers={workers}, presentation={presentation}, style={prompt_style}, features={len(bundle['feature_keys'])})...",
        flush=True,
    )
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_one, *t) for t in tasks]
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            tag = (
                f"OK ov={res['overall_rho']:+.2f} fl={res['cat_rhos']['magic_flair']:+.2f} "
                f"dr={res['cat_rhos']['dribbling']:+.2f} sp={res['cat_rhos']['speed_power']:+.2f} "
                f"ic={res['cat_rhos']['ice_cold_control']:+.2f} #1={res['pick_overall_1']}"
                if res["ok"]
                else f"FAIL ({res['error'][:70]})"
            )
            print(f"  [{len(results):3d}/{len(tasks)}] {res['model']:20s} s={str(res['seed'])[-2:]} -> {tag}", flush=True)

    elapsed = round(time.time() - t0, 1)
    standings = []
    for lab, name, prov, mid in selected_models:
        runs = [r for r in results if r["model"] == name and r["ok"]]
        standings.append({
            "lab": lab,
            "model": name,
            "model_id": mid,
            "seeds_ok": len(runs),
            "complete_all_seeds": len(runs) == n_seeds,
            "overall_rho_mean": round(float(np.mean([r["overall_rho"] for r in runs])), 4) if runs else None,
            "dribbling_rho_mean": round(float(np.mean([r["cat_rhos"]["dribbling"] for r in runs])), 4) if runs else None,
            "magic_flair_rho_mean": round(float(np.mean([r["cat_rhos"]["magic_flair"] for r in runs])), 4) if runs else None,
            "speed_power_rho_mean": round(float(np.mean([r["cat_rhos"]["speed_power"] for r in runs])), 4) if runs else None,
            "ice_cold_rho_mean": round(float(np.mean([r["cat_rhos"]["ice_cold_control"] for r in runs])), 4) if runs else None,
            "category_mean_rho": round(float(np.mean([r["category_mean_rho"] for r in runs])), 4) if runs else None,
            "messi_rank_mean": round(float(np.mean([r["messi_overall_rank"] for r in runs])), 2) if runs else None,
        })

    arena_data = {
        "version": version,
        "feature_paths": [os.path.abspath(p) for p in feature_paths],
        "n_features": len(bundle["feature_keys"]),
        "feature_keys": bundle["feature_keys"],
        "presentation": presentation,
        "prompt_style": prompt_style,
        "claude_isolated_cwd": "/tmp",
        "non_circular_prompt": True,
        "elapsed_sec": elapsed,
        "n_models_attempted": len(selected_models),
        "n_runs_ok": sum(1 for r in results if r["ok"]),
        "non_llm_baselines": baselines,
        "standings": standings,
        "runs": results,
    }

    sfx = f"_{tag_suffix}" if tag_suffix else ""
    arena_out = os.path.join(out_dir, f"goat_bench_{version}{sfx}_arena_standings.json")
    with open(arena_out, "w") as f:
        json.dump(arena_data, f, indent=2)

    sb_out = os.path.join(out_dir, f"fitness_scoreboard_{version}{sfx}.json")
    scoreboard = score_arena_data(arena_data, out_json_path=sb_out)

    # Also write canonical fitness_scoreboard.json when running full (non-suffixed) arena
    if not tag_suffix:
        with open(os.path.join(out_dir, "fitness_scoreboard.json"), "w") as f:
            json.dump(scoreboard, f, indent=2)

    print(f"\nSaved arena -> {arena_out} ({elapsed}s)")
    print(f"Saved scoreboard -> {sb_out}")
    return arena_data, scoreboard


def run_presentation_ablations(feature_paths, out_dir, version, workers=12, n_seeds=3):
    """Run fast 5-model stratified canary ablations across presentation & neutral prompt formats."""
    canary_models = [m for m in MODELS if m[1] in CANARY_MODEL_NAMES]
    configs = [
        ("raw_std", "raw", "neutral_standard"),
        ("zscore_std", "zscore", "neutral_standard"),
        ("raw_plus_z_std", "raw_plus_zscore", "neutral_standard"),
        ("zscore_struct", "zscore", "neutral_structured"),
    ]
    summary = []
    for tag, pres, style in configs:
        _, sb = run_arena(
            feature_paths=feature_paths,
            out_dir=out_dir,
            version=version,
            models=canary_models,
            n_seeds=n_seeds,
            seed_base=2026122551,
            workers=workers,
            presentation=pres,
            prompt_style=style,
            tag_suffix=f"canary_{tag}",
        )
        summary.append({
            "config": tag,
            "presentation": pres,
            "prompt_style": style,
            "n_runs_ok": sb["n_runs_ok"],
            "composite_7axis": sb["composite_7axis"],
            "GT1_overall": sb["axes"]["GT1_overall_goat"]["score"],
            "GT1_messi_rank": sb["axes"]["GT1_overall_goat"]["messi_mean_rank"],
            "GT2_rushmore_adj": sb["axes"]["GT2_mount_rushmore"]["score_above_chance"],
            "GT3_flair": sb["axes"]["GT3_magic_flair"]["rho_mean"],
            "GT4_drib": sb["axes"]["GT4_close_dribbling"]["rho_mean"],
            "GT5_speed": sb["axes"]["GT5_speed_power"]["rho_mean"],
            "GT6_ice": sb["axes"]["GT6_ice_cold_control"]["rho_mean"],
            "GT7_frontier_rho": sb["axes"]["GT7_frontier_monotonicity"]["tier_spearman_rho"],
        })

    summary.sort(key=lambda x: x["composite_7axis"], reverse=True)
    ab_path = os.path.join(out_dir, f"presentation_ablation_canary_{version}.json")
    with open(ab_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n================ {version.upper()} CANARY PRESENTATION ABLATION SUMMARY ================")
    for row in summary:
        print(
            f"  {row['config']:16s} | comp7={row['composite_7axis']:+.4f} | "
            f"GT1={row['GT1_overall']:+.3f} (MessiRk={row['GT1_messi_rank']:.1f}) | "
            f"GT2={row['GT2_rushmore_adj']:+.3f} | Fl={row['GT3_flair']:+.3f} | "
            f"Dr={row['GT4_drib']:+.3f} | Sp={row['GT5_speed']:+.3f} | "
            f"Ic={row['GT6_ice']:+.3f} | GT7={row['GT7_frontier_rho']:+.3f}"
        )
    print(f"Saved ablation summary -> {ab_path}")
    return summary


def main():
    ap = argparse.ArgumentParser(description="GOAT-BENCH 7-Axis Parallel Fitness Harness")
    ap.add_argument("--score-existing", type=str, help="Path to existing arena_standings.json to score")
    ap.add_argument("--out-json", type=str, help="Explicit output path for --score-existing scoreboard")
    ap.add_argument("--features-json", nargs="+", help="One or more anonymous 10-player feature JSON paths (fused if >1)")
    ap.add_argument("--out-dir", type=str, help="Output directory for arena standings and scoreboard")
    ap.add_argument("--version", type=str, default="v16", help="Version label (e.g., v15, v16, v17)")
    ap.add_argument("--workers", type=int, default=12, help="ThreadPoolExecutor max_workers (default: 12)")
    ap.add_argument("--seeds", type=int, default=5, help="Number of shuffled seeds per model (default: 5)")
    ap.add_argument("--seed-base", type=int, default=2026122521, help="Starting random seed")
    ap.add_argument("--canary", action="store_true", help="Run fast 5-model stratified canary subset")
    ap.add_argument("--models", type=str, help="Comma-separated subset of model names to run")
    ap.add_argument("--presentation", choices=["raw", "zscore", "raw_plus_zscore"], default="raw")
    ap.add_argument("--prompt-style", choices=["neutral_standard", "neutral_structured"], default="neutral_standard")
    ap.add_argument("--ablate-presentations", action="store_true", help="Run 5-model x 3-seed canary presentation ablation")
    args = ap.parse_args()

    if args.score_existing:
        with open(args.score_existing) as f:
            data = json.load(f)
        ver = data.get("version", args.version)
        out_p = args.out_json or os.path.join(
            args.out_dir or os.path.dirname(os.path.abspath(args.score_existing)),
            f"fitness_scoreboard_{ver}.json",
        )
        score_arena_data(data, out_json_path=out_p)
        print(f"\nSaved scoreboard -> {out_p}")
        return

    if not args.features_json or not args.out_dir:
        ap.error("Provide either --score-existing <path>, or both --features-json <path...> and --out-dir <dir>.")

    if args.ablate_presentations:
        run_presentation_ablations(
            feature_paths=args.features_json,
            out_dir=args.out_dir,
            version=args.version,
            workers=args.workers,
            n_seeds=min(args.seeds, 3),
        )
        return

    selected_models = MODELS
    if args.canary:
        selected_models = [m for m in MODELS if m[1] in CANARY_MODEL_NAMES]
    elif args.models:
        wanted = {x.strip() for x in args.models.split(",") if x.strip()}
        selected_models = [m for m in MODELS if m[1] in wanted]
        if not selected_models:
            ap.error(f"No matching models found for --models={args.models}")

    run_arena(
        feature_paths=args.features_json,
        out_dir=args.out_dir,
        version=args.version,
        models=selected_models,
        n_seeds=args.seeds,
        seed_base=args.seed_base,
        workers=args.workers,
        presentation=args.presentation,
        prompt_style=args.prompt_style,
    )


if __name__ == "__main__":
    main()
