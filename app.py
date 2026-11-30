"""Profit isn't cash — IAS 7 explained with Lufthansa's COVID-19 crisis.

Streamlit version of Leon Ye's presentation (Frankfurt UAS, Accounting for Finance,
Dr. Christoph Wallek, winter term 2026/27).

Run locally:  streamlit run app.py
Navigate:     → / ←, PageDown / PageUp (clickers) or the buttons at the bottom.
              Keys 1–4 add hand votes on the guess slide, key 0 resets the poll.
              Speaker notes: open the sidebar (>).
Live poll:    the QR code on slide 3 opens  <app>/?vote  on the audience's phones; their
              answers appear on the slide within a second. <app>/?results is a hidden feed
              that the HTML version of the deck embeds to show the same live votes.
Figures:      Lufthansa Group annual reports 2020–2022, page references on every slide
              and in SOURCES.md next to this project.
"""
from __future__ import annotations

import json
import re
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Callable

import plotly.graph_objects as go
import segno
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Profit isn't cash · IAS 7", page_icon="✈️", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------------------------------------------------------- design tokens
NIGHT, PANEL, PANEL2, RULE = "#0B0F17", "#121A27", "#1A2537", "#28354B"
INK, INK2, INK3 = "#F1EDE4", "#B3BCCB", "#818B9D"
AMBER, PAPER, BLUE, VIOLET, GREY, CORAL, MINT = ("#FFB547", "#E6DFD2", "#5AA9FF", "#B794FF",
                                                 "#8D97A8", "#FF7468", "#63DDB0")
PAPER_FILL = "rgba(230,223,210,0.16)"
MINUS = "−"

# Public address of the deployed app. The QR code on slide 3 points to its voting page.
PUBLIC_URL = "https://ias7-lufthansa.streamlit.app"
VOTE_URL = PUBLIC_URL + "/?vote"
QUESTION = "Lufthansa lost €6.7 bn in 2020. How much cash did its operations burn?"
OPTIONS = [("A", "€6.7 bn"), ("B", "€4.4 bn"), ("C", "€2.3 bn"), ("D", "€0")]
ANSWER = 2  # C


def fmt(v: float, sign: bool = False) -> str:
    a = f"{abs(round(v)):,}"
    if v < 0:
        return MINUS + a
    return "+" + a if (sign and v > 0) else a


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, .stApp { background: #0B0F17; }
.stApp { font-family: Inter, system-ui, -apple-system, "Segoe UI", Arial, sans-serif; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding: 2.4rem 3.4rem 7rem; max-width: 1580px; }
.eyebrow { font: 600 15px/1.2 Inter, sans-serif; letter-spacing: .2em; text-transform: uppercase; color: #FFB547; margin: 0 0 .45rem; }
.title { font: 700 clamp(34px, 3.8vw, 60px)/1.04 "Barlow Condensed", "Arial Narrow", sans-serif; color: #F1EDE4; margin: 0 0 1.3rem; text-wrap: balance; }
.reveal { animation: rise .65s cubic-bezier(.2,.7,.2,1) both; }
@keyframes rise { from { opacity: 0; transform: translateY(18px); } }
.card { background: #121A27; border: 1px solid #28354B; border-radius: 18px; padding: 20px 24px; display: flex; flex-direction: column; gap: 10px; height: 100%; box-sizing: border-box; }
.chip { align-self: flex-start; display: inline-block; font: 700 12px/1 Inter, sans-serif; letter-spacing: .16em; text-transform: uppercase; padding: 7px 12px; border-radius: 999px; border: 2px solid currentColor; white-space: nowrap; }
.ref { font: 600 13px/1.3 "JetBrains Mono", monospace; color: #818B9D; letter-spacing: .02em; }
.def { font: 400 19px/1.45 Inter, sans-serif; color: #F1EDE4; margin: 0; }
.ex { font: 400 16px/1.45 Inter, sans-serif; color: #B3BCCB; margin: 0; }
.big { font: 700 54px/1 "Barlow Condensed", sans-serif; font-variant-numeric: tabular-nums; }
.kv { display: flex; justify-content: space-between; align-items: baseline; border-top: 1px solid #28354B; padding-top: 10px; margin-top: auto; }
.kv span { font: 500 14px/1.2 Inter, sans-serif; color: #818B9D; }
.op { color: #FFB547; } .inv { color: #5AA9FF; } .fin { color: #B794FF; } .none { color: #8D97A8; } .neg { color: #FF7468; } .pos { color: #63DDB0; } .muted { color: #B3BCCB; }
.src { font: 400 13px/1.4 Inter, sans-serif; color: #818B9D; margin: 1rem 0 0; }
.banner { font: 400 18px/1.5 Inter, sans-serif; color: #B3BCCB; background: #1A2537; border-radius: 14px; padding: 14px 18px; margin: 0; }
.banner b { color: #F1EDE4; } .banner .tag { font: 700 13px/1 Inter, sans-serif; letter-spacing: .16em; text-transform: uppercase; color: #FFB547; margin-right: 10px; }
.cl { font: 500 16px/1.4 Inter, sans-serif; color: #F1EDE4; background: #121A27; border: 1px solid #28354B; padding: 10px 14px; border-radius: 12px; margin: 0; }
.opt-l { font: 700 18px/1 "JetBrains Mono", monospace; color: #818B9D; }
.opt-a { font: 700 64px/1 "Barlow Condensed", sans-serif; color: #F1EDE4; }
.stmt { list-style: none; padding: 0; margin: 4px 0; border-top: 1px solid #28354B; }
.stmt li { display: flex; justify-content: space-between; gap: 14px; padding: 8px 0; border-bottom: 1px solid #28354B; font: 400 17px/1.3 Inter, sans-serif; color: #B3BCCB; }
.stmt li b { font-family: "JetBrains Mono", monospace; color: #F1EDE4; }
.stmt li.tot { color: #F1EDE4; font-weight: 600; }
.tbl { width: 100%; border-collapse: collapse; }
.tbl td { padding: 9px 0; border-bottom: 1px solid #28354B; font: 400 19px/1.3 Inter, sans-serif; color: #F1EDE4; }
.tbl td.v { text-align: right; font: 700 20px/1 "JetBrains Mono", monospace; }
.tbl td.inv { color: #5AA9FF; } .tbl td.fin { color: #B794FF; }
.ftab { width: 100%; border-collapse: collapse; }
.ftab th, .ftab td { padding: 12px 14px; border-bottom: 1px solid #28354B; text-align: right; }
.ftab thead th { font: 700 24px/1 "Barlow Condensed", sans-serif; color: #B3BCCB; }
.ftab tbody th { text-align: left; width: 190px; }
.ftab td { font: 700 26px/1 "JetBrains Mono", monospace; color: #F1EDE4; }
.ftab tr.story td, .ftab tr.story th { font: 500 15px/1.3 Inter, sans-serif; color: #B3BCCB; border-bottom: none; }
.tl { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18px; margin-top: 18px; }
.tl div { border-top: 2px solid #28354B; padding-top: 10px; }
.tl b { display: block; font: 700 15px/1 "JetBrains Mono", monospace; color: #B794FF; margin-bottom: 6px; }
.tl span { font: 400 15px/1.4 Inter, sans-serif; color: #B3BCCB; }
.tk h3 { font: 700 46px/1.02 "Barlow Condensed", sans-serif; color: #FFB547; margin: 0 0 10px; }
.tk p { font: 400 19px/1.5 Inter, sans-serif; color: #B3BCCB; margin: 0; }
.tk { border-top: 2px solid #28354B; padding-top: 16px; }
.close { font: 600 clamp(32px, 3.6vw, 54px)/1.12 "Barlow Condensed", sans-serif; color: #F1EDE4; margin: 1.6rem 0 0; }
.t-big { font: 700 clamp(72px, 9.5vw, 160px)/.88 "Barlow Condensed", sans-serif; color: #F1EDE4; margin: .2rem 0 1rem; }
.t-big em { font-style: normal; color: #FFB547; }
.t-sub { font: 500 clamp(22px, 2.4vw, 36px)/1.15 "Barlow Condensed", sans-serif; color: #B3BCCB; margin: 0 0 1.6rem; }
.pass { display: flex; flex-wrap: wrap; gap: 14px 40px; padding: 18px 26px; border: 2px dashed #28354B; border-radius: 16px; background: #121A27; }
.pass div { display: flex; flex-direction: column; gap: 6px; }
.pass span { font: 600 12px/1 Inter, sans-serif; letter-spacing: .2em; text-transform: uppercase; color: #818B9D; }
.pass b { font: 600 18px/1.2 Inter, sans-serif; color: #F1EDE4; }
.rt { fill: none; stroke: #FFB547; stroke-width: 1.4; opacity: .45; stroke-dasharray: 1; stroke-dashoffset: 0; }
.rt.draw { animation: draw 1.8s cubic-bezier(.2,.7,.2,1) both; }
@keyframes draw { from { stroke-dashoffset: 1; } }
.qa-big { font: 700 clamp(80px, 10vw, 150px)/.9 "Barlow Condensed", sans-serif; color: #F1EDE4; margin: 0; }
.srcs { font: 400 15px/1.45 Inter, sans-serif; color: #B3BCCB; padding-left: 22px; }
.srcs li { margin-bottom: 8px; }
.liq { display: flex; gap: 20px; align-items: stretch; }
.liq-bar { width: 110px; display: flex; flex-direction: column; }
.liq-lbl b { font: 700 40px/1 "Barlow Condensed", sans-serif; display: block; }
.liq-lbl span { font: 400 16px/1.3 Inter, sans-serif; color: #B3BCCB; }
.timer { display: flex; align-items: center; gap: 22px; }
.timer svg { width: 150px; height: 150px; transform: rotate(-90deg); }
.timer .tt { font: 700 48px/1 "JetBrains Mono", monospace; color: #F1EDE4; }
.timer.done .tt { color: #FF7468; }
.sol { font: 700 28px/1.25 "JetBrains Mono", monospace; color: #F1EDE4; margin: 4px 0 0; }
/* live poll (slide 3) */
.poll { display: flex; flex-direction: column; gap: 14px; }
.prow { display: grid; grid-template-columns: 40px 150px minmax(0, 1fr) 64px; align-items: center; gap: 18px; padding: 15px 22px; background: #121A27; border: 2px solid #28354B; border-radius: 16px; transition: opacity .45s, border-color .35s, background-color .35s; }
.prow .pl { font: 700 20px/1 "JetBrains Mono", monospace; color: #818B9D; }
.prow .pa { font: 700 46px/1 "Barlow Condensed", sans-serif; color: #F1EDE4; font-variant-numeric: tabular-nums; white-space: nowrap; }
.prow .pb { height: 16px; border-radius: 8px; background: #1A2537; overflow: hidden; }
.prow .pb i { display: block; height: 100%; width: var(--to); background: #8D97A8; border-radius: 8px; animation: pgrow .7s cubic-bezier(.2,.7,.2,1) both; }
@keyframes pgrow { from { width: var(--from); } to { width: var(--to); } }
.prow .pn { font: 700 34px/1 "JetBrains Mono", monospace; color: #B3BCCB; text-align: right; }
.prow.bump .pn { animation: bump .6s ease-out; }
@keyframes bump { 35% { color: #FFB547; transform: scale(1.3); } }
.prow.hl { border-color: #FFB547; background: rgba(255,181,71,.09); }
.prow.hl .pa, .prow.hl .pn { color: #FFB547; }
.prow.hl .pb i { background: #FFB547; }
.prow.dim { opacity: .3; }
.ptot { font: 500 17px/1.3 Inter, sans-serif; color: #818B9D; margin: 4px 0 0; }
.ptot .live { color: #63DDB0; font-weight: 600; }
.qrcard { background: #F1EDE4; border-radius: 20px; padding: 22px 22px 18px; display: flex; flex-direction: column; align-items: center; gap: 10px; }
.qrcard .eyebrow { color: #0B0F17; margin: 0; text-align: center; }
.qrcard svg { width: 100%; max-width: 300px; height: auto; display: block; }
.qrcard .qurl { font: 600 15px/1.3 "JetBrains Mono", monospace; color: #0B0F17; margin: 0; text-align: center; word-break: break-all; }
.st-key-vote0, .st-key-vote1, .st-key-vote2, .st-key-vote3, .st-key-vote_reset, .st-key-cookie { position: absolute !important; width: 1px !important; height: 1px !important; overflow: hidden !important; opacity: 0 !important; pointer-events: none !important; }
/* bottom navigation bar */
.st-key-navbar { position: fixed; left: 0; right: 0; bottom: 0; z-index: 999; background: rgba(11,15,23,.95); border-top: 1px solid #28354B; padding: 10px 28px 12px; backdrop-filter: blur(6px); }
.st-key-navbar .navinfo { font: 600 14px/1.3 "JetBrains Mono", monospace; color: #818B9D; margin: 0; }
.st-key-navbar .navbar-progress { position: absolute; left: 0; top: -1px; height: 3px; background: #FFB547; transition: width .45s cubic-bezier(.2,.7,.2,1); }
.st-key-nav_pgdn, .st-key-nav_pgup, .st-key-nav_space { position: absolute !important; width: 1px !important; height: 1px !important; overflow: hidden !important; opacity: 0 !important; pointer-events: none !important; }
button[data-testid="stBaseButton-primary"] { color: #0B0F17 !important; font-weight: 700 !important; }
[data-testid="stSidebar"] { background: #121A27; }
</style>
"""

VOTE_CSS = """
<style>
.block-container { padding: 1.4rem 1.1rem 2.5rem !important; max-width: 560px; }
.vq { font-size: clamp(28px, 7.4vw, 40px) !important; margin-bottom: 1.1rem !important; }
[class*="st-key-pick"] button { min-height: 78px; border-radius: 16px; justify-content: flex-start; padding: 0 22px; }
[class*="st-key-pick"] button p { font: 700 32px/1 "Barlow Condensed", "Arial Narrow", sans-serif !important; }
.vthanks { font: 500 18px/1.45 Inter, sans-serif; color: #B3BCCB; margin: .5rem 0 0; }
.vthanks b { color: #FFB547; }
[data-testid="stSidebarCollapsedControl"], [data-testid="stSidebar"] { display: none !important; }
</style>
"""

# ---------------------------------------------------------------- state & navigation
ss = st.session_state
for _k, _v in {"slide": 0, "step": 0, "anim": True, "votes": [0, 0, 0, 0], "t0": None,
               "timer_start": None, "timer_frozen": None, "board_prev": -1, "poll_since": time.time(),
               "poll_prev": [0.0] * 4, "poll_prev_counts": [0] * 4}.items():
    if _k not in ss:
        ss[_k] = _v
if "qp_done" not in ss:  # deep link: ?slide=8 opens slide 8 on first load
    ss.qp_done = True
    try:
        ss.slide = max(0, int(st.query_params.get("slide", "1")) - 1)
    except ValueError:
        pass


@dataclass
class Slide:
    key: str
    title: str
    steps: int
    render: Callable[[], None]
    notes: list[str]


SLIDES: list[Slide] = []  # filled at the bottom of the file


def _enter(slide: int, step: int, anim: bool = True) -> None:
    prev_slide, prev_step = ss.slide, ss.step
    ss.board_prev = prev_step if prev_slide == 0 else -1
    ss.slide, ss.step, ss.anim = slide, step, anim
    if ss.t0 is None:
        ss.t0 = time.time()
    if SLIDES[slide].key == "exercise":
        if step == 0:
            ss.timer_start, ss.timer_frozen = None, None
        elif step == 1 and not (prev_slide == slide and prev_step == 1):
            ss.timer_start, ss.timer_frozen = time.time(), None
        elif step >= 2 and ss.timer_frozen is None and ss.timer_start is not None:
            ss.timer_frozen = max(0.0, 90 - (time.time() - ss.timer_start))


def nav_next() -> None:
    s, k = ss.slide, ss.step
    if k < SLIDES[s].steps - 1:
        _enter(s, k + 1)
    elif s < len(SLIDES) - 1:
        _enter(s + 1, 0)


def nav_prev() -> None:
    s, k = ss.slide, ss.step
    if k > 0:
        _enter(s, k - 1, anim=False)
    elif s > 0:
        _enter(s - 1, SLIDES[s - 1].steps - 1, anim=False)


def jump(i: int) -> None:
    _enter(i, 0)


def add_vote(i: int) -> None:
    ss.votes = [v + (1 if j == i else 0) for j, v in enumerate(ss.votes)]
    ss.anim = False


def reset_votes() -> None:
    """Start the poll again: hand votes go to zero and only phone votes from now on count."""
    ss.votes = [0, 0, 0, 0]
    ss.poll_since = time.time()
    ss.anim = False


# ---------------------------------------------------------------- helpers
def rv(k: int) -> str | None:
    """CSS class for content that appears at step k: None while hidden."""
    if ss.step < k:
        return None
    return "reveal" if (ss.anim and ss.step == k) else "static"


def block(markup: str, k: int = 0) -> None:
    cls = rv(k)
    if cls is not None:
        st.html(f'<div class="{cls}">{markup}</div>')


def header(eyebrow: str, title: str) -> None:
    st.html(f'<p class="eyebrow">{eyebrow}</p><p class="title">{title}</p>')


def source(text: str) -> None:
    st.html(f'<p class="src">{text}</p>')


def style_fig(fig: go.Figure, height: int, yrange: list[float] | None = None) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=70, r=16, t=16, b=64), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, sans-serif", color=INK2, size=15),
                      showlegend=False, bargap=0.32, separators=".,",
                      transition=dict(duration=600, easing="cubic-in-out"))
    fig.update_yaxes(gridcolor=RULE, zerolinecolor=INK3, zerolinewidth=2, tickformat=",",
                     tickfont=dict(family="JetBrains Mono, monospace", size=13, color=INK3), fixedrange=True)
    fig.update_xaxes(showgrid=False, tickfont=dict(size=15, color=INK2), fixedrange=True, automargin=True)
    if yrange:
        fig.update_yaxes(range=yrange)
    return fig


def show(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, key=key, theme=None, config={"displayModeBar": False})


def floating_chart(items: list[dict], upto: int, height: int, yrange: list[float], key: str,
                   value_size: int = 18) -> None:
    """Waterfall-style chart from floating bars; items appear while their 'step' <= upto."""
    labels = [it["label"] for it in items]
    vis = [it.get("step", 0) <= upto for it in items]
    base = [min(it["start"], it["end"]) for it in items]
    height_v = [abs(it["end"] - it["start"]) if v else 0 for it, v in zip(items, vis)]
    fig = go.Figure(go.Bar(x=labels, y=height_v, base=base,
                           marker=dict(color=[it["color"] for it in items],
                                       line=dict(color=[it.get("line", it["color"]) for it in items], width=2)),
                           hoverinfo="skip"))
    for i, (it, v) in enumerate(zip(items, vis)):
        if not v:
            continue
        down = it["end"] < it["start"]
        txt = fmt(it["end"]) if it.get("total") else fmt(it["end"] - it["start"], sign=True)
        fig.add_annotation(x=labels[i], y=min(it["start"], it["end"]) if down else max(it["start"], it["end"]),
                           text=txt, showarrow=False, yshift=-16 if down else 16,
                           font=dict(family="JetBrains Mono, monospace", size=value_size,
                                     color=it.get("text", it["color"])))
        if i > 0 and vis[i - 1]:
            lvl = items[i - 1]["end"]
            fig.add_shape(type="line", x0=i - 1 + 0.34, x1=i - 0.34, y0=lvl, y1=lvl, xref="x", yref="y",
                          line=dict(color=INK3, width=1.5, dash="dot"))
    show(style_fig(fig, height, yrange), key)


# ---------------------------------------------------------------- live poll (slide 3)
VOTER_COOKIE = "ias7_voter"


@st.cache_resource
def poll_store() -> dict:
    """One ballot box for every session of this app process: phones write it, the slide reads it."""
    return {"lock": threading.Lock(), "votes": {}}  # voter id -> (option, time of the vote)


def voter_id() -> str:
    """Anonymous random id. A cookie keeps it across reloads, so reloading the page cannot add a second vote."""
    if "voter" not in ss:
        cookie = st.context.cookies.get(VOTER_COOKIE) or ""
        ss.voter = cookie if re.fullmatch(r"[0-9a-f]{32}", cookie) else uuid.uuid4().hex
    return ss.voter


def cast_vote(option: int) -> None:
    store = poll_store()
    with store["lock"]:
        votes = store["votes"]
        votes[voter_id()] = (option, time.time())
        if len(votes) > 3000:  # keeps memory bounded if someone spams the link
            for k in sorted(votes, key=lambda v: votes[v][1])[:1000]:
                del votes[k]


def my_vote() -> int | None:
    store = poll_store()
    with store["lock"]:
        v = store["votes"].get(voter_id())
    return None if v is None else v[0]


def live_counts(since: float) -> list[int]:
    """Phone votes cast (or changed) since `since`; each phone counts once, with its latest answer."""
    store = poll_store()
    with store["lock"]:
        picks = [opt for opt, ts in store["votes"].values() if ts >= since]
    return [picks.count(i) for i in range(len(OPTIONS))]


@st.cache_data
def qr_svg(url: str) -> str:
    return segno.make(url, error="m").svg_inline(scale=10, border=2, dark=NIGHT, light=INK, omitsize=True)


def vote_page() -> None:
    """What the audience sees after scanning the QR code."""
    st.html(VOTE_CSS)
    voter_id()
    with st.container(key="cookie"):
        components.html(f"<script>document.cookie='{VOTER_COOKIE}={ss.voter};max-age=1209600;path=/;"
                        "SameSite=Lax';</script>", height=1)
    mine = my_vote()
    st.html(f'<p class="eyebrow">Live poll · IAS 7 × Lufthansa</p><p class="title vq">{QUESTION}</p>')
    for i, (letter, amount) in enumerate(OPTIONS):
        st.button(f"{letter} · {amount}", key=f"pick{i}", on_click=cast_vote, args=(i,), width="stretch",
                  type="primary" if mine == i else "secondary")
    if mine is None:
        st.html('<p class="vthanks">Tap one answer. It shows up on the slide straight away.</p>')
    else:
        st.html(f'<p class="vthanks">Your answer: <b>{OPTIONS[mine][0]}</b>. Now look at the screen. '
                'You can still change it until the answer is revealed.</p>')
    source("Anonymous: no name, no login. The app only keeps the letter you tap, in memory, until it restarts.")


def results_page() -> None:
    """Hidden live feed for the HTML version of the deck, which embeds  <app>/?results  in a small frame."""
    st.html("<style>html,body,.stApp{background:transparent!important}.block-container{padding:4px 8px!important}"
            "</style>")
    if "feed_since" not in ss:  # reloading the frame starts a fresh count
        ss.feed_since = time.time()
    results_feed()


@st.fragment(run_every=1)
def results_feed() -> None:
    counts = live_counts(ss.feed_since)
    msg = json.dumps({"type": "ias7-votes", "counts": counts, "beat": int(time.time() // 4)})
    # Hand the counts to every page that embeds this one (the deck); "beat" re-sends them every 4 s.
    components.html("<script>const m=" + msg + ";let w=window;for(let i=0;i<8&&w!==w.parent;i++){w=w.parent;"
                    "try{w.postMessage(m,'*')}catch(e){}}</script>", height=1)
    st.html(f'<p class="src" style="margin:0">live feed · {sum(counts)} phone votes</p>')


@st.fragment(run_every=1)
def poll_view() -> None:
    """Live bars on slide 3: phone votes plus hand votes, refreshed every second."""
    live = live_counts(ss.poll_since)
    counts = [a + b for a, b in zip(live, ss.votes)]
    mx = max(1, max(counts))
    pct = [100 * c / mx for c in counts]
    reveal = ss.step >= 1
    rows = []
    for i, (letter, amount) in enumerate(OPTIONS):
        cls = "prow" + (" hl" if reveal and i == ANSWER else " dim" if reveal else "")
        if counts[i] > ss.poll_prev_counts[i]:
            cls += " bump"
        rows.append(f'<div class="{cls}"><span class="pl">{letter}</span><span class="pa">{amount}</span>'
                    f'<span class="pb"><i style="--from:{ss.poll_prev[i]:.1f}%;--to:{pct[i]:.1f}%"></i></span>'
                    f'<span class="pn">{counts[i]}</span></div>')
    total, phones, hands = sum(counts), sum(live), sum(ss.votes)
    st.html('<div class="poll">' + "".join(rows) + f'<p class="ptot"><span class="live">● live</span> · {total} '
            f'vote{"" if total == 1 else "s"} ({phones} by phone, {hands} by hand)</p></div>')
    ss.poll_prev, ss.poll_prev_counts = pct, counts


# ---------------------------------------------------------------- split-flap board (component)
BOARD_DOC = r"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;700&family=Inter:wght@500;600&display=swap">
<style>
html,body{margin:0;height:100%;background:#0B0F17;overflow:hidden;font-family:Inter,system-ui,sans-serif}
#wrap{position:absolute;left:50%;top:0;width:1660px;transform-origin:50% 0}
.board{background:#0D1219;border:1px solid #1F2834;border-radius:20px;padding:30px 40px 38px;box-shadow:0 30px 70px rgba(0,0,0,.45)}
.b-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;font:700 30px/1 "JetBrains Mono",monospace;letter-spacing:.1em;color:#F2EDE3}
.b-left{display:flex;align-items:center;gap:16px}.b-left svg{width:38px;height:38px;fill:#FFB547}
.b-sub{color:#FFB547;font-weight:500}
.b-cols{position:relative;height:28px;margin-bottom:10px;font:600 19px/1 Inter,sans-serif;letter-spacing:.2em;color:#9AA3B2}
.b-cols span{position:absolute;top:4px;white-space:nowrap}
.b-rows{display:flex;flex-direction:column;gap:10px}.b-row{display:flex;gap:4px}
.flap{position:relative;flex:none;width:35px;height:54px;border-radius:5px;display:grid;place-items:center;overflow:hidden;background:linear-gradient(180deg,#1C2331 0%,#171D28 49%,#0E131B 51%,#151B25 100%);box-shadow:inset 0 1px 0 rgba(255,255,255,.05),0 2px 0 rgba(0,0,0,.55)}
.flap b{font:700 36px/1 "JetBrains Mono",monospace;color:#F2EDE3}
.flap::after{content:"";position:absolute;left:0;right:0;top:calc(50% - 1px);height:2px;background:rgba(0,0,0,.65)}
.flap.amb b{color:#FFB547}.flap.neg b{color:#FF7468}.flap.dim2 b{color:#9AA3B2}
.flap.ta b{animation:fa 66ms linear}.flap.tb b{animation:fb 66ms linear}
@keyframes fa{50%{transform:scaleY(.12);opacity:.6}}@keyframes fb{50%{transform:scaleY(.12);opacity:.6}}
.flap.blink{animation:blink 1.2s steps(2,jump-none) infinite}@keyframes blink{50%{opacity:.35}}
.cap{margin:26px 0 0;text-align:center;font:500 32px/1.35 Inter,sans-serif;color:#B3BCCB;min-height:44px;transition:opacity .4s}
@media (prefers-reduced-motion: reduce){.flap.blink{animation:none}}
</style></head><body>
<div id="wrap"><div class="board">
<div class="b-head"><span class="b-left"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 19h19v2h-19v-2zm19.57-9.36c-.21-.8-1.04-1.28-1.84-1.06L14.92 10 8 3.57l-1.93.52 4.14 7.17-4.97 1.33-1.97-1.54-1.45.39 2.59 4.49L21 11.49c.81-.23 1.28-1.05 1.07-1.85z"/></svg><span id="t">DEPARTURES</span></span><span class="b-sub" id="s"></span></div>
<div class="b-cols" id="c"></div><div class="b-rows" id="r"></div></div>
<p class="cap" id="cap"></p></div>
<script>
const PREV = __PREV__, TARGET = __TARGET__;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const FLAP = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:.-→€%';
function compose(segs){const chars=[],cls=[];segs.forEach((g,i)=>{let s=String(g[0]).toUpperCase();s=(g[3]==='r'?s.padStart(g[1]):s.padEnd(g[1])).slice(0,g[1]);for(const ch of s){chars.push(ch);cls.push(ch===' '?'':(g[2]||''));}if(i<segs.length-1){chars.push(' ');cls.push('');}});return{chars,cls};}
const grid=[];const root=document.getElementById('r');
for(let r=0;r<8;r++){const row=document.createElement('div');row.className='b-row';const rc=[];for(let c=0;c<40;c++){const f=document.createElement('span');f.className='flap';const b=document.createElement('b');b.textContent=' ';f.appendChild(b);row.appendChild(f);rc.push({el:f,b:b,ch:' ',t:0,flip:false});}root.appendChild(row);grid.push(rc);}
const showCh=(cell,ch)=>{cell.b.textContent=ch===' '?' ':ch;};
const tick=cell=>{cell.flip=!cell.flip;cell.el.classList.toggle('ta',cell.flip);cell.el.classList.toggle('tb',!cell.flip);};
function set(cell,ch,cls,anim,delay){clearTimeout(cell.t);cell.el.className='flap'+(cls?' '+cls:'');if(!anim||cell.ch===ch){cell.ch=ch;showCh(cell,ch);return;}let n=3+Math.floor(Math.random()*6);cell.ch=ch;const spin=()=>{tick(cell);if(n-->0){showCh(cell,FLAP[Math.floor(Math.random()*FLAP.length)]);cell.t=setTimeout(spin,64);}else showCh(cell,ch);};cell.t=setTimeout(spin,delay);}
const DEP=[['07:05','LH 400','NEW YORK JFK','BOARDING'],['07:20','LH 1026','PARIS CDG','ON TIME'],['07:40','LH 900','LONDON LHR','ON TIME'],['08:05','LH 454','SAN FRANCISCO','ON TIME'],['08:25','LH 716','TOKYO HANEDA','ON TIME'],['08:50','LH 760','DELHI','ON TIME'],['09:15','LH 1130','BARCELONA','ON TIME'],['09:40','LH 498','MEXICO CITY','DELAYED']];
const dep=(r,x)=>compose([[r[0],5,'dim2'],[r[1],7,''],[r[2],15,''],[x?'CANCELLED':r[3],10,x?'neg':(r[3]==='BOARDING'?'amb blink':'amb')]]);
const KPI=[['PASSENGERS','145.3M → 36.4M','−75%'],['FLIGHTS','1.19M → 0.39M','−67%'],['REVENUE','€36.4BN → €13.6BN','−63%'],['GROUNDED','≈700 AIRCRAFT',''],['NET RESULT','€1.2BN → −€6.7BN',''],['','',''],['CASH BURN','€?.?BN',''],['','','']];
const kpi=r=>compose([[r[0],15,''],[r[1],17,r[0]==='CASH BURN'?'amb blink':'amb'],[r[2],6,'neg','r']]);
const blank=compose([['',40,'']]);
const DC=[['TIME',0],['FLIGHT',6],['DESTINATION',14],['STATUS',30]];
const S=[{t:'DEPARTURES',s:'FRANKFURT · MARCH 2020',c:DC,rows:DEP.map(r=>dep(r,false)),g:70,cap:''},
{t:'DEPARTURES',s:'FRANKFURT · MARCH 2020',c:DC,rows:DEP.map(r=>dep(r,true)),g:170,cap:'Early March 2020: COVID-19 brings Lufthansa’s flights almost to a standstill.'},
{t:'LUFTHANSA GROUP',s:'ANNUAL REPORT 2020',c:[['2019 → 2020',16],['CHANGE',34]],rows:KPI.map(kpi),g:80,cap:'Lufthansa Group, 2020 compared with 2019'},
{t:'NEXT DEPARTURE',s:'TODAY',c:DC,rows:[blank,blank,blank,dep(['NOW','LH 2020','IAS 7 CASH FLOW','BOARDING'],false),blank,blank,blank,blank],g:60,cap:'Today’s flight: what the statement of cash flows reveals.'}];
function show(k,anim){const st=S[k];document.getElementById('t').textContent=st.t;document.getElementById('s').textContent=st.s;const c=document.getElementById('c');c.textContent='';st.c.forEach(v=>{const sp=document.createElement('span');sp.textContent=v[0];sp.style.left=(v[1]*39)+'px';c.appendChild(sp);});document.getElementById('cap').textContent=st.cap;st.rows.forEach((row,r)=>{for(let x=0;x<40;x++)set(grid[r][x],row.chars[x]||' ',row.cls[x]||'',anim&&!reduce,r*st.g+x*20+Math.random()*50);});}
function fit(){const s=Math.min(innerWidth/1680,innerHeight/770);document.getElementById('wrap').style.transform='translateX(-50%) scale('+s+')';}
addEventListener('resize',fit);fit();
if(PREV>=0)show(PREV,false);
if(TARGET!==PREV)setTimeout(()=>show(TARGET,TARGET>PREV),150);else show(TARGET,false);
</script></body></html>"""


def board_doc(prev: int, target: int) -> str:
    return BOARD_DOC.replace("__PREV__", json.dumps(prev)).replace("__TARGET__", json.dumps(target))


def routes_svg(animated: bool) -> str:
    hub = (560.0, 380.0)
    seed = 11
    parts = []
    n = 0
    import math
    for _ in range(60):
        if n >= 28:
            break
        seed = (seed * 16807) % 2147483647
        a = seed / 2147483647 * math.pi * 2
        seed = (seed * 16807) % 2147483647
        r = 140 + seed / 2147483647 * 360
        x, y = hub[0] + math.cos(a) * r * 1.2, hub[1] + math.sin(a) * r * 0.82
        if not (40 < x < 1060 and 30 < y < 730):
            continue
        dx, dy = x - hub[0], y - hub[1]
        ln = math.hypot(dx, dy) or 1
        bend = 0.2 * ln
        cx, cy = (hub[0] + x) / 2 - dy / ln * bend, (hub[1] + y) / 2 + dx / ln * bend
        delay = f' style="animation-delay:{0.2 + (n % 14) * 0.07:.2f}s"' if animated else ""
        parts.append(f'<path class="rt{" draw" if animated else ""}" pathLength="1"{delay} '
                     f'd="M{hub[0]:.0f} {hub[1]:.0f} Q{cx:.1f} {cy:.1f} {x:.1f} {y:.1f}"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#FFB547" opacity=".55"/>')
        n += 1
    parts.append(f'<circle cx="{hub[0]:.0f}" cy="{hub[1]:.0f}" r="9" fill="#FFB547"/>'
                 f'<text x="{hub[0] + 18:.0f}" y="{hub[1] - 16:.0f}" fill="#FFB547" '
                 f'style="font:700 24px JetBrains Mono, monospace;letter-spacing:.1em">FRA</text>')
    return (f'<svg viewBox="0 0 1100 760" width="100%" role="img" aria-label="Route network from Frankfurt">'
            f'{"".join(parts)}</svg>')


# ---------------------------------------------------------------- slides
def s_board() -> None:
    k = ss.step
    components.html(board_doc(ss.board_prev if ss.anim else k, k), height=600)
    source("Sources: Lufthansa Group, Annual Report 2020, pp. 2, 140, 196 · Departure board: illustration")


def s_title() -> None:
    c1, c2 = st.columns([1.1, 1], vertical_alignment="center")
    with c1:
        block('<p class="eyebrow">IAS 7 · Statement of Cash Flows</p>'
              '<p class="t-big">Profit<br>isn’t cash<em>.</em></p>'
              '<p class="t-sub">How IAS 7 explains Lufthansa’s COVID-19 crisis</p>'
              '<div class="pass"><div><span>Presenter</span><b>Leon Ye</b></div>'
              '<div><span>Course</span><b>Accounting for Finance</b></div>'
              '<div><span>Lecturer</span><b>Dr. Christoph Wallek</b></div>'
              '<div><span>Frankfurt UAS</span><b>Winter term 2026/27</b></div></div>', 0)
    with c2:
        st.markdown(routes_svg(ss.anim), unsafe_allow_html=True)


def s_guess() -> None:
    header("Before we start · your guess", QUESTION)
    c1, c2 = st.columns([2.3, 1], gap="large", vertical_alignment="center")
    with c1:
        poll_view()
    with c2:
        st.markdown(f'<div class="qrcard"><p class="eyebrow">Scan · tap your answer</p>{qr_svg(VOTE_URL)}'
                    f'<p class="qurl">{VOTE_URL.split("//", 1)[1]}</p></div>', unsafe_allow_html=True)
    block('<p class="title" style="font-size:clamp(26px,2.6vw,40px);margin:.6rem 0 .3rem">C: operating activities used '
          '<span class="op">€2,328m</span> of cash. The net loss was <span class="neg">€6,725m</span>.</p>'
          '<p class="def muted">More than €4 bn of the loss never left the bank account in 2020. IAS 7 shows why.</p>', 1)
    for i, (letter, _) in enumerate(OPTIONS):  # invisible: keys 1–4 add a hand vote, key 0 resets the poll
        st.button(f"hand vote {letter}", key=f"vote{i}", on_click=add_vote, args=(i,), shortcut=str(i + 1))
    st.button("reset poll", key="vote_reset", on_click=reset_votes, shortcut="0")
    source("Source: Lufthansa Group, Annual Report 2020, p. 2 (net loss) and p. 139 (statement of cash flows) · "
           "Phones: scan the code · no phone: keys 1–4 add hand votes · key 0 resets")


def s_purpose() -> None:
    header("IAS 7 basics · purpose and scope", "Where did the cash come from, and where did it go?")
    c1, c2 = st.columns([1.35, 1], gap="large", vertical_alignment="center")
    with c1:
        block('<p class="ref">IAS 7 · Objective</p><p class="def">Information about the <b>historical changes in cash and '
              'cash equivalents</b>, classified into operating, investing and financing activities.</p>', 0)
        block('<p class="ref" style="margin-top:14px">IAS 7.1</p><p class="def">Every IFRS reporter presents a statement '
              'of cash flows as an <b>integral part</b> of its financial statements.</p>', 0)
        block('<p class="ref" style="margin-top:14px">IAS 7.6–7.8</p><p class="def"><b>Cash equivalents</b> are '
              'short-term, highly liquid, readily convertible to known amounts of cash and carry an insignificant '
              'risk of value changes: normally <b>three months or less</b> from acquisition.</p>', 1)
    with c2:
        block('<p class="ref">LUFTHANSA · 31 DEC 2020 · € MILLION</p><div class="liq" style="margin-top:10px">'
              '<div class="liq-bar"><div style="height:241px;background:rgba(90,169,255,.18);border:2px dashed #5AA9FF;'
              'border-bottom:none;border-radius:10px 10px 0 0"></div><div style="height:119px;background:#FFB547;'
              'border-radius:0 0 10px 10px"></div></div><div style="display:flex;flex-direction:column">'
              '<div class="liq-lbl" style="height:241px;display:flex;flex-direction:column;justify-content:center">'
              '<b>3,654</b><span>Current securities<br><span class="inv">not cash under IAS 7</span></span></div>'
              '<div class="liq-lbl" style="height:119px;display:flex;flex-direction:column;justify-content:center">'
              '<b class="op">1,804</b><span>Cash and cash equivalents</span></div></div></div>'
              '<p class="def muted" style="margin-top:12px"><b style="color:#F1EDE4">5,458</b> “liquidity”, '
              'Lufthansa’s own wider measure</p><p class="ex">Even fixed-term deposits of 4–12 months (€2m) are '
              'left out of cash equivalents.</p>', 2)
    source("Sources: IAS 7 Objective, paras 1, 6–8 · Lufthansa Group, Annual Report 2020, pp. 139, 203")


def s_activities() -> None:
    header("IAS 7 basics · classification", "Every cash flow goes into one of three boxes")
    cards = [("op", "Operating", "The principal revenue-producing activities, plus everything that is not investing "
              "or financing.", "Tickets and refunds, fuel, staff, taxes · IAS 7.6, 7.14", "−2,328"),
             ("inv", "Investing", "Buying and selling long-term assets and investments that are not cash equivalents.",
              "Aircraft, spare parts, stakes in companies · IAS 7.6, 7.16", "−962"),
             ("fin", "Financing", "Changes in the size and composition of equity and borrowings.",
              "Loans, bonds, capital increases, lease repayments · IAS 7.6, 7.17", "+5,076")]
    cols = st.columns(3, gap="medium")
    for i, (col, (c, name, d, ex, val)) in enumerate(zip(cols, cards)):
        with col:
            block(f'<div class="card"><p class="chip {c}">{name}</p><p class="def">{d}</p><p class="ex">{ex}</p>'
                  f'<p class="kv"><span>Lufthansa 2020</span><b class="big {c}">{val}</b></p></div>', i)
    if ss.step >= 3:
        items = [dict(label="Cash<br>1 Jan 2020", start=0, end=1431, color=GREY, total=True, text=INK2),
                 dict(label="Operating", start=1431, end=-897, color=AMBER),
                 dict(label="Investing", start=-897, end=-1859, color=BLUE),
                 dict(label="Securities<br>bought (net)", start=-1859, end=-3239, color="rgba(90,169,255,0.22)",
                      line=BLUE, text=BLUE),
                 dict(label="Financing", start=-3239, end=1837, color=VIOLET),
                 dict(label="Currency<br>effects", start=1837, end=1804, color=GREY, text=INK2),
                 dict(label="Cash<br>31 Dec 2020", start=0, end=1804, color=GREY, total=True, text=INK2)]
        floating_chart(items, 0, 290, [-3900, 2500], "mini_bridge", value_size=15)
    source("Sources: IAS 7.6, 7.10, 7.14, 7.16, 7.17 · Lufthansa Group, Annual Report 2020, p. 139 · € million")


def s_game() -> None:
    header("Your turn · one finger operating, two investing, three financing", "Operating, investing or financing?")
    qs = [("€3.9 bn of refunds to passengers for cancelled flights", "op", "Operating",
           "IAS 7.14 · paying customers back is part of the core business", AMBER),
          ("€1 bn drawn from the KfW syndicated loan", "fin", "Financing", "IAS 7.17(c) · proceeds from borrowings",
           VIOLET),
          ("€1.2 bn paid for new aircraft and other fixed assets", "inv", "Investing",
           "IAS 7.16(a) · acquisition of property, plant and equipment", BLUE),
          ("€1.8 bn impairment on four-engine aircraft", "none", "No cash flow",
           "IAS 7.20(b) · a non-cash expense, added back under the indirect method", GREY),
          ("Repayment of aircraft lease liabilities", "fin", "Financing",
           "IAS 7.17(e) · principal part of lease payments (IFRS 16)", VIOLET),
          ("Interest paid on loans and bonds", "op", "It depends",
           "IAS 7.33 · operating or financing. Lufthansa: financing. IFRS 18: financing from 2027", AMBER)]
    for row in (0, 1):
        cols = st.columns(3, gap="medium")
        for j, col in enumerate(cols):
            n = row * 3 + j
            q, c, ans, why, color = qs[n]
            k = n + 1
            cls = rv(k)
            answer = (f'<div class="{cls}" style="margin-top:auto;display:flex;flex-direction:column;gap:6px">'
                      f'<p class="chip {c}">{ans}</p><p class="ex">{why}</p></div>') if cls else ""
            border = color if cls else RULE
            with col:
                st.html(f'<div class="card" style="min-height:190px;border:2px solid {border}">'
                        f'<p class="ref">{n + 1}</p><p class="def" style="font-weight:500">{q}</p>{answer}</div>')
    source("Sources: IAS 7.14, 7.16(a), 7.17(c), 7.17(e), 7.20, 7.33 · Lufthansa Group, Annual Report 2020, "
           "pp. 42–44, 101, 139")


def s_methods() -> None:
    header("IAS 7 basics · presenting operating cash flow", "Two ways to show operating cash flow")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        block('<div class="card"><p><span class="chip muted">Direct method</span> <span class="ref">IAS 7.18(a)</span></p>'
              '<p class="def">Shows the gross cash receipts and payments.</p><ul class="stmt">'
              '<li><span>Cash received from customers</span><b>+</b></li><li><span>Cash paid to suppliers</span><b>−</b></li>'
              '<li><span>Cash paid to and for employees</span><b>−</b></li><li><span>Income taxes paid</span><b>−</b></li>'
              '<li class="tot"><span>Net cash from operating activities</span><b>=</b></li></ul>'
              '<p class="ex">Encouraged by IAS 7.19 because it shows where the cash came from. Rare in practice.</p></div>', 0)
    with c2:
        block('<div class="card"><p><span class="chip op">Indirect method</span> <span class="ref">IAS 7.18(b), 7.20</span></p>'
              '<p class="def">Starts from profit or loss and adjusts it.</p><ul class="stmt">'
              '<li><span>Profit before income taxes</span><b></b></li>'
              '<li><span>Depreciation, amortisation, impairment</span><b>+</b></li>'
              '<li><span>Changes in inventories, receivables, payables</span><b>±</b></li>'
              '<li><span>Items that belong to investing or financing</span><b>±</b></li>'
              '<li class="tot"><span>Net cash from operating activities</span><b>=</b></li></ul>'
              '<p class="ex">Used by Lufthansa, starting from profit before income taxes.</p></div>', 1)
    block('<p class="banner" style="margin-top:14px"><span class="tag">IFRS 18 · from 1 January 2027</span>The indirect '
          'method must start from <b>operating profit</b>, and the choices for interest and dividends disappear for '
          'most companies.</p>', 2)
    source("Sources: IAS 7.18–7.20 · IFRS 18, amendments to IAS 7 (effective 1 Jan 2027) · Lufthansa Group, "
           "Annual Report 2020, p. 203")


def s_bridge() -> None:
    header("Lufthansa 2020 · indirect method", "From an €8.6 bn loss before tax to €2.3 bn of cash burn")
    items = [dict(label="Profit<br>before tax", start=0, end=-8631, color=PAPER_FILL, line=PAPER, text=PAPER,
                  total=True, step=0),
             dict(label="Depreciation,<br>amortisation, impairment", start=-8631, end=-4079, color=MINT, step=1),
             dict(label="Interest, taxes,<br>other non-cash", start=-4079, end=-3179, color=MINT, step=2),
             dict(label="Working<br>capital", start=-3179, end=-3862, color=CORAL, step=3),
             dict(label="Other assets<br>and liabilities", start=-3862, end=-2328, color=MINT, step=4),
             dict(label="Operating<br>cash flow", start=0, end=-2328, color=AMBER, total=True, step=5)]
    floating_chart(items, ss.step, 430, [-9800, 900], "waterfall_2020")
    c = st.columns(3, gap="small")
    with c[0]:
        block('<p class="cl"><b class="pos">€1,828m</b> of it: impairments on aircraft</p>', 1)
    with c[1]:
        block('<p class="cl"><b class="neg">€3,851m</b> ticket refunds inside working capital</p>', 3)
    with c[2]:
        block('<p class="cl"><b class="pos">+€1.6 bn</b> COVID special measures (deferred taxes and charges), '
              'repaid in 2021</p>', 4)
    source("Sources: Lufthansa Group, Annual Report 2020, p. 139 (statement of cash flows), pp. 42–43; "
           "Annual Report 2021, p. 45 · € million")


@st.fragment(run_every=1)
def timer_view() -> None:
    if ss.timer_frozen is not None:
        left = ss.timer_frozen
    elif ss.timer_start is not None:
        left = max(0.0, 90 - (time.time() - ss.timer_start))
    else:
        left = 90.0
    secs = int(left + 0.999)
    off = 1 - left / 90
    done = " done" if left <= 0 else ""
    st.markdown(f'<div class="timer{done}"><svg viewBox="0 0 300 300" aria-hidden="true">'
            f'<circle cx="150" cy="150" r="128" fill="none" stroke="#1A2537" stroke-width="16"/>'
            f'<circle cx="150" cy="150" r="128" fill="none" stroke="#FFB547" stroke-width="16" stroke-linecap="round" '
            f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="{off:.4f}"/></svg>'
            f'<span class="tt">{secs // 60}:{secs % 60:02d}</span></div>', unsafe_allow_html=True)


def s_exercise() -> None:
    header("Your turn · 90 seconds with your neighbour", "Mini Air: what is the operating cash flow?")
    c1, c2 = st.columns([1.15, 1], gap="large")
    trap = ss.step >= 3
    with c1:
        block('<p class="ref">MINI AIR · 2020 · € MILLION</p><table class="tbl">'
              '<tr><td>Net loss</td><td class="v">100</td></tr><tr><td>Depreciation</td><td class="v">40</td></tr>'
              '<tr><td>Impairment of aircraft</td><td class="v">30</td></tr>'
              '<tr><td>Liabilities for unused tickets decreased (refunds)</td><td class="v">50</td></tr>'
              '<tr><td>Trade receivables decreased</td><td class="v">20</td></tr>'
              f'<tr><td class="{"inv" if trap else ""}">Paid for a new aircraft</td><td class="v {"inv" if trap else ""}">60</td></tr>'
              f'<tr><td class="{"fin" if trap else ""}">Received a new bank loan</td><td class="v {"fin" if trap else ""}">80</td></tr>'
              '</table>', 0)
    with c2:
        if ss.step >= 1:
            timer_view()
        block('<p class="ref" style="margin-top:10px">OPERATING CASH FLOW</p>'
              '<p class="sol">−100 + 40 + 30 − 50 + 20 = <span class="op">−60</span></p>', 2)
        block('<p class="def" style="margin-top:10px"><b class="inv">Investing:</b> aircraft −60<br>'
              '<b class="fin">Financing:</b> bank loan +80<br><span class="muted">Change in cash: −60 − 60 + 80 = '
              '<b>−40</b></span></p>', 3)
    if ss.step >= 3:
        with st.expander("Try other numbers: live calculator"):
            ic = st.columns(5)
            nl = ic[0].number_input("Net loss", value=100, step=10, key="ma_nl")
            dp = ic[1].number_input("Depreciation", value=40, step=5, key="ma_dp")
            im = ic[2].number_input("Impairment", value=30, step=5, key="ma_im")
            rf = ic[3].number_input("Fall in ticket liabilities", value=50, step=5, key="ma_rf")
            rc = ic[4].number_input("Fall in receivables", value=20, step=5, key="ma_rc")
            ocf = -nl + dp + im - rf + rc
            lv = [-nl, -nl + dp, -nl + dp + im, -nl + dp + im - rf, ocf]
            items = [dict(label="Net loss", start=0, end=lv[0], color=PAPER_FILL, line=PAPER, text=PAPER, total=True),
                     dict(label="Depreciation", start=lv[0], end=lv[1], color=MINT),
                     dict(label="Impairment", start=lv[1], end=lv[2], color=MINT),
                     dict(label="Ticket liabilities", start=lv[2], end=lv[3], color=CORAL if rf >= 0 else MINT),
                     dict(label="Receivables", start=lv[3], end=lv[4], color=MINT if rc >= 0 else CORAL),
                     dict(label="Operating<br>cash flow", start=0, end=ocf, color=AMBER, total=True)]
            lo, hi = min(0, *lv) * 1.25 - 10, max(0, *lv) * 1.25 + 10
            floating_chart(items, 0, 300, [lo, hi], "mini_air_live", value_size=15)
    source("Mini Air is a made-up example for practice")


def s_years() -> None:
    header("Lufthansa 2019–2022 · € million", "Profit and cash told different stories every year")
    yrs = ["2019", "2020", "2021", "2022"]
    p, c = [1213, -6725, -2191, 791], [4030, -2328, 399, 5168]
    k = ss.step
    pv = [v if i <= k else 0 for i, v in enumerate(p)]
    cv = [v if i <= k else 0 for i, v in enumerate(c)]
    fig = go.Figure([
        go.Bar(name="Net profit / loss", x=yrs, y=pv, marker=dict(color=PAPER_FILL, line=dict(color=PAPER, width=2)),
               text=[fmt(v) if i <= k else "" for i, v in enumerate(p)], textposition="outside",
               textfont=dict(family="JetBrains Mono, monospace", size=17, color=PAPER), hoverinfo="skip"),
        go.Bar(name="Operating cash flow", x=yrs, y=cv, marker=dict(color=AMBER),
               text=[fmt(v) if i <= k else "" for i, v in enumerate(c)], textposition="outside",
               textfont=dict(family="JetBrains Mono, monospace", size=17, color=AMBER), hoverinfo="skip")])
    style_fig(fig, 430, [-7900, 6200])
    fig.update_layout(showlegend=True, barmode="group", bargroupgap=0.08,
                      legend=dict(orientation="h", x=0, y=1.08, font=dict(size=15, color=INK2)))
    fig.update_xaxes(tickfont=dict(family="Barlow Condensed, sans-serif", size=24, color=INK2))
    if k >= 2:
        fig.add_annotation(x="2021", y=3300, text="2021: loss of €2.2 bn,<br>yet operating cash flow +€0.4 bn",
                           showarrow=False, font=dict(size=15, color=INK), bgcolor=PANEL, bordercolor=RULE,
                           borderpad=8)
    show(fig, "years")
    block('<p class="def" style="font-weight:500">The gap is never zero: depreciation, impairments and working capital '
          'move profit and cash apart.</p>', 4)
    source("Sources: Lufthansa Group, Annual Reports 2020 (p. 2), 2021 (p. 2), 2022 (pp. 2, 168) · 2021 operating "
           "cash flow as restated (first reported: 618)")


def s_bookings() -> None:
    header("Lufthansa 2020–2022 · working capital", "Passengers pay before they fly")
    c1, c2 = st.columns([1, 1.05], gap="large", vertical_alignment="center")
    with c1:
        block('<p class="def">Ticket money arrives before the flight. Until the flight it is a <b>contract liability</b> '
              '(IFRS 15): cash first, revenue later.</p>', 0)
        block('<p class="def" style="margin-top:14px">2020 ran in reverse: <b class="neg">€3.9 bn of refunds</b> and '
              'almost no new bookings.</p>', 1)
        block('<p class="def" style="margin-top:14px">2021: bookings returned, so cash arrived before revenue. Operating '
              'cash flow turned positive despite the loss.</p>', 2)
        block('<p class="def muted" style="margin-top:14px">End of 2022: <b class="op">€4.9 bn</b> of unused tickets, '
              'like an interest-free loan from passengers.</p>', 3)
    with c2:
        if ss.step >= 1:
            vals = [-2007, 1276, 1558]
            shown = [v if i + 1 <= ss.step else 0 for i, v in enumerate(vals)]
            fig = go.Figure(go.Bar(x=["2020", "2021", "2022"], y=shown,
                                   marker=dict(color=[CORAL, AMBER, AMBER]), hoverinfo="skip",
                                   text=[fmt(v, True) if i + 1 <= ss.step else "" for i, v in enumerate(vals)],
                                   textposition="outside",
                                   textfont=dict(family="JetBrains Mono, monospace", size=18,
                                                 color=[CORAL, AMBER, AMBER])))
            style_fig(fig, 400, [-2700, 2200])
            fig.update_xaxes(tickfont=dict(family="Barlow Condensed, sans-serif", size=24, color=INK2))
            st.html('<p class="ref">CHANGE IN LIABILITIES FROM UNUSED FLIGHT DOCUMENTS · € MILLION</p>')
            show(fig, "ufd")
    source("Sources: Lufthansa Group, Annual Report 2020, pp. 43, 101; Annual Report 2021, p. 45; Annual Report 2022, "
           "pp. 45, 166 · € million")


def s_financing() -> None:
    header("Lufthansa 2019–2022 · the three boxes · € million", "In the crisis, financing kept the airline flying")
    rows = [('<span class="chip op">Operating</span>', ["4,030", '<span class="neg">−2,328</span>', "399", "5,168"]),
            ('<span class="chip inv">Investing</span>', ["−3,448", "−962", "−1,119", "−2,286"]),
            ('<span class="chip fin">Financing</span>', ["−161", '<span class="fin">+5,076</span>',
                                                         '<span class="fin">+2,874</span>', "−2,266"])]
    body = ""
    for i, (lab, vals) in enumerate(rows):
        cls = rv(i)
        if cls:
            body += f'<tr class="{cls}"><th>{lab}</th>' + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
    cls = rv(3)
    if cls:
        body += (f'<tr class="story {cls}"><th class="ref">PATTERN</th><td>Healthy: earns, invests, repays</td>'
                 '<td>Survives on outside money</td><td>Recovers, repays state aid</td><td>Funds itself again</td></tr>')
    st.html('<table class="ftab"><thead><tr><th></th><th>2019</th><th>2020</th><th>2021</th><th>2022</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')
    block('<div class="tl"><div><b>2020</b><span>State stabilisation package of up to €9 bn; €3.3 bn drawn by '
          'year-end</span></div><div><b>Feb 2021</b><span>KfW loan of €1 bn repaid</span></div><div><b>Oct 2021</b>'
          '<span>Capital increase of about €2.2 bn; Silent Participation I (€1.5 bn) repaid</span></div><div>'
          '<b>Nov 2021</b><span>Silent Participation II (€1 bn) repaid: all German state aid paid back</span></div></div>',
          4)
    source("Sources: Lufthansa Group, Annual Reports 2020 (pp. 36, 44, 139), 2021 (pp. 22, 39), 2022 (p. 168) · "
           "investing excludes securities (cash management)")


def s_fineprint() -> None:
    header("IAS 7 · choices, restatements, disclosures", "Same cash, different picture")
    cards = [("IAS 7.31–7.34", "Interest and dividends: a choice",
              "Lufthansa: interest paid → financing; interest and dividends received → investing. IFRS 18 removes the "
              "choice for most companies from 2027."),
             ("IFRS 16 · AR 2020, p. 203", 'Leases changed boxes: <span class="op">+€432m</span>',
              "Lease payments are financing cash flows, so Lufthansa’s 2020 operating cash flow is €432m higher and "
              "financing €432m lower."),
             ("AR 2022, p. 168", 'Restated: <span class="op">€618m → €399m</span>',
              "2021 operating cash flow, after Lufthansa moved all pension payments into operating activities."),
             ("AR 2021, p. 2 · AR 2022, p. 2", "Free cash flow is not IAS 7",
              "Companies define it themselves. Lufthansa’s adjusted free cash flow for 2021: −€855m first, −€1,049m "
              "after a change of definition.")]
    for row in (0, 1):
        cols = st.columns(2, gap="medium")
        for j, col in enumerate(cols):
            n = row * 2 + j
            ref, head, txt = cards[n]
            with col:
                block(f'<div class="card" style="margin-bottom:12px"><p class="ref">{ref}</p>'
                      f'<p class="title" style="font-size:clamp(24px,2.3vw,34px);margin:0">{head}</p>'
                      f'<p class="ex">{txt}</p></div>', n)
    block('<p class="banner"><span class="tag">Also required</span>non-cash transactions (7.43) · changes in liabilities '
          'from financing activities (7.44A–E) · supplier finance arrangements (7.44F–H, since 2024) · cash not '
          'available for use (7.48)</p>', 4)
    source("Sources: IAS 7.31–7.34, 7.43, 7.44A–H, 7.48 · Lufthansa Group, Annual Reports 2020 (pp. 139, 203), "
           "2021 (p. 2), 2022 (pp. 2, 168)")


def s_takeaways() -> None:
    header("Arrival · to take home", "Three things to remember")
    items = [("Profit ≠ cash", "In 2020 Lufthansa lost €8.6 bn before tax, but its operations used €2.3 bn of cash. "
              "Non-cash items and working capital explain the gap."),
             ("Three boxes", "Operating cash collapsed, investing was cut, financing kept the airline alive, and the "
              "German state aid was repaid by the end of 2021."),
             ("Read the fine print", "Cash equivalents, policy choices, restatements and IFRS 18 all change what the "
              "statement shows.")]
    cols = st.columns(3, gap="large")
    for i, (col, (h, t)) in enumerate(zip(cols, items)):
        with col:
            block(f'<div class="tk"><h3>{h}</h3><p>{t}</p></div>', i)
    block('<p class="close">Profit tells you whether a company earns money.<br>'
          '<span class="op">Cash tells you whether it survives.</span></p>', 3)


def s_qa() -> None:
    c1, c2 = st.columns([1, 1.1], gap="large", vertical_alignment="center")
    with c1:
        block('<p class="eyebrow">Thank you</p><p class="qa-big">Questions?</p>', 0)
    with c2:
        block('<p class="ref">SOURCES</p><ol class="srcs">'
              '<li>IFRS Foundation, IAS 7 <i>Statement of Cash Flows</i>, as endorsed in Commission Regulation (EU) '
              '2023/1803; amendments in Regulation (EU) 2024/1317.</li>'
              '<li>IFRS Foundation (2024), IFRS 18 <i>Presentation and Disclosure in Financial Statements</i>, amendments '
              'to IAS 7 (effective 1 Jan 2027).</li>'
              '<li>Deutsche Lufthansa AG (2021), Annual Report 2020, pp. 2, 25, 36, 42–44, 101, 139–140, 196, 203.</li>'
              '<li>Deutsche Lufthansa AG (2022), Annual Report 2021, pp. 2, 22, 39, 45, 159.</li>'
              '<li>Deutsche Lufthansa AG (2023), Annual Report 2022, pp. 2, 45, 166, 168.</li>'
              '<li>KPMG (2026), IFRS 18 changes the statement of cash flows.</li>'
              '<li>Deloitte, IAS Plus: IAS 7 Statement of Cash Flows (summary and history).</li></ol>', 0)
    source("All Lufthansa figures in € million from the Group’s annual reports")


# ---------------------------------------------------------------- slide list with speaker notes
SLIDES.extend([
    Slide("board", "Departures, March 2020", 4, s_board, [
        "**0:00** Lights down. Say nothing while the board flips in.",
        "**→** Flights flip to CANCELLED: “March 2020. Within days, Lufthansa had to cancel almost every flight.”",
        "**→** The board turns into numbers: three out of four passengers gone, revenue −63 %, about 700 aircraft "
        "parked, net loss €6.7 bn.",
        "**→** “One number is missing: how much cash did Lufthansa actually burn? Today’s flight: IAS 7.”"]),
    Slide("title", "Profit isn’t cash", 1, s_title, [
        "**0:50** Introduce yourself. Main message: profit is not cash.",
        "Roadmap: a quick guess, IAS 7 basics, Lufthansa through its cash flow statement, two exercises."]),
    Slide("guess", "Your guess", 2, s_guess, [
        "**1:05** “How much cash did Lufthansa’s operations burn in 2020? Scan the code and tap A, B, C or D.”",
        "The bars fill live (about 30 s). No phone? Count hands with keys 1–4. Key 0 resets the poll: "
        "press it once before the talk if you tested it.",
        "**→** Reveal C (€2.3 bn): more than €4 bn of the loss never left the bank account. B (€4.4 bn) is the gap."]),
    Slide("purpose", "IAS 7 at a glance", 3, s_purpose, [
        "**2:05** Objective and para 1: every IFRS reporter presents it as an integral part of the statements.",
        "**→** Cash equivalents (paras 6–8): short-term, highly liquid, ≤ 3 months; overdrafts can be included.",
        "**→** Lufthansa: €5.5 bn “liquidity”, but only €1.8 bn are cash and cash equivalents under IAS 7."]),
    Slide("activities", "Three boxes", 4, s_activities, [
        "**3:00** Para 10 and 6: three boxes.",
        "Operating (para 14): −€2.3 bn. **→** Investing (para 16): −€1.0 bn. **→** Financing (para 17): +€5.1 bn.",
        "**→** Bridge: cash 1.4 → 1.8 bn; €1.4 bn of new money went into securities, outside cash equivalents."]),
    Slide("game", "Classification game", 7, s_game, [
        "**4:00** One finger operating, two investing, three financing. Read, vote, reveal; about 15 s per card.",
        "Card 4: an impairment is not a cash flow (para 20). Card 6: interest paid can be operating or financing "
        "(para 33); Lufthansa chose financing."]),
    Slide("methods", "Direct vs. indirect", 3, s_methods, [
        "**5:45** Para 18: two methods. Direct is encouraged (para 19) but rare.",
        "**→** Indirect (para 20): start with profit, add back non-cash items, adjust working capital.",
        "**→** IFRS 18 from 2027: start from operating profit; interest and dividend choices disappear."]),
    Slide("bridge", "2020: from loss to cash", 6, s_bridge, [
        "**6:30** Lufthansa’s real indirect method (AR 2020, p. 139): −€8.6 bn before tax.",
        "**→** +€4.6 bn D&A and impairment (€1.8 bn impairments). **→** +€0.9 bn interest, taxes, other non-cash.",
        "**→** Working capital −€0.7 bn incl. €3.9 bn refunds. **→** Other +€1.5 bn; COVID special measures "
        "added €1.6 bn, repaid in 2021. **→** Result −€2.3 bn."]),
    Slide("exercise", "Mini Air exercise", 4, s_exercise, [
        "**7:45** 90 seconds with your neighbour. The next click starts the timer.",
        "**→** Solution: −100 + 40 + 30 − 50 + 20 = −60. **→** Traps: aircraft = investing, loan = financing; "
        "change in cash −40.",
        "Optional: open the live calculator and change one number with the audience."]),
    Slide("years", "2019–2022: profit vs. cash", 5, s_years, [
        "**9:15** Profit (outline) vs. operating cash flow (amber), year by year.",
        "2021: still a loss of €2.2 bn, but operating cash flow positive (restated 399, first reported 618)."]),
    Slide("bookings", "Passengers pay first", 4, s_bookings, [
        "**10:00** Contract liabilities (IFRS 15): cash first, revenue later.",
        "2020 −€2.0 bn (refunds €3.9 bn). **→** 2021 +€1.3 bn. **→** 2022 +€1.6 bn; €4.9 bn in total."]),
    Slide("financing", "Who paid the bills?", 5, s_financing, [
        "**10:45** Read the three boxes per year like a pattern.",
        "**→** State aid of up to €9 bn (€3.3 bn drawn in 2020); KfW repaid Feb 2021; capital increase Oct 2021; "
        "silent participations repaid Oct/Nov 2021."]),
    Slide("fineprint", "Read the fine print", 5, s_fineprint, [
        "**11:45** Interest choice (31–34) · IFRS 16 +€432m · restatement 618 → 399 · free cash flow not in IAS 7.",
        "**→** Disclosures: 7.43, 7.44A–E, 7.44F–H (since 2024), 7.48."]),
    Slide("takeaways", "Takeaways", 4, s_takeaways, [
        "**12:45** Three points, then slowly: “Profit tells you whether a company earns money. Cash tells you "
        "whether it survives.”"]),
    Slide("qa", "Questions", 1, s_qa, ["**13:15** “Thank you. I’m happy to take your questions.”"]),
])

# ---------------------------------------------------------------- page
st.html(CSS)
if "vote" in st.query_params:  # audience phone: the QR code opens <app>/?vote
    vote_page()
    st.stop()
if "results" in st.query_params:  # hidden feed for the HTML deck
    results_page()
    st.stop()
ss.slide = min(ss.slide, len(SLIDES) - 1)
current = SLIDES[ss.slide]
ss.step = min(ss.step, current.steps - 1)
current.render()

total = sum(s.steps for s in SLIDES)
done = sum(s.steps for s in SLIDES[:ss.slide]) + ss.step + 1
with st.container(key="navbar", horizontal=True, vertical_alignment="center", gap="medium"):
    st.html(f"<style>.st-key-navbar{{background-image:linear-gradient(#FFB547,#FFB547);"
            f"background-size:{100 * done / total:.1f}% 3px;background-repeat:no-repeat;background-position:0 0;"
            f"transition:background-size .45s}}</style>")
    st.button("◀  Back", key="nav_back", on_click=nav_prev, shortcut="Left",
              disabled=ss.slide == 0 and ss.step == 0)
    st.button("Next  ▶", key="nav_next", on_click=nav_next, shortcut="Right", type="primary",
              disabled=ss.slide == len(SLIDES) - 1 and ss.step == current.steps - 1)
    st.html(f'<p class="navinfo">{ss.slide + 1:02d} / {len(SLIDES):02d} · {current.title} · step {ss.step + 1}/'
            f'{current.steps}</p>')
    st.button("next", key="nav_pgdn", on_click=nav_next, shortcut="PageDown")
    st.button("back", key="nav_pgup", on_click=nav_prev, shortcut="PageUp")
    st.button("space", key="nav_space", on_click=nav_next, shortcut="Space")

with st.sidebar:
    st.markdown("### Presenter")
    if ss.t0 is not None:
        el = int(time.time() - ss.t0)
        st.caption(f"Elapsed since first click: {el // 60:02d}:{el % 60:02d} (updates on every click)")
    st.markdown(f"**Slide {ss.slide + 1}: {current.title}** · step {ss.step + 1}/{current.steps}")
    for line in current.notes:
        st.markdown(line)
    if current.key == "guess":
        st.divider()
        st.markdown("**Live poll**")
        mins = int(time.time() - ss.poll_since) // 60
        st.caption(f"Phones vote at {VOTE_URL}. Counting votes from the last {mins} min, since this window "
                   "opened or the last reset.")
        st.button("Reset poll (phones and hands)", key="vote_reset_sb", on_click=reset_votes)
    st.divider()
    st.markdown("**Jump to slide**")
    for i, s in enumerate(SLIDES):
        st.button(f"{i + 1}. {s.title}", key=f"jump{i}", on_click=jump, args=(i,), type="tertiary")

ss.anim = False
