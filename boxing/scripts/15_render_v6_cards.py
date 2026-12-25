#!/usr/bin/env python3
"""
Render 3 House-Brand #FAF8F4 2400x1350 X Cards (_v3.png) for GOAT-BENCH BOXING v6_clean.
Zero em dashes, strict #1 Gold > #2 Slate > #3 Soft hierarchy, exact 106 clips / 54 fights / 829 bouts.
"""
import json
import os
import subprocess
from collections import Counter

ROOT = "."
OUT_DIR = f"{ROOT}/cards"
os.makedirs(OUT_DIR, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SB = json.load(open(f"{ROOT}/results/v6_final_100runs/fitness_scoreboard_v6_clean.json"))
AR = json.load(open(f"{ROOT}/results/v6_final_100runs/goat_bench_boxing_v6_clean_arena_standings.json"))
FLIP = json.load(open(f"{ROOT}/results/unblinded_flip_v6/blind_vs_unblinded_summary.json"))
REF = json.load(open(f"{ROOT}/results/referee_court_v6/referee_court_verdicts_v6.json"))

CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}
LAB_COL = {
    "Anthropic": "#D97706", "OpenAI": "#0F766E", "Google": "#2563EB",
    "xAI": "#334155", "Meta": "#4F46E5", "DeepSeek": "#DC2626",
    "Moonshot": "#B91C1C", "Zhipu": "#991B1B", "Alibaba": "#EA580C",
}
SHORT_NAME = {
    "ali": "Ali", "robinson": "Robinson", "tyson": "Tyson", "mayweather": "Mayweather",
    "pacquiao": "Pacquiao", "leonard": "Leonard", "roy_jones": "Roy Jones",
    "foreman": "Foreman", "duran": "Duran", "joe_louis": "Joe Louis",
}
PICK_COL = {
    "ali": "#0284C7", "robinson": "#D97706", "pacquiao": "#0F766E",
    "foreman": "#DC2626", "mayweather": "#4F46E5", "leonard": "#7C3AED", "tyson": "#1E293B",
}


def render_html(html_str, slug):
    assert "\u2014" not in html_str, f"EM DASH FOUND in {slug}!"
    hp = f"{OUT_DIR}/_{slug}.html"
    pp = f"{OUT_DIR}/{slug}.png"
    with open(hp, "w") as f:
        f.write(html_str)
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1200,675", "--force-device-scale-factor=2", f"--screenshot={pp}", f"file://{hp}"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(f"Rendered {pp} (2400x1350)")
    return pp


def build_card1():
    cons = SB["per_category_consensus"]
    gt7 = SB["axes"]["GT7_frontier_monotonicity"]
    ov = cons["overall_goat"]
    rush = ov["top4_by_mean_rank"]
    ov_top3 = ov["full_order"][:3]

    def podium_card(title, subtitle, ck, rho_val):
        c = cons[ck]
        t3 = c["full_order"][:3]
        return f"""
        <div class="q-card">
          <div class="q-hdr">
            <div><div class="q-title">{title}</div><div class="q-sub">{subtitle}</div></div>
            <div class="q-rho">rho {rho_val:+.2f}</div>
          </div>
          <div class="podium">
            <div class="pod p1"><span class="med m1">#1</span><span class="pname">{t3[0]['display']}</span><span class="prk">avg #{t3[0]['mean_rank']:.2f}</span></div>
            <div class="pod p2"><span class="med m2">#2</span><span class="pname">{t3[1]['display']}</span><span class="prk">avg #{t3[1]['mean_rank']:.2f}</span></div>
            <div class="pod p3"><span class="med m3">#3</span><span class="pname">{t3[2]['display']}</span><span class="prk">avg #{t3[2]['mean_rank']:.2f}</span></div>
          </div>
        </div>"""

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden; background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 26px 36px 20px 36px; display: flex; flex-direction: column; justify-content: space-between;
}}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 29px; font-weight: 800; letter-spacing: -0.025em; margin-top: 6px; line-height: 1.12; }}
.sub {{ font-size: 13.5px; color: #475569; margin-top: 4px; }}
.hero {{
  background: linear-gradient(135deg, #FFFBEB 0%, #FFFFFF 65%);
  border: 2px solid #D97706; border-radius: 14px; padding: 14px 20px;
  display: grid; grid-template-columns: 1.35fr 1fr; gap: 20px; align-items: center; margin-top: 12px;
}}
.h-lbl {{ font-family: "SF Mono", monospace; font-size: 11px; font-weight: 800; color: #B45309; letter-spacing: 0.08em; }}
.h-win {{ font-size: 32px; font-weight: 900; color: #0F172A; margin-top: 2px; }}
.h-meta {{ font-size: 13px; color: #475569; margin-top: 3px; }}
.rush-box {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 14px; }}
.rush-t {{ font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 800; color: #64748B; text-transform: uppercase; margin-bottom: 6px; }}
.rush-list {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; font-size: 13px; font-weight: 700; color: #1E293B; }}
.r-item {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 4px 8px; }}
.r-item.gold {{ background: #FEF3C7; border-color: #F59E0B; color: #92400E; }}
.grid4 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 12px; flex: 1; }}
.q-card {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 13px 16px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 2px 5px rgba(15,23,42,0.03); }}
.q-hdr {{ display: flex; justify-content: space-between; align-items: flex-start; border-bottom: 1px solid #F1F5F9; padding-bottom: 7px; }}
.q-title {{ font-size: 15.5px; font-weight: 800; color: #0F172A; }}
.q-sub {{ font-size: 11.5px; color: #64748B; margin-top: 1px; }}
.q-rho {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 800; background: #ECFDF5; color: #047857; padding: 3px 8px; border-radius: 6px; }}
.podium {{ display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }}
.pod {{ display: flex; align-items: center; justify-content: space-between; padding: 6px 10px; border-radius: 8px; }}
.p1 {{ background: #FEF3C7; border: 1.5px solid #F59E0B; }}
.p2 {{ background: #F1F5F9; border: 1px solid #CBD5E1; }}
.p3 {{ background: #F8FAFC; border: 1px solid #E2E8F0; }}
.med {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 900; width: 28px; }}
.m1 {{ color: #B45309; }} .m2 {{ color: #334155; }} .m3 {{ color: #64748B; }}
.pname {{ flex: 1; font-size: 14px; font-weight: 800; color: #0F172A; }}
.p2 .pname {{ font-weight: 700; color: #1E293B; }}
.p3 .pname {{ font-weight: 600; color: #475569; }}
.prk {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; color: #64748B; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">GOAT-BENCH BOXING v6</span> 20 FRONTIER US &amp; CN MODELS | BLIND 3D/2D MOTION PHYSICS</div>
    <h1>Blind AI crowned {ov_top3[0]['display']} Boxing's GOAT from anonymous motion physics</h1>
    <div class="sub">10 legends stripped to 18 anonymous z-scored 3D/2D pose and quantized pacing metrics (106 clips, 54 fights, 829 bouts, zero names).</div>
  </div>
  <div class="hero">
    <div>
      <div class="h-lbl">BLIND #1 OVERALL GOAT CONSENSUS ({SB['n_runs_ok']} RUNS)</div>
      <div class="h-win">{ov_top3[0]['display']}</div>
      <div class="h-meta">Mean rank #{ov_top3[0]['mean_rank']:.2f} | #2 {ov_top3[1]['display']} (#{ov_top3[1]['mean_rank']:.2f}) | #3 {ov_top3[2]['display']} (#{ov_top3[2]['mean_rank']:.2f})</div>
    </div>
    <div class="rush-box">
      <div class="rush-t">Blind Mount Rushmore (Top 4)</div>
      <div class="rush-list">
        <div class="r-item gold">1. {rush[0]}</div>
        <div class="r-item">2. {rush[1]}</div>
        <div class="r-item">3. {rush[2]}</div>
        <div class="r-item">4. {rush[3]}</div>
      </div>
    </div>
  </div>
  <div class="grid4">
    {podium_card("Footwork & Elusive Defense", "Cadence, range & guard mechanics", "footwork_defense", SB["axes"]["GT3_footwork_defense"]["rho_mean"])}
    {podium_card("Explosive Knockout Power", "Hip yaw torque & quantized stopping rate", "ko_power", SB["axes"]["GT4_ko_power"]["rho_mean"])}
    {podium_card("Hand Speed & Combination Flurry", "Zero-Z-jitter 2D wrist speed & combos", "hand_speed", SB["axes"]["GT5_hand_speed"]["rho_mean"])}
    {podium_card("Ring IQ & Counter-Punching", "Counter ratio, guard asymmetry & pacing", "ring_iq", SB["axes"]["GT6_ring_iq"]["rho_mean"])}
  </div>
  <div class="ftr">
    <span>106 audited 3D clips (54 fights, LOO 0.989) + 829 bouts | 7/7 axes positive | Frontier p = {gt7['tier_spearman_p']:.4f}</span>
    <span>@rpinho_sci | GOAT-BENCH BOXING</span>
  </div>
</body></html>"""
    return render_html(html, "card1_boxing_blind_winners_v3")


def build_card2():
    lab_map = {r["model"]: r["lab"] for r in AR["runs"]}
    rows_sorted = sorted(SB["per_model"].items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
    standings = []
    for rk, (mname, v) in enumerate(rows_sorted, 1):
        lab = lab_map.get(mname, "Other")
        standings.append({"rank": rk, "model": mname, "lab": lab, "region": "CN" if lab in CN_LABS else "US", "score": v["composite_6gt"], "pick": v["modal_goat_pick"]})
    gt7 = SB["axes"]["GT7_frontier_monotonicity"]
    t1_base = gt7["tier1_small_mean"] or 0.35
    top1 = standings[0]
    min_sc = min(0.20, min(s["score"] for s in standings) - 0.04)
    max_sc = max(s["score"] for s in standings) + 0.03

    def bar_pct(val):
        return max(3.0, min(100.0, (val - min_sc) / max(0.05, max_sc - min_sc) * 100.0))

    base_pct = bar_pct(t1_base)

    def row_html(r):
        p_short = SHORT_NAME.get(r["pick"], r["pick"].title())
        pcol = PICK_COL.get(r["pick"], "#475569")
        lcol = LAB_COL.get(r["lab"], "#475569")
        reg_cls = "reg-cn" if r["region"] == "CN" else "reg-us"
        top_cls = "top-row" if r["rank"] <= 3 else ""
        pct = bar_pct(r["score"])
        return f"""
        <div class="m-row {top_cls}">
          <div class="rk">#{r['rank']}</div>
          <div class="m-info"><span class="m-name">{r['model']}</span><span class="reg {reg_cls}">{r['region']}</span></div>
          <div class="track"><div class="rand-line" style="left:{base_pct:.1f}%"></div><div class="fill" style="width:{pct:.1f}%;background:{lcol}"></div></div>
          <div class="sc">{r['score']:+.3f}</div>
          <div class="pick"><span class="p-pill" style="background:{pcol}">{p_short}</span></div>
        </div>"""

    pc = Counter(SHORT_NAME.get(s["pick"], s["pick"]) for s in standings)
    pick_summary = " / ".join(f"{k} {v}" for k, v in pc.most_common(3))

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden; background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 24px 34px 18px 34px; display: flex; flex-direction: column; justify-content: space-between;
}}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 27px; font-weight: 800; letter-spacing: -0.025em; margin-top: 5px; line-height: 1.12; }}
.sub {{ font-size: 13.2px; color: #475569; margin-top: 4px; }}
.badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
.badge-box {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #0F766E; border-radius: 10px; padding: 8px 12px; min-width: 146px; }}
.badge-box.blue {{ border-top-color: #0284C7; }}
.badge-box.amber {{ border-top-color: #D97706; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 18px; font-weight: 800; color: #0F172A; }}
.b-lbl {{ font-size: 9.8px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 2px; white-space: nowrap; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; flex: 1; margin-top: 14px; }}
.panel {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 12px 16px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 0 2px 5px rgba(15,23,42,0.03); }}
.col-hdr {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 86px; gap: 8px; font-family: "SF Mono", monospace; font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; padding: 0 4px 6px 4px; border-bottom: 1px solid #E2E8F0; }}
.m-row {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 86px; align-items: center; gap: 8px; padding: 5px 4px; border-radius: 6px; }}
.top-row {{ background: #FFFBEB; }}
.rk {{ font-family: "SF Mono", monospace; font-size: 13.5px; font-weight: 800; color: #64748B; }}
.top-row .rk {{ color: #B45309; }}
.m-info {{ display: flex; align-items: center; gap: 6px; white-space: nowrap; overflow: hidden; }}
.m-name {{ font-size: 13.3px; font-weight: 700; color: #0F172A; }}
.reg {{ font-family: "SF Mono", monospace; font-size: 9.5px; font-weight: 800; padding: 1px 5px; border-radius: 4px; }}
.reg-us {{ background: #EFF6FF; color: #1D4ED8; }}
.reg-cn {{ background: #FEF2F2; color: #B91C1C; }}
.track {{ height: 16px; background: #F1F5F9; border-radius: 4px; position: relative; }}
.fill {{ height: 100%; border-radius: 4px; opacity: 0.90; }}
.rand-line {{ position: absolute; top: -2px; bottom: -2px; width: 0; border-left: 2px dashed #94A3B8; z-index: 2; }}
.sc {{ font-family: "SF Mono", monospace; font-size: 13.5px; font-weight: 800; text-align: right; color: #0F172A; }}
.pick {{ text-align: right; }}
.p-pill {{ display: inline-block; color: #FFFFFF; font-size: 10.5px; font-weight: 800; padding: 2px 7px; border-radius: 5px; min-width: 76px; text-align: center; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH BOXING v6</span> 20 FRONTIER US &amp; CN MODELS | BLIND 3D/2D MOTION PHYSICS</div>
      <h1>{top1['model']} leads GOAT-BENCH BOXING ({top1['score']:+.3f}) from blind motion physics</h1>
      <div class="sub">Models saw ONLY 18 anonymous z-scored 3D/2D pose + quantized pacing metrics (Boxer A-J, 5 seeds). Dashed line = Tier 1 small mean ({t1_base:+.3f}).</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">{top1['score']:+.3f}</div><div class="b-lbl">#1 {top1['model'].upper()}</div></div>
      <div class="badge-box blue"><div class="b-val" style="font-size:14px;padding-top:3px">{pick_summary}</div><div class="b-lbl">BLIND #1 GOAT PICKS</div></div>
      <div class="badge-box amber"><div class="b-val">p = {gt7['tier_spearman_p']:.4f}</div><div class="b-lbl">FRONTIER SCALING</div></div>
    </div>
  </div>
  <div class="cols">
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>6-GT Composite</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>
      {''.join(row_html(r) for r in standings[:10])}
    </div>
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>6-GT Composite</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>
      {''.join(row_html(r) for r in standings[10:])}
    </div>
  </div>
  <div class="ftr">
    <span>106 audited 3D clips (54 fights) + 829 bouts | {SB['n_runs_ok']}/100 blind runs | 6-Axis {REF['boxer_6axis_composite']:+.3f} | 7-Axis {SB['composite_7axis']:+.3f}</span>
    <span>@rpinho_sci | GOAT-BENCH BOXING</span>
  </div>
</body></html>"""
    return render_html(html, "card2_boxing_20model_arena_leaderboard_v3")


def build_card3():
    boosts = sorted(FLIP["boxer_name_boost"].values(), key=lambda x: x["name_boost_spots"], reverse=True)
    max_abs = max(1.0, max(abs(x["name_boost_spots"]) for x in boosts))

    def boost_row(b):
        val = b["name_boost_spots"]
        pos = val >= 0
        pct = min(100.0, abs(val) / max_abs * 100.0)
        col = "#0F766E" if pos else "#DC2626"
        sign = f"+{val:.2f}" if pos else f"{val:.2f}"
        return f"""
        <div class="b-row">
          <div class="b-name">{b['display']}</div>
          <div class="b-rks">#{b['blind_overall_rank']:.1f} &rarr; #{b['unblinded_overall_rank']:.1f}</div>
          <div class="b-bar-wrap">
            <div class="b-half left">{f'<div class="b-fill neg" style="width:{pct:.1f}%"></div>' if not pos else ''}</div>
            <div class="b-mid"></div>
            <div class="b-half right">{f'<div class="b-fill pos" style="width:{pct:.1f}%"></div>' if pos else ''}</div>
          </div>
          <div class="b-val" style="color:{col}">{sign}</div>
        </div>"""

    top_boost = boosts[0]
    top_drop = boosts[-1]
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden; background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 26px 36px 20px 36px; display: flex; flex-direction: column; justify-content: space-between;
}}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; }}
h1 {{ font-size: 28px; font-weight: 800; letter-spacing: -0.025em; margin-top: 6px; line-height: 1.12; }}
.sub {{ font-size: 13.5px; color: #475569; margin-top: 4px; }}
.kpis {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 12px; }}
.kpi {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #D97706; border-radius: 10px; padding: 10px 14px; }}
.kpi.teal {{ border-top-color: #0F766E; }}
.kpi.red {{ border-top-color: #DC2626; }}
.kv {{ font-family: "SF Mono", monospace; font-size: 18px; font-weight: 800; color: #0F172A; white-space: nowrap; }}
.kl {{ font-size: 11px; font-weight: 700; color: #64748B; text-transform: uppercase; margin-top: 2px; }}
.panel {{ background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 20px; margin-top: 12px; flex: 1; display: flex; flex-direction: column; justify-content: space-between; }}
.p-hdr {{ display: grid; grid-template-columns: 200px 115px 1fr 75px; gap: 12px; font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 700; color: #64748B; text-transform: uppercase; border-bottom: 1px solid #E2E8F0; padding-bottom: 6px; }}
.b-row {{ display: grid; grid-template-columns: 200px 115px 1fr 75px; gap: 12px; align-items: center; padding: 4px 0; }}
.b-name {{ font-size: 14px; font-weight: 700; color: #0F172A; }}
.b-rks {{ font-family: "SF Mono", monospace; font-size: 12px; color: #475569; }}
.b-bar-wrap {{ display: grid; grid-template-columns: 1fr 2px 1fr; align-items: center; height: 18px; background: #F8FAFC; border-radius: 4px; }}
.b-half {{ height: 100%; display: flex; align-items: center; }}
.b-half.left {{ justify-content: flex-end; }}
.b-mid {{ width: 2px; height: 22px; background: #94A3B8; }}
.b-fill {{ height: 14px; border-radius: 3px; }}
.b-fill.pos {{ background: #0F766E; }}
.b-fill.neg {{ background: #DC2626; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 14px; font-weight: 800; text-align: right; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">NAME-FLIP EXPERIMENT v6</span> IDENTICAL 18-FEATURE TABLE | ANONYMOUS VS REAL BOXER NAMES</div>
    <h1>Revealing names flipped {FLIP['n_flipped_goat_pick']}/{FLIP['n_models']} AI models' #1 Boxing GOAT pick</h1>
    <div class="sub">Exact same 18 z-scored features given to all 20 US &amp; CN models twice: blind (Boxer A-J) vs unblinded (real names, 3 shuffled seeds).</div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="kv">{FLIP['n_flipped_goat_pick']}/{FLIP['n_models']} models</div><div class="kl">Flipped #1 Overall GOAT Pick</div></div>
    <div class="kpi teal"><div class="kv">{top_boost['display']} ({top_boost['name_boost_spots']:+.2f})</div><div class="kl">Biggest Name-Induced Boost</div></div>
    <div class="kpi red"><div class="kv">{top_drop['display']} ({top_drop['name_boost_spots']:+.2f})</div><div class="kl">Biggest Drop When Named</div></div>
  </div>
  <div class="panel">
    <div class="p-hdr"><div>Boxing Legend</div><div>Blind &rarr; Named</div><div style="text-align:center">Overall Rank Shift (Spots Gained / Lost When Name Revealed)</div><div style="text-align:right">Shift</div></div>
    {''.join(boost_row(b) for b in boosts)}
  </div>
  <div class="ftr">
    <span>All-5-cat L1 shift: {FLIP['mean_l1_shift_all_5cats']:.2f} vs {REF['blind_vs_blind_baseline']['blind_vs_blind_mean_l1_all_5cats']:.2f} blind-vs-blind noise | Blind {FLIP['composite_7axis_blind']:+.3f} vs Named {FLIP['composite_7axis_unblinded']:+.3f}</span>
    <span>@rpinho_sci | GOAT-BENCH BOXING</span>
  </div>
</body></html>"""
    return render_html(html, "card3_boxing_name_flip_v3")


if __name__ == "__main__":
    build_card1()
    build_card2()
    build_card3()
