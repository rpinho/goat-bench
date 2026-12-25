#!/usr/bin/env python3
"""
v7 Blind 2-Model Clean-Room Referee Court (Claude Opus 5.6 + GPT-6.3 Astra in /tmp).
Includes the FULL UNTRUNCATED rendered blind prompt + complete 114-clip / 46-video
visual audit ledger summary + 8/18 ANOVA (6/18 BH-FDR) + LOO-Video min/mean + full
20-model tier list & non-LLM baselines.
"""
import json
import os
import subprocess
import urllib.request

ROOT = "."
V7_DIR = f"{ROOT}/results/v7_expanded"
FLIP_DIR = f"{ROOT}/results/v7_unblinded_flip"
POSE_DIR = f"{ROOT}/results/pose_clean_v7"
OUT_DIR = f"{ROOT}/results/v7_referee_court"
os.makedirs(OUT_DIR, exist_ok=True)


def load_or_key():
    p = os.path.expanduser("~/.config/openrouter/gmail_account.env")
    with open(p) as f:
        for line in f:
            if line.strip().startswith("OPENROUTER_API_KEY="):
                return line.strip().split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("OPENROUTER_API_KEY")


def build_dossier():
    sb = json.load(open(f"{V7_DIR}/fitness_scoreboard_v7_expanded.json"))
    st = json.load(open(f"{V7_DIR}/goat_bench_ufc_v7_expanded_arena_standings.json"))
    flip = json.load(open(f"{FLIP_DIR}/blind_vs_unblinded_summary.json"))
    pose = json.load(open(f"{POSE_DIR}/ufc_pose_3d_v7_clean.json"))
    ledger = json.load(open(f"{POSE_DIR}/ufc_v7_visual_audit_ledger.json"))
    prompt_txt = open(f"{V7_DIR}/exact_rendered_prompt_v7_expanded.txt").read()

    ok_runs = [r for r in st["runs"] if r.get("ok")]
    vote_sums = {ck: sum(sb["per_category_consensus"][ck]["first_place_votes"].values()) for ck in sb["per_category_consensus"]}
    loo_mins = [v["loo_video_rho_min"] for v in pose["loo_video_stability"].values()]

    dossier = {
        "study": "GOAT-BENCH MMA / UFC (v7_expanded)",
        "n_runs_attempted": len(st["runs"]),
        "n_runs_ok": len(ok_runs),
        "n_models": sb["n_models"],
        "n_features": st["n_features"],
        "vote_sums_per_category": vote_sums,
        "composite_7axis": sb["composite_7axis"],
        "all_7_positive": sb["all_7_positive"],
        "axes": sb["axes"],
        "per_model_standings": [
            {"rank": rk, "model": m, "tier4": v["tier"], "tier3": v["tier3"], "seeds_ok": v["seeds_ok"], "composite_6gt": v["composite_6gt"], "modal_pick": v["modal_goat_pick_display"]}
            for rk, (m, v) in enumerate(sorted(sb["per_model"].items(), key=lambda kv: -kv[1]["composite_6gt"]), 1)
        ],
        "per_category_consensus": {
            ck: {
                "winner": v["winner_display"],
                "mean_rank": v["winner_mean_rank"],
                "top3_votes": list(v["first_place_votes"].items())[:3],
                "top4": v["top4_by_mean_rank"],
            }
            for ck, v in sb["per_category_consensus"].items()
        },
        "non_llm_baselines": st["non_llm_baselines"],
        "pose_3d_audit_v7": {
            "total_inspected": ledger["total_inspected"],
            "verified_kept": ledger["verified"],
            "purged_non_target": ledger["rejected"],
            "per_fighter_clip_counts": pose["per_fighter_clip_counts"],
            "per_fighter_video_counts": pose["per_fighter_video_counts"],
            "anova_summary": pose["anova_summary"],
            "mean_loo_video_rho": pose["mean_loo_video_rho"],
            "worst_feature_loo_video_min": min(loo_mins),
        },
        "unblinded_flip_summary": {
            "n_flipped": flip["n_models_flipped_goat_pick"],
            "n_compared": flip["n_models_compared"],
            "flip_rate_pct": flip["flip_rate_pct"],
            "blind_first_votes_overall": flip["blind_first_votes_overall"],
            "unblinded_first_votes_overall": flip["unblinded_first_votes_overall"],
            "top_shifts_overall": flip["blind_vs_unblinded_ranks"]["overall_goat"][:6],
        },
    }

    prompt = f"""You are an independent, adversarial CLEAN_ROOM scientific referee auditing **GOAT-BENCH MMA / UFC (v7_expanded)**.
You have ZERO prior context and must judge strictly from the empirical dossier and the COMPLETE, UNTRUNCATED rendered blind prompt below.

Check for:
1. Statistical integrity (valid runs, vote sums, 4-tier & 3-tier frontier monotonicity p < 0.05, Pareto top-tier ordering, non-LLM baselines).
2. Zero direct identity leakage across the ENTIRE untruncated rendered prompt (all 50 feature definitions + full 10-fighter z-score table + task instructions).
3. Upgraded v7 visual audit rigor (372 candidate clips inspected, 258 purged, 114 verified target-fighter clips across 46 distinct HD videos, >=10 clips per fighter across all 10 legends, 8/18 clip-level ANOVA p<0.05 and 6/18 BH-FDR q<0.05, LOO-Video stability).
4. Honest caveats that MUST still be disclosed (development-benchmark hill-climbing v1->v7 on the same 10-fighter reference set; equal z-score sum baseline on overall GOAT; weak GT-4 Striking Precision rho; subjective MMA consensus reference rankings).

Return a concise structured referee report ending with ONE explicit verdict line:
`VERDICT: ACCEPT` or `VERDICT: ACCEPT_WITH_CAVEATS` or `VERDICT: REJECT`

=== EMPIRICAL DOSSIER (JSON) ===
{json.dumps(dossier, indent=2)}

=== COMPLETE UNTRUNCATED RENDERED BLIND PROMPT (SEED 0) ===
{prompt_txt}
"""
    return prompt


def call_opus(prompt):
    r = subprocess.run(
        ["claude", "-p", "--model", "claude-opus-5-6", "--output-format", "text"],
        input=prompt, capture_output=True, text=True, timeout=180, cwd="/tmp",
    )
    if r.returncode != 0:
        raise RuntimeError(f"Opus rc={r.returncode}: {r.stderr[:200]}")
    return r.stdout.strip()


def call_astra(prompt):
    key = load_or_key()
    payload = {
        "model": "openai/gpt-6.3-astra",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 4000,
    }
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode())
    return data["choices"][0]["message"]["content"].strip()


def main():
    prompt = build_dossier()
    with open(f"{OUT_DIR}/referee_prompt_v7.txt", "w") as f:
        f.write(prompt)

    print("[REFEREE-V7 1/2] Calling Claude Opus 5.6 (clean-room /tmp)...", flush=True)
    opus_txt = call_opus(prompt)
    with open(f"{OUT_DIR}/referee_1_claude_opus_5_6_v7.md", "w") as f:
        f.write(opus_txt)

    print("[REFEREE-V7 2/2] Calling GPT-6.3 Astra (clean-room OpenRouter)...", flush=True)
    astra_txt = call_astra(prompt)
    with open(f"{OUT_DIR}/referee_2_gpt_6_3_astra_v7.md", "w") as f:
        f.write(astra_txt)

    def extract_verdict(txt):
        for line in reversed(txt.splitlines()):
            if "VERDICT:" in line.upper():
                return line.strip()
        return "NO_EXPLICIT_VERDICT"

    summary = {"claude_opus_5_6": extract_verdict(opus_txt), "gpt_6_3_astra": extract_verdict(astra_txt)}
    with open(f"{OUT_DIR}/referee_verdicts_v7_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\n=== V7 2-MODEL CLEAN-ROOM REFEREE COURT VERDICTS ===")
    print("Claude Opus 5.6 :", summary["claude_opus_5_6"])
    print("GPT-6.3 Astra   :", summary["gpt_6_3_astra"])


if __name__ == "__main__":
    main()
