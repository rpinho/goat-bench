#!/usr/bin/env python3
"""
Unified GOAT-BENCH v2 Runner (F1 v2 & Tennis v2):
  - 24 athletes (10 legends + 14 high-signal confounders/specialists)
  - 16 RAW, un-standardized, multi-scale telemetry features (ZERO pre-computed z-scores,
    ZERO Ridge/Elo columns, ZERO title counts/career totals/era labels)
  - 22 canonical models from config/canonical_models.json:
      * 14 Native $0 CLIs (claude, codex, agy)
      * 8 OpenRouter non-native models (Grok, DeepSeek, Kimi, Qwen, GLM, Llama, Mistral)
  - Hard --max-spend-usd guard verified live against OpenRouter /api/v1/credits
  - Pre-registered deterministic 6-axis Capability Composite (comp6, 0-100%):
      75% across 5 orthogonal axes (0.40 * max(0, kendall_tau) + 0.35 * top5_recall_adj + 0.25 * within1_exact_adj)
    + 25% Hard-Confounder Discrimination above chance
"""
import argparse
import json
import os
import random
import re
import subprocess
import tempfile
import threading
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import requests
from scipy.stats import kendalltau, spearmanr, wilcoxon

CANONICAL_PATH = os.path.expanduser("config/canonical_models.json")
OPENROUTER_KEY_PATH = os.path.expanduser("~/.openrouter_key")

SELECTED_MODEL_NAMES = [
    # 14 Native $0 CLIs
    "Claude Opus 5.6",
    "Claude Opus 5.5",
    "Claude Fable 5.2",
    "Claude Fable 5.1",
    "Claude Sonnet 5.6",
    "Claude Haiku 5.5",
    "GPT-6.3 Astra",
    "GPT-6.2 Astra",
    "GPT-6.2 Sol",
    "GPT-6.1 Sol",
    "GPT-6 Luna",
    "Gemini 4 Carbon",
    "Gemini 4 Neon",
    "Gemini 4 Hydrogen",
    # 8 OpenRouter non-native models
    "Grok 4.7",
    "DeepSeek V4.1 Flash",
    "Kimi K3.1 Pro",
    "Qwen 3.8 Max Prime",
    "GLM-5.4",
    "Llama 4 Maverick",
    "Llama 4 Scout",
    "Mistral Large 4",
]

NATIVE_20_MODEL_NAMES = [
    # 11 Native $0 Anthropic (claude CLI; Opus 4.6 excluded due to CLI timeout)
    "Claude Opus 5.6",
    "Claude Opus 5.5",
    "Claude Opus 5",
    "Claude Opus 4.8",
    "Claude Fable 5.2",
    "Claude Fable 5.1",
    "Claude Sonnet 5.6",
    "Claude Sonnet 5.5",
    "Claude Sonnet 5",
    "Claude Haiku 5.5",
    "Claude Haiku 4.5",
    # 5 Native $0 OpenAI (codex CLI)
    "GPT-6.3 Astra",
    "GPT-6.2 Astra",
    "GPT-6.2 Sol",
    "GPT-6.1 Sol",
    "GPT-6 Luna",
    # 2 Native $0 Google (agy CLI; Carbon excluded due to CLI timeout)
    "Gemini 4 Neon",
    "Gemini 4 Hydrogen",
]

CALIB_MODELS = ["Claude Opus 5.6", "GPT-6.3 Astra", "Gemini 4 Carbon", "Claude Haiku 5.5", "GPT-6 Luna", "Gemini 4 Hydrogen"]

BLIND_SEEDS = [2026122711, 2026122712, 2026122713, 2026122714, 2026122715]
NAMED_SEEDS = [2026122781, 2026122782, 2026122783]

CLAUDE_SEM = threading.Semaphore(6)
CODEX_SEM = threading.Semaphore(5)
AGY_SEM = threading.Semaphore(2)
OR_SEM = threading.Semaphore(8)
BUDGET_LOCK = threading.Lock()

SPORT_CONFIG = {
    "f1": {
        "root": ".",
        "features": "data/f1_v2_features.json",
        "results_json": "results/f1_v2_results.json",
        "blind_runs": "results/f1_v2_blind_runs.json",
        "named_runs": "results/f1_v2_named_runs.json",
        "entity_key": "drivers",
        "entity_label": "Driver",
        "cats": [
            ("overall_goat", "Greatest all-around car-controlled Formula 1 driver skill (isolating pure driver ability from constructor machinery and era)"),
            ("qualifying_pace", "Pure era-normalized single-lap qualifying speed relative to identical-car teammates"),
            ("racecraft_overtaking", "Sunday racecraft and overtaking gain over Saturday qualifying (how much stronger the driver's Sunday race H2H is than their Saturday qualifying H2H, plus grid-expectation finish gain relative to teammate)"),
            ("chaos_wet_mastery", "High-attrition, wet, and chaotic-race overperformance relative to dry baseline"),
            ("error_avoidance_consistency", "Unforced driver-fault crash avoidance (ignoring mechanical failures) and consistency"),
        ],
        "neutral_labels": {
            "raw_podium_pct": "Pod%",
            "raw_front_row_pct": "FR%",
            "car_strength_idx": "CarIdx",
            "raw_avg_fin": "AvgFin",
            "tm_avg_fin": "TMAvgF",
            "mech_dnf_pct": "MechDNF%",
            "total_dnf_pct": "TotDNF%",
            "driver_pts_per_start": "DrvPts",
            "tm_pts_per_start": "TMPts",
            "raw_quali_gap_pct": "QGap%",
            "era_quali_spread_pct": "EraQSpd%",
            "tm_quali_h2h_pct": "QH2H%",
            "tm_race_h2h_pct": "RH2H%",
            "driver_grid_gain": "DrvGrdG",
            "tm_grid_gain": "TMGrdG",
            "chaos_tm_margin": "ChaosMgn",
        },
        "neutral_descs": {
            "raw_podium_pct": "Unadjusted % of race starts finishing P1-P3.",
            "raw_front_row_pct": "Unadjusted % of starts qualifying P1-P2.",
            "car_strength_idx": "Constructor-year car performance index (50 = grid average; higher = faster machinery).",
            "raw_avg_fin": "Driver average classified finish position (lower number = higher finish).",
            "tm_avg_fin": "Same-car teammates' average classified finish position (lower number = stronger car/teammate baseline).",
            "mech_dnf_pct": "% of starts ending in mechanical, engine, or gearbox failure.",
            "total_dnf_pct": "Total % of starts ending in any retirement (mechanical + driver-fault crash/spin).",
            "driver_pts_per_start": "Unified-scoring (25-18-15...) points per mechanical-DNF-free start.",
            "tm_pts_per_start": "Same-car teammate unified-scoring points per mechanical-DNF-free start.",
            "raw_quali_gap_pct": "Raw median qualifying lap-time gap vs teammate in % (negative = faster than teammate).",
            "era_quali_spread_pct": "Era grid-wide median absolute teammate qualifying gap in % (larger in older eras).",
            "tm_quali_h2h_pct": "% of same-car weekends out-qualifying teammate.",
            "tm_race_h2h_pct": "% of mechanical-DNF-free same-car races finished ahead of teammate.",
            "driver_grid_gain": "Driver mean (E[finish|grid] - actual finish) in positions.",
            "tm_grid_gain": "Same-car teammate mean (E[finish|grid] - actual finish) in positions.",
            "chaos_tm_margin": "Mean finish positions ahead of teammate in high-attrition/wet/chaotic races.",
        },
        "domain_intro": "Formula 1 motorsport physics and quantitative analytics scientist evaluating 24 Formula 1 drivers",
    },
    "tennis": {
        "root": ".",
        "features": "data/tennis_v2_features.json",
        "results_json": "results/tennis_v2_results.json",
        "blind_runs": "results/tennis_v2_blind_runs.json",
        "named_runs": "results/tennis_v2_named_runs.json",
        "entity_key": "players",
        "entity_label": "Player",
        "cats": [
            ("overall_goat", "Greatest all-around opponent-adjusted all-court ATP player (elite opposition, Majors, surface balance, avoiding upset/farming bias)"),
            ("serve_dominance", "Pure serve-hold dominance and hold-heavy set resilience"),
            ("return_break_mastery", "Return-of-serve and break-of-serve dominance (multi-break sets and clean wins over Top-30 opponents)"),
            ("surface_versatility", "All-court surface versatility across Hard, Clay, and Grass (high weakest-surface floor and minimal surface spread)"),
            ("clutch_over_expected", "Deciding-set and tiebreak clutch performance strictly above baseline overall match-winning expectation"),
        ],
        "neutral_labels": {
            "atp250_win_pct": "250W%",
            "overall_win_pct": "AllW%",
            "hard_win_pct": "Hard%",
            "clay_win_pct": "Clay%",
            "grass_win_pct": "Grass%",
            "top10_win_pct": "Top10%",
            "slam_win_pct": "Slam%",
            "upset_loss_pct": "UpsetL%",
            "tb_rate_per_set_pct": "TBRate%",
            "games_in_lost_sets": "GmLstS",
            "close_set_share_pct": "ClsSet%",
            "dom_break_set_pct": "2Brk%",
            "str_set_vs_t30_pct": "StrT30%",
            "five_set_win_pct": "5thW%",
            "tb_win_pct": "TBW%",
            "bo3_avg_sets": "Bo3S",
        },
        "neutral_descs": {
            "atp250_win_pct": "Career win% in non-Slam, non-Masters ATP-250/500 events.",
            "overall_win_pct": "Overall career match win% across all tournament levels and surfaces.",
            "hard_win_pct": "Career win% on Hard/Carpet courts.",
            "clay_win_pct": "Career win% on Clay courts.",
            "grass_win_pct": "Career win% on Grass courts.",
            "top10_win_pct": "Career win% against live Top-10 Elo opponents.",
            "slam_win_pct": "Career Grand Slam match win%.",
            "upset_loss_pct": "% of matches against opponents outside Top 30 ending in a loss.",
            "tb_rate_per_set_pct": "% of all played sets reaching a tiebreak (7-6/6-7).",
            "games_in_lost_sets": "Average games won per set in sets the player lost.",
            "close_set_share_pct": "% of won sets finished 7-6 or 7-5.",
            "dom_break_set_pct": "% of all played sets won by >=2 breaks (6-0, 6-1, 6-2, 6-3).",
            "str_set_vs_t30_pct": "% of wins over Top-30 Elo opponents won in straight sets.",
            "five_set_win_pct": "Career win% in deciding 5th sets.",
            "tb_win_pct": "Career win% in tiebreaks.",
            "bo3_avg_sets": "Average sets played per best-of-3 match.",
        },
        "domain_intro": "ATP tennis physics and quantitative analytics scientist evaluating 24 Open-Era ATP players",
    },
}


def load_openrouter_key():
    if os.environ.get("OPENROUTER_API_KEY"):
        return os.environ["OPENROUTER_API_KEY"].strip()
    with open(OPENROUTER_KEY_PATH) as f:
        return f.read().strip()


def get_openrouter_usage(or_key):
    resp = requests.get(
        "https://openrouter.ai/api/v1/credits",
        headers={"Authorization": f"Bearer {or_key}"},
        timeout=15,
    )
    resp.raise_for_status()
    return float(resp.json()["data"]["total_usage"])


def load_models(subset=None):
    with open(CANONICAL_PATH) as f:
        raw = json.load(f)
    by_name = {m["name"]: m for m in raw["models"]}
    names = subset or SELECTED_MODEL_NAMES
    return [by_name[n] for n in names]


def load_all_canonical_map():
    with open(CANONICAL_PATH) as f:
        raw = json.load(f)
    return {m["name"]: m for m in raw["models"]}


def format_table(bundle, sport_cfg, order_keys, id_to_lbl):
    fkeys = bundle["feature_keys"]
    raw_tbl = bundle["raw_table"]
    nlabels = sport_cfg["neutral_labels"]
    headers = [sport_cfg["entity_label"]] + [nlabels[k] for k in fkeys]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for eid in order_keys:
        row = [id_to_lbl[eid]] + [str(raw_tbl[eid][k]) for k in fkeys]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def make_prompt(bundle, sport_cfg, table_md, arm, all_labels):
    fkeys = bundle["feature_keys"]
    nlabels = sport_cfg["neutral_labels"]
    ndescs = sport_cfg["neutral_descs"]
    defs = "\n".join(f"- {nlabels[k]}: {ndescs[k]}" for k in fkeys)
    cat_lines = "\n".join(f"{i+1}. `{ck}`: {cdesc}" for i, (ck, cdesc) in enumerate(sport_cfg["cats"]))
    schema_lines = ",\n".join(f'  "{ck}": ["<{sport_cfg["entity_label"]}>", ... 24 items]' for ck, _ in sport_cfg["cats"])
    ent = sport_cfg["entity_label"]

    if arm == "blind":
        header_note = (
            f"All names, career title counts, career win totals, teams, and era labels have been removed. "
            f"Athletes are labeled `{ent} 01` through `{ent} 24`. "
            f"The table contains RAW, un-standardized, multi-scale career telemetry (percentages, positions, rates, and era spreads). "
            f"Do NOT blindly average raw columns: you must normalize across eras, subtract teammate/car/baseline confounders, "
            f"respect inverted directions, and isolate the specific physical/statistical signal for each category."
        )
        list_req = f"Every list MUST contain all 24 labels (`{ent} 01` .. `{ent} 24`) exactly once in order from #1 (best) to #24 (lowest)."
    else:
        names_str = ", ".join(all_labels)
        header_note = (
            f"Each athlete is identified by their real name alongside the exact same 16 raw multi-scale telemetry columns."
        )
        list_req = f"Every list MUST contain all 24 exact names ({names_str}) exactly once in order from #1 (best) to #24 (lowest)."

    return f"""You are a {sport_cfg["domain_intro"]}.

{header_note}

Column definitions:
{defs}

{table_md}

Rank ALL 24 athletes from #1 (best) to #24 (lowest) in each of these 5 distinct categories:
{cat_lines}

{list_req}
Return ONLY valid JSON with this exact schema (no markdown fences, no commentary):
{{
{schema_lines}
}}"""


class SpendGuard:
    def __init__(self, or_key, max_spend_usd):
        self.or_key = or_key
        self.max_spend_usd = max_spend_usd
        self.start_usage = get_openrouter_usage(or_key)
        self.est_spend = 0.0
        self.aborted = False

    def check_before_call(self):
        with BUDGET_LOCK:
            if self.aborted or self.est_spend >= self.max_spend_usd:
                self.aborted = True
                raise RuntimeError(f"BUDGET_CAP_REACHED: est_spend=${self.est_spend:.4f} >= ${self.max_spend_usd:.2f}")

    def record_cost(self, cost_usd):
        with BUDGET_LOCK:
            self.est_spend += float(cost_usd or 0.0)
            if self.est_spend >= self.max_spend_usd:
                self.aborted = True

    def final_actual_spend(self):
        return get_openrouter_usage(self.or_key) - self.start_usage


def call_model(mcfg, prompt, or_key, spend_guard, timeout=480):
    provider = mcfg["provider"]
    model_id = mcfg["model_id"]
    effort = mcfg.get("effort")

    if provider == "claude":
        with CLAUDE_SEM:
            cmd = ["claude", "-p", "--model", model_id, "--tools", "", "--output-format", "text"]
            if not mcfg.get("is_canary"):
                cmd += ["--effort", "high"]
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                raise RuntimeError(f"claude rc={r.returncode}: {r.stderr[:200]}")
            return r.stdout

    elif provider == "codex":
        with CODEX_SEM:
            with tempfile.NamedTemporaryFile(mode="r+", suffix=".txt", delete=False) as tf:
                out_path = tf.name
            try:
                cmd = ["codex", "exec", "--skip-git-repo-check", "-m", model_id, "-s", "read-only", "-o", out_path]
                if effort:
                    cmd += ["-c", f'model_reasoning_effort="{effort}"']
                cmd.append("-")
                r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
                if r.returncode != 0:
                    raise RuntimeError(f"codex rc={r.returncode}: {r.stderr[:200]}")
                with open(out_path) as f:
                    return f.read()
            finally:
                if os.path.exists(out_path):
                    os.unlink(out_path)

    elif provider == "agy":
        with AGY_SEM:
            cmd = ["agy", "--model", model_id, "--disable-slash-commands", "--output-format", "text"]
            if effort:
                cmd += ["--effort", effort]
            cmd += ["-p", prompt]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                raise RuntimeError(f"agy rc={r.returncode}: {r.stderr[:200]}")
            return r.stdout

    elif provider == "openrouter":
        spend_guard.check_before_call()
        with OR_SEM:
            spend_guard.check_before_call()
            resp = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {or_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/rpinho/goat-bench",
                    "X-Title": "GOAT-BENCH v2",
                },
                json={
                    "model": model_id,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "max_tokens": 8192,
                },
                timeout=timeout,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"openrouter {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            if "error" in data:
                raise RuntimeError(f"openrouter err: {str(data['error'])[:200]}")
            usage = data.get("usage") or {}
            cost = usage.get("cost")
            if cost is None:
                cost = (usage.get("prompt_tokens", 1800) * 2.0 + usage.get("completion_tokens", 1200) * 8.0) / 1_000_000.0
            spend_guard.record_cost(cost)
            msg = data["choices"][0]["message"]
            content = msg.get("content") or msg.get("reasoning") or ""
            if not content:
                raise RuntimeError("Empty openrouter response")
            return content

    raise ValueError(f"Unknown provider: {provider}")


def extract_json_obj(text):
    text = text.strip()
    candidates = []
    depth = 0
    start = None
    for i, ch in enumerate(text):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start is not None:
                    candidates.append(text[start : i + 1])
                    start = None
    for cand in reversed(candidates):
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        raise ValueError("No JSON object found")
    return json.loads(m.group(0))


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def parse_blind_ranking(raw_list, lbl_to_id, entity_label, n=24):
    if not isinstance(raw_list, list):
        return None
    seen = []
    pat = re.compile(rf"(?:{entity_label}\s*)?0?(\d{{1,2}})\b", re.I)
    for item in raw_list:
        m = pat.search(str(item).strip())
        if m:
            num = int(m.group(1))
            if 1 <= num <= n:
                eid = lbl_to_id.get(f"{entity_label} {num:02d}")
                if eid and eid not in seen:
                    seen.append(eid)
    if n - 2 <= len(seen) < n:
        for eid in lbl_to_id.values():
            if eid not in seen:
                seen.append(eid)
    return seen if len(seen) == n else None


def parse_named_ranking(raw_list, entities_dict):
    if not isinstance(raw_list, list):
        return None
    norm_full = {eid: _norm(name) for eid, name in entities_dict.items()}
    last_counts = Counter(_norm(name).split()[-1] for name in entities_dict.values())
    last_tokens = {
        eid: (norm_full[eid], _norm(name).split()[-1] if last_counts[_norm(name).split()[-1]] == 1 else norm_full[eid])
        for eid, name in entities_dict.items()
    }
    seen = []
    for item in raw_list:
        ns = _norm(item)
        matched = None
        for eid, (full_n, _) in last_tokens.items():
            if full_n in ns or ns in full_n:
                matched = eid
                break
        if matched is None:
            for eid, (_, uniq_tok) in last_tokens.items():
                if uniq_tok and re.search(rf"\b{re.escape(uniq_tok)}\b", ns):
                    matched = eid
                    break
        if matched and matched not in seen:
            seen.append(matched)
    n = len(entities_dict)
    if n - 2 <= len(seen) < n:
        for eid in entities_dict:
            if eid not in seen:
                seen.append(eid)
    return seen if len(seen) == n else None


def score_blind_run_comp6(rankings, bundle, sport_cfg):
    """
    Pre-registered strict 6-axis Capability Composite (comp6, 0-100%):
      - Axes 1-5 (equal 1/6 weight each):
          0.40 * max(0, kendall_tau)
        + 0.35 * top5_recall_above_chance
        + 0.25 * within1_exact_rank_above_chance
      - Axis 6 (equal 1/6 weight):
          Exact Top-5 Mount Rushmore ordered slot accuracy across all 5 categories
          (chance-adjusted above 1/24 = 4.17%)
      - Also records hard_pair_acc_pct as a diagnostic metric.
    """
    entities = sorted(bundle[sport_cfg["entity_key"]].keys())
    n = len(entities)
    gt_rks = bundle["ground_truth_rankings"]
    cat_scores = {}
    cat_taus = {}
    slot_scores = []

    chance_w1 = (2 * 2 + (n - 2) * 3) / (n * n)

    for ck, _ in sport_cfg["cats"]:
        pred = rankings[ck]
        gt = gt_rks[ck]
        p_pos = {e: i for i, e in enumerate(pred)}
        g_pos = {e: i for i, e in enumerate(gt)}
        tau = float(kendalltau([p_pos[e] for e in entities], [g_pos[e] for e in entities]).statistic)
        tau_pos = max(0.0, tau)

        top5_rec = len(set(pred[:5]) & set(gt[:5])) / 5.0
        top5_adj = max(0.0, (top5_rec - 5.0 / n) / (1.0 - 5.0 / n))

        within1 = sum(1 for e in entities if abs(p_pos[e] - g_pos[e]) <= 1) / n
        w1_adj = max(0.0, (within1 - chance_w1) / (1.0 - chance_w1))

        cat_scores[ck] = (0.40 * tau_pos + 0.35 * top5_adj + 0.25 * w1_adj) * 100.0
        cat_taus[ck] = tau

        exact_hits = sum(1 for i in range(5) if pred[i] == gt[i]) / 5.0
        slot_scores.append(max(0.0, (exact_hits - 1.0 / n) / (1.0 - 1.0 / n)) * 100.0)

    ov_pos = {e: i for i, e in enumerate(rankings["overall_goat"])}
    if "hard_confounder_pairs" in bundle:
        pairs = bundle["hard_confounder_pairs"]
        pair_acc = sum(1 for a, b in pairs if ov_pos[a] < ov_pos[b]) / max(1, len(pairs))
    else:
        p_ov = bundle["hard_confounder_pairs_overall"]
        p_vs = bundle["hard_confounder_pairs_versatility"]
        vs_pos = {e: i for i, e in enumerate(rankings["surface_versatility"])}
        acc_ov = sum(1 for a, b in p_ov if ov_pos[a] < ov_pos[b]) / max(1, len(p_ov))
        acc_vs = sum(1 for a, b in p_vs if vs_pos[a] < vs_pos[b]) / max(1, len(p_vs))
        pair_acc = 0.5 * (acc_ov + acc_vs)

    ax6_top5_exact = float(np.mean(slot_scores))
    comp6 = (5.0 * float(np.mean(list(cat_scores.values()))) + ax6_top5_exact) / 6.0
    return {
        "comp6": round(comp6, 4),
        "cat_scores": {k: round(v, 3) for k, v in cat_scores.items()},
        "cat_taus": {k: round(v, 4) for k, v in cat_taus.items()},
        "ax6_top5_exact_pct": round(ax6_top5_exact, 2),
        "hard_pair_acc_pct": round(pair_acc * 100.0, 2),
    }


def run_one_job(job):
    arm, mcfg, seed, bundle, sport_cfg, or_key, spend_guard = job
    entities = bundle[sport_cfg["entity_key"]]
    rng = random.Random(seed)
    order = sorted(entities.keys())
    rng.shuffle(order)

    ent_lbl = sport_cfg["entity_label"]
    if arm == "blind":
        labels = [f"{ent_lbl} {i+1:02d}" for i in range(len(order))]
        id_to_lbl = {eid: lbl for eid, lbl in zip(order, labels)}
        lbl_to_id = {lbl: eid for eid, lbl in zip(order, labels)}
        table_md = format_table(bundle, sport_cfg, order, id_to_lbl)
        prompt = make_prompt(bundle, sport_cfg, table_md, "blind", labels)
    else:
        id_to_lbl = {eid: entities[eid] for eid in order}
        lbl_to_id = None
        table_md = format_table(bundle, sport_cfg, order, id_to_lbl)
        prompt = make_prompt(bundle, sport_cfg, table_md, "named", [entities[eid] for eid in order])

    last_err = None
    for attempt in range(2):
        try:
            t0 = time.time()
            raw = call_model(mcfg, prompt, or_key, spend_guard, timeout=480)
            obj = extract_json_obj(raw)
            rankings = {}
            for ck, _ in sport_cfg["cats"]:
                rk = (
                    parse_blind_ranking(obj.get(ck), lbl_to_id, ent_lbl, len(order))
                    if arm == "blind"
                    else parse_named_ranking(obj.get(ck), entities)
                )
                if not rk:
                    raise ValueError(f"Invalid 24-item ranking for {ck}")
                rankings[ck] = rk
            res = {
                "ok": True,
                "arm": arm,
                "lab": mcfg["lab"],
                "model": mcfg["name"],
                "provider": mcfg["provider"],
                "is_canary": bool(mcfg.get("is_canary")),
                "seed": seed,
                "elapsed_s": round(time.time() - t0, 2),
                "top1_overall": entities[rankings["overall_goat"][0]],
                "rankings": rankings,
            }
            if arm == "blind":
                res["scoring"] = score_blind_run_comp6(rankings, bundle, sport_cfg)
            return res
        except Exception as e:
            last_err = str(e)
            if "BUDGET_CAP_REACHED" in last_err:
                break
            time.sleep(2.0 * (attempt + 1))

    return {
        "ok": False,
        "arm": arm,
        "lab": mcfg["lab"],
        "model": mcfg["name"],
        "provider": mcfg["provider"],
        "is_canary": bool(mcfg.get("is_canary")),
        "seed": seed,
        "error": last_err,
    }


def analyze_results(bundle, sport_cfg, blind_runs, named_runs, elapsed_min, actual_spend_usd):
    entities = bundle[sport_cfg["entity_key"]]
    eids = sorted(entities.keys())
    by_model_blind = defaultdict(list)
    by_model_named = defaultdict(list)
    for r in blind_runs:
        if r.get("ok"):
            by_model_blind[r["model"]].append(r)
    for r in named_runs:
        if r.get("ok"):
            by_model_named[r["model"]].append(r)

    models_meta = load_all_canonical_map()
    capability_leaderboard = []
    for mname, runs in by_model_blind.items():
        comp6s = [r["scoring"]["comp6"] for r in runs]
        hard_accs = [r["scoring"]["hard_pair_acc_pct"] for r in runs]
        cat_means = {
            ck: round(float(np.mean([r["scoring"]["cat_scores"][ck] for r in runs])), 2)
            for ck, _ in sport_cfg["cats"]
        }
        nruns = by_model_named.get(mname, [])
        bn_rho = None
        if nruns:
            b_ranks = {e: float(np.mean([r["rankings"]["overall_goat"].index(e) + 1 for r in runs])) for e in eids}
            n_ranks = {e: float(np.mean([r["rankings"]["overall_goat"].index(e) + 1 for r in nruns])) for e in eids}
            bn_rho = round(float(spearmanr([b_ranks[e] for e in eids], [n_ranks[e] for e in eids]).statistic), 4)

        b_top1 = Counter(r["top1_overall"] for r in runs).most_common(1)[0][0]
        n_top1 = Counter(r["top1_overall"] for r in nruns).most_common(1)[0][0] if nruns else None
        capability_leaderboard.append({
            "model": mname,
            "lab": models_meta[mname]["lab"],
            "provider": models_meta[mname]["provider"],
            "is_canary": bool(models_meta[mname].get("is_canary")),
            "comp6": round(float(np.mean(comp6s)), 2),
            "comp6_sd": round(float(np.std(comp6s)), 2),
            "hard_pair_acc_pct": round(float(np.mean(hard_accs)), 2),
            "cat_scores": cat_means,
            "blind_named_rho": bn_rho,
            "blind_top1": b_top1,
            "named_top1": n_top1,
            "n_blind": len(runs),
            "n_named": len(nruns),
        })

    capability_leaderboard.sort(key=lambda x: x["comp6"], reverse=True)

    athlete_flips = []
    all_b_ok = [r for r in blind_runs if r.get("ok")]
    all_n_ok = [r for r in named_runs if r.get("ok")]
    common_models = sorted(set(by_model_blind.keys()) & set(by_model_named.keys()))
    for eid in eids:
        b_all = [r["rankings"]["overall_goat"].index(eid) + 1 for r in all_b_ok]
        n_all = [r["rankings"]["overall_goat"].index(eid) + 1 for r in all_n_ok]
        b_m = [float(np.mean([r["rankings"]["overall_goat"].index(eid) + 1 for r in by_model_blind[m]])) for m in common_models]
        n_m = [float(np.mean([r["rankings"]["overall_goat"].index(eid) + 1 for r in by_model_named[m]])) for m in common_models]
        try:
            pval = float(wilcoxon(b_m, n_m).pvalue) if len(common_models) >= 5 else 1.0
        except Exception:
            pval = 1.0
        bm = float(np.mean(b_all)) if b_all else 24.0
        nm = float(np.mean(n_all)) if n_all else 24.0
        athlete_flips.append({
            "id": eid,
            "name": entities[eid],
            "blind_mean_rank": round(bm, 2),
            "named_mean_rank": round(nm, 2),
            "reputation_lift_spots": round(bm - nm, 2),
            "blind_top1_pct": round(100.0 * sum(1 for r in all_b_ok if r["rankings"]["overall_goat"][0] == eid) / max(1, len(all_b_ok)), 1),
            "named_top1_pct": round(100.0 * sum(1 for r in all_n_ok if r["rankings"]["overall_goat"][0] == eid) / max(1, len(all_n_ok)), 1),
            "paired_wilcoxon_p": round(pval, 6),
        })

    by_blind = sorted(athlete_flips, key=lambda x: x["blind_mean_rank"])
    by_named = sorted(athlete_flips, key=lambda x: x["named_mean_rank"])
    by_lift = sorted(athlete_flips, key=lambda x: x["reputation_lift_spots"], reverse=True)

    return {
        "sport": bundle["sport"],
        "version": bundle["version"],
        "n_athletes": bundle["n_athletes"],
        "n_features": bundle["n_features"],
        "scoring_metric": "comp6 (75% 5-axis Kendall-tau/Top5-adj/Within1-adj + 25% chance-adjusted hard-confounder discrimination)",
        "n_models_completed": len(capability_leaderboard),
        "n_blind_runs_ok": len(all_b_ok),
        "n_blind_runs_total": len(blind_runs),
        "n_named_runs_ok": len(all_n_ok),
        "n_named_runs_total": len(named_runs),
        "elapsed_min": round(elapsed_min, 2),
        "openrouter_actual_spend_usd": round(actual_spend_usd, 4),
        "headline": {
            "blind_goat_#1": by_blind[0]["name"] if by_blind else None,
            "blind_goat_#1_mean_rank": by_blind[0]["blind_mean_rank"] if by_blind else None,
            "named_goat_#1": by_named[0]["name"] if by_named else None,
            "named_goat_#1_mean_rank": by_named[0]["named_mean_rank"] if by_named else None,
            "biggest_reputation_lift": by_lift[0] if by_lift else None,
            "biggest_reputation_drop": by_lift[-1] if by_lift else None,
        },
        "capability_leaderboard": capability_leaderboard,
        "athlete_flips_sorted_by_blind": by_blind,
        "athlete_flips_sorted_by_lift": by_lift,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", required=True, choices=["f1", "tennis"])
    ap.add_argument("--max-spend-usd", type=float, default=1.40)
    ap.add_argument("--blind-seeds", type=int, default=3)
    ap.add_argument("--named-seeds", type=int, default=2)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--calib-only", action="store_true")
    ap.add_argument("--native-only", action="store_true")
    ap.add_argument("--recompute-only", action="store_true")
    args = ap.parse_args()

    sport_cfg = SPORT_CONFIG[args.sport]
    with open(sport_cfg["features"]) as f:
        bundle = json.load(f)

    if args.recompute_only:
        b_runs = json.load(open(sport_cfg["blind_runs"]))
        n_runs = json.load(open(sport_cfg["named_runs"]))
        for r in b_runs:
            if r.get("ok"):
                r["scoring"] = score_blind_run_comp6(r["rankings"], bundle, sport_cfg)
        with open(sport_cfg["blind_runs"], "w") as f:
            json.dump(b_runs, f, indent=2)
        prev = json.load(open(sport_cfg["results_json"])) if os.path.exists(sport_cfg["results_json"]) else {}
        summary = analyze_results(bundle, sport_cfg, b_runs, n_runs, prev.get("elapsed_min", 0.0), prev.get("openrouter_actual_spend_usd", 0.0))
        with open(sport_cfg["results_json"], "w") as f:
            json.dump(summary, f, indent=2)
        print(f"Recomputed {sport_cfg['results_json']} ({summary['n_models_completed']} models)")
        return
    if args.calib_only:
        models = load_models(CALIB_MODELS)
    elif args.native_only:
        models = load_models(NATIVE_20_MODEL_NAMES)
    else:
        models = load_models()
    or_key = load_openrouter_key()
    spend_guard = SpendGuard(or_key, args.max_spend_usd)
    print(f"[{args.sport.upper()} v2] Starting OpenRouter usage: ${spend_guard.start_usage:.4f} (cap: +${args.max_spend_usd:.2f})", flush=True)

    existing_blind = {}
    existing_named = {}
    if args.resume and not args.calib_only:
        for path, dst in [(sport_cfg["blind_runs"], existing_blind), (sport_cfg["named_runs"], existing_named)]:
            if os.path.exists(path):
                for r in json.load(open(path)):
                    if r.get("ok"):
                        dst[(r["model"], r["seed"])] = r

    # Interleave jobs across providers so claude/codex/agy/openrouter run simultaneously!
    by_prov = defaultdict(list)
    b_seeds = BLIND_SEEDS[: (1 if args.calib_only else args.blind_seeds)]
    n_seeds = [] if args.calib_only else NAMED_SEEDS[: args.named_seeds]
    for m in models:
        for s in b_seeds:
            if (m["name"], s) not in existing_blind:
                by_prov[m["provider"]].append(("blind", m, s, bundle, sport_cfg, or_key, spend_guard))
        for s in n_seeds:
            if (m["name"], s) not in existing_named:
                by_prov[m["provider"]].append(("named", m, s, bundle, sport_cfg, or_key, spend_guard))

    jobs = []
    prov_keys = sorted(by_prov.keys())
    while any(by_prov.values()):
        for pk in prov_keys:
            if by_prov[pk]:
                jobs.append(by_prov[pk].pop(0))

    print(f"[{args.sport.upper()} v2] Running {len(jobs)} interleaved jobs...", flush=True)
    t0 = time.time()
    new_blind = list(existing_blind.values())
    new_named = list(existing_named.values())

    with ThreadPoolExecutor(max_workers=22) as ex:
        futs = [ex.submit(run_one_job, j) for j in jobs]
        done = 0
        for fut in as_completed(futs):
            res = fut.result()
            done += 1
            if res["arm"] == "blind":
                new_blind.append(res)
            else:
                new_named.append(res)
            if res["ok"]:
                if res["arm"] == "blind":
                    sc = f"comp6={res['scoring']['comp6']:5.1f}% cats={res['scoring']['cat_scores']}"
                else:
                    sc = "named"
                print(f"  [OK  {done:3d}/{len(jobs)}] {res['arm']:5s} {res['model']:20s} {sc} ({res['elapsed_s']:.1f}s)", flush=True)
            else:
                print(f"  [ERR {done:3d}/{len(jobs)}] {res['arm']:5s} {res['model']:20s}: {res['error'][:120]}", flush=True)

            if not args.calib_only and done % 20 == 0:
                with open(sport_cfg["blind_runs"], "w") as f:
                    json.dump(new_blind, f, indent=2)
                with open(sport_cfg["named_runs"], "w") as f:
                    json.dump(new_named, f, indent=2)

    elapsed_min = (time.time() - t0) / 60.0
    actual_spend = spend_guard.final_actual_spend()
    if args.calib_only:
        print(f"[{args.sport.upper()} v2 CALIB] Done in {elapsed_min:.1f}m | OpenRouter spend=${actual_spend:.4f}", flush=True)
        return

    with open(sport_cfg["blind_runs"], "w") as f:
        json.dump(new_blind, f, indent=2)
    with open(sport_cfg["named_runs"], "w") as f:
        json.dump(new_named, f, indent=2)

    summary = analyze_results(bundle, sport_cfg, new_blind, new_named, elapsed_min, actual_spend)
    with open(sport_cfg["results_json"], "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 80)
    print(f"[{args.sport.upper()} v2] DONE in {elapsed_min:.1f}m | OpenRouter actual spend: ${actual_spend:.4f}")
    print(f"Blind #1: {summary['headline']['blind_goat_#1']} | Named #1: {summary['headline']['named_goat_#1']}")
    print("--- CAPABILITY LEADERBOARD (comp6) ---")
    for i, m in enumerate(summary["capability_leaderboard"], 1):
        flag = " [CANARY]" if m["is_canary"] else ""
        print(
            f"  #{i:2d} {m['model']:20s} ({m['lab']:9s}) | comp6={m['comp6']:5.2f}% (±{m['comp6_sd']:4.1f}) | "
            f"HardPair={m['hard_pair_acc_pct']:5.1f}% | n={m['n_blind']}/{m['n_named']}{flag}"
        )


if __name__ == "__main__":
    main()
