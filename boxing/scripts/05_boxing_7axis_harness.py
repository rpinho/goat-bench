#!/usr/bin/env python3
"""
GOAT-BENCH BOXING: 20-Model x 5-Seed = 100-Run Parallel 7-Axis Fitness Harness.

Replicates the exact GOAT-BENCH v21_clean 20 US & Chinese AI model arena, 4-tier
frontier monotonicity hierarchy (GT-7), and 7-axis fitness scoreboard for Boxing:
  GT-1 Overall GOAT        : 0.5 * top2_consensus_hit@1 + 0.5 * overall_rho_mean
                             (also logs ali_hit@1, robinson_hit@1, ali_mean_rank, robinson_mean_rank)
  GT-2 Mount Rushmore      : (rushmore_hits_frac - 0.40) / 0.60  (Top 4: Ali, Robinson, Joe Louis, Mayweather)
  GT-3 Footwork & Defense  : 20-model mean Spearman rho
  GT-4 Explosive KO Power  : 20-model mean Spearman rho
  GT-5 Hand Speed & Flurry : 20-model mean Spearman rho
  GT-6 Ring IQ & Counters  : 20-model mean Spearman rho
  GT-7 Frontier Monoton.   : 4-tier Spearman rho(tier, composite_6gt), target p < 0.05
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
TAXONOMY_PATH = f"{ROOT}/data/boxing_goat_taxonomy.json"

DISPLAY = {
    "ali": "Muhammad Ali",
    "robinson": "Sugar Ray Robinson",
    "tyson": "Mike Tyson",
    "mayweather": "Floyd Mayweather Jr.",
    "pacquiao": "Manny Pacquiao",
    "leonard": "Sugar Ray Leonard",
    "roy_jones": "Roy Jones Jr.",
    "foreman": "George Foreman",
    "duran": "Roberto Duran",
    "joe_louis": "Joe Louis",
}

CAT_KEYS = ["overall_goat", "footwork_defense", "ko_power", "hand_speed", "ring_iq"]
MOUNT_RUSHMORE = {"ali", "robinson", "joe_louis", "mayweather"}
GOAT_TOP2 = {"ali", "robinson"}

# Exact pre-registered 4-tier frontier capability hierarchy from v21_clean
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
]

DEFAULT_FEATURE_META = {
    "lead_wrist_vel_p95": ("LeadVel", "{:.2f}", "95th-pct 3D lead-hand wrist speed relative to shoulder midpoint (TL/s)"),
    "rear_wrist_vel_p95": ("RearVel", "{:.2f}", "95th-pct 3D rear-hand wrist speed relative to shoulder midpoint (TL/s)"),
    "max_wrist_vel_p95": ("MaxHandVel", "{:.2f}", "95th-pct peak 3D wrist speed across either hand (TL/s)"),
    "wrist_accel_p95": ("HandAcc", "{:.1f}", "95th-pct 3D wrist acceleration magnitude (TL/s^2)"),
    "punch_rate_hz": ("PunchRate", "{:.2f}", "distinct wrist-thrust velocity peaks per second (Hz)"),
    "combo_burst_vel": ("ComboVel", "{:.2f}", "mean 3D wrist speed across top-3 distinct punch peaks in 2s window (TL/s)"),
    "power_arc_ratio": ("ArcRatio", "{:.2f}", "ratio of tangential hook/uppercut wrist velocity to radial straight velocity"),
    "arm_ext_p90": ("ArmExt", "{:.3f}", "90th-pct shoulder-to-wrist extension ratio relative to full arm length"),
    "axial_torque_deg": ("AxialTrq", "{:.1f}", "P10-P90 3D torso-pelvis axial twist range (deg)"),
    "peak_hip_yaw_dps": ("HipYaw", "{:.1f}", "85th-pct 3D pelvis yaw angular speed (deg/s)"),
    "trunk_drive_vel_p85": ("TrunkDrv", "{:.2f}", "85th-pct 3D shoulder-over-hip forward drive velocity (TL/s)"),
    "head_slip_vel_p85": ("HeadSlip", "{:.2f}", "85th-pct 3D head velocity relative to pelvis midpoint (TL/s)"),
    "head_lateral_amp": ("HeadLat", "{:.3f}", "RMS lateral 3D head displacement relative to hip centerline (TL)"),
    "head_bob_amp": ("HeadBob", "{:.3f}", "RMS vertical 3D head bob/weave displacement (TL)"),
    "trunk_lean_back_p90": ("TrunkLean", "{:.1f}", "90th-pct trunk inclination angle from vertical (deg)"),
    "shoulder_roll_deg": ("ShRoll", "{:.1f}", "P10-P90 shoulder-hip coronal roll range (deg)"),
    "guard_height_med": ("GuardH", "{:.3f}", "median wrist elevation relative to shoulder midpoint (TL)"),
    "guard_asym_abs": ("GuardAsym", "{:.3f}", "median absolute vertical height difference between left and right wrists (TL)"),
    "footwork_cadence_hz": ("FootCad", "{:.2f}", "dominant ankle-crossing / footwork bounce frequency (Hz)"),
    "foot_burst_p85": ("FootBurst", "{:.2f}", "85th-pct 3D ankle speed relative to pelvis (LL/s)"),
    "stance_width_med": ("StanceW", "{:.3f}", "median 3D ankle-to-ankle stance width in leg-lengths (LL)"),
    "stance_width_var": ("StanceVar", "{:.3f}", "SD of 3D stance width across the exchange (LL)"),
    "com_stability_deg": ("ComStab", "{:.2f}", "SD of trunk pitch residual after regressing pelvis yaw speed (deg; lower = steadier)"),
    "pocket_frac": ("PocketFrac", "{:.2f}", "fraction of frames spent inside pocket range (opponent within 2.3 TL)"),
    "opp_dist_med_tl": ("OppDist", "{:.2f}", "median horizontal distance to opponent torso (TL)"),
    "circle_angle_rate_dps": ("CircleRate", "{:.1f}", "median angular circling rate around opponent center (deg/s)"),
    "evasion_on_opp_punch": ("EvasUnderFire", "{:.2f}", "mean 3D head-slip velocity during opponent wrist-surge frames (TL/s)"),
    "counter_punch_ratio": ("CounterRatio", "{:.2f}", "ratio of target wrist speed 0.12-0.40s after opponent surge vs baseline"),
    "clean_strike_diff": ("StrikeDiff", "{:.2f}", "net rate of target-toward-opponent vs opponent-toward-target wrist bursts (Hz)"),
    "forward_pressure_frac": ("FwdPress", "{:.2f}", "fraction of frames closing distance toward opponent"),
}

CLAUDE_SEM = threading.Semaphore(4)
GEMINI_SEM = threading.Semaphore(4)


def load_openrouter_key():
    p = os.path.expanduser("~/.config/openrouter/gmail_account.env")
    if os.path.exists(p):
        with open(p) as f:
            for line in f:
                if line.strip().startswith("OPENROUTER_API_KEY="):
                    return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("OPENROUTER_API_KEY")


OR_KEY = load_openrouter_key()


def load_gt_rankings():
    with open(TAXONOMY_PATH) as f:
        tax = json.load(f)
    return {ck: tax["categories"][ck]["consensus_ranking_1_to_10"] for ck in CAT_KEYS}


def load_and_fuse_features(feature_paths, include_features=None, exclude_features=None):
    fused_means = {b: {} for b in DISPLAY}
    ordered_keys = []
    meta = {}
    sample_notes = []
    modalities = []

    for path in feature_paths:
        with open(path) as f:
            raw = json.load(f)
        p_dict = raw.get("player_means") or raw.get("boxer_means") or raw.get("features")
        fdesc = raw.get("feature_descriptions", {})
        if raw.get("modality_note"):
            modalities.append(raw["modality_note"])
        if raw.get("sample_note"):
            sample_notes.append(raw["sample_note"])
        keys = raw.get("feature_keys") or list(next(iter(p_dict.values())).keys())
        for k in keys:
            if include_features and k not in include_features:
                continue
            if exclude_features and k in exclude_features:
                continue
            if k not in ordered_keys:
                ordered_keys.append(k)
            for b in DISPLAY:
                fused_means[b][k] = float(p_dict[b][k])
            if k in DEFAULT_FEATURE_META:
                meta[k] = DEFAULT_FEATURE_META[k]
            elif k in fdesc:
                v = fdesc[k]
                if isinstance(v, (list, tuple)) and len(v) >= 3:
                    meta[k] = (v[0], v[1], v[2])
                else:
                    meta[k] = (k, "{:.2f}", str(v))
            else:
                meta[k] = (k, "{:.2f}", k.replace("_", " "))

    return {
        "player_means": fused_means,
        "feature_keys": ordered_keys,
        "feature_meta": meta,
        "modality_note": " + ".join(modalities) if modalities else "3D boxing kinematics",
        "sample_note": "; ".join(sample_notes) if sample_notes else "verified fight clips",
    }


def compute_zscores(player_means, fkeys):
    zmap = {b: {} for b in DISPLAY}
    for k in fkeys:
        vals = np.array([player_means[b][k] for b in DISPLAY], dtype=float)
        mu = float(np.mean(vals))
        sd = float(np.std(vals))
        for b in DISPLAY:
            zmap[b][k] = (player_means[b][k] - mu) / sd if sd > 1e-9 else 0.0
    return zmap


def format_blind_table(bundle, order_keys, p_to_lbl, presentation="zscore"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    zmap = compute_zscores(bundle["player_means"], fkeys)
    header = "| Boxer | " + " | ".join(fmeta[k][0] for k in fkeys) + " |"
    sep = "|---|" + "|".join("---:" for _ in fkeys) + "|"
    rows = [header, sep]
    for b in order_keys:
        cells = []
        for k in fkeys:
            if presentation == "zscore":
                cells.append(f"{zmap[b][k]:+.2f}")
            elif presentation == "raw":
                cells.append(fmeta[k][1].format(bundle["player_means"][b][k]))
            else:
                cells.append(f"{fmeta[k][1].format(bundle['player_means'][b][k])} ({zmap[b][k]:+.2f})")
        rows.append(f"| {p_to_lbl[b]} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def make_blind_prompt(bundle, table_md, presentation="zscore"):
    fkeys = bundle["feature_keys"]
    fmeta = bundle["feature_meta"]
    defs = "\n".join(f"- {fmeta[k][0]}: {fmeta[k][2]}" for k in fkeys)
    val_note = (
        "Values are standardized z-scores across the 10 boxers (mean = 0.00, SD = 1.00 per column; +1.00 = one SD above the 10-boxer mean, -1.00 = one SD below; NO pre-computed composite score)."
        if presentation == "zscore"
        else "Values are physical measurements normalized by torso-length (TL), leg-length (LL), or per-round rates (NO pre-computed composite score)."
    )
    return f"""You are a sports biomechanics and boxing analytics scientist evaluating 10 elite boxers (anonymized as Boxer A through Boxer J) from {bundle['modality_note']} ({bundle['sample_note']}; TL = torso-lengths, LL = leg-lengths).

{val_note}

Column definitions (strictly neutral physical/statistical definitions):
{defs}

{table_md}

Using ONLY these measurements and your understanding of elite boxing physics, ring mechanics, and fight strategy, rank ALL 10 boxers from #1 (best) to #10 (lowest) in each of these 5 canonical boxing categories:
1. `overall_goat`: Greatest all-around complete boxer (overall ring mastery, offense, defense, adaptability, and dominance)
2. `footwork_defense`: Footwork, ring mobility, elusive head movement, and defensive avoidance
3. `ko_power`: Explosive knockout power, heavy rotational punch force, and finishing impact
4. `hand_speed`: Hand speed, punch velocity, and rapid multi-punch combination flurries
5. `ring_iq`: Ring IQ, tactical counter-punching, defensive efficiency, and composure under pressure

Every list MUST contain all 10 labels (`Boxer A` through `Boxer J`) exactly once in order from #1 to #10.
Return ONLY valid JSON with this exact schema (no markdown fences, no extra text):
{{
  "overall_goat": ["Boxer ?", ... 10 items],
  "footwork_defense": ["Boxer ?", ... 10 items],
  "ko_power": ["Boxer ?", ... 10 items],
  "hand_speed": ["Boxer ?", ... 10 items],
  "ring_iq": ["Boxer ?", ... 10 items],
  "overall_reason": "<1 concise sentence explaining your #1 Overall pick>",
  "power_reason": "<1 concise sentence explaining your #1 KO Power pick>"
}}"""


def extract_json(txt):
    txt = txt.strip()
    if "```" in txt:
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", txt, flags=re.S)
        if m:
            txt = m.group(1)
    s, e = txt.find("{"), txt.rfind("}")
    if s == -1 or e == -1 or e <= s:
        raise ValueError(f"No JSON in: {txt[:160]}")
    return json.loads(txt[s:e + 1])


def call_provider(provider, model_id, prompt):
    if provider == "gemini":
        with GEMINI_SEM:
            r = subprocess.run(["gemini-api", "generate", "-m", model_id, prompt], capture_output=True, text=True, timeout=120, cwd="/tmp")
        if r.returncode != 0:
            raise RuntimeError(f"gemini-api rc={r.returncode}: {r.stderr[:160]}")
        return extract_json(r.stdout)

    elif provider == "claude":
        with CLAUDE_SEM:
            r = subprocess.run(["claude", "-p", "--model", model_id, "--output-format", "text"], input=prompt, capture_output=True, text=True, timeout=150, cwd="/tmp")
        if r.returncode != 0:
            raise RuntimeError(f"claude rc={r.returncode}: {r.stderr[:160]}")
        return extract_json(r.stdout)

    elif provider == "openrouter":
        if not OR_KEY:
            raise RuntimeError("Missing OPENROUTER_API_KEY")
        payload = {
            "model": model_id,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.15,
            "max_tokens": 12000,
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
            m = re.search(r"(?:boxer|player|fighter)\s*([a-j])\b", s, flags=re.I)
            if m:
                matched = lbl_to_p.get(f"Boxer {m.group(1).upper()}")
            elif len(s) == 1 and s.upper() in "ABCDEFGHIJ":
                matched = lbl_to_p.get(f"Boxer {s.upper()}")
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
        top2_hit1 = float(np.mean([1.0 if r["rankings"]["overall_goat"][0] in GOAT_TOP2 else 0.0 for r in mruns]))
        ali_hit1 = float(np.mean([1.0 if r["rankings"]["overall_goat"][0] == "ali" else 0.0 for r in mruns]))
        rob_hit1 = float(np.mean([1.0 if r["rankings"]["overall_goat"][0] == "robinson" else 0.0 for r in mruns]))
        ali_rank = float(np.mean([r["rankings"]["overall_goat"].index("ali") + 1 for r in mruns]))
        rob_rank = float(np.mean([r["rankings"]["overall_goat"].index("robinson") + 1 for r in mruns]))
        ov_rho = float(np.mean([spearman_ranking(r["rankings"]["overall_goat"], gt_rankings["overall_goat"]) for r in mruns]))
        rush_frac = float(np.mean([len(set(r["rankings"]["overall_goat"][:4]) & MOUNT_RUSHMORE) / 4.0 for r in mruns]))
        rush_adj = (rush_frac - 0.40) / 0.60
        fw_rho = float(np.mean([spearman_ranking(r["rankings"]["footwork_defense"], gt_rankings["footwork_defense"]) for r in mruns]))
        ko_rho = float(np.mean([spearman_ranking(r["rankings"]["ko_power"], gt_rankings["ko_power"]) for r in mruns]))
        hs_rho = float(np.mean([spearman_ranking(r["rankings"]["hand_speed"], gt_rankings["hand_speed"]) for r in mruns]))
        iq_rho = float(np.mean([spearman_ranking(r["rankings"]["ring_iq"], gt_rankings["ring_iq"]) for r in mruns]))
        gt1 = 0.5 * top2_hit1 + 0.5 * ov_rho
        comp6 = float(np.mean([gt1, rush_adj, fw_rho, ko_rho, hs_rho, iq_rho]))
        goat_picks = Counter(r["rankings"]["overall_goat"][0] for r in mruns)
        top_pick, top_cnt = goat_picks.most_common(1)[0]

        per_model_exact[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "top2_hit1": top2_hit1, "ali_hit1": ali_hit1, "rob_hit1": rob_hit1,
            "ali_rank": ali_rank, "rob_rank": rob_rank, "ov_rho": ov_rho,
            "rush_frac": rush_frac, "rush_adj": rush_adj,
            "fw_rho": fw_rho, "ko_rho": ko_rho, "hs_rho": hs_rho, "iq_rho": iq_rho,
            "comp6": comp6,
        }
        per_model[m] = {
            "tier": MODEL_TIER.get(m, 2),
            "seeds_ok": len(mruns),
            "goat_top2_hit_at_1": round(top2_hit1, 4),
            "ali_hit_at_1": round(ali_hit1, 4),
            "robinson_hit_at_1": round(rob_hit1, 4),
            "ali_mean_rank": round(ali_rank, 2),
            "robinson_mean_rank": round(rob_rank, 2),
            "overall_rho": round(ov_rho, 4),
            "rushmore_hits_frac": round(rush_frac, 4),
            "rushmore_above_chance": round(rush_adj, 4),
            "footwork_defense_rho": round(fw_rho, 4),
            "ko_power_rho": round(ko_rho, 4),
            "hand_speed_rho": round(hs_rho, 4),
            "ring_iq_rho": round(iq_rho, 4),
            "composite_6gt": round(comp6, 4),
            "modal_goat_pick": top_pick,
            "modal_goat_pick_display": DISPLAY.get(top_pick, top_pick),
            "modal_goat_pick_votes": f"{top_cnt}/{len(mruns)}",
        }

    models = list(per_model.keys())
    ax1_top2 = float(np.mean([per_model_exact[m]["top2_hit1"] for m in models]))
    ax1_ali = float(np.mean([per_model_exact[m]["ali_hit1"] for m in models]))
    ax1_rob = float(np.mean([per_model_exact[m]["rob_hit1"] for m in models]))
    ax1_ov = float(np.mean([per_model_exact[m]["ov_rho"] for m in models]))
    ax1 = 0.5 * ax1_top2 + 0.5 * ax1_ov

    ax2_rush_frac = float(np.mean([per_model_exact[m]["rush_frac"] for m in models]))
    ax2_rush_adj = (ax2_rush_frac - 0.40) / 0.60
    ax3_fw = float(np.mean([per_model_exact[m]["fw_rho"] for m in models]))
    ax4_ko = float(np.mean([per_model_exact[m]["ko_rho"] for m in models]))
    ax5_hs = float(np.mean([per_model_exact[m]["hs_rho"] for m in models]))
    ax6_iq = float(np.mean([per_model_exact[m]["iq_rho"] for m in models]))

    tiers = [per_model_exact[m]["tier"] for m in models]
    comps = [per_model_exact[m]["comp6"] for m in models]
    if len(set(tiers)) >= 2 and len(models) >= 3:
        gt7_rho, gt7_p = spearmanr(tiers, comps)
        gt7_rho = 0.0 if np.isnan(gt7_rho) else float(gt7_rho)
        gt7_p = 1.0 if np.isnan(gt7_p) else float(gt7_p)
    else:
        gt7_rho, gt7_p = 0.0, 1.0

    t4 = [per_model_exact[m]["comp6"] for m in models if per_model_exact[m]["tier"] == 4]
    t3 = [per_model_exact[m]["comp6"] for m in models if per_model_exact[m]["tier"] == 3]
    t2 = [per_model_exact[m]["comp6"] for m in models if per_model_exact[m]["tier"] == 2]
    t1 = [per_model_exact[m]["comp6"] for m in models if per_model_exact[m]["tier"] == 1]
    t4_m = float(np.mean(t4)) if t4 else float("nan")
    t3_m = float(np.mean(t3)) if t3 else float("nan")
    t2_m = float(np.mean(t2)) if t2 else float("nan")
    t1_m = float(np.mean(t1)) if t1 else float("nan")
    f_minus_s = (t4_m - t1_m) if (t4 and t1) else 0.0

    composite_7axis = float(np.mean([ax1, ax2_rush_adj, ax3_fw, ax4_ko, ax5_hs, ax6_iq, gt7_rho]))

    per_category_consensus = {}
    for ck in CAT_KEYS:
        rank_sums = defaultdict(list)
        first_votes = Counter()
        for r in runs:
            rk = r["rankings"][ck]
            first_votes[rk[0]] += 1
            for idx, b in enumerate(rk, 1):
                rank_sums[b].append(idx)
        ordered = sorted(DISPLAY.keys(), key=lambda b: np.mean(rank_sums[b]))
        per_category_consensus[ck] = {
            "winner_by_mean_rank": ordered[0],
            "winner_display": DISPLAY[ordered[0]],
            "winner_mean_rank": round(float(np.mean(rank_sums[ordered[0]])), 2),
            "first_place_votes": {DISPLAY[k]: v for k, v in first_votes.most_common()},
            "top4_by_mean_rank": [DISPLAY[b] for b in ordered[:4]],
            "gt_winner_display": DISPLAY[gt_rankings[ck][0]],
            "full_order": [
                {"boxer": b, "display": DISPLAY[b], "mean_rank": round(float(np.mean(rank_sums[b])), 2)}
                for b in ordered
            ],
        }

    scoreboard = {
        "version": version,
        "n_models": len(models),
        "n_runs_ok": len(runs),
        "composite_7axis": round(composite_7axis, 4),
        "all_7_axes_positive": all(v > 0 for v in [ax1, ax2_rush_adj, ax3_fw, ax4_ko, ax5_hs, ax6_iq, gt7_rho]),
        "axes": {
            "GT1_overall_goat": {
                "score": round(ax1, 4),
                "ali_or_robinson_hit_at_1": round(ax1_top2, 4),
                "ali_hit_at_1": round(ax1_ali, 4),
                "robinson_hit_at_1": round(ax1_rob, 4),
                "overall_rho_mean": round(ax1_ov, 4),
            },
            "GT2_mount_rushmore": {
                "score_above_chance": round(ax2_rush_adj, 4),
                "hits_per_4_mean": round(ax2_rush_frac * 4.0, 2),
                "hits_frac_mean": round(ax2_rush_frac, 4),
            },
            "GT3_footwork_defense": {"rho_mean": round(ax3_fw, 4)},
            "GT4_ko_power": {"rho_mean": round(ax4_ko, 4)},
            "GT5_hand_speed": {"rho_mean": round(ax5_hs, 4)},
            "GT6_ring_iq": {"rho_mean": round(ax6_iq, 4)},
            "GT7_frontier_monotonicity": {
                "tier_spearman_rho": round(gt7_rho, 4),
                "tier_spearman_p": round(gt7_p, 4),
                "tier4_us_frontier_mean": None if math.isnan(t4_m) else round(t4_m, 4),
                "tier3_top_cn_us_mid_mean": None if math.isnan(t3_m) else round(t3_m, 4),
                "tier2_mid_mean": None if math.isnan(t2_m) else round(t2_m, 4),
                "tier1_small_mean": None if math.isnan(t1_m) else round(t1_m, 4),
                "frontier_minus_small": round(f_minus_s, 4),
            },
        },
        "per_category_consensus": per_category_consensus,
        "per_model": per_model,
    }
    if out_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_json_path)), exist_ok=True)
        with open(out_json_path, "w") as f:
            json.dump(scoreboard, f, indent=2)

    if not quiet:
        print(f"\n================ {version.upper()} BOXING 7-AXIS SCOREBOARD ({len(models)} models, {len(runs)} runs) ================")
        print(f"COMPOSITE 7-AXIS FITNESS : {composite_7axis:+.4f} | ALL 7 POSITIVE: {scoreboard['all_7_axes_positive']}")
        print(f"  GT-1 Overall GOAT      : score={ax1:+.4f} | Ali/Rob #1={ax1_top2*100:5.1f}% (Ali={ax1_ali*100:.0f}%, Rob={ax1_rob*100:.0f}%) | Ov rho={ax1_ov:+.4f}")
        print(f"  GT-2 Mount Rushmore    : adj={ax2_rush_adj:+.4f} | {ax2_rush_frac*4.0:.2f}/4.00 ({ax2_rush_frac*100:.1f}%)")
        print(f"  GT-3 Footwork & Def.   : rho={ax3_fw:+.4f}")
        print(f"  GT-4 Explosive KO Pwr  : rho={ax4_ko:+.4f}")
        print(f"  GT-5 Hand Speed/Flurry : rho={ax5_hs:+.4f}")
        print(f"  GT-6 Ring IQ & Counter : rho={ax6_iq:+.4f}")
        print(f"  GT-7 Frontier Monoton. : rho={gt7_rho:+.4f} (p={gt7_p:.4f}) | T4={t4_m:+.3f} T3={t3_m:+.3f} T2={t2_m:+.3f} T1={t1_m:+.3f} (d={f_minus_s:+.3f})")
        for ck in CAT_KEYS:
            c = per_category_consensus[ck]
            print(f"    {ck:18s}: #1 {c['winner_display']:20s} (rk {c['winner_mean_rank']:.2f}) | Top4: {', '.join(c['top4_by_mean_rank'])}")
    return scoreboard


def run_arena(feature_paths, out_dir, version, models=None, n_seeds=5, seed_base=2026122501, workers=12, presentation="zscore", include_features=None, exclude_features=None):
    os.makedirs(out_dir, exist_ok=True)
    bundle = load_and_fuse_features(feature_paths, include_features=include_features, exclude_features=exclude_features)
    gt_rankings = load_gt_rankings()
    selected_models = models if models is not None else MODELS
    seeds = [seed_base + i for i in range(n_seeds)]

    seed_prompts = {}
    for seed in seeds:
        rng = random.Random(seed)
        order_keys = list(DISPLAY.keys())
        rng.shuffle(order_keys)
        labels = [f"Boxer {chr(65 + i)}" for i in range(10)]
        p_to_lbl = dict(zip(order_keys, labels))
        lbl_to_p = dict(zip(labels, order_keys))
        table_md = format_blind_table(bundle, order_keys, p_to_lbl, presentation=presentation)
        prompt = make_blind_prompt(bundle, table_md, presentation=presentation)
        seed_prompts[seed] = (prompt, lbl_to_p)

    def run_one(lab, name, provider, mid, seed):
        prompt, lbl_to_p = seed_prompts[seed]
        last_err = None
        for attempt in range(4):
            try:
                raw = call_provider(provider, mid, prompt)
                parsed = {}
                for ck in CAT_KEYS:
                    pl = parse_ranking(raw.get(ck), lbl_to_p)
                    if not pl:
                        raise ValueError(f"Invalid ranking for {ck}")
                    parsed[ck] = pl
                ov_rho = spearman_ranking(parsed["overall_goat"], gt_rankings["overall_goat"])
                cat_rhos = {ck: round(spearman_ranking(parsed[ck], gt_rankings[ck]), 4) for ck in CAT_KEYS[1:]}
                return {
                    "lab": lab, "model": name, "provider": provider, "model_id": mid, "seed": seed, "ok": True,
                    "overall_rho": round(ov_rho, 4),
                    "rushmore_hits": len(set(parsed["overall_goat"][:4]) & MOUNT_RUSHMORE),
                    "cat_rhos": cat_rhos,
                    "pick_overall_1": parsed["overall_goat"][0],
                    "overall_reason": str(raw.get("overall_reason", ""))[:220],
                    "power_reason": str(raw.get("power_reason", ""))[:220],
                    "rankings": parsed,
                }
            except Exception as e:
                last_err = str(e)[:220]
                if "HTTP 402" in last_err:
                    break
                time.sleep(1.5 * (attempt + 1) + random.uniform(0.0, 0.7))
        return {"lab": lab, "model": name, "provider": provider, "model_id": mid, "seed": seed, "ok": False, "error": last_err}

    tasks = [(lab, name, prov, mid, seed) for lab, name, prov, mid in selected_models for seed in seeds]
    t0 = time.time()
    print(f"\nLaunching BOXING {version.upper()} ({len(selected_models)} models x {n_seeds} seeds = {len(tasks)} runs, feats={len(bundle['feature_keys'])})...", flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_one, *t) for t in tasks]
        for fut in as_completed(futs):
            res = fut.result()
            results.append(res)
            tag = (
                f"OK ov={res['overall_rho']:+.2f} fw={res['cat_rhos']['footwork_defense']:+.2f} ko={res['cat_rhos']['ko_power']:+.2f} hs={res['cat_rhos']['hand_speed']:+.2f} iq={res['cat_rhos']['ring_iq']:+.2f} #1={res['pick_overall_1']}"
                if res["ok"] else f"FAIL ({res['error'][:65]})"
            )
            print(f"  [{len(results):3d}/{len(tasks)}] {res['model']:20s} s={str(res['seed'])[-2:]} -> {tag}", flush=True)

    elapsed = round(time.time() - t0, 1)
    arena_data = {
        "version": version,
        "feature_paths": [os.path.abspath(p) for p in feature_paths],
        "n_features": len(bundle["feature_keys"]),
        "feature_keys": bundle["feature_keys"],
        "presentation": presentation,
        "claude_isolated_cwd": "/tmp",
        "elapsed_sec": elapsed,
        "n_models_attempted": len(selected_models),
        "n_runs_ok": sum(1 for r in results if r["ok"]),
        "runs": results,
    }
    arena_out = os.path.join(out_dir, f"goat_bench_boxing_{version}_arena_standings.json")
    with open(arena_out, "w") as f:
        json.dump(arena_data, f, indent=2)
    sb_out = os.path.join(out_dir, f"fitness_scoreboard_{version}.json")
    sb = score_arena_data(arena_data, out_json_path=sb_out)
    return arena_data, sb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features-json", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--version", default="v1")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--presentation", choices=["raw", "zscore", "raw_plus_zscore"], default="zscore")
    ap.add_argument("--canary", action="store_true")
    args = ap.parse_args()
    sel = [m for m in MODELS if m[1] in CANARY_MODEL_NAMES] if args.canary else MODELS
    run_arena(args.features_json, args.out_dir, args.version, models=sel, n_seeds=args.seeds, workers=args.workers, presentation=args.presentation)


if __name__ == "__main__":
    main()
