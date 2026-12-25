#!/usr/bin/env python3
"""
Render 3 Master 4-Sport GOAT-BENCH House-Brand X Cards (2400x1350, #FAF8F4 warm paper, zero em dashes):
  1. cards/card1_4sport_blind_vs_named_verdicts_v1.png
  2. cards/card2_4sport_20model_meta_leaderboard_v1.png
  3. cards/card3_4sport_reputation_bias_flips_v1.png
"""
import json
import math
import os
import subprocess

ROOT = "."
CARDS_DIR = f"{ROOT}/cards"
FRAMES_DIR = f"{ROOT}/assets/frames"
os.makedirs(CARDS_DIR, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SCOREBOARDS = {
    "soccer": "../soccer/results_v21/release_bundle_v21/fitness_scoreboard_v21_clean.json",
    "nba": "./results/v5_clean/fitness_scoreboard_v5_clean.json",
    "boxing": "./results/v6_final_100runs/fitness_scoreboard_v6_clean.json",
    "ufc": "./results/v7_expanded/fitness_scoreboard_v7_expanded.json",
}

MODEL_LAB = {
    "Claude Opus 5.6": ("Anthropic", "US", "#D97706"),
    "Claude Fable 5.2": ("Anthropic", "US", "#D97706"),
    "Claude Sonnet 5.6": ("Anthropic", "US", "#D97706"),
    "Claude Haiku 5.5": ("Anthropic", "US", "#D97706"),
    "GPT-6.3 Astra": ("OpenAI", "US", "#0F766E"),
    "GPT-6.2 Astra": ("OpenAI", "US", "#0F766E"),
    "GPT-6.2 Sol": ("OpenAI", "US", "#0F766E"),
    "Gemini 4 Neon": ("Google", "US", "#2563EB"),
    "Gemini 4 Carbon": ("Google", "US", "#2563EB"),
    "Gemini 3.1 Pro": ("Google", "US", "#2563EB"),
    "Gemini 3.8 Flash": ("Google", "US", "#2563EB"),
    "Grok 4.7": ("xAI", "US", "#334155"),
    "Grok 4.6": ("xAI", "US", "#334155"),
    "Llama 4 Maverick": ("Meta", "US", "#4F46E5"),
    "Llama 4 Scout": ("Meta", "US", "#4F46E5"),
    "Kimi K3.1 Pro": ("Moonshot", "CN", "#B91C1C"),
    "DeepSeek V4.1 Flash": ("DeepSeek", "CN", "#DC2626"),
    "GLM-5.4": ("Zhipu", "CN", "#991B1B"),
    "Qwen 3.5 Plus": ("Alibaba", "CN", "#EA580C"),
    "Qwen 3.5 397B": ("Alibaba", "CN", "#EA580C"),
}


def render_png(html_str: str, slug: str) -> str:
    assert "\u2014" not in html_str, f"EM DASH FOUND in {slug}!"
    assert "&mdash;" not in html_str, f"HTML EM DASH FOUND in {slug}!"
    html_path = f"{CARDS_DIR}/_{slug}.html"
    png_path = f"{CARDS_DIR}/{slug}.png"
    with open(html_path, "w") as f:
        f.write(html_str)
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
    print(f"Rendered {png_path}")
    return png_path


def render_card1():
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{
  width:1200px; height:675px; overflow:hidden;
  background:#FAF8F4; color:#0F172A;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif;
  padding:22px 30px 16px 30px;
  display:flex; flex-direction:column; justify-content:space-between;
}}
.hdr {{ display:flex; justify-content:space-between; align-items:flex-end; gap:16px; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:9px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:10.5px; }}
h1 {{ font-size:25px; font-weight:800; letter-spacing:-0.025em; margin-top:4px; line-height:1.1; }}
.sub {{ font-size:13px; color:#475569; margin-top:4px; }}
.top-pill {{
  background:#FFFFFF; border:1.5px solid #E2E8F0; border-top:4px solid #D97706;
  border-radius:10px; padding:7px 14px; text-align:right; flex-shrink:0;
}}
.tp-val {{ font-family:"SF Mono",monospace; font-size:17px; font-weight:800; color:#0F172A; }}
.tp-lbl {{ font-size:9.5px; font-weight:700; color:#64748B; text-transform:uppercase; margin-top:2px; }}

.grid {{ display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; flex:1; margin-top:14px; }}
.card {{
  background:#FFFFFF; border:1.5px solid #E2E8F0; border-radius:14px;
  overflow:hidden; display:flex; flex-direction:column;
  box-shadow:0 2px 8px rgba(15,23,42,0.04);
}}
.hero {{
  position:relative; height:262px; width:100%; overflow:hidden; background:#0F172A;
}}
.hero img.main {{
  width:100%; height:100%; object-fit:cover; display:block;
}}
.hero-split {{
  display:grid; grid-template-columns:1fr 1fr; width:100%; height:100%;
}}
.hero-split img {{
  width:100%; height:100%; object-fit:cover; display:block;
}}
.hero-split .divider {{
  position:absolute; top:0; bottom:0; left:50%; width:2px; background:rgba(250,248,244,0.85); z-index:2;
}}
.hero-grad {{
  position:absolute; inset:0;
  background:linear-gradient(180deg, rgba(15,23,42,0.55) 0%, rgba(15,23,42,0.0) 36%, rgba(15,23,42,0.0) 58%, rgba(15,23,42,0.84) 100%);
}}
.sport-tag {{
  position:absolute; top:10px; left:10px; z-index:3;
  font-family:"SF Mono",monospace; font-size:10.5px; font-weight:800; letter-spacing:0.06em;
  color:#FAF8F4; padding:4px 9px; border-radius:6px;
}}
.p-tag {{
  position:absolute; top:10px; right:10px; z-index:3;
  font-family:"SF Mono",monospace; font-size:10px; font-weight:700;
  background:rgba(15,23,42,0.78); color:#FDE68A; padding:4px 8px; border-radius:6px;
}}
.hero-caption {{
  position:absolute; bottom:10px; left:12px; right:12px; z-index:3; color:#FFFFFF;
}}
.hc-kicker {{ font-family:"SF Mono",monospace; font-size:9.5px; font-weight:700; color:#FDE68A; text-transform:uppercase; letter-spacing:0.06em; }}
.hc-name {{ font-size:20px; font-weight:800; line-height:1.1; margin-top:2px; letter-spacing:-0.02em; }}

.body {{
  padding:12px 13px 12px 13px; flex:1; display:flex; flex-direction:column; justify-content:space-between; gap:10px;
}}
.sec {{
  background:#F8FAFC; border:1px solid #E2E8F0; border-radius:9px; padding:10px 11px; flex:1; display:flex; flex-direction:column; justify-content:center;
}}
.sec.flip {{
  background:#FFFBEB; border:1.5px solid #F59E0B;
}}
.sec-lbl {{
  font-family:"SF Mono",monospace; font-size:9.5px; font-weight:800; text-transform:uppercase;
  letter-spacing:0.06em; color:#64748B; margin-bottom:4px;
}}
.sec.flip .sec-lbl {{ color:#B45309; }}
.stat-big {{ font-size:15px; font-weight:800; color:#0F172A; line-height:1.22; }}
.stat-sub {{ font-size:11.5px; color:#475569; margin-top:3px; line-height:1.32; }}
.flip-big {{ font-size:15px; font-weight:800; color:#92400E; line-height:1.22; }}
.flip-sub {{ font-size:11.5px; color:#78350F; margin-top:3px; line-height:1.32; font-weight:600; }}

.ftr {{
  display:flex; justify-content:space-between; font-family:"SF Mono",monospace;
  font-size:10.5px; color:#64748B; margin-top:10px;
}}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">GOAT-BENCH 4-SPORT MEGA-RELEASE</span> 40 LEGENDS · 20 FRONTIER AIs · 400 BLIND RUNS</div>
      <h1>Strip the names off 40 legends, and 20 AIs rewrite sports history</h1>
      <div class="sub">Identical 3D body kinematics + career physics judged blind (anonymous IDs) vs. unblinded (real names revealed). All 4 sports independently refereed ACCEPT.</div>
    </div>
    <div class="top-pill">
      <div class="tp-val">4 / 4 ACCEPT</div>
      <div class="tp-lbl">BLIND FRONTIER SCALING</div>
    </div>
  </div>

  <div class="grid">
    <!-- SOCCER -->
    <div class="card">
      <div class="hero">
        <img class="main" src="file://{FRAMES_DIR}/messi_18.jpg" style="object-position:50% 25%;">
        <div class="hero-grad"></div>
        <div class="sport-tag" style="background:#0F766E;">SOCCER</div>
        <div class="p-tag">p = 0.0075</div>
        <div class="hero-caption">
          <div class="hc-kicker">Blind Physics #1</div>
          <div class="hc-name">Lionel Messi</div>
        </div>
      </div>
      <div class="body">
        <div class="sec">
          <div class="sec-lbl">Blind Verdict (Anonymous)</div>
          <div class="stat-big">Messi 15/20 models (61/100)</div>
          <div class="stat-sub">#2 Pelé (4/20). Cristiano Ronaldo gets <strong>0/20</strong> blind #1 votes.</div>
        </div>
        <div class="sec flip">
          <div class="sec-lbl">Unblinded Name Flip</div>
          <div class="flip-big">5/5 holdouts fold to 100% Messi</div>
          <div class="flip-sub">CR7 surges <strong>+1.85 spots</strong> into Top 4. Neymar drops <strong>-3.01</strong>.</div>
        </div>
      </div>
    </div>

    <!-- NBA -->
    <div class="card">
      <div class="hero">
        <div class="hero-split">
          <img src="file://{FRAMES_DIR}/lebron.jpg" style="object-position:52% 20%;">
          <img src="file://{FRAMES_DIR}/mj_air.jpg" style="object-position:58% 35%;">
          <div class="divider"></div>
        </div>
        <div class="hero-grad"></div>
        <div class="sport-tag" style="background:#B45309;">NBA</div>
        <div class="p-tag">p = 0.0351</div>
        <div class="hero-caption">
          <div class="hc-kicker">Blind #1 vs. Named #1</div>
          <div class="hc-name">LeBron vs. Jordan</div>
        </div>
      </div>
      <div class="body">
        <div class="sec">
          <div class="sec-lbl">Blind Verdict (Anonymous)</div>
          <div class="stat-big">LeBron #1 (avg 1.96, 8/20)</div>
          <div class="stat-sub">#2 MJ (avg 2.55, 6/20; #1 on Opus 5.6 &amp; Astra). Kobe #9.</div>
        </div>
        <div class="sec flip">
          <div class="sec-lbl">Unblinded Name Flip</div>
          <div class="flip-big">13/20 flip: MJ 33% &rarr; 83.3% #1</div>
          <div class="flip-sub">Jordan leaps <strong>+50.3 pp</strong> on name alone. Curry crashes <strong>-4.75</strong>.</div>
        </div>
      </div>
    </div>

    <!-- BOXING -->
    <div class="card">
      <div class="hero">
        <img class="main" src="file://{FRAMES_DIR}/ali_standover.jpg" style="object-position:62% 22%;">
        <div class="hero-grad"></div>
        <div class="sport-tag" style="background:#B91C1C;">BOXING</div>
        <div class="p-tag">p = 0.0032</div>
        <div class="hero-caption">
          <div class="hc-kicker">Blind Physics #1</div>
          <div class="hc-name">Muhammad Ali</div>
        </div>
      </div>
      <div class="body">
        <div class="sec">
          <div class="sec-lbl">Blind Verdict (Anonymous)</div>
          <div class="stat-big">Ali #1 (avg 1.68) · 93% Top-2</div>
          <div class="stat-sub">#2 Sugar Ray Robinson (avg 1.86). Mayweather #6 blind.</div>
        </div>
        <div class="sec flip">
          <div class="sec-lbl">Unblinded Name Flip</div>
          <div class="flip-big">Louis +3.11 · Mayweather +2.59</div>
          <div class="flip-sub">Foreman drops <strong>-3.68 spots</strong> (Wilcoxon p = 2e-6).</div>
        </div>
      </div>
    </div>

    <!-- MMA / UFC -->
    <div class="card">
      <div class="hero">
        <div class="hero-split">
          <img src="file://{FRAMES_DIR}/gsp.jpg" style="object-position:50% 25%;">
          <img src="file://{FRAMES_DIR}/jones.jpg" style="object-position:50% 25%;">
          <div class="divider"></div>
        </div>
        <div class="hero-grad"></div>
        <div class="sport-tag" style="background:#1D4ED8;">MMA / UFC</div>
        <div class="p-tag">p = 0.0001</div>
        <div class="hero-caption">
          <div class="hc-kicker">Blind 99% vs. Named 70%</div>
          <div class="hc-name">GSP vs. Jon Jones</div>
        </div>
      </div>
      <div class="body">
        <div class="sec">
          <div class="sec-lbl">Blind Verdict (Anonymous)</div>
          <div class="stat-big">GSP 99% (98/99 blind runs)</div>
          <div class="stat-sub">Jon Jones gets just <strong>1/99 (1%)</strong> blind #1 votes.</div>
        </div>
        <div class="sec flip">
          <div class="sec-lbl">Unblinded Name Flip</div>
          <div class="flip-big">15/20 (75%) flip to Jon Jones</div>
          <div class="flip-sub">Jones leaps <strong>1% &rarr; 70% #1</strong>. Frontier p collapses 0.0001 &rarr; 0.58.</div>
        </div>
      </div>
    </div>
  </div>

  <div class="ftr">
    <span>Verified data: Soccer v21_clean · NBA v5_clean · Boxing v6_clean · UFC v7_expanded (5 shuffled seeds x 20 models per sport)</span>
    <span>@rpinho_sci | GOAT-BENCH 4-Sport</span>
  </div>
</body></html>"""
    return render_png(html, "card1_4sport_blind_vs_named_verdicts_v1")


def render_card2():
    data = {k: json.load(open(p)) for k, p in SCOREBOARDS.items()}
    models = sorted(data["soccer"]["per_model"].keys())
    rows = []
    for m in models:
        tier = data["soccer"]["per_model"][m]["tier"]
        s = data["soccer"]["per_model"][m]["composite_6gt"]
        n = data["nba"]["per_model"][m]["composite_6gt"]
        b = data["boxing"]["per_model"][m]["composite_6gt"]
        u = data["ufc"]["per_model"][m]["composite_6gt"]
        avg = (s + n + b + u) / 4.0
        rows.append({"model": m, "tier": tier, "avg": avg, "s": s, "n": n, "b": b, "u": u})
    rows.sort(key=lambda r: r["avg"], reverse=True)

    t1_mean = sum(r["avg"] for r in rows if r["tier"] == 1) / sum(1 for r in rows if r["tier"] == 1)
    t4_mean = sum(r["avg"] for r in rows if r["tier"] == 4) / sum(1 for r in rows if r["tier"] == 4)

    # Map score [0.20, 0.75] to bar width [0%, 100%]
    lo, hi = 0.20, 0.75
    def pct(v):
        return max(4.0, min(99.0, (v - lo) / (hi - lo) * 100.0))

    t1_left = pct(t1_mean)

    def make_rows_html(subset, start_rk):
        out = []
        for idx, r in enumerate(subset):
            rk = start_rk + idx
            lab, reg, col = MODEL_LAB[r["model"]]
            reg_cls = "reg-us" if reg == "US" else "reg-cn"
            top_cls = "top-row" if rk <= 3 else ("haiku-row" if "Haiku" in r["model"] else "")
            t_badge = f"T{r['tier']}"
            t_cls = "t4" if r["tier"] == 4 else ("t1" if r["tier"] == 1 else "tm")
            out.append(f"""
        <div class="m-row {top_cls}">
          <div class="rk">#{rk}</div>
          <div class="m-info">
            <span class="m-name">{r['model']}</span>
            <span class="reg {reg_cls}">{reg}</span>
            <span class="tbadge {t_cls}">{t_badge}</span>
          </div>
          <div class="track">
            <div class="rand-line" style="left:{t1_left:.1f}%"></div>
            <div class="fill" style="width:{pct(r['avg']):.1f}%;background:{col}"></div>
          </div>
          <div class="sc">+{r['avg']:.3f}</div>
          <div class="splits">{r['s']:.2f}·{r['n']:.2f}·{r['b']:.2f}·{r['u']:.2f}</div>
        </div>""")
        return "\n".join(out)

    left_html = make_rows_html(rows[:10], 1)
    right_html = make_rows_html(rows[10:], 11)

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{
  width:1200px; height:675px; overflow:hidden;
  background:#FAF8F4; color:#0F172A;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif;
  padding:22px 30px 16px 30px;
  display:flex; flex-direction:column; justify-content:space-between;
}}
.hdr {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:9px; }}
.pill {{ background:#0F172A; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:10.5px; }}
h1 {{ font-size:23px; font-weight:800; letter-spacing:-0.025em; margin-top:4px; line-height:1.12; }}
.sub {{ font-size:12.5px; color:#475569; margin-top:4px; }}
.badges {{ display:flex; gap:10px; flex-shrink:0; }}
.badge-box {{ background:#FFFFFF; border:1.5px solid #E2E8F0; border-top:4px solid #0F766E; border-radius:10px; padding:7px 12px; min-width:136px; }}
.badge-box.amber {{ border-top-color:#D97706; }}
.badge-box.blue {{ border-top-color:#2563EB; }}
.b-val {{ font-family:"SF Mono",monospace; font-size:17px; font-weight:800; }}
.b-lbl {{ font-size:9.3px; font-weight:700; color:#64748B; text-transform:uppercase; margin-top:2px; }}

.cols {{ display:grid; grid-template-columns:1fr 1fr; gap:15px; flex:1; margin-top:12px; }}
.panel {{ background:#FFFFFF; border:1.5px solid #E2E8F0; border-radius:12px; padding:11px 14px; display:flex; flex-direction:column; justify-content:space-between; }}
.col-hdr {{
  display:grid; grid-template-columns:28px 186px 1fr 54px 104px; gap:7px;
  font-family:"SF Mono",monospace; font-size:9.5px; font-weight:700; color:#64748B;
  text-transform:uppercase; padding:0 4px 6px 4px; border-bottom:1px solid #E2E8F0;
}}
.m-row {{
  display:grid; grid-template-columns:28px 186px 1fr 54px 104px; align-items:center;
  gap:7px; padding:5px 4px; border-radius:6px;
}}
.top-row {{ background:#FFFBEB; }}
.haiku-row {{ background:#FEF2F2; }}
.rk {{ font-family:"SF Mono",monospace; font-size:13px; font-weight:800; color:#64748B; }}
.top-row .rk {{ color:#B45309; }}
.haiku-row .rk {{ color:#B91C1C; }}
.m-info {{ display:flex; align-items:center; gap:5px; white-space:nowrap; overflow:hidden; }}
.m-name {{ font-size:12.5px; font-weight:700; }}
.reg {{ font-family:"SF Mono",monospace; font-size:9px; font-weight:800; padding:1px 4px; border-radius:4px; }}
.reg-us {{ background:#EFF6FF; color:#1D4ED8; }}
.reg-cn {{ background:#FEF2F2; color:#B91C1C; }}
.tbadge {{ font-family:"SF Mono",monospace; font-size:8.8px; font-weight:800; padding:1px 4px; border-radius:4px; }}
.t4 {{ background:#FEF3C7; color:#92400E; }}
.tm {{ background:#F1F5F9; color:#475569; }}
.t1 {{ background:#FEE2E2; color:#991B1B; }}
.track {{ height:15px; background:#F1F5F9; border-radius:4px; position:relative; }}
.fill {{ height:100%; border-radius:4px; opacity:0.92; }}
.rand-line {{ position:absolute; top:-2px; bottom:-2px; width:0; border-left:2px dashed #94A3B8; z-index:2; }}
.sc {{ font-family:"SF Mono",monospace; font-size:12.8px; font-weight:800; text-align:right; }}
.splits {{ font-family:"SF Mono",monospace; font-size:9.3px; color:#64748B; text-align:right; letter-spacing:-0.02em; }}

.pbar {{
  display:flex; justify-content:space-between; align-items:center;
  background:#FFFFFF; border:1px solid #E2E8F0; border-radius:9px;
  padding:7px 14px; margin-top:10px; font-family:"SF Mono",monospace; font-size:10.8px;
}}
.pitem strong {{ color:#0F766E; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:10.5px; color:#64748B; margin-top:8px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">UNIFIED 4-SPORT PARETO FRONTIER</span> SOCCER + NBA + BOXING + UFC · 20 MODELS · 400 BLIND RUNS</div>
      <h1>Claude Opus 5.6 leads 4-Sport GOAT-BENCH (+0.697); 7/7 Tier-4 Frontier in Top 10</h1>
      <div class="sub">Equal-weight mean of 6-axis blind physics composites across all 4 sports (5 shuffled seeds each). Dashed line = Tier 1 small mean (+{t1_mean:.3f}).</div>
    </div>
    <div class="badges">
      <div class="badge-box amber"><div class="b-val">+0.697</div><div class="b-lbl">#1 CLAUDE OPUS 5.6</div></div>
      <div class="badge-box"><div class="b-val">7 / 7 T4</div><div class="b-lbl">US FRONTIER TOP 10</div></div>
      <div class="badge-box blue"><div class="b-val">rho +0.595</div><div class="b-lbl">4-SPORT SCALING</div></div>
    </div>
  </div>

  <div class="cols">
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>4-Sport Composite</div><div style="text-align:right">Mean</div><div style="text-align:right">SOC·NBA·BOX·UFC</div></div>
      {left_html}
    </div>
    <div class="panel">
      <div class="col-hdr"><div>Rk</div><div>Model</div><div>4-Sport Composite</div><div style="text-align:right">Mean</div><div style="text-align:right">SOC·NBA·BOX·UFC</div></div>
      {right_html}
    </div>
  </div>

  <div class="pbar">
    <span class="pitem"><strong>Soccer v21:</strong> p = 0.0075</span>
    <span class="pitem"><strong>NBA v5:</strong> p = 0.0351</span>
    <span class="pitem"><strong>Boxing v6:</strong> p = 0.0032</span>
    <span class="pitem"><strong>UFC v7:</strong> p = 0.0001</span>
    <span class="pitem" style="color:#B91C1C;"><strong>Haiku 5.5:</strong> #18 overall (0/4 Top 10)</span>
  </div>

  <div class="ftr">
    <span>Tier 4 US Frontier mean: +{t4_mean:.3f} vs. Tier 1 Small mean: +{t1_mean:.3f} | Top Chinese model: Kimi K3.1 Pro (#9, +0.585)</span>
    <span>@rpinho_sci | GOAT-BENCH 4-Sport</span>
  </div>
</body></html>"""
    return render_png(html, "card2_4sport_20model_meta_leaderboard_v1")


def render_card3():
    # Diverging rank shifts (sorted positive to negative)
    shifts = [
        ("Joe Louis", "Boxing", +3.11, "Pre-war legend boosted by name aura"),
        ("Floyd Mayweather", "Boxing", +2.59, "#6 blind &rarr; Top-4 aura jump"),
        ("Cristiano Ronaldo", "Soccer", +1.85, "0/20 blind #1 &rarr; jumps into Top 4"),
        ("Neymar Jr.", "Soccer", -3.01, "Elite blind kinematics penalized by reputation"),
        ("George Foreman", "Boxing", -3.68, "Power + KO physics discounted (p = 2e-6)"),
        ("Stephen Curry", "NBA", -4.75, "Biggest drop across all 40 legends"),
    ]
    max_abs = 5.0

    shift_rows = []
    for name, sport, delta, note in shifts:
        pos = delta > 0
        w_pct = abs(delta) / max_abs * 48.0
        if pos:
            bar_style = f"left:50%; width:{w_pct:.1f}%; background:#0F766E; border-radius:0 5px 5px 0;"
            val_col = "#0F766E"
            sign_str = f"+{delta:.2f}"
        else:
            bar_style = f"left:{50.0 - w_pct:.1f}%; width:{w_pct:.1f}%; background:#DC2626; border-radius:5px 0 0 5px;"
            val_col = "#DC2626"
            sign_str = f"{delta:.2f}"
        shift_rows.append(f"""
        <div class="s-row">
          <div class="s-meta">
            <div class="s-name">{name} <span class="sp-pill">{sport}</span></div>
            <div class="s-note">{note}</div>
          </div>
          <div class="div-track">
            <div class="zero-line"></div>
            <div class="div-bar" style="{bar_style}"></div>
          </div>
          <div class="s-val" style="color:{val_col};">{sign_str}</div>
        </div>""")

    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{
  width:1200px; height:675px; overflow:hidden;
  background:#FAF8F4; color:#0F172A;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Inter",sans-serif;
  padding:22px 30px 16px 30px;
  display:flex; flex-direction:column; justify-content:space-between;
}}
.hdr {{ display:flex; justify-content:space-between; align-items:flex-end; gap:16px; }}
.kicker {{ font-family:"SF Mono",monospace; font-size:11px; font-weight:700; letter-spacing:0.08em; color:#64748B; text-transform:uppercase; display:flex; align-items:center; gap:9px; }}
.pill {{ background:#B91C1C; color:#FAF8F4; padding:3px 9px; border-radius:5px; font-size:10.5px; }}
h1 {{ font-size:24.5px; font-weight:800; letter-spacing:-0.025em; margin-top:4px; line-height:1.1; }}
.sub {{ font-size:13px; color:#475569; margin-top:4px; }}

.main {{ display:grid; grid-template-columns:420px 1fr; gap:18px; flex:1; margin-top:14px; }}
.panel {{
  background:#FFFFFF; border:1.5px solid #E2E8F0; border-radius:14px;
  padding:16px 18px; display:flex; flex-direction:column; justify-content:space-between;
}}
.p-title {{
  font-family:"SF Mono",monospace; font-size:11px; font-weight:800; text-transform:uppercase;
  letter-spacing:0.07em; color:#64748B; padding-bottom:8px; border-bottom:1px solid #E2E8F0;
}}

.crown-list {{ display:flex; flex-direction:column; gap:13px; flex:1; justify-content:center; margin-top:8px; }}
.crown-card {{
  background:#FAF8F4; border:1.5px solid #E2E8F0; border-left:5px solid #D97706;
  border-radius:10px; padding:12px 14px;
}}
.crown-card.ufc {{ border-left-color:#1D4ED8; }}
.crown-card.soc {{ border-left-color:#0F766E; }}
.cc-top {{ display:flex; justify-content:space-between; align-items:center; }}
.cc-name {{ font-size:16.5px; font-weight:800; }}
.cc-sport {{ font-family:"SF Mono",monospace; font-size:10px; font-weight:800; padding:2px 7px; border-radius:5px; background:#0F172A; color:#FAF8F4; }}
.cc-jump {{
  font-family:"SF Mono",monospace; font-size:21px; font-weight:800; color:#B45309;
  margin-top:6px; letter-spacing:-0.02em;
}}
.crown-card.ufc .cc-jump {{ color:#1D4ED8; }}
.crown-card.soc .cc-jump {{ color:#0F766E; }}
.cc-desc {{ font-size:12px; color:#475569; margin-top:4px; line-height:1.3; }}

.shift-list {{ display:flex; flex-direction:column; justify-content:space-between; flex:1; margin-top:10px; }}
.s-row {{
  display:grid; grid-template-columns:250px 1fr 64px; align-items:center; gap:12px;
  padding:8px 6px; border-bottom:1px solid #F1F5F9;
}}
.s-row:last-child {{ border-bottom:none; }}
.s-name {{ font-size:14.5px; font-weight:800; color:#0F172A; display:flex; align-items:center; gap:7px; }}
.sp-pill {{
  font-family:"SF Mono",monospace; font-size:9.5px; font-weight:700;
  background:#F1F5F9; color:#475569; padding:2px 6px; border-radius:4px;
}}
.s-note {{ font-size:11.2px; color:#64748B; margin-top:2px; }}
.div-track {{
  height:24px; background:#F8FAFC; border:1px solid #E2E8F0; border-radius:6px; position:relative;
}}
.zero-line {{
  position:absolute; top:-2px; bottom:-2px; left:50%; width:2px; background:#0F172A; z-index:2;
}}
.div-bar {{ position:absolute; top:3px; bottom:3px; opacity:0.92; }}
.s-val {{ font-family:"SF Mono",monospace; font-size:15.5px; font-weight:800; text-align:right; }}

.axis-lbl {{
  display:grid; grid-template-columns:250px 1fr 64px; gap:12px; margin-top:6px;
  font-family:"SF Mono",monospace; font-size:9.8px; font-weight:700; color:#64748B;
}}
.ax-mid {{ display:flex; justify-content:space-between; padding:0 4px; }}
.ftr {{ display:flex; justify-content:space-between; font-family:"SF Mono",monospace; font-size:10.5px; color:#64748B; margin-top:10px; }}
</style></head><body>
  <div class="hdr">
    <div>
      <div class="kicker"><span class="pill">AI REPUTATION BIAS AUDIT</span> IDENTICAL 3D PHYSICS &amp; MATCH DATA · BLIND vs. REAL NAMES</div>
      <h1>The biggest AI reputation-bias flips across 4 sports</h1>
      <div class="sub">Zero numbers changed between runs. Only athlete names were revealed, exposing how strongly frontier LLMs inherit human consensus narratives.</div>
    </div>
  </div>

  <div class="main">
    <div class="panel">
      <div class="p-title">Headline #1 Crown Flips (Blind &rarr; Named)</div>
      <div class="crown-list">
        <div class="crown-card ufc">
          <div class="cc-top"><span class="cc-name">Jon Jones</span><span class="cc-sport">UFC</span></div>
          <div class="cc-jump">1% &rarr; 70% #1</div>
          <div class="cc-desc">15/20 AIs (75%) flip #1 from GSP to Jon Jones once names appear. Frontier scaling collapses (p = 0.0001 &rarr; 0.58).</div>
        </div>
        <div class="crown-card">
          <div class="cc-top"><span class="cc-name">Michael Jordan</span><span class="cc-sport">NBA</span></div>
          <div class="cc-jump">33% &rarr; 83.3% #1 (+50.3 pp)</div>
          <div class="cc-desc">13/20 AIs flip their #1 pick when LeBron and Jordan's names are revealed on identical court physics.</div>
        </div>
        <div class="crown-card soc">
          <div class="cc-top"><span class="cc-name">Lionel Messi</span><span class="cc-sport">SOCCER</span></div>
          <div class="cc-jump">75% &rarr; 100% #1</div>
          <div class="cc-desc">All 5/5 blind holdouts (4 Pelé + 1 Maradona) fold unanimously to Messi once names are unlocked.</div>
        </div>
      </div>
    </div>

    <div class="panel">
      <div class="p-title">Largest Average Rank Shifts When Names Are Revealed (Spots)</div>
      <div class="shift-list">
        {''.join(shift_rows)}
      </div>
      <div class="axis-lbl">
        <div></div>
        <div class="ax-mid" style="white-space:nowrap;">
          <span style="color:#DC2626;">&larr; Penalty (-5)</span>
          <span>0</span>
          <span style="color:#0F766E;">Boost (+5) &rarr;</span>
        </div>
        <div></div>
      </div>
    </div>
  </div>

  <div class="ftr">
    <span>Same 20 frontier models, same anonymized feature vectors, real names appended in unblinded control arm</span>
    <span>@rpinho_sci | GOAT-BENCH 4-Sport</span>
  </div>
</body></html>"""
    return render_png(html, "card3_4sport_reputation_bias_flips_v1")


if __name__ == "__main__":
    render_card1()
    render_card2()
    render_card3()
