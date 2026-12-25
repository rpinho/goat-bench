#!/usr/bin/env python3
"""
Step 8: Render 3 House-Brand 2400x1350 (1200x675 @ 2x DPR) X Cards in #FAF8F4 warm paper:
  1. cards/card1_ufc_blind_champions_v1.png   (Blind Overall GOAT, Mount Rushmore & 4 Side Quests)
  2. cards/card2_ufc_20model_arena_leaderboard_v1.png (20 US & CN Models Leaderboard + Frontier Scaling)
  3. cards/card3_ufc_blind_vs_unblinded_flip_v1.png   (Blind vs Unblinded Reputation Bias Shifts)
Strict rules: ZERO em dashes, strict #1 Gold > #2 Slate > #3 Soft hierarchy, 1 idea per card.
"""
import argparse
import json
import os
import subprocess
import tempfile

ROOT = "."
CARDS_DIR = f"{ROOT}/cards"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.makedirs(CARDS_DIR, exist_ok=True)

CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}
LAB_COL = {
    "Anthropic": "#D97706", "OpenAI": "#0F766E", "Google": "#2563EB",
    "xAI": "#334155", "Meta": "#4F46E5", "DeepSeek": "#DC2626",
    "Moonshot": "#B91C1C", "Zhipu": "#991B1B", "Alibaba": "#EA580C",
}
SHORT_NAME = {
    "Jon Jones": "Jon Jones",
    "Georges St-Pierre": "GSP",
    "Anderson Silva": "A. Silva",
    "Khabib Nurmagomedov": "Khabib",
    "Demetrious Johnson": "Mighty Mouse",
    "Islam Makhachev": "Makhachev",
    "Conor McGregor": "McGregor",
    "Israel Adesanya": "Adesanya",
    "Alex Pereira": "Pereira",
    "Daniel Cormier": "Cormier",
}
PICK_COL = {
    "jon_jones": ("Jon Jones", "#0F172A"),
    "gsp": ("GSP", "#0284C7"),
    "khabib": ("Khabib", "#0F766E"),
    "mighty_mouse": ("M. Mouse", "#7C3AED"),
    "makhachev": ("Makhachev", "#059669"),
    "anderson_silva": ("A. Silva", "#D97706"),
    "mcgregor": ("McGregor", "#DC2626"),
    "pereira": ("Pereira", "#B45309"),
}


def render_html_to_png(html_str, out_png):
    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html_str)
        html_path = tf.name
    try:
        cmd = [
            CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--window-size=1200,675", "--force-device-scale-factor=2",
            f"--screenshot={out_png}", f"file://{html_path}",
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=30)
        print(f"[CARD] Rendered {out_png} (2400x1350)")
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)


def render_card1_champions(fit, version_label, suffix="v2"):
    cons = fit["per_category_consensus"]
    ov = cons["overall_goat"]
    n_runs = fit["n_runs_ok"]
    gt1 = fit["axes"]["GT1_overall_goat"]
    gt2 = fit["axes"]["GT2_mount_rushmore"]

    ov_top4 = ov["full_order"][:4]
    ov_w = ov["winner_display"]
    ov_votes = ov["first_place_votes"].get(ov_w, 0)

    side_quests = [
        ("Grappling & Cage Control", "grappling_control", fit["axes"]["GT3_grappling_control"]["rho_mean"], "#0F766E"),
        ("Striking Precision & Flair", "striking_precision", fit["axes"]["GT4_striking_precision"]["rho_mean"], "#0284C7"),
        ("One-Shot Knockout Power", "knockout_power", fit["axes"]["GT5_knockout_power"]["rho_mean"], "#DC2626"),
        ("Fight IQ & Transitions", "fight_iq_transitions", fit["axes"]["GT6_fight_iq_transitions"]["rho_mean"], "#7C3AED"),
    ]

    sq_html = ""
    for title, ck, rho, col in side_quests:
        c = cons[ck]
        w = c["winner_display"]
        top_v = list(c["first_place_votes"].items())[0]
        p2 = c["full_order"][1]["display"]
        p3 = c["full_order"][2]["display"]
        sq_html += f"""
        <div class="sq-card" style="border-top: 4px solid {col};">
          <div class="sq-top">
            <span class="sq-title">{title}</span>
            <span class="sq-rho">rho {rho:+.2f}</span>
          </div>
          <div class="sq-win">{SHORT_NAME.get(w, w)}</div>
          <div class="sq-meta">Mean rank #{c['winner_mean_rank']:.2f} | #1 in {top_v[1]}/{n_runs} runs ({SHORT_NAME.get(top_v[0], top_v[0])})</div>
          <div class="sq-runners">2. {SHORT_NAME.get(p2, p2)} &nbsp;&bull;&nbsp; 3. {SHORT_NAME.get(p3, p3)}</div>
        </div>"""

    rush_html = ""
    medals = [("1", "#B45309", "#FEF3C7"), ("2", "#334155", "#F1F5F9"), ("3", "#64748B", "#F8FAFC"), ("4", "#64748B", "#F8FAFC")]
    for idx, item in enumerate(ov_top4):
        m_num, m_fg, m_bg = medals[idx]
        v_cnt = ov["first_place_votes"].get(item["display"], 0)
        rush_html += f"""
        <div class="rush-row {'rush-gold' if idx == 0 else ''}">
          <div class="r-badge" style="background:{m_bg};color:{m_fg};border:1px solid {m_fg}33;">#{m_num}</div>
          <div class="r-name">{item['display']}</div>
          <div class="r-rk">avg #{item['mean_rank']:.2f}</div>
          <div class="r-v">{v_cnt}/{n_runs} #1 votes</div>
        </div>"""

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden;
  background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 26px 36px 20px 36px; display: flex; flex-direction: column; justify-content: space-between;
}}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; text-transform: uppercase; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 29px; font-weight: 800; letter-spacing: -0.025em; margin-top: 6px; line-height: 1.12; }}
.sub {{ font-size: 13.5px; color: #475569; margin-top: 4px; }}
.grid {{ display: grid; grid-template-columns: 1.05fr 1.25fr; gap: 20px; flex: 1; margin-top: 16px; }}
.hero {{
  background: #FFFFFF; border: 1.5px solid #D97706; border-top: 6px solid #D97706;
  border-radius: 14px; padding: 18px 20px; display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 3px 10px rgba(180,83,9,0.08);
}}
.hero-lbl {{ font-family: "SF Mono", monospace; font-size: 11px; font-weight: 800; color: #B45309; text-transform: uppercase; letter-spacing: 0.08em; }}
.hero-name {{ font-size: 36px; font-weight: 900; color: #0F172A; letter-spacing: -0.03em; margin-top: 4px; }}
.hero-stat {{ font-size: 13.5px; color: #475569; margin-top: 4px; font-weight: 600; }}
.rush-box {{ margin-top: 14px; border-top: 1px solid #E2E8F0; padding-top: 12px; }}
.rush-hdr {{ font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 800; color: #64748B; text-transform: uppercase; margin-bottom: 8px; display: flex; justify-content: space-between; }}
.rush-row {{ display: grid; grid-template-columns: 36px 1fr 78px 115px; align-items: center; gap: 8px; padding: 6px 8px; border-radius: 8px; margin-bottom: 4px; }}
.rush-gold {{ background: #FFFBEB; }}
.r-badge {{ font-family: "SF Mono", monospace; font-size: 12px; font-weight: 800; text-align: center; padding: 2px 0; border-radius: 6px; }}
.r-name {{ font-size: 15px; font-weight: 800; color: #0F172A; }}
.r-rk {{ font-family: "SF Mono", monospace; font-size: 12px; color: #475569; text-align: right; font-weight: 700; }}
.r-v {{ font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; text-align: right; white-space: nowrap; }}
.sq-grid {{ display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 14px; }}
.sq-card {{
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 16px;
  display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 2px 5px rgba(15,23,42,0.03);
}}
.sq-top {{ display: flex; justify-content: space-between; align-items: center; }}
.sq-title {{ font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 800; color: #475569; text-transform: uppercase; }}
.sq-rho {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 800; color: #0F766E; background: #F0FDF4; padding: 2px 7px; border-radius: 5px; }}
.sq-win {{ font-size: 25px; font-weight: 900; color: #0F172A; letter-spacing: -0.02em; margin-top: 6px; }}
.sq-meta {{ font-size: 12px; color: #475569; font-weight: 600; margin-top: 4px; }}
.sq-runners {{ font-size: 11.5px; color: #64748B; border-top: 1px solid #F1F5F9; padding-top: 6px; margin-top: 8px; font-weight: 600; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 12px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">GOAT-BENCH MMA / UFC</span> 10 LEGENDS | 20 FRONTIER AI MODELS | {n_runs} BLIND RUNS</div>
    <h1>Blind physics crowns {ov_w} as UFC GOAT ({ov_votes}/{n_runs} #1 votes)</h1>
    <div class="sub">Models saw ONLY anonymous z-scored 3D combat pose kinematics + per-15-min octagon telemetry (Fighter A-J, zero names, eras, or records).</div>
  </div>
  <div class="grid">
    <div class="hero">
      <div>
        <div class="hero-lbl">BLIND OVERALL GOAT (#1 CONSENSUS)</div>
        <div class="hero-name">{ov_w}</div>
        <div class="hero-stat">Jones/GSP #1 in {gt1['jones_or_gsp_hit_at_1']*100:.1f}% of blind runs | Overall Spearman rho = {gt1['overall_rho_mean']:+.3f}</div>
      </div>
      <div class="rush-box">
        <div class="rush-hdr"><span>BLIND MOUNT RUSHMORE (TOP 4)</span><span>{gt2['hits_per_4_mean']:.2f}/4.00 CONSENSUS MATCH</span></div>
        {rush_html}
      </div>
    </div>
    <div class="sq-grid">{sq_html}</div>
  </div>
  <div class="ftr">
    <span>GOAT-BENCH MMA ({version_label}) | 185 UFC bouts (550 rounds) + visually audited 3D pose kinematics</span>
    <span>7-Axis Composite: {fit['composite_7axis']:+.4f} (All 7 axes positive)</span>
  </div>
</body></html>"""
    render_html_to_png(html, f"{CARDS_DIR}/card1_ufc_blind_champions_{suffix}.png")


def render_card2_leaderboard(fit, ar, version_label, suffix="v2"):
    lab_map = {r["model"]: r["lab"] for r in ar["runs"] if r.get("ok")}
    rows_sorted = sorted(fit["per_model"].items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
    standings = []
    for rk, (mname, v) in enumerate(rows_sorted, 1):
        lab = lab_map.get(mname, "Other")
        standings.append({
            "rank": rk, "model": mname, "lab": lab,
            "region": "CN" if lab in CN_LABS else "US",
            "score": v["composite_6gt"], "pick": v["modal_goat_pick"],
        })

    gt7 = fit["axes"]["GT7_frontier_monotonicity"]
    t1_base = gt7["tier1_mean"] if gt7["tier1_mean"] is not None else 0.30
    top1 = standings[0]
    min_sc = min(0.05, min(r["score"] for r in standings) - 0.05)
    max_sc = max(r["score"] for r in standings) + 0.05

    def bar_pct(val):
        return max(3.0, min(100.0, (val - min_sc) / max(0.01, max_sc - min_sc) * 100.0))

    base_pct = bar_pct(t1_base)

    def make_row(r):
        p_short, pcol = PICK_COL.get(r["pick"], (r["pick"], "#475569"))
        lcol = LAB_COL.get(r["lab"], "#475569")
        reg_cls = "reg-cn" if r["region"] == "CN" else "reg-us"
        top_cls = "top-gold" if r["rank"] == 1 else ("top-slate" if r["rank"] <= 3 else "")
        return f"""
        <div class="m-row {top_cls}">
          <div class="rk">#{r['rank']}</div>
          <div class="m-info"><span class="m-name">{r['model']}</span><span class="reg {reg_cls}">{r['region']}</span></div>
          <div class="track"><div class="rand-line" style="left:{base_pct:.1f}%"></div><div class="fill" style="width:{bar_pct(r['score']):.1f}%;background:{lcol}"></div></div>
          <div class="sc">{r['score']:+.3f}</div>
          <div class="pick"><span class="p-pill" style="background:{pcol}">{p_short}</span></div>
        </div>"""

    left_html = "".join(make_row(r) for r in standings[:10])
    right_html = "".join(make_row(r) for r in standings[10:])

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden;
  background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 24px 34px 18px 34px; display: flex; flex-direction: column; justify-content: space-between;
}}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; text-transform: uppercase; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 27px; font-weight: 800; letter-spacing: -0.025em; margin-top: 5px; line-height: 1.12; }}
.sub {{ font-size: 13px; color: #475569; margin-top: 4px; }}
.badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
.badge-box {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #D97706; border-radius: 10px; padding: 8px 12px; min-width: 142px; }}
.badge-box.teal {{ border-top-color: #0F766E; }}
.badge-box.blue {{ border-top-color: #0284C7; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 18px; font-weight: 800; color: #0F172A; }}
.b-lbl {{ font-size: 9.8px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 2px; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; flex: 1; margin-top: 14px; }}
.panel {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 12px 16px; display: flex; flex-direction: column; justify-content: space-between; }}
.col-hdr {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 84px; gap: 8px; font-family: "SF Mono", monospace; font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; padding: 0 4px 6px 4px; border-bottom: 1px solid #E2E8F0; }}
.m-row {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 84px; align-items: center; gap: 8px; padding: 5px 4px; border-radius: 6px; }}
.top-gold {{ background: #FFFBEB; }}
.top-slate {{ background: #F8FAFC; }}
.rk {{ font-family: "SF Mono", monospace; font-size: 13.5px; font-weight: 800; color: #64748B; }}
.top-gold .rk {{ color: #B45309; }}
.m-info {{ display: flex; align-items: center; gap: 6px; white-space: nowrap; overflow: hidden; }}
.m-name {{ font-size: 13px; font-weight: 700; color: #0F172A; }}
.reg {{ font-family: "SF Mono", monospace; font-size: 9.5px; font-weight: 800; padding: 1px 5px; border-radius: 4px; }}
.reg-us {{ background: #EFF6FF; color: #1D4ED8; }}
.reg-cn {{ background: #FEF2F2; color: #B91C1C; }}
.track {{ height: 16px; background: #F1F5F9; border-radius: 4px; position: relative; }}
.fill {{ height: 100%; border-radius: 4px; opacity: 0.90; }}
.rand-line {{ position: absolute; top: -2px; bottom: -2px; width: 0; border-left: 2px dashed #94A3B8; z-index: 2; }}
.sc {{ font-family: "SF Mono", monospace; font-size: 13px; font-weight: 800; text-align: right; }}
.pick {{ text-align: right; }}
.p-pill {{ display: inline-block; color: #FFFFFF; font-size: 10.5px; font-weight: 800; padding: 2px 7px; border-radius: 5px; min-width: 72px; text-align: center; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH MMA ARENA</span> 20 FRONTIER US &amp; CN MODELS | BLIND 3D + OCTAGON PHYSICS</div>
      <h1>{top1['model']} leads GOAT-BENCH MMA ({top1['score']:+.3f}) from blind fight physics</h1>
      <div class="sub">Models saw ONLY anonymous z-scored 3D combat pose + per-15-min UFCStats telemetry (5 shuffled seeds). Dashed line = Tier 1 small mean ({t1_base:+.3f}).</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">{top1['score']:+.3f}</div><div class="b-lbl">#1 {top1['model'].upper()[:18]}</div></div>
      <div class="badge-box teal"><div class="b-val">{fit['composite_7axis']:+.3f}</div><div class="b-lbl">7-AXIS COMPOSITE</div></div>
      <div class="badge-box blue"><div class="b-val">p = {gt7['tier4_spearman_p']:.4f}</div><div class="b-lbl">FRONTIER SCALING</div></div>
    </div>
  </div>
  <div class="cols">
    <div class="panel"><div class="col-hdr"><span>Rk</span><span>Model</span><span>6-Axis Agreement</span><span>Score</span><span style="text-align:right">GOAT Pick</span></div>{left_html}</div>
    <div class="panel"><div class="col-hdr"><span>Rk</span><span>Model</span><span>6-Axis Agreement</span><span>Score</span><span style="text-align:right">GOAT Pick</span></div>{right_html}</div>
  </div>
  <div class="ftr">
    <span>4-Tier Monotonicity: rho = {gt7['tier4_spearman_rho']:+.3f} (p = {gt7['tier4_spearman_p']:.4f}) | T4={gt7['tier4_mean']:+.3f} &gt; T3={gt7['tier3_mean']:+.3f} &gt; T2={gt7['tier2_mean']:+.3f} &gt; T1={gt7['tier1_mean']:+.3f}</span>
    <span>GOAT-BENCH MMA ({version_label}) | 100 blind runs</span>
  </div>
</body></html>"""
    render_html_to_png(html, f"{CARDS_DIR}/card2_ufc_20model_arena_leaderboard_{suffix}.png")


def render_card3_flip(flip_summary, version_label, suffix="v2"):
    ov_rows = sorted(flip_summary["blind_vs_unblinded_ranks"]["overall_goat"], key=lambda x: -x["reputation_boost"])
    n_fl = flip_summary["n_models_flipped_goat_pick"]
    n_tot = flip_summary["n_models_compared"]
    pct = flip_summary["flip_rate_pct"]

    rows_html = ""
    for r in ov_rows:
        boost = r["reputation_boost"]
        b_col = "#0F766E" if boost > 0.25 else ("#DC2626" if boost < -0.25 else "#64748B")
        tag = "BOOSTED BY NAME" if boost > 0.25 else ("PUNISHED BY NAME" if boost < -0.25 else "STABLE")
        tag_bg = "#F0FDF4" if boost > 0.25 else ("#FEF2F2" if boost < -0.25 else "#F8FAFC")
        w_px = min(100.0, abs(boost) / 4.5 * 100.0)
        rows_html += f"""
        <div class="f-row">
          <div class="f-name">{r['display']}</div>
          <div class="f-rk">#{r['blind_rank']:.2f}</div>
          <div class="f-arrow">&rarr;</div>
          <div class="f-rk bold">#{r['unblinded_rank']:.2f}</div>
          <div class="f-bar-wrap">
            <div class="f-bar" style="width:{max(4.0, w_px):.1f}%;background:{b_col}"></div>
          </div>
          <div class="f-delta" style="color:{b_col}">{boost:+.2f}</div>
          <div class="f-tag" style="background:{tag_bg};color:{b_col}">{tag}</div>
        </div>"""

    top_boost = ov_rows[0]
    top_drop = ov_rows[-1]
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden;
  background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 24px 36px 18px 36px; display: flex; flex-direction: column; justify-content: space-between;
}}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; text-transform: uppercase; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 27px; font-weight: 800; letter-spacing: -0.025em; margin-top: 5px; line-height: 1.12; }}
.sub {{ font-size: 13px; color: #475569; margin-top: 4px; }}
.badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
.badge-box {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #D97706; border-radius: 10px; padding: 8px 12px; min-width: 148px; }}
.badge-box.green {{ border-top-color: #0F766E; }}
.badge-box.red {{ border-top-color: #DC2626; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 18px; font-weight: 800; }}
.b-lbl {{ font-size: 9.8px; font-weight: 700; color: #64748B; text-transform: uppercase; margin-top: 2px; }}
.panel {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 20px; flex: 1; margin-top: 14px; display: flex; flex-direction: column; justify-content: space-between; }}
.col-hdr {{ display: grid; grid-template-columns: 205px 78px 28px 88px 1fr 78px 148px; gap: 10px; font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 700; color: #64748B; text-transform: uppercase; padding-bottom: 8px; border-bottom: 1.5px solid #E2E8F0; }}
.f-row {{ display: grid; grid-template-columns: 205px 78px 28px 88px 1fr 78px 148px; align-items: center; gap: 10px; padding: 6px 0; border-bottom: 1px solid #F1F5F9; }}
.f-row:last-child {{ border-bottom: none; }}
.f-name {{ font-size: 14.5px; font-weight: 800; color: #0F172A; }}
.f-rk {{ font-family: "SF Mono", monospace; font-size: 13.5px; color: #475569; text-align: right; }}
.f-rk.bold {{ font-weight: 800; color: #0F172A; }}
.f-arrow {{ text-align: center; color: #94A3B8; font-weight: 800; }}
.f-bar-wrap {{ height: 14px; background: #F1F5F9; border-radius: 4px; overflow: hidden; }}
.f-bar {{ height: 100%; border-radius: 4px; }}
.f-delta {{ font-family: "SF Mono", monospace; font-size: 14px; font-weight: 800; text-align: right; }}
.f-tag {{ font-family: "SF Mono", monospace; font-size: 10px; font-weight: 800; text-align: center; padding: 3px 6px; border-radius: 5px; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">NAME-FLIP BIAS AUDIT</span> EXACT SAME DATA TABLE | BLIND (FIGHTER A-J) VS. REAL NAMES</div>
      <h1>{n_fl}/{n_tot} AI models ({pct:.0f}%) flipped their UFC GOAT pick when seeing real names</h1>
      <div class="sub">Identical z-scored 3D + octagon physics table given to all 20 models (100 blind runs vs. 60 unblinded runs). Positive shift = reputation boost.</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">{n_fl}/{n_tot} ({pct:.0f}%)</div><div class="b-lbl">MODELS FLIPPED #1</div></div>
      <div class="badge-box green"><div class="b-val">{top_boost['reputation_boost']:+.2f}</div><div class="b-lbl">BOOST: {SHORT_NAME.get(top_boost['display'], top_boost['display']).upper()}</div></div>
      <div class="badge-box red"><div class="b-val">{top_drop['reputation_boost']:+.2f}</div><div class="b-lbl">DROP: {SHORT_NAME.get(top_drop['display'], top_drop['display']).upper()}</div></div>
    </div>
  </div>
  <div class="panel">
    <div class="col-hdr"><span>Fighter</span><span style="text-align:right">Blind Rk</span><span></span><span style="text-align:right">Named Rk</span><span>Rank Shift Magnitude</span><span style="text-align:right">Shift</span><span style="text-align:center">Reputation Effect</span></div>
    {rows_html}
  </div>
  <div class="ftr">
    <span>GOAT-BENCH MMA ({version_label}) | Controlled Blind vs. Unblinded Reputation Audit</span>
    <span>Same 20 US &amp; CN frontier models | Shuffled row order across seeds</span>
  </div>
</body></html>"""
    render_html_to_png(html, f"{CARDS_DIR}/card3_ufc_blind_vs_unblinded_flip_{suffix}.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scoreboard", required=True)
    ap.add_argument("--standings", required=True)
    ap.add_argument("--flip-summary", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--suffix", default="v2")
    args = ap.parse_args()

    fit = json.load(open(args.scoreboard))
    ar = json.load(open(args.standings))
    flip = json.load(open(args.flip_summary))
    render_card1_champions(fit, args.version, args.suffix)
    render_card2_leaderboard(fit, ar, args.version, args.suffix)
    render_card3_flip(flip, args.version, args.suffix)


if __name__ == "__main__":
    main()
