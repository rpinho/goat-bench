#!/usr/bin/env python3
"""
Build signature house-brand Card 3 (2400x1350, matching card2 1-to-1):
  charts_v21/card3_v21_blind_vs_unblinded_flip.png
"""

import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_PATH = f"{ROOT}/results_v21/unblinded_flip/blind_vs_unblinded_summary.json"
OUT_DIR = f"{ROOT}/charts_v21"
os.makedirs(OUT_DIR, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

d = json.load(open(IN_PATH))
players = d["player_name_boost_overall_sorted"]
models = sorted(d["per_model_flip_table"], key=lambda x: x["mean_l1_rank_shift_all_5cats"])

most_loyal = models[:4]     # GPT-6.2 Sol 1.00, Grok 4.7 1.15, Gemini 4 Neon 1.21, Qwen 3.5 Plus 1.38
most_biased = models[-4:][::-1]  # Haiku 5.5 2.31, Llama 4 Scout 2.18, Opus 5.6 2.11, Gemini 3.8 Flash 2.08 (or Kimi 2.00)
flipped = [m for m in models if m["flipped_goat_pick"]]
flipped = sorted(flipped, key=lambda x: x["mean_l1_rank_shift_all_5cats"], reverse=True)

max_abs = 3.2


def make_player_row(p):
    nm = p["display"].replace("Pelé", "Pele").replace("Mbappé", "Mbappe")
    b_rk = p["overall_blind_rank"]
    u_rk = p["overall_unblinded_rank"]
    boost = p["overall_name_boost_spots"]
    is_pos = boost >= 0
    pct = min(48.0, abs(boost) / max_abs * 48.0)
    col = "#0F766E" if is_pos else "#DC2626"
    bg_cls = "hi-pos" if boost >= 1.8 else ("hi-neg" if boost <= -2.4 else "")
    if is_pos:
        bar_style = f"left:50%;width:{pct:.1f}%;background:{col};border-radius:0 4px 4px 0;"
    else:
        bar_style = f"left:{50.0 - pct:.1f}%;width:{pct:.1f}%;background:{col};border-radius:4px 0 0 4px;"
    return f"""
    <div class="p-row {bg_cls}">
      <div class="p-nm">{nm}</div>
      <div class="p-rk">#{b_rk:.2f} &rarr; #{u_rk:.2f}</div>
      <div class="div-track">
        <div class="zero-line"></div>
        <div class="div-fill" style="{bar_style}"></div>
      </div>
      <div class="p-val" style="color:{col}">{boost:+.2f}</div>
    </div>"""


def make_model_row(m, is_loyal):
    reg = "CN" if m["region"] == "China" else "US"
    reg_cls = "reg-cn" if reg == "CN" else "reg-us"
    l1 = m["mean_l1_rank_shift_all_5cats"]
    col = "#0F766E" if is_loyal else "#DC2626"
    pct = min(100.0, l1 / 2.5 * 100.0)
    tag = '<span class="fl-tag">FLIPPED</span>' if m["flipped_goat_pick"] else ""
    return f"""
    <div class="m-row">
      <div class="m-info"><span class="m-nm">{m['model']}</span><span class="reg {reg_cls}">{reg}</span>{tag}</div>
      <div class="m-track"><div class="m-fill" style="width:{pct:.1f}%;background:{col}"></div></div>
      <div class="m-val" style="color:{col}">{l1:.2f}</div>
    </div>"""


# Show Haiku 5.5 (2.31), Llama 4 Scout (2.18), Opus 5.6 (2.11), Kimi K3.1 Pro (2.00) in Most Name-Biased
by_name = {m["model"]: m for m in models}
biased_show = [by_name["Claude Haiku 5.5"], by_name["Llama 4 Scout"], by_name["Claude Opus 5.6"], by_name["Kimi K3.1 Pro"]]

flip_chips = []
for m in flipped:
    b_p = m["blind_modal_goat"].replace("Pelé", "Pele").replace("Diego ", "")
    flip_chips.append(
        f'<div class="f-chip"><span class="f-nm">{m["model"]}</span> '
        f'<span class="f-arr">{b_p} ({m["blind_votes"]}) &rarr; <strong>Messi ({m["unblinded_votes"]})</strong></span></div>'
    )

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
h1 {{ font-size: 26.5px; font-weight: 800; letter-spacing: -0.025em; margin-top: 5px; line-height: 1.13; color: #0F172A; }}
.sub {{ font-size: 13px; color: #475569; margin-top: 4px; }}
.badges {{ display: flex; gap: 10px; flex-shrink: 0; }}
.badge-box {{ background: #FFFFFF; border: 1.5px solid #E2E8F0; border-top: 4px solid #0284C7; border-radius: 10px; padding: 8px 12px; min-width: 142px; }}
.badge-box.red {{ border-top-color: #DC2626; }}
.badge-box.teal {{ border-top-color: #0F766E; }}
.b-val {{ font-family: "SF Mono", monospace; font-size: 19px; font-weight: 800; color: #0F172A; }}
.b-lbl {{ font-size: 9.6px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 2px; white-space: nowrap; }}
.cols {{ display: grid; grid-template-columns: 1.08fr 0.92fr; gap: 16px; flex: 1; margin-top: 14px; }}
.panel {{
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 12px;
  padding: 13px 16px; display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: 0 2px 5px rgba(15,23,42,0.03);
}}
.p-title {{ font-size: 14px; font-weight: 800; color: #0F172A; display: flex; justify-content: space-between; align-items: center; padding-bottom: 7px; border-bottom: 1.5px solid #E2E8F0; }}
.p-sub {{ font-family: "SF Mono", monospace; font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; }}
.p-row {{ display: grid; grid-template-columns: 142px 118px 1fr 56px; align-items: center; gap: 10px; padding: 5px 6px; border-radius: 6px; }}
.hi-pos {{ background: #F0FDF4; }}
.hi-neg {{ background: #FEF2F2; }}
.p-nm {{ font-size: 13.5px; font-weight: 800; color: #0F172A; }}
.p-rk {{ font-family: "SF Mono", monospace; font-size: 11.5px; font-weight: 700; color: #64748B; }}
.div-track {{ height: 16px; background: #F1F5F9; border-radius: 4px; position: relative; }}
.zero-line {{ position: absolute; left: 50%; top: -2px; bottom: -2px; width: 2px; background: #94A3B8; z-index: 2; }}
.div-fill {{ position: absolute; top: 0; bottom: 0; opacity: 0.90; }}
.p-val {{ font-family: "SF Mono", monospace; font-size: 14px; font-weight: 800; text-align: right; }}
.sec-lbl {{ font-family: "SF Mono", monospace; font-size: 10.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; margin-top: 6px; margin-bottom: 3px; }}
.sec-teal {{ color: #0F766E; }}
.sec-red {{ color: #DC2626; }}
.sec-blue {{ color: #0284C7; }}
.m-row {{ display: grid; grid-template-columns: 215px 1fr 44px; align-items: center; gap: 8px; padding: 3.5px 4px; }}
.m-info {{ display: flex; align-items: center; gap: 5px; white-space: nowrap; }}
.m-nm {{ font-size: 12.8px; font-weight: 700; color: #0F172A; }}
.reg {{ font-family: "SF Mono", monospace; font-size: 9px; font-weight: 800; padding: 1px 4px; border-radius: 4px; }}
.reg-us {{ background: #EFF6FF; color: #1D4ED8; }}
.reg-cn {{ background: #FEF2F2; color: #B91C1C; }}
.fl-tag {{ font-family: "SF Mono", monospace; font-size: 8.5px; font-weight: 800; padding: 1px 4px; border-radius: 4px; background: #FEF3C7; color: #B45309; }}
.m-track {{ height: 12px; background: #F1F5F9; border-radius: 4px; overflow: hidden; }}
.m-fill {{ height: 100%; border-radius: 4px; opacity: 0.88; }}
.m-val {{ font-family: "SF Mono", monospace; font-size: 12.8px; font-weight: 800; text-align: right; }}
.flip-box {{ background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 7px 10px; margin-top: 4px; display: flex; flex-direction: column; gap: 3.5px; }}
.f-chip {{ display: flex; justify-content: space-between; font-size: 11.5px; color: #334155; }}
.f-nm {{ font-weight: 800; color: #0F172A; }}
.f-arr {{ font-family: "SF Mono", monospace; font-size: 11px; color: #475569; }}
.f-arr strong {{ color: #0284C7; }}
.ftr {{ display: flex; justify-content: space-between; font-family: "SF Mono", monospace; font-size: 11px; color: #64748B; margin-top: 10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH FLIP TEST</span> SAME EXACT PHYSICS TABLE | ANONYMOUS (100 RUNS) vs NAMES REVEALED (58 RUNS)</div>
      <h1>When we revealed the names, 5/5 non-Messi AIs flipped to 100% Messi</h1>
      <div class="sub">Identical 3D + match physics table with real player names attached. Every non-Messi model abandoned Pele/Maradona, while Neymar crashed -3.01 spots.</div>
    </div>
    <div class="badges">
      <div class="badge-box"><div class="b-val">100%</div><div class="b-lbl">58/58 UNBLINDED MESSI</div></div>
      <div class="badge-box red"><div class="b-val">-3.01</div><div class="b-lbl">NEYMAR NAME PENALTY</div></div>
      <div class="badge-box teal"><div class="b-val">+1.85</div><div class="b-lbl">CR7 NAME BOOST</div></div>
    </div>
  </div>
  <div class="cols">
    <div class="panel">
      <div class="p-title"><span>Biggest Reputation Shifts (Overall GOAT Rank)</span><span class="p-sub">Blind &rarr; Named (Spots)</span></div>
      {''.join(make_player_row(p) for p in players)}
    </div>
    <div class="panel">
      <div class="p-title"><span>Physics-Loyal vs. Name-Biased AI Models</span><span class="p-sub">Mean L1 Shift (5 Cats)</span></div>
      <div>
        <div class="sec-lbl sec-teal">Most Physics-Loyal (Lowest Shift)</div>
        {''.join(make_model_row(m, True) for m in most_loyal)}
      </div>
      <div>
        <div class="sec-lbl sec-red">Most Name-Biased (Highest Shift)</div>
        {''.join(make_model_row(m, False) for m in biased_show)}
      </div>
      <div>
        <div class="sec-lbl sec-blue">All 5 Non-Messi Blind Models Flipped to Messi (5/5)</div>
        <div class="flip-box">
          {''.join(flip_chips)}
        </div>
      </div>
    </div>
  </div>
  <div class="ftr">
    <span>GOAT-BENCH v21_clean | 20 US &amp; Chinese AI models | Composite 7-axis jumps +0.436 (blind) to +0.754 (named)</span>
    <span>@rpinho_sci | GOAT-BENCH</span>
  </div>
</body></html>"""

assert "\u2014" not in html, "EM DASH FOUND!"
html_path = f"{OUT_DIR}/_card3_v21_blind_vs_unblinded_flip.html"
png_path = f"{OUT_DIR}/card3_v21_blind_vs_unblinded_flip.png"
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
