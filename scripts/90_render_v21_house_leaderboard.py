#!/usr/bin/env python3
"""
Rebuild charts_v21/card2_v21_20model_arena_leaderboard.png in the exact signature
GOAT-BENCH ARENA house branding (matching charts_v11/goat_bench_arena_card1_leaderboard.png 1-to-1).
"""

import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V21_DIR = f"{ROOT}/results_v21/release_bundle_v21"
OUT_DIR = f"{ROOT}/charts_v21"
os.makedirs(OUT_DIR, exist_ok=True)

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
fit = json.load(open(f"{V21_DIR}/fitness_scoreboard_v21_clean.json"))
ar = json.load(open(f"{V21_DIR}/goat_bench_v21_clean_arena_standings.json"))
lab_map = {s["model"]: s["lab"] for s in ar["standings"]}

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

PICK_COL = {
    "messi": ("Messi", "#0284C7"),
    "pele": ("Pele", "#D97706"),
    "maradona": ("Maradona", "#0F766E"),
}

rows_sorted = sorted(fit["per_model"].items(), key=lambda kv: kv[1]["composite_6gt"], reverse=True)
standings = []
for rk, (mname, v) in enumerate(rows_sorted, 1):
    lab = lab_map.get(mname, "Other")
    standings.append({
        "rank": rk,
        "model": mname,
        "lab": lab,
        "region": "CN" if lab in CN_LABS else "US",
        "score": v["composite_6gt"],
        "pick": v["modal_goat_pick"],
    })

gt7 = fit["axes"]["GT7_frontier_monotonicity"]
t1_base = gt7["tier1_small_mean"]  # +0.3292
top1 = standings[0]

min_sc = 0.15
max_sc = 0.56


def bar_pct(val):
    return max(3.0, min(100.0, (val - min_sc) / (max_sc - min_sc) * 100.0))


base_pct = bar_pct(t1_base)
left_rows = standings[:10]
right_rows = standings[10:]


def make_row_html(r):
    sc = r["score"]
    p_short, pcol = PICK_COL.get(r["pick"], (r["pick"].title(), "#475569"))
    lcol = LAB_COL.get(r["lab"], "#475569")
    reg_cls = "reg-cn" if r["region"] == "CN" else "reg-us"
    top_cls = "top-row" if r["rank"] <= 3 else ""
    pct = bar_pct(sc)
    return f"""
    <div class="m-row {top_cls}">
      <div class="rk">#{r['rank']}</div>
      <div class="m-info">
        <span class="m-name">{r['model']}</span>
        <span class="reg {reg_cls}">{r['region']}</span>
      </div>
      <div class="track">
        <div class="rand-line" style="left:{base_pct:.1f}%"></div>
        <div class="fill" style="width:{pct:.1f}%;background:{lcol}"></div>
      </div>
      <div class="sc">+{sc:.3f}</div>
      <div class="pick"><span class="p-pill" style="background:{pcol}">{p_short}</span></div>
    </div>"""


html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1200px; height: 675px; overflow: hidden;
  background: #FAF8F4; color: #0F172A;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", sans-serif;
  padding: 24px 34px 18px 34px;
  display: flex; flex-direction: column; justify-content: space-between;
}}
.hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 18px; }}
.kicker {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; color: #64748B; text-transform: uppercase; display: flex; align-items: center; gap: 10px; }}
.pill {{ background: #0F172A; color: #FAF8F4; padding: 3px 9px; border-radius: 5px; font-size: 11px; white-space: nowrap; }}
h1 {{ font-size: 27px; font-weight: 800; letter-spacing: -0.025em; margin-top: 5px; line-height: 1.12; color: #0F172A; }}
.sub {{ font-size: 13.2px; color: #475569; margin-top: 4px; }}
.badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
.badge-box {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #0F766E; border-radius: 10px; padding: 8px 12px; min-width: 142px; }}
.badge-box.blue {{ border-top-color: #0284C7; }}
.badge-box.amber {{ border-top-color: #D97706; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 18.5px; font-weight: 800; color: #0F172A; }}
.b-lbl {{ font-size: 9.8px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 2px; white-space: nowrap; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; flex: 1; margin-top: 14px; }}
.panel {{
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
  padding: 12px 16px; display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 2px 5px rgba(15,23,42,0.03);
}}
.col-hdr {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 84px; gap: 8px; font-family: "SF Mono", monospace; font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; padding: 0 4px 6px 4px; border-bottom: 1px solid #E2E8F0; }}
.m-row {{ display: grid; grid-template-columns: 32px 180px 1fr 56px 84px; align-items: center; gap: 8px; padding: 5px 4px; border-radius: 6px; }}
.top-row {{ background: #F0FDF4; }}
.rk {{ font-family: "SF Mono", monospace; font-size: 13.5px; font-weight: 800; color: #64748B; }}
.top-row .rk {{ color: #0F766E; }}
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
.p-pill {{ display: inline-block; color: #FFFFFF; font-size: 11px; font-weight: 800; padding: 2px 7px; border-radius: 5px; min-width: 74px; text-align: center; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH ARENA</span> 20 FRONTIER US &amp; CN MODELS | BLIND 3D + MATCH PHYSICS</div>
      <h1>GPT-6.3 Astra leads GOAT-BENCH (+{top1['score']:.3f}) from blind 3D + match physics</h1>
      <div class="sub">Models saw ONLY anonymous z-scored 3D + match physics (Player A-J, 5 shuffled seeds, zero names). Dashed line = Tier 1 small mean (+{t1_base:.3f}).</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">+{top1['score']:.3f}</div><div class="b-lbl">#1 GPT-6.3 ASTRA</div></div>
      <div class="badge-box blue"><div class="b-val">15 / 4 / 1</div><div class="b-lbl">MESSI / PELE / MARADONA</div></div>
      <div class="badge-box amber"><div class="b-val">p = {gt7['tier_spearman_p']:.4f}</div><div class="b-lbl">FRONTIER SCALING</div></div>
    </div>
  </div>
  <div class="cols">
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>Composite Score</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>
      {''.join(make_row_html(r) for r in left_rows)}
    </div>
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>Composite Score</div><div style="text-align:right">Score</div><div style="text-align:right">#1 Pick</div></div>
      {''.join(make_row_html(r) for r in right_rows)}
    </div>
  </div>
  <div class="ftr">
    <span>116 purified 3D clips + 731 StatsBomb matches | 100/100 blind runs | Refereed ACCEPT (Opus 5.6 + Astra 6.3)</span>
    <span>@rpinho_sci | GOAT-BENCH</span>
  </div>
</body></html>"""

assert "\u2014" not in html, "EM DASH FOUND!"
html_path = f"{OUT_DIR}/_card2_v21_20model_arena_leaderboard.html"
png_path = f"{OUT_DIR}/card2_v21_20model_arena_leaderboard.png"
with open(html_path, "w") as f:
    f.write(html)

subprocess.run(
    [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--window-size=1200,675",
        "--force-device-scale-factor=2",
        f"--screenshot={png_path}",
        f"file://{html_path}",
    ],
    check=True,
    capture_output=True,
)
print(f"Rendered 2400x1350 -> {png_path} ({os.path.getsize(png_path) // 1024} KB)")
