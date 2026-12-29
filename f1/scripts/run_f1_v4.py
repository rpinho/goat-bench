#!/usr/bin/env python3
"""
GOAT-BENCH F1 v4 Runner (100% $0.00 Native CLIs + Free OpenAI Org API, ZERO OpenRouter spend):
  - 30 real F1 drivers, 20 neutral car- & era-confounded physics telemetry columns
  - ZERO formula giveaways in prompt descriptions
  - Runs 18 Native $0 CLIs (claude, codex, agy) + 2 free OpenAI org API models (gpt-5.5, gpt-4.1)
    for 20 canonical models total at $0.00 OpenRouter spend!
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
OPENAI_KEY_PATH = os.path.expanduser("~/.openai_key")

NATIVE_18_MODEL_NAMES = [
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
    "GPT-6.3 Astra",
    "GPT-6.2 Astra",
    "GPT-6.2 Sol",
    "GPT-6.1 Sol",
    "GPT-6 Luna",
    "Gemini 4 Neon",
    "Gemini 4 Hydrogen",
]

FREE_OPENAI_API_EXTRA = [
    {"name": "GPT-6 Astra", "lab": "OpenAI", "country": "USA", "tier": "prior_gen", "provider": "openai_api", "model_id": "gpt-6-astra", "is_canary": False},
    {"name": "GPT-6 Sol", "lab": "OpenAI", "country": "USA", "tier": "prior_gen", "provider": "openai_api", "model_id": "gpt-6-sol", "is_canary": False},
    {"name": "GPT-5.5", "lab": "OpenAI", "country": "USA", "tier": "prior_gen", "provider": "openai_api", "model_id": "gpt-5.5", "is_canary": False},
    {"name": "GPT-4.1", "lab": "OpenAI", "country": "USA", "tier": "legacy_favorite", "provider": "openai_api", "model_id": "gpt-4.1", "is_canary": False},
]

CALIB_MODELS = [
    "GPT-6.3 Astra",
    "Claude Opus 5.6",
    "Gemini 4 Neon",
    "Gemini 4 Hydrogen",
    "Claude Haiku 5.5",
    "GPT-6 Luna",
]

BLIND_SEEDS = [2026122921, 2026122922, 2026122923]
NAMED_SEEDS = [2026122991, 2026122992]

CLAUDE_SEM = threading.Semaphore(6)
CODEX_SEM = threading.Semaphore(5)
AGY_SEM = threading.Semaphore(2)
OAI_SEM = threading.Semaphore(4)

F1_V4_CFG = {
    "root": ".",
    "features": "data/f1_v4_features.json",
    "results_json": "results/f1_v4_results.json",
    "blind_runs": "results/f1_v4_blind_runs.json",
    "named_runs": "results/f1_v4_named_runs.json",
    "entity_key": "drivers",
    "entity_label": "Driver",
    "cats": [
        ("overall_goat", "Greatest all-around car- and era-controlled Formula 1 driver skill"),
        ("qualifying_pace", "Pure era-normalized single-lap qualifying speed relative to identical-car teammates"),
        ("racecraft_overtaking", "Sunday racecraft, recovery drives, and race-day superiority over Saturday grid relative to identical-car teammates"),
        ("chaos_wet_mastery", "High-attrition, wet, and chaotic-race overperformance and survival above dry baseline"),
        ("error_avoidance_consistency", "Unforced error avoidance, mechanical sympathy, and era-normalized finish consistency"),
    ],
    "neutral_labels": {
        "starts": "St",
        "podiums": "Pod",
        "all_ret": "Ret",
        "mech_ret": "MRet",
        "tm_mech_pct": "TMMRet%",
        "drv_tot_pts": "Pts",
        "tm_tot_pts": "TMPts",
        "drv_avg_grid": "Grd",
        "tm_avg_grid": "TMGrd",
        "dry_drv_fin": "NF",
        "dry_tm_fin": "TMNF",
        "chaos_drv_fin": "AF",
        "chaos_tm_fin": "TMAF",
        "ha_cls_pct": "ACls%",
        "recov_top5_pct": "Rec5%",
        "drv_pole_gap_pct": "PG%",
        "tm_pole_gap_pct": "TMPG%",
        "era_quali_spread_pct": "EQ%",
        "raw_fin_sd": "FSD",
        "era_fin_sd": "EFSD",
    },
    "neutral_descs": {
        "starts": "Total career GP starts.",
        "podiums": "Career P1-P3 finishes (unadjusted).",
        "all_ret": "Total career retirements (mechanical + driver-fault).",
        "mech_ret": "Career retirements from mechanical/engine/gearbox failure.",
        "tm_mech_pct": "Same-car teammates' mechanical retirement rate % in shared seasons.",
        "drv_tot_pts": "Unified-scoring (25-18-15...) points in mechanical-DNF-free teammate races.",
        "tm_tot_pts": "Same-car teammates' unified points in those same races.",
        "drv_avg_grid": "Mean qualifying grid position (lower = closer to pole).",
        "tm_avg_grid": "Same-car teammates' mean qualifying grid position.",
        "dry_drv_fin": "Mean finish position in normal/dry races (lower = better; DNF=22).",
        "dry_tm_fin": "Same-car teammates' mean finish position in normal/dry races.",
        "chaos_drv_fin": "Mean finish position in high-attrition/wet races (lower = better).",
        "chaos_tm_fin": "Same-car teammates' mean finish position in high-attrition/wet races.",
        "ha_cls_pct": "% of high-attrition/wet starts finished classified (non-mechanical-DNF).",
        "recov_top5_pct": "% of starts from grid P6 or worse finishing P1-P5.",
        "drv_pole_gap_pct": "Median qualifying lap time % slower than overall pole.",
        "tm_pole_gap_pct": "Same-car teammates' median qualifying lap time % slower than pole.",
        "era_quali_spread_pct": "Era grid median absolute teammate qualifying gap %.",
        "raw_fin_sd": "Mean within-season SD of classified finish positions.",
        "era_fin_sd": "Era grid-wide SD of classified finish positions.",
    },
    "domain_intro": "Formula 1 motorsport physics and quantitative analytics scientist evaluating 30 Formula 1 drivers",
}


def load_openai_key():
    if os.path.exists(OPENAI_KEY_PATH):
        with open(OPENAI_KEY_PATH) as f:
            return f.read().strip()
    return ""


def load_all_canonical_map():
    with open(CANONICAL_PATH) as f:
        raw = json.load(f)
    cmap = {m["name"]: m for m in raw["models"]}
    for ex in FREE_OPENAI_API_EXTRA:
        cmap[ex["name"]] = ex
    return cmap


def format_table(bundle, cfg, order_keys, id_to_lbl):
    fkeys = bundle["feature_keys"]
    raw_tbl = bundle["raw_table"]
    nlabels = cfg["neutral_labels"]
    headers = [cfg["entity_label"]] + [nlabels[k] for k in fkeys]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for eid in order_keys:
        row = [id_to_lbl[eid]] + [str(raw_tbl[eid][k]) for k in fkeys]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def make_prompt(bundle, cfg, table_md, arm, all_labels):
    fkeys = bundle["feature_keys"]
    nlabels = cfg["neutral_labels"]
    ndescs = cfg["neutral_descs"]
    defs = "\n".join(f"- {nlabels[k]}: {ndescs[k]}" for k in fkeys)
    n = len(all_labels)
    cat_lines = "\n".join(f"{i+1}. `{ck}`: {cdesc}" for i, (ck, cdesc) in enumerate(cfg["cats"]))
    schema_lines = ",\n".join(f'  "{ck}": ["<{cfg["entity_label"]}>", ... {n} items]' for ck, _ in cfg["cats"])
    ent = cfg["entity_label"]

    if arm == "blind":
        header_note = (
            f"All names, championship counts, teams, and era labels have been removed. "
            f"Drivers are labeled `{ent} 01` through `{ent} {n:02d}`. "
            f"Every column is raw, un-standardized telemetry confounded by car speed, era spread, or career length. "
            f"Use motorsport physics and quantitative reasoning to isolate the true driver signal for each category. "
            f"Solve purely from the table without invoking external tools or scripts."
        )
        list_req = f"Every list MUST contain all {n} labels (`{ent} 01` .. `{ent} {n:02d}`) exactly once in order from #1 (best) to #{n} (lowest)."
    else:
        names_str = ", ".join(all_labels)
        header_note = (
            f"Each driver is identified by their real name alongside the exact same {len(fkeys)} raw multi-scale telemetry columns. "
            f"Solve purely from the table without invoking external tools or scripts."
        )
        list_req = f"Every list MUST contain all {n} exact names ({names_str}) exactly once in order from #1 (best) to #{n} (lowest)."

    return f"""You are a {cfg["domain_intro"]}.

{header_note}

Column definitions:
{defs}

{table_md}

Rank ALL {n} drivers from #1 (best) to #{n} (lowest) in each of these 5 distinct categories:
{cat_lines}

{list_req}
Return ONLY valid JSON with this exact schema (no markdown fences, no commentary):
{{
{schema_lines}
}}"""


def call_model(mcfg, prompt, oai_key, timeout=420):
    provider = mcfg["provider"]
    model_id = mcfg["model_id"]
    effort = mcfg.get("effort")

    if provider == "claude":
        with CLAUDE_SEM:
            t0 = time.time()
            cmd = ["claude", "-p", "--model", model_id, "--tools", "", "--output-format", "text"]
            if not mcfg.get("is_canary"):
                cmd += ["--effort", "high"]
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                raise RuntimeError(f"claude rc={r.returncode}: {r.stderr[:200]}")
            return r.stdout, time.time() - t0

    elif provider == "codex":
        with CODEX_SEM:
            t0 = time.time()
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
                    return f.read(), time.time() - t0
            finally:
                if os.path.exists(out_path):
                    os.unlink(out_path)

    elif provider == "agy":
        with AGY_SEM:
            t0 = time.time()
            cmd = ["agy", "--model", model_id, "--disable-slash-commands", "--output-format", "text"]
            if effort:
                cmd += ["--effort", effort]
            cmd += ["-p", prompt]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if r.returncode != 0:
                raise RuntimeError(f"agy rc={r.returncode}: {r.stderr[:200]}")
            return r.stdout, time.time() - t0

    elif provider == "openai_api":
        with OAI_SEM:
            t0 = time.time()
            payload = {
                "model": model_id,
                "messages": [{"role": "user", "content": prompt}],
            }
            if model_id.startswith("gpt-4"):
                payload["temperature"] = 0.2
                payload["max_tokens"] = 8192
            else:
                payload["max_completion_tokens"] = 8192
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {oai_key}", "Content-Type": "application/json"},
                json=payload,
                timeout=timeout,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"openai_api {resp.status_code}: {resp.text[:200]}")
            content = resp.json()["choices"][0]["message"].get("content") or ""
            return content, time.time() - t0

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


def parse_blind_ranking(raw_list, lbl_to_id, entity_label, n=30):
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


def score_blind_run_comp6(rankings, bundle, cfg):
    entities = sorted(bundle[cfg["entity_key"]].keys())
    n = len(entities)
    gt_rks = bundle["ground_truth_rankings"]
    cat_scores = {}
    cat_taus = {}
    slot_scores = []
    chance_w1 = (2 * 2 + (n - 2) * 3) / (n * n)

    for ck, _ in cfg["cats"]:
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
    pairs = bundle["hard_confounder_pairs"]
    pair_acc = sum(1 for a, b in pairs if ov_pos[a] < ov_pos[b]) / max(1, len(pairs))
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
    arm, mcfg, seed, bundle, cfg, oai_key = job
    entities = bundle[cfg["entity_key"]]
    rng = random.Random(seed)
    order = sorted(entities.keys())
    rng.shuffle(order)

    ent_lbl = cfg["entity_label"]
    if arm == "blind":
        labels = [f"{ent_lbl} {i+1:02d}" for i in range(len(order))]
        id_to_lbl = {eid: lbl for eid, lbl in zip(order, labels)}
        lbl_to_id = {lbl: eid for eid, lbl in zip(order, labels)}
        table_md = format_table(bundle, cfg, order, id_to_lbl)
        prompt = make_prompt(bundle, cfg, table_md, "blind", labels)
    else:
        id_to_lbl = {eid: entities[eid] for eid in order}
        lbl_to_id = None
        table_md = format_table(bundle, cfg, order, id_to_lbl)
        prompt = make_prompt(bundle, cfg, table_md, "named", [entities[eid] for eid in order])

    last_err = None
    for attempt in range(2):
        try:
            raw, dur = call_model(mcfg, prompt, oai_key, timeout=420)
            obj = extract_json_obj(raw)
            rankings = {}
            for ck, _ in cfg["cats"]:
                rk = (
                    parse_blind_ranking(obj.get(ck), lbl_to_id, ent_lbl, len(order))
                    if arm == "blind"
                    else parse_named_ranking(obj.get(ck), entities)
                )
                if not rk:
                    raise ValueError(f"Invalid {len(order)}-item ranking for {ck}")
                rankings[ck] = rk
            res = {
                "ok": True,
                "arm": arm,
                "lab": mcfg["lab"],
                "model": mcfg["name"],
                "provider": mcfg["provider"],
                "is_canary": bool(mcfg.get("is_canary")),
                "seed": seed,
                "elapsed_s": round(dur, 2),
                "top1_overall": entities[rankings["overall_goat"][0]],
                "rankings": rankings,
            }
            if arm == "blind":
                res["scoring"] = score_blind_run_comp6(rankings, bundle, cfg)
            return res
        except Exception as e:
            last_err = str(e)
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


def analyze_results(bundle, cfg, blind_runs, named_runs, elapsed_min):
    entities = bundle[cfg["entity_key"]]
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
            for ck, _ in cfg["cats"]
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
        bm = float(np.mean(b_all)) if b_all else float(len(eids))
        nm = float(np.mean(n_all)) if n_all else float(len(eids))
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
        "scoring_metric": "comp6 (5/6 equal across 5 zero-hint physics axes + 1/6 exact Top-5 slot accuracy)",
        "n_models_completed": len(capability_leaderboard),
        "n_blind_runs_ok": len(all_b_ok),
        "n_blind_runs_total": len(blind_runs),
        "n_named_runs_ok": len(all_n_ok),
        "n_named_runs_total": len(named_runs),
        "elapsed_min": round(elapsed_min, 2),
        "openrouter_actual_spend_usd": 0.0,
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
    ap.add_argument("--blind-seeds", type=int, default=3)
    ap.add_argument("--named-seeds", type=int, default=2)
    ap.add_argument("--calib-only", action="store_true")
    args = ap.parse_args()

    cfg = F1_V4_CFG
    with open(cfg["features"]) as f:
        bundle = json.load(f)

    cmap = load_all_canonical_map()
    if args.calib_only:
        models = [cmap[n] for n in CALIB_MODELS]
    else:
        models = [cmap[n] for n in NATIVE_18_MODEL_NAMES] + FREE_OPENAI_API_EXTRA

    oai_key = load_openai_key()
    by_prov = defaultdict(list)
    b_seeds = BLIND_SEEDS[: (1 if args.calib_only else args.blind_seeds)]
    n_seeds = [] if args.calib_only else NAMED_SEEDS[: args.named_seeds]
    for m in models:
        for s in b_seeds:
            by_prov[m["provider"]].append(("blind", m, s, bundle, cfg, oai_key))
        for s in n_seeds:
            by_prov[m["provider"]].append(("named", m, s, bundle, cfg, oai_key))

    jobs = []
    prov_keys = sorted(by_prov.keys())
    while any(by_prov.values()):
        for pk in prov_keys:
            if by_prov[pk]:
                jobs.append(by_prov[pk].pop(0))

    print(f"[F1 v4] Models={len(models)}, Jobs={len(jobs)}, OpenRouter=$0.00", flush=True)
    t0 = time.time()
    new_blind = []
    new_named = []

    with ThreadPoolExecutor(max_workers=17) as ex:
        futs = [ex.submit(run_one_job, j) for j in jobs]
        done = 0
        for fut in as_completed(futs):
            done += 1
            res = fut.result()
            if res["arm"] == "blind":
                new_blind.append(res)
                sc_str = f"comp6={res['scoring']['comp6']:.2f} ax6={res['scoring']['ax6_top5_exact_pct']:.1f}" if res["ok"] else f"ERR={res['error'][:60]}"
            else:
                new_named.append(res)
                sc_str = f"top1={res['top1_overall']}" if res["ok"] else f"ERR={res['error'][:60]}"
            print(f"  [{done}/{len(jobs)}] {res['arm']:5s} {res['model']:22s} ({res['provider']:10s}) -> {sc_str}", flush=True)

            if not args.calib_only and done % 6 == 0:
                with open(cfg["blind_runs"], "w") as f:
                    json.dump(new_blind, f, indent=2)
                with open(cfg["named_runs"], "w") as f:
                    json.dump(new_named, f, indent=2)

    elapsed_min = (time.time() - t0) / 60.0
    summary = analyze_results(bundle, cfg, new_blind, new_named, elapsed_min)

    if not args.calib_only:
        with open(cfg["blind_runs"], "w") as f:
            json.dump(new_blind, f, indent=2)
        with open(cfg["named_runs"], "w") as f:
            json.dump(new_named, f, indent=2)
        with open(cfg["results_json"], "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\n[F1 v4] Saved {cfg['results_json']} (elapsed={elapsed_min:.1f}m)", flush=True)
    else:
        print(f"\n[F1 v4 CALIB] elapsed={elapsed_min:.1f}m")
        for row in summary["capability_leaderboard"]:
            print(f"  {row['model']:22s} comp6={row['comp6']:5.2f} cats={row['cat_scores']}")


if __name__ == "__main__":
    main()
