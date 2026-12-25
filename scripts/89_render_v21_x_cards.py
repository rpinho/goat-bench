#!/usr/bin/env python3
"""
Render 2 crisp Warm-Paper Phone-Readable X Reply Cards for v21_clean (2400x1350, zero em dashes, zero overlap):
  - charts_v21/card1_v21_winners_and_goat_votes.png
  - charts_v21/card2_v21_20model_arena_leaderboard.png
"""

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V21_DIR = f"{ROOT}/results_v21/release_bundle_v21"
OUT_DIR = f"{ROOT}/charts_v21"
os.makedirs(OUT_DIR, exist_ok=True)

fit = json.load(open(f"{V21_DIR}/fitness_scoreboard_v21_clean.json"))
ar = json.load(open(f"{V21_DIR}/goat_bench_v21_clean_arena_standings.json"))
lab_map = {s["model"]: s["lab"] for s in ar["standings"]}

BG = "#FAF7F2"
CARD_BG = "#F3EDE2"
INK = "#1B1E23"
MUTED = "#5A606A"
GRID = "#E5DFD5"
BORDER = "#D8CFC2"

MESSI_BLUE = "#1E6091"
MESSI_SOFT = "#E4F0F8"
PELE_GOLD = "#B87A14"
PELE_SOFT = "#FBF1DC"
MARA_TEAL = "#1F7A6E"
MARA_SOFT = "#E5F3F0"
FLAIR_GOLD = "#C98A1B"
CONTROL_BLUE = "#26547C"

LAB_COLORS = {
    "Anthropic": "#C96A3B",
    "OpenAI": "#1F7A6E",
    "Google": "#26547C",
    "xAI": "#333842",
    "Meta": "#5B7C99",
    "DeepSeek": "#6B4C9A",
    "Moonshot": "#8C564B",
    "Zhipu": "#B07AA1",
    "Alibaba": "#C98A1B",
}

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#CFC7BA"


def card1_winners_and_goat_votes():
    """
    Card 1 (2400x1350):
    Left: Who each of the 20 US & Chinese AI models crowned as #1 GOAT (15 Messi, 4 Pele, 1 Maradona).
    Right: The 4 Side-Quest Category Winners (Ronaldinho 51/100, Messi 81/100, Maradona 83/100, Messi 76/100).
    """
    fig = plt.figure(figsize=(12, 6.75), dpi=200)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1200)
    ax.set_ylim(0, 675)
    ax.axis("off")
    ax.set_facecolor(BG)

    ax.text(36, 636, "GOAT-BENCH: Who 20 Frontier AI Models Crowned Blind",
            fontsize=20, fontweight="bold", color=INK, va="center")
    ax.text(36, 606, "100 blind runs (20 US & Chinese models x 5 seeds) across 10 legends, 116 purified 3D clips, and 731 real matches.",
            fontsize=11, color=MUTED, va="center")

    pm = fit["per_model"]
    ranked = sorted(pm.items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
    messi_models = [(m, v["modal_goat_pick_votes"]) for m, v in ranked if v["modal_goat_pick"] == "messi"]
    pele_models = [(m, v["modal_goat_pick_votes"]) for m, v in ranked if v["modal_goat_pick"] == "pele"]
    mara_models = [(m, v["modal_goat_pick_votes"]) for m, v in ranked if v["modal_goat_pick"] == "maradona"]

    # Messi Box (15 / 20 -> 2 columns: 8 left, 7 right)
    box_m = FancyBboxPatch((36, 198), 675, 384, boxstyle="round,pad=0,rounding_size=14",
                           facecolor=MESSI_SOFT, edgecolor=MESSI_BLUE, linewidth=2.2)
    ax.add_patch(box_m)
    ax.text(58, 554, "OVERALL GOAT: LIONEL MESSI", fontsize=15.5, fontweight="bold", color=MESSI_BLUE, va="center")
    ax.text(688, 554, "15 / 20 AIs", fontsize=16, fontweight="bold", color=MESSI_BLUE, ha="right", va="center")
    ax.text(58, 528, "61 / 100 #1 votes across all blind runs (mean rank 1.57)", fontsize=10.2, color=MUTED, va="center")
    ax.plot([56, 690], [511, 511], color="#B9D3E6", linewidth=1.2)

    for idx, (mname, votes) in enumerate(messi_models):
        col = idx // 8
        row = idx % 8
        px = 58 + col * 324
        py = 483 - row * 35.5
        pill = FancyBboxPatch((px, py - 13), 308, 28, boxstyle="round,pad=0,rounding_size=6",
                              facecolor="#FFFFFF", edgecolor="#C3D9EA", linewidth=1.0)
        ax.add_patch(pill)
        dot_col = LAB_COLORS.get(lab_map[mname], MESSI_BLUE)
        ax.scatter([px + 14], [py + 1], s=44, color=dot_col, zorder=5)
        ax.text(px + 28, py + 1, mname, fontsize=9.8, fontweight="bold", color=INK, va="center")
        ax.text(px + 298, py + 1, votes, fontsize=9.5, fontweight="bold", color=MESSI_BLUE, ha="right", va="center")

    # Pele Box (4 / 20) on bottom-left + Maradona Box (1 / 20) on bottom-right of left column
    box_p = FancyBboxPatch((36, 48), 462, 134, boxstyle="round,pad=0,rounding_size=14",
                           facecolor=PELE_SOFT, edgecolor=PELE_GOLD, linewidth=2.2)
    ax.add_patch(box_p)
    ax.text(56, 158, "RUNNER-UP: PELE", fontsize=14, fontweight="bold", color=PELE_GOLD, va="center")
    ax.text(478, 158, "4 / 20 AIs", fontsize=14.5, fontweight="bold", color=PELE_GOLD, ha="right", va="center")
    ax.text(56, 134, "27 / 100 #1 votes (19/20 picked Messi or Pele)", fontsize=9.3, color=MUTED, va="center")

    for idx, (mname, votes) in enumerate(pele_models):
        col = idx % 2
        row = idx // 2
        px = 56 + col * 214
        py = 100 - row * 34
        pill = FancyBboxPatch((px, py - 12), 204, 26, boxstyle="round,pad=0,rounding_size=6",
                              facecolor="#FFFFFF", edgecolor="#E6D2A8", linewidth=1.0)
        ax.add_patch(pill)
        dot_col = LAB_COLORS.get(lab_map[mname], PELE_GOLD)
        ax.scatter([px + 12], [py + 1], s=38, color=dot_col, zorder=5)
        short_nm = mname.replace("Claude ", "Cl. ").replace("Gemini ", "Gem. ")
        ax.text(px + 24, py + 1, short_nm, fontsize=9.1, fontweight="bold", color=INK, va="center")
        ax.text(px + 195, py + 1, votes, fontsize=8.9, fontweight="bold", color=PELE_GOLD, ha="right", va="center")

    # Maradona Box (1 / 20)
    box_d = FancyBboxPatch((512, 48), 199, 134, boxstyle="round,pad=0,rounding_size=14",
                           facecolor=MARA_SOFT, edgecolor=MARA_TEAL, linewidth=2.0)
    ax.add_patch(box_d)
    ax.text(526, 158, "MARADONA", fontsize=11.0, fontweight="bold", color=MARA_TEAL, va="center")
    ax.text(698, 158, "1 / 20", fontsize=11.2, fontweight="bold", color=MARA_TEAL, ha="right", va="center")
    ax.text(528, 134, "5 / 100 #1 votes", fontsize=9.2, color=MUTED, va="center")
    if mara_models:
        mname, votes = mara_models[0]
        pill = FancyBboxPatch((528, 72), 168, 30, boxstyle="round,pad=0,rounding_size=6",
                              facecolor="#FFFFFF", edgecolor="#B5DCD5", linewidth=1.0)
        ax.add_patch(pill)
        ax.scatter([540], [87], s=38, color=LAB_COLORS.get(lab_map[mname], MARA_TEAL), zorder=5)
        ax.text(552, 87, mname, fontsize=8.8, fontweight="bold", color=INK, va="center")
        ax.text(689, 87, votes, fontsize=8.8, fontweight="bold", color=MARA_TEAL, ha="right", va="center")

    # ==========================================================
    # RIGHT PANEL: THE 4 SIDE-QUEST WINNERS (v21_clean exact!)
    # ==========================================================
    rx0 = 736
    rw = 428
    ax.text(rx0, 566, "THE 4 SIDE-QUEST WINNERS", fontsize=14.5, fontweight="bold", color=INK, va="center")
    ax.text(rx0, 543, "Blind #1 picks across 100 runs (names hidden)", fontsize=10, color=MUTED, va="center")

    quests = [
        ("MAGIC & FLAIR",     "RONALDINHO",     "51 / 100 #1 votes", "2nd: Maradona (32), 3rd: Messi / R9 (8)", FLAIR_GOLD,   "#FBF4E4"),
        ("CLOSE DRIBBLING",   "LIONEL MESSI",   "81 / 100 #1 votes", "2nd: Maradona (11), 3rd: Ronaldinho (4)", MESSI_BLUE,   "#E8F2F9"),
        ("SPEED & POWER",     "DIEGO MARADONA", "83 / 100 #1 votes", "2nd: C. Ronaldo (13), 3rd: Yamal (2)",    MARA_TEAL,    "#E5F3F0"),
        ("ICE COLD CONTROL",  "LIONEL MESSI",   "76 / 100 #1 votes", "2nd: Zidane (21), 3rd: Ronaldinho (2)",   CONTROL_BLUE, "#E8F0F6"),
    ]

    for i, (cat, winner, votes, runner, col, fill_c) in enumerate(quests):
        qy = 415 - i * 122
        qbox = FancyBboxPatch((rx0, qy), rw, 108, boxstyle="round,pad=0,rounding_size=12",
                              facecolor=fill_c, edgecolor=col, linewidth=2.0)
        ax.add_patch(qbox)
        bar = FancyBboxPatch((rx0, qy), 10, 108, boxstyle="round,pad=0,rounding_size=4",
                             facecolor=col, edgecolor="none")
        ax.add_patch(bar)
        ax.text(rx0 + 24, qy + 84, cat, fontsize=10.5, fontweight="bold", color=col, va="center")
        ax.text(rx0 + rw - 16, qy + 84, votes, fontsize=10.5, fontweight="bold", color=col, ha="right", va="center")
        ax.text(rx0 + 24, qy + 49, winner, fontsize=19, fontweight="bold", color=INK, va="center")
        ax.text(rx0 + 24, qy + 19, runner, fontsize=9.3, color=MUTED, va="center")

    ax.text(36, 18, "Source: GOAT-BENCH v21_clean (10 legends, 116 visually-purified 3D clips, 81 videos, 731 real matches, 20 US & Chinese AIs x 5 blind seeds).",
            fontsize=8.6, color=MUTED, va="center")

    out = f"{OUT_DIR}/card1_v21_winners_and_goat_votes.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print("Saved", out)


def card2_arena_leaderboard():
    """
    Card 2 (2400x1350):
    Full 20-Model US vs China Arena Leaderboard (v21_clean):
    #1 GPT-6.3 Astra (+0.514), #2 Claude Opus 5.6 (+0.511), #3 Gemini 3.1 Pro (+0.480),
    #4 Gemini 4 Carbon (+0.475), #5 GPT-6.2 Astra (+0.474), #6 Gemini 4 Neon (+0.474).
    GT-7 significant: Tier 4 (+0.477) > Tier 3 (+0.424) > Tier 2 (+0.346) > Tier 1 (+0.329), rho=+0.579, p=0.0075.
    """
    pm = fit["per_model"]
    rows = sorted(pm.items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
    rows_rev = rows[::-1]

    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)

    names = [m for m, _ in rows_rev]
    vals = [v["composite_6gt"] for _, v in rows_rev]
    colors = [LAB_COLORS.get(lab_map[m], MESSI_BLUE) for m in names]
    tiers = [v["tier"] for _, v in rows_rev]
    picks = [(v["modal_goat_pick"], v["modal_goat_pick_votes"]) for _, v in rows_rev]

    y = np.arange(len(names))
    bars = ax.barh(y, vals, height=0.68, color=colors, edgecolor="none", alpha=0.92, zorder=3)

    for idx, (bar, v, (pk, vt), tr) in enumerate(zip(bars, vals, picks, tiers)):
        if pk == "messi":
            pk_lbl, pk_col = "Messi", MESSI_BLUE
        elif pk == "pele":
            pk_lbl, pk_col = "Pele", PELE_GOLD
        else:
            pk_lbl, pk_col = "Maradona", MARA_TEAL
        ax.text(v + 0.008, bar.get_y() + bar.get_height() / 2,
                f"+{v:.3f}", va="center", ha="left", fontsize=9.8, fontweight="bold", color=INK)
        ax.text(v + 0.068, bar.get_y() + bar.get_height() / 2,
                f"[{pk_lbl} {vt}]", va="center", ha="left", fontsize=9.0, fontweight="bold", color=pk_col)

    ytick_labels = [f"#{len(names)-i}  {m}  (T{t})" for i, (m, t) in enumerate(zip(names, tiers))]
    ax.set_yticks(y)
    ax.set_yticklabels(ytick_labels, fontsize=9.8, fontweight="bold", color=INK)
    ax.set_xlim(0.0, 0.78)
    ax.set_xlabel("GOAT-BENCH Composite Score (6 Blind Ground-Truth Axes, 5 Shuffled Seeds per Model)",
                  fontsize=11, fontweight="bold", color=INK, labelpad=8)
    ax.grid(axis="x", color=GRID, linewidth=0.9, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    gt7 = fit["axes"]["GT7_frontier_monotonicity"]
    callout_txt = (
        "SIGNIFICANT FRONTIER SEPARATION\n"
        f"Tier 4 (US Frontier):  +{gt7['tier4_us_frontier_mean']:.3f}\n"
        f"Tier 3 (Top CN/Mid):   +{gt7['tier3_top_cn_us_mid_mean']:.3f}\n"
        f"Tier 2 (Mid-Tier):     +{gt7['tier2_mid_mean']:.3f}\n"
        f"Tier 1 (Small):        +{gt7['tier1_small_mean']:.3f}\n"
        f"Spearman rho = +{gt7['tier_spearman_rho']:.3f} (p = {gt7['tier_spearman_p']:.4f})"
    )
    ax.text(0.495, 2.3, callout_txt,
            fontsize=9.1, fontweight="bold", color=INK, family="monospace",
            va="center", ha="left",
            bbox=dict(boxstyle="round,pad=0.52", facecolor=CARD_BG, edgecolor=BORDER, linewidth=1.6),
            zorder=5)

    legend_labs = [
        ("OpenAI", LAB_COLORS["OpenAI"]),
        ("Anthropic", LAB_COLORS["Anthropic"]),
        ("Google", LAB_COLORS["Google"]),
        ("xAI", LAB_COLORS["xAI"]),
        ("Alibaba", LAB_COLORS["Alibaba"]),
        ("Moonshot", LAB_COLORS["Moonshot"]),
        ("DeepSeek", LAB_COLORS["DeepSeek"]),
        ("Zhipu", LAB_COLORS["Zhipu"]),
        ("Meta", LAB_COLORS["Meta"]),
    ]
    handles = [plt.Line2D([0], [0], marker="s", color="w", label=lb,
                          markerfacecolor=cl, markersize=8.5) for lb, cl in legend_labs]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.48, 1.005), ncol=9,
              frameon=False, fontsize=8.4, handletextpad=0.25, columnspacing=0.95)

    fig.text(0.035, 0.948, "GOAT-BENCH Arena: 20 US & Chinese AI Models Ranked Blind",
             fontsize=18, fontweight="bold", color=INK)
    fig.text(0.035, 0.910, "#1 GPT-6.3 Astra (+0.514), #2 Claude Opus 5.6 (+0.511), #3 Gemini 3.1 Pro (+0.480). Brackets show each model's #1 GOAT pick.",
             fontsize=10.5, color=MUTED)
    fig.text(0.035, 0.014, "Source: GOAT-BENCH v21_clean (100/100 blind runs; 116 purified 3D clips + 731 real matches; refereed ACCEPT by Opus 5.6 + GPT-6.3 Astra).",
             fontsize=8.5, color=MUTED)

    plt.subplots_adjust(left=0.265, right=0.965, top=0.835, bottom=0.11)
    out = f"{OUT_DIR}/card2_v21_20model_arena_leaderboard.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print("Saved", out)


if __name__ == "__main__":
    card1_winners_and_goat_votes()
    card2_arena_leaderboard()
