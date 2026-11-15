"""Design system for the Streamlit app: 'Institutional Calm' tokens + infographic components.

Palette contrast checked against WCAG 2.1 (see docs/design-system.md). Text on tier colours
uses navy where white would fail 4.5:1.
"""
import streamlit as st

# ---- tokens
NAVY, PAPER, AMBER, AMBER_TEXT = "#0F1E3D", "#F7F8FA", "#E0A100", "#8A6100"
MUTED, LINE = "#4A5568", "#E2E8F0"
BLUE, GREEN, RED, GREY = "#2E6F95", "#2F7D5B", "#9B1C31", "#718096"
TIER_COLORS = {"Low": "#2E6F95", "Medium": "#B7860B", "High": "#AD4C14", "Very high": "#9B1C31"}
TIER_TEXT = {"Low": "#FFFFFF", "Medium": NAVY, "High": "#FFFFFF", "Very high": "#FFFFFF"}
BADGES = {"Observed": ("#2E6F95", "measured in the data"),
          "Estimated": ("#5B4B8A", "produced by the model"),
          "Assumed": ("#8A6100", "set by you; not in the data"),
          "Simulated": ("#4A5568", "synthetic scenario")}

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input, select, textarea {{font-family:'IBM Plex Sans',system-ui,sans-serif;}}
.block-container {{padding-top:3.2rem; max-width:1280px;}}
.stTabs [data-baseweb="tab-list"] {{gap:2px; flex-wrap:wrap;}}
.stTabs [data-baseweb="tab"] {{padding:6px 10px;}}
.num {{font-family:'IBM Plex Mono',ui-monospace,monospace; font-variant-numeric:tabular-nums;}}
.hero {{background:{NAVY}; color:#fff; border-radius:16px; padding:26px 30px; margin-bottom:18px; border-bottom:4px solid {AMBER};}}
.hero h1 {{color:#fff; margin:0 0 6px; font-size:30px; font-weight:700;}}
.hero p {{margin:0; opacity:.92; font-size:15px;}}
.cards {{display:flex; gap:14px; flex-wrap:wrap; margin:6px 0 14px;}}
.card {{flex:1 1 150px; background:#fff; border:1px solid {LINE}; border-radius:12px; padding:14px 16px;}}
.card .ic {{font-size:24px;}}
.card .v {{font-size:27px; font-weight:700; margin:2px 0; line-height:1.15; font-family:'IBM Plex Mono',monospace; font-variant-numeric:tabular-nums;}}
.card .t {{font-weight:600; color:{NAVY}; font-size:14px;}}
.card .s {{color:{MUTED}; font-size:13px; margin-top:4px; line-height:1.35;}}
.flow {{display:flex; align-items:stretch; gap:8px; flex-wrap:wrap; margin:8px 0 18px;}}
.step {{flex:1 1 150px; background:#EEF2F8; border-radius:12px; padding:14px; text-align:center;}}
.step .n {{display:inline-block; width:26px; height:26px; border-radius:50%; background:{NAVY}; color:#fff; font-weight:700; line-height:26px; font-size:13px;}}
.step .h {{font-weight:700; margin:6px 0 2px; color:{NAVY};}} .step .d {{font-size:12.5px; color:{MUTED};}}
.arrow {{align-self:center; font-size:22px; color:{AMBER};}}
.chip {{display:inline-block; padding:3px 10px; border-radius:999px; font-size:12.5px; font-weight:600; margin:2px 4px 2px 0;}}
.badge {{display:inline-block; padding:1px 8px; border-radius:6px; font-size:11px; font-weight:700; letter-spacing:.02em; color:#fff; vertical-align:middle; margin-left:6px;}}
.prov {{display:inline-block; font-family:'IBM Plex Mono',monospace; font-size:11.5px; color:{MUTED}; background:#EEF2F8; border-radius:6px; padding:3px 8px; margin-top:6px;}}
.big-risk {{border-radius:16px; padding:18px 20px;}}
.big-risk .pct {{font-size:52px; font-weight:700; line-height:1; font-family:'IBM Plex Mono',monospace;}}
.big-risk .lbl {{font-size:15px;}}
.icons {{display:grid; grid-template-columns:repeat(20, 1fr); gap:3px; max-width:440px; margin:10px 0 6px;}}
.driver {{display:flex; align-items:center; gap:10px; border-radius:10px; padding:9px 12px; margin:6px 0; font-size:14px;}}
.driver.up {{background:#FBF1F3; border-left:4px solid {RED};}}
.driver.down {{background:#EEF5F9; border-left:4px solid {BLUE};}}
.driver .bar {{height:8px; border-radius:4px; margin-top:4px;}}
.check {{display:flex; gap:8px; align-items:flex-start; padding:6px 0; border-bottom:1px solid #EDF2F7; font-size:14px;}}
.section-title {{font-size:19px; font-weight:700; margin:18px 0 6px; color:{NAVY};}}
.muted {{color:{MUTED}; font-size:13.5px;}}
.band {{position:relative; height:16px; background:#EEF2F8; border-radius:8px; margin:8px 0 2px;}}
.band .rng {{position:absolute; top:0; height:16px; background:{AMBER}; opacity:.55; border-radius:8px;}}
.band .pt {{position:absolute; top:-3px; width:4px; height:22px; background:{NAVY}; border-radius:2px;}}
.band .thr {{position:absolute; top:-5px; width:0; height:26px; border-left:2px dashed {MUTED};}}
.cf {{border:1px solid {LINE}; border-left:5px solid {GREEN}; border-radius:12px; padding:12px 14px; margin:8px 0; background:#fff;}}
.cf .chg {{display:inline-block; background:#EEF6F1; border-radius:6px; padding:2px 8px; margin:2px 4px 2px 0; font-size:13px;}}
.qa {{border:1px solid {LINE}; border-radius:12px; padding:12px 16px; margin:8px 0; background:#fff;}}
.qa .q {{font-weight:700; color:{NAVY};}} .qa .a {{color:#2D3748; font-size:14px; margin-top:4px;}}
</style>
"""

PERSON = ('<svg viewBox="0 0 24 24" width="100%" aria-hidden="true"><circle cx="12" cy="6.5" r="4" fill="{c}"/>'
          '<path d="M4 22c0-5 3.6-8.5 8-8.5s8 3.5 8 8.5z" fill="{c}"/></svg>')


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def html(s):
    st.markdown(s, unsafe_allow_html=True)


def badge(kind):
    color, meaning = BADGES[kind]
    return f'<span class="badge" style="background:{color}" title="{kind}: {meaning}">{kind.upper()}</span>'


def badge_legend():
    return " ".join(f'{badge(k)} <span class="muted">{v[1]}</span>&nbsp;&nbsp;' for k, v in BADGES.items())


def provenance(text):
    return f'<span class="prov">🔖 {text}</span>'


def cards(items):
    """items: (icon, title, value, subtitle, color[, badge_kind])."""
    out = '<div class="cards">'
    for it in items:
        ic, t, v, s, c = it[:5]
        b = badge(it[5]) if len(it) > 5 and it[5] else ""
        out += (f'<div class="card"><div class="ic">{ic}</div><div class="t">{t}{b}</div>'
                f'<div class="v" style="color:{c}">{v}</div><div class="s">{s}</div></div>')
    html(out + "</div>")


def icon_array(p, color=RED, rest="#D5DCE6", n=100):
    """F1: natural-frequency icon array ('k out of 100 similar customers')."""
    k = int(round(p * n))
    icons = "".join(f"<div>{PERSON.format(c=color if i < k else rest)}</div>" for i in range(n))
    return f'<div class="icons" role="img" aria-label="{k} out of {n} similar customers">{icons}</div>', k


def chip(text, color, text_color="#fff"):
    return f'<span class="chip" style="background:{color};color:{text_color}">{text}</span>'


def flow(steps):
    out = '<div class="flow">'
    for i, (h, d) in enumerate(steps, 1):
        out += f'<div class="step"><span class="n">{i}</span><div class="h">{h}</div><div class="d">{d}</div></div>'
        if i < len(steps):
            out += '<div class="arrow">➜</div>'
    html(out + "</div>")


def uncertainty_band(p, lo, hi, thr):
    pct = lambda x: f"{max(0, min(100, x * 100)):.1f}%"  # noqa: E731
    return (f'<div class="band" role="img" aria-label="Estimate {p:.0%}, range across equally accurate models {lo:.0%} to {hi:.0%}">'
            f'<div class="rng" style="left:{pct(lo)};width:{max(hi - lo, 0.004) * 100:.1f}%"></div>'
            f'<div class="thr" style="left:{pct(thr)}"></div><div class="pt" style="left:calc({pct(p)} - 2px)"></div></div>'
            f'<div class="muted" style="display:flex;justify-content:space-between"><span>0%</span>'
            f'<span>dashed line = churn-flag threshold {thr:.0%}</span><span>100%</span></div>')


def driver_row(text, value, max_abs, up):
    width = max(6, int(100 * abs(value) / max_abs)) if max_abs else 6
    color = RED if up else BLUE
    arrow = "▲ raises risk" if up else "▼ lowers risk"
    return (f'<div class="driver {"up" if up else "down"}"><div style="flex:1"><b>{text}</b>'
            f'<div class="bar" style="width:{width}%;background:{color}"></div></div>'
            f'<div style="color:{color};font-size:12.5px;white-space:nowrap">{arrow}</div></div>')
