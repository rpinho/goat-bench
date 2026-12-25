#!/usr/bin/env python3
"""
Render 4 signature GOAT-BENCH NBA House-Brand X Cards (2400x1350, #FAF8F4 warm paper,
zero em dashes, strict #1 Gold > #2 Slate > #3 Soft hierarchy):
  1. cards/card1a_nba_goat_verdict_v1.png
  2. cards/card1b_nba_side_quests_v1.png
  3. cards/card2_nba_20model_leaderboard_v1.png
  4. cards/card3_nba_blind_vs_unblinded_flip_v1.png
"""
import argparse
import json
import os
import subprocess

ROOT = "."
OUT_DIR = f"{ROOT}/cards"
os.makedirs(OUT_DIR, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CN_LABS = {"DeepSeek", "Moonshot", "Zhipu", "Alibaba"}
LAB_COL = {
    "Anthropic": "#D97706",
    "OpenAI": "#0F766E",
    "Google": "#2563EB",
    "xAI": "#334155",
    "Meta": "#4F46E5",
    "DeepSeek": "#DC2626",
    "Moonshot": "#B91C1C",
    "Zhipu": "#991B1B",
    "Alibaba": "#EA580C",
}

PLAYER_COL = {
    "mj": ("MJ", "#B45309"),
    "lebron": ("LeBron", "#0F766E"),
    "kareem": ("Kareem", "#7C3AED"),
    "magic": ("Magic", "#6D28D9"),
    "bird": ("Bird", "#15803D"),
    "kobe": ("Kobe", "#9333EA"),
    "curry": ("Curry", "#1D4ED8"),
    "shaq": ("Shaq", "#0369A1"),
    "duncan": ("Duncan", "#334155"),
    "wilt": ("Wilt", "#475569"),
}


def render_png(html_str, slug):
    assert "\u2014" not in html_str, f"EM DASH FOUND in {slug}!"
    html_path = f"{OUT_DIR}/_{slug}.html"
    png_path = f"{OUT_DIR}/{slug}.png"
    with open(html_path, "w") as f:
        f.write(html_str)
    subprocess.run(
        [
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--window-size=1200,675", "--force-device-scale-factor=2",
            f"--screenshot={png_path}", f"file://{html_path}",
        ],
        check=True, capture_output=True,
    )
    print(f"Rendered 2400x1350 -> {png_path} ({os.path.getsize(png_path)//1024} KB)")
    return png_path


def render_card1a(fit, ar, n_clips, n_vids, suffix="v1"):
    lab_map = {s["model"]: s["lab"] for s in ar["standings"]}
    ranked = sorted(fit["per_model"].items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
    by_pick = {}
    for m, v in ranked:
        by_pick.setdefault(v["modal_goat_pick"], []).append((m, v["modal_goat_pick_votes"], lab_map.get(m, "Other")))
    sorted_picks = sorted(by_pick.items(), key=lambda kv: len(kv[1]), reverse=True)
    p1_key, p1_list = sorted_picks[0]
    p2_key, p2_list = sorted_picks[1] if len(sorted_picks) > 1 else ("lebron", [])
    p3_items = []
    for k, lst in sorted_picks[2:]:
        for m, vt, lab in lst:
            p3_items.append((m, f"{PLAYER_COL.get(k, (k,''))[0]} ({vt})", lab))

    ov_cons = fit["per_category_consensus"]["overall_goat"]
    full_names = {x["player"]: x["display"] for x in ov_cons["full_order"]}
    rk_map = {x["player"]: x["mean_rank"] for x in ov_cons["full_order"]}

    def chip(m, vt, lab, col):
        dot = LAB_COL.get(lab, col)
        reg = "CN" if lab in CN_LABS else "US"
        rcls = "reg-cn" if reg == "CN" else "reg-us"
        return f'<div class="chip"><span class="cl"><span class="dot" style="background:{dot}"></span><span class="mn">{m}</span><span class="reg {rcls}">{reg}</span></span><span class="vt" style="color:{col}">{vt}</span></div>'

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1200px; height:675px; overflow:hidden; background:#FAF8F4; color:#0F172A; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif; padding:26px 34px 20px 34px; display:flex; flex-direction:column; justify-content:space-between; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11.5px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:10px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:11px; }}
h1 {{ font-size:29px; font-weight:800; letter-spacing:-0.025em; margin-top:6px; line-height:1.12; }}
.sub {{ font-size:13.5px; color:#475569; margin-top:4px; }}
.grid {{ display:grid; grid-template-columns:1.25fr 0.92fr 0.83fr; gap:16px; flex:1; margin-top:16px; }}
.card {{ background:#FFFFFF; border:1.5px solid #E2E8F0; border-radius:14px; padding:16px 18px; display:flex; flex-direction:column; }}
.gold {{ border-top:6px solid #D97706; background:linear-gradient(180deg,#FFFBEB 0%,#FFFFFF 26%); box-shadow:0 6px 18px rgba(217,119,6,0.10); }}
.slate {{ border-top:5px solid #334155; }}
.soft {{ border-top:4px solid #94A3B8; background:#FCFBF8; }}
.rank-tag {{ font-family:"SF Mono",monospace; font-size:11px; font-weight:800; letter-spacing:0.06em; text-transform:uppercase; }}
.gold .rank-tag {{ color:#B45309; }}
.slate .rank-tag {{ color:#334155; }}
.soft .rank-tag {{ color:#64748B; }}
.hero-nm {{ font-size:28px; font-weight:900; letter-spacing:-0.02em; margin-top:4px; }}
.slate .hero-nm {{ font-size:23px; }}
.soft .hero-nm {{ font-size:20px; color:#334155; }}
.big-num {{ font-family:"SF Mono",monospace; font-size:36px; font-weight:900; margin-top:4px; }}
.gold .big-num {{ color:#B45309; }}
.slate .big-num {{ font-size:28px; color:#0F172A; }}
.soft .big-num {{ font-size:24px; color:#475569; }}
.meta {{ font-size:12px; color:#64748B; margin-bottom:10px; }}
.chips {{ display:flex; flex-direction:column; gap:5px; overflow:hidden; }}
.chip {{ display:flex; justify-content:space-between; align-items:center; background:#F8FAFC; border:1px solid #E2E8F0; border-radius:7px; padding:4px 9px; font-size:12px; }}
.gold .chip {{ background:#FFFFFF; border-color:#FDE68A; }}
.cl {{ display:flex; align-items:center; gap:6px; }}
.dot {{ width:8px; height:8px; border-radius:50%; flex-shrink:0; }}
.mn {{ font-weight:700; color:#0F172A; }}
.reg {{ font-family:"SF Mono",monospace; font-size:9.5px; font-weight:800; padding:1px 4px; border-radius:4px; }}
.reg-us {{ background:#EFF6FF; color:#1D4ED8; }}
.reg-cn {{ background:#FEF2F2; color:#B91C1C; }}
.vt {{ font-family:"SF Mono",monospace; font-size:11.5px; font-weight:800; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:11px; color:#64748B; margin-top:12px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">GOAT-BENCH NBA</span> BLIND OVERALL GOAT VERDICT | 20 FRONTIER US &amp; CN MODELS</div>
    <h1>Blind physics crowns {full_names[p1_key]} as the NBA GOAT ({len(p1_list)} of 20 models)</h1>
    <div class="sub">Models saw ONLY anonymous z-scored 3D kinematics + pace-normalized court physics (Player A-J, 5 shuffled seeds, zero names or career totals).</div>
  </div>
  <div class="grid">
    <div class="card gold">
      <div class="rank-tag">#1 BLIND CONSENSUS GOAT</div>
      <div class="hero-nm">{full_names[p1_key]}</div>
      <div class="big-num">{len(p1_list)} / 20 models</div>
      <div class="meta">Mean blind rank #{rk_map[p1_key]:.2f} | Overall rho {fit['axes']['GT1_overall_goat']['overall_rho_mean']:+.3f}</div>
      <div class="chips">{''.join(chip(m, vt, lab, '#B45309') for m, vt, lab in p1_list[:11])}</div>
    </div>
    <div class="card slate">
      <div class="rank-tag">#2 RUNNER-UP</div>
      <div class="hero-nm">{full_names.get(p2_key, p2_key)}</div>
      <div class="big-num">{len(p2_list)} / 20 models</div>
      <div class="meta">Mean blind rank #{rk_map.get(p2_key, 2.0):.2f} | Mount Rushmore {fit['axes']['GT2_mount_rushmore']['hits_per_4_mean']:.2f}/4.00</div>
      <div class="chips">{''.join(chip(m, vt, lab, '#334155') for m, vt, lab in p2_list[:10])}</div>
    </div>
    <div class="card soft">
      <div class="rank-tag">#3 OTHER PICKS</div>
      <div class="hero-nm">Remaining Models</div>
      <div class="big-num">{len(p3_items)} / 20 models</div>
      <div class="meta">Consensus Top 4: {', '.join(ov_cons['top4_by_mean_rank'][:4])}</div>
      <div class="chips">{''.join(chip(m, vt, lab, '#64748B') for m, vt, lab in p3_items[:10])}</div>
    </div>
  </div>
  <div class="ftr">
    <span>{n_clips} verified 3D clips ({n_vids} videos) + 322 NBA seasons | {fit['n_runs_ok']}/100 blind runs | Refereed ACCEPT (Opus 5.6 + Astra 6.3)</span>
    <span>@rpinho_sci | GOAT-BENCH NBA</span>
  </div>
</body></html>"""
    return render_png(html, f"card1a_nba_goat_verdict_{suffix}")


def render_card1b(fit, n_clips, n_vids, suffix="v1"):
    quests = [
        ("shooting_gravity", "SHOOTING & GRAVITY", "GT3_shooting_gravity", "#1D4ED8"),
        ("airborne_athleticism", "AIRBORNE RIM PHYSICS", "GT4_airborne_athleticism", "#B45309"),
        ("post_paint_power", "POST POWER & PAINT", "GT5_post_paint_power", "#0F766E"),
        ("playmaking_vision", "PLAYMAKING & VISION", "GT6_playmaking_vision", "#7C3AED"),
    ]
    panels = []
    for ck, title, ax_key, col in quests:
        c = fit["per_category_consensus"][ck]
        rho = fit["axes"][ax_key]["rho_mean"]
        top3 = c["full_order"][:3]
        votes = c["first_place_votes"].get(c["winner_display"], 0)
        rows = []
        for idx, item in enumerate(top3, 1):
            cls = "r1" if idx == 1 else ("r2" if idx == 2 else "r3")
            rows.append(f'<div class="qr {cls}"><span class="qrk">#{idx}</span><span class="qnm">{item["display"]}</span><span class="qsc">avg #{item["mean_rank"]:.2f}</span></div>')
        panels.append(f"""
        <div class="qcard" style="border-top:5px solid {col}">
          <div class="qhdr"><span class="qtag" style="color:{col}">{title}</span><span class="qrho">rho = {rho:+.3f}</span></div>
          <div class="qwin">{c['winner_display']}</div>
          <div class="qsub">Blind #1 in {votes}/{fit['n_runs_ok']} runs (Consensus GT: {c['gt_winner_display']})</div>
          <div class="qrows">{''.join(rows)}</div>
        </div>""")

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1200px; height:675px; overflow:hidden; background:#FAF8F4; color:#0F172A; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif; padding:26px 34px 20px 34px; display:flex; flex-direction:column; justify-content:space-between; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11.5px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:10px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:11px; }}
h1 {{ font-size:28px; font-weight:800; letter-spacing:-0.025em; margin-top:6px; }}
.sub {{ font-size:13.5px; color:#475569; margin-top:4px; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:16px; flex:1; margin-top:16px; }}
.qcard {{ background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px; padding:16px 20px; display:flex; flex-direction:column; justify-content:space-between; }}
.qhdr {{ display:flex; justify-content:space-between; align-items:center; font-family:"SF Mono",monospace; font-size:11.5px; font-weight:800; letter-spacing:0.06em; }}
.qrho {{ background:#F1F5F9; color:#0F172A; padding:3px 8px; border-radius:5px; }}
.qwin {{ font-size:27px; font-weight:900; letter-spacing:-0.02em; margin-top:2px; }}
.qsub {{ font-size:12.5px; color:#64748B; margin-bottom:8px; }}
.qrows {{ display:flex; flex-direction:column; gap:6px; }}
.qr {{ display:flex; align-items:center; justify-content:space-between; padding:6px 10px; border-radius:8px; font-size:13.5px; }}
.r1 {{ background:#FFFBEB; border:1px solid #FDE68A; font-weight:800; }}
.r2 {{ background:#F8FAFC; border:1px solid #E2E8F0; font-weight:700; color:#334155; }}
.r3 {{ background:#FCFBF8; border:1px solid #F1F5F9; font-weight:600; color:#64748B; }}
.qrk {{ font-family:"SF Mono",monospace; width:30px; }}
.qnm {{ flex:1; }}
.qsc {{ font-family:"SF Mono",monospace; font-size:12px; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:11px; color:#64748B; margin-top:12px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">GOAT-BENCH NBA</span> THE 4 BLIND SIDE-QUEST WINNERS | ZERO NAMES, PURE PHYSICS</div>
    <h1>Blind AI models nail 3 of 4 NBA side quests from anonymous physics</h1>
    <div class="sub">Each panel shows the 20-model x 5-seed blind consensus winner and Spearman correlation against NBA historical consensus.</div>
  </div>
  <div class="grid">{''.join(panels)}</div>
  <div class="ftr">
    <span>{n_clips} verified 3D clips ({n_vids} videos) + 322 NBA seasons | Composite 7-axis: {fit['composite_7axis']:+.4f}</span>
    <span>@rpinho_sci | GOAT-BENCH NBA</span>
  </div>
</body></html>"""
    return render_png(html, f"card1b_nba_side_quests_{suffix}")


def render_card2(fit, ar, n_clips, n_vids, suffix="v1"):
    lab_map = {s["model"]: s["lab"] for s in ar["standings"]}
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
    t1_base = gt7["tier1_small_mean"] or 0.30
    top1 = standings[0]
    min_sc = min(0.20, min(r["score"] for r in standings) - 0.05)
    max_sc = max(r["score"] for r in standings) + 0.04

    def bar_pct(val):
        return max(3.0, min(100.0, (val - min_sc) / max(0.05, max_sc - min_sc) * 100.0))

    base_pct = bar_pct(t1_base)

    def make_row(r):
        p_short, pcol = PLAYER_COL.get(r["pick"], (r["pick"].title(), "#475569"))
        lcol = LAB_COL.get(r["lab"], "#475569")
        rcls = "reg-cn" if r["region"] == "CN" else "reg-us"
        tcls = "top-row" if r["rank"] <= 3 else ""
        return f"""
        <div class="m-row {tcls}">
          <div class="rk">#{r['rank']}</div>
          <div class="m-info"><span class="m-name">{r['model']}</span><span class="reg {rcls}">{r['region']}</span></div>
          <div class="track"><div class="rand-line" style="left:{base_pct:.1f}%"></div><div class="fill" style="width:{bar_pct(r['score']):.1f}%;background:{lcol}"></div></div>
          <div class="sc">{r['score']:+.3f}</div>
          <div class="pick"><span class="p-pill" style="background:{pcol}">{p_short}</span></div>
        </div>"""

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1200px; height:675px; overflow:hidden; background:#FAF8F4; color:#0F172A; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif; padding:24px 34px 18px 34px; display:flex; flex-direction:column; justify-content:space-between; }}
.hdr {{ display:flex; justify-content:space-between; align-items:flex-start; gap:18px; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11.5px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:10px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:11px; }}
h1 {{ font-size:23.5px; font-weight:800; letter-spacing:-0.025em; margin-top:5px; line-height:1.12; }}
.sub {{ font-size:13px; color:#475569; margin-top:4px; }}
.badges {{ display:flex; gap:10px; flex-shrink:0; }}
.badge-box {{ background:#FFFFFF; border:1.5px solid #E2E8F0; border-top:4px solid #0F766E; border-radius:10px; padding:8px 12px; min-width:138px; }}
.badge-box.amber {{ border-top-color:#D97706; }}
.b-val {{ font-family:"SF Mono",monospace; font-size:18px; font-weight:800; }}
.b-lbl {{ font-size:9.8px; font-weight:700; color:#64748B; text-transform:uppercase; margin-top:2px; }}
.cols {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; flex:1; margin-top:14px; }}
.panel {{ background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:12px 16px; display:flex; flex-direction:column; justify-content:space-between; }}
.col-hdr {{ display:grid; grid-template-columns:32px 180px 1fr 56px 76px; gap:8px; font-family:"SF Mono",monospace; font-size:10px; font-weight:700; color:#64748B; text-transform:uppercase; padding:0 4px 6px 4px; border-bottom:1px solid #E2E8F0; }}
.m-row {{ display:grid; grid-template-columns:32px 180px 1fr 56px 76px; align-items:center; gap:8px; padding:5px 4px; border-radius:6px; }}
.top-row {{ background:#FFFBEB; }}
.rk {{ font-family:"SF Mono",monospace; font-size:13.5px; font-weight:800; color:#64748B; }}
.top-row .rk {{ color:#B45309; }}
.m-info {{ display:flex; align-items:center; gap:6px; white-space:nowrap; overflow:hidden; }}
.m-name {{ font-size:13.2px; font-weight:700; }}
.reg {{ font-family:"SF Mono",monospace; font-size:9.5px; font-weight:800; padding:1px 5px; border-radius:4px; }}
.reg-us {{ background:#EFF6FF; color:#1D4ED8; }}
.reg-cn {{ background:#FEF2F2; color:#B91C1C; }}
.track {{ height:16px; background:#F1F5F9; border-radius:4px; position:relative; }}
.fill {{ height:100%; border-radius:4px; opacity:0.90; }}
.rand-line {{ position:absolute; top:-2px; bottom:-2px; width:0; border-left:2px dashed #94A3B8; z-index:2; }}
.sc {{ font-family:"SF Mono",monospace; font-size:13.2px; font-weight:800; text-align:right; }}
.pick {{ text-align:right; }}
.p-pill {{ display:inline-block; color:#FFFFFF; font-size:11px; font-weight:800; padding:2px 6px; border-radius:5px; min-width:66px; text-align:center; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:11px; color:#64748B; margin-top:10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH NBA</span> 20 FRONTIER US &amp; CN MODELS | BLIND 3D + COURT PHYSICS</div>
      <h1>{top1['model']} leads GOAT-BENCH NBA ({top1['score']:+.3f}) from blind physics</h1>
      <div class="sub">Models saw ONLY anonymous z-scored 3D kinematics + pace-normalized court physics (5 shuffled seeds). Dashed line = Tier 1 small mean ({t1_base:+.3f}).</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">{top1['score']:+.3f}</div><div class="b-lbl">#1 {top1['model'].upper()}</div></div>
      <div class="badge-box amber"><div class="b-val">p = {gt7['tier_spearman_p']:.4f}</div><div class="b-lbl">FRONTIER SCALING</div></div>
    </div>
  </div>
  <div class="cols">
    <div class="panel"><div class="col-hdr"><div>Rk</div><div>Model</div><div>Composite Score</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>{''.join(make_row(r) for r in standings[:10])}</div>
    <div class="panel"><div class="col-hdr"><div>Rk</div><div>Model</div><div>Composite Score</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>{''.join(make_row(r) for r in standings[10:])}</div>
  </div>
  <div class="ftr">
    <span>{n_clips} verified 3D clips ({n_vids} videos) + 322 NBA seasons | {fit['n_runs_ok']}/100 blind runs | Refereed ACCEPT (Opus 5.6 + Astra 6.3)</span>
    <span>@rpinho_sci | GOAT-BENCH NBA</span>
  </div>
</body></html>"""
    return render_png(html, f"card2_nba_20model_leaderboard_{suffix}")


def render_card3(flip, suffix="v1"):
    players = flip["player_overall_rank_shifts"]
    models = sorted(flip["per_model_flip_table"], key=lambda x: x["mean_l1_rank_shift_all_5cats"])
    most_loyal = models[:4]
    most_biased = models[-4:][::-1]
    flipped = [m for m in models if m["flipped_goat_pick"]]
    max_abs = max(2.5, max(abs(p["rank_gain_when_named"]) for p in players) + 0.3)

    def p_row(p):
        g = p["rank_gain_when_named"]
        pct = min(48.0, abs(g) / max_abs * 48.0)
        col = "#0F766E" if g >= 0 else "#DC2626"
        st = f"left:50%;width:{pct:.1f}%;background:{col};border-radius:0 4px 4px 0;" if g >= 0 else f"left:{50-pct:.1f}%;width:{pct:.1f}%;background:{col};border-radius:4px 0 0 4px;"
        return f'<div class="pr"><div class="pn">{p["display"]}</div><div class="prk">#{p["blind_mean_rank"]:.2f} &rarr; #{p["unblinded_mean_rank"]:.2f}</div><div class="dt"><div class="zl"></div><div class="df" style="{st}"></div></div><div class="pv" style="color:{col}">{g:+.2f}</div></div>'

    def m_row(m, loyal):
        reg = "CN" if m["region"] == "China" else "US"
        rcls = "reg-cn" if reg == "CN" else "reg-us"
        col = "#0F766E" if loyal else "#DC2626"
        pct = min(100.0, m["mean_l1_rank_shift_all_5cats"] / 2.8 * 100.0)
        tag = '<span class="ft">FLIP</span>' if m["flipped_goat_pick"] else ""
        return f'<div class="mr"><div class="mi"><span class="mn">{m["model"]}</span><span class="reg {rcls}">{reg}</span>{tag}</div><div class="mt"><div class="mf" style="width:{pct:.1f}%;background:{col}"></div></div><div class="mv" style="color:{col}">{m["mean_l1_rank_shift_all_5cats"]:.2f}</div></div>'

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ width:1200px; height:675px; overflow:hidden; background:#FAF8F4; color:#0F172A; font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif; padding:24px 34px 18px 34px; display:flex; flex-direction:column; justify-content:space-between; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11.5px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:10px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:11px; }}
h1 {{ font-size:26px; font-weight:800; letter-spacing:-0.025em; margin-top:5px; }}
.sub {{ font-size:13px; color:#475569; margin-top:4px; }}
.cols {{ display:grid; grid-template-columns:1.15fr 0.85fr; gap:16px; flex:1; margin-top:14px; }}
.panel {{ background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:14px 18px; display:flex; flex-direction:column; justify-content:space-between; }}
.st {{ font-family:"SF Mono",monospace; font-size:11px; font-weight:800; color:#64748B; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:6px; }}
.pr {{ display:grid; grid-template-columns:160px 104px 1fr 48px; align-items:center; gap:8px; padding:4px 0; font-size:13px; }}
.pn {{ font-weight:700; }}
.prk {{ font-family:"SF Mono",monospace; font-size:11.5px; color:#64748B; }}
.dt {{ height:14px; background:#F1F5F9; border-radius:4px; position:relative; }}
.zl {{ position:absolute; left:50%; top:-2px; bottom:-2px; width:1.5px; background:#94A3B8; }}
.df {{ position:absolute; top:0; bottom:0; }}
.pv {{ font-family:"SF Mono",monospace; font-size:12.5px; font-weight:800; text-align:right; }}
.mr {{ display:grid; grid-template-columns:185px 1fr 42px; align-items:center; gap:8px; padding:5px 0; font-size:12.5px; }}
.mi {{ display:flex; align-items:center; gap:5px; }}
.mn {{ font-weight:700; }}
.reg {{ font-family:"SF Mono",monospace; font-size:9px; font-weight:800; padding:1px 4px; border-radius:4px; }}
.reg-us {{ background:#EFF6FF; color:#1D4ED8; }}
.reg-cn {{ background:#FEF2F2; color:#B91C1C; }}
.ft {{ font-family:"SF Mono",monospace; font-size:9px; font-weight:800; background:#FEF3C7; color:#B45309; padding:1px 4px; border-radius:4px; }}
.mt {{ height:14px; background:#F1F5F9; border-radius:4px; }}
.mf {{ height:100%; border-radius:4px; }}
.mv {{ font-family:"SF Mono",monospace; font-size:12px; font-weight:800; text-align:right; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:11px; color:#64748B; margin-top:10px; }}
</style></head><body>
  <div>
    <div class="kicker"><span class="pill">NAME-FLIP EXPERIMENT</span> REPUTATION BIAS AUDIT | SAME DATA, REAL NAMES REVEALED</div>
    <h1>Revealing NBA names flips {flip['models_flipped_goat']}/{flip['total_models']} models' #1 GOAT pick (MJ: {flip['blind_mj_hit1']*100:.0f}% &rarr; {flip['unblinded_mj_hit1']*100:.0f}%)</h1>
    <div class="sub">Identical z-scored physics table with Player A-J replaced by real NBA names (20 models x 3 seeds = {flip['unblinded_runs_ok']}/60 runs).</div>
  </div>
  <div class="cols">
    <div class="panel">
      <div class="st">OVERALL RANK SHIFT WHEN REAL NAMES REVEALED (SPOTS GAINED / LOST)</div>
      {''.join(p_row(p) for p in players)}
    </div>
    <div class="panel">
      <div>
        <div class="st">MOST DATA-LOYAL MODELS (LOWEST MEAN L1 RANK SHIFT)</div>
        {''.join(m_row(m, True) for m in most_loyal)}
      </div>
      <div style="margin-top:12px">
        <div class="st">MOST NAME-BIASED MODELS (HIGHEST MEAN L1 RANK SHIFT)</div>
        {''.join(m_row(m, False) for m in most_biased)}
      </div>
      <div style="margin-top:10px;font-family:'SF Mono',monospace;font-size:11.5px;color:#475569;background:#F8FAFC;padding:8px 10px;border-radius:8px;border:1px solid #E2E8F0">
        Mean L1 shift across all 20 models: <strong>{flip['mean_l1_shift_all_models']:.2f} spots</strong> | Flipped #1 GOAT: <strong>{len(flipped)}/{flip['total_models']} models</strong>
      </div>
    </div>
  </div>
  <div class="ftr">
    <span>Blind ({flip['blind_runs_ok']}/100 runs) vs Unblinded ({flip['unblinded_runs_ok']}/60 runs) | Identical physics features</span>
    <span>@rpinho_sci | GOAT-BENCH NBA</span>
  </div>
</body></html>"""
    return render_png(html, f"card3_nba_blind_vs_unblinded_flip_{suffix}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scoreboard", required=True)
    ap.add_argument("--standings", required=True)
    ap.add_argument("--flip-summary", required=True)
    ap.add_argument("--n-clips", type=int, required=True)
    ap.add_argument("--n-vids", type=int, required=True)
    ap.add_argument("--suffix", default="v1")
    args = ap.parse_args()

    fit = json.load(open(args.scoreboard))
    ar = json.load(open(args.standings))
    flip = json.load(open(args.flip_summary))

    render_card1a(fit, ar, args.n_clips, args.n_vids, args.suffix)
    render_card1b(fit, args.n_clips, args.n_vids, args.suffix)
    render_card2(fit, ar, args.n_clips, args.n_vids, args.suffix)
    render_card3(flip, args.suffix)


if __name__ == "__main__":
    main()
