"""
Earnings Call Sentiment Tracker — Streamlit Application
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from analyser.edgar import fetch_transcript
from analyser.sentiment import analyse_transcript
from analyser.price_data import get_post_earnings_return

# ── Constants ──────────────────────────────────────────────────────────────────
CALLS_FILE = Path(__file__).parent / "data" / "calls.json"
BG_DARK    = "#0d1117"
PURPLE     = "#9333ea"
PURPLE_DIM = "#6b21a8"
TEXT_LIGHT = "#e2e8f0"
CARD_BG    = "#161b22"
BORDER     = "#21262d"

# ── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Earnings Call Sentiment Tracker",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@300;400;500;600;700&display=swap');

  html, body, [class*="css"] {{
      background-color: {BG_DARK};
      color: {TEXT_LIGHT};
      font-family: 'Inter', sans-serif;
  }}
  .stApp {{ background-color: {BG_DARK}; }}

  /* Header */
  .main-header {{
      text-align: center;
      padding: 2.5rem 0 1.5rem;
  }}
  .main-header h1 {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 2.4rem;
      font-weight: 700;
      background: linear-gradient(135deg, {PURPLE}, #c084fc, #818cf8);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin: 0;
  }}
  .main-header p {{
      color: #64748b;
      font-size: 0.95rem;
      margin-top: 0.4rem;
  }}

  /* Tabs */
  .stTabs [data-baseweb="tab-list"] {{
      background-color: {CARD_BG};
      border-radius: 12px;
      padding: 4px;
      border: 1px solid {BORDER};
      gap: 4px;
  }}
  .stTabs [data-baseweb="tab"] {{
      background-color: transparent;
      color: #64748b;
      border-radius: 8px;
      font-weight: 500;
      padding: 0.5rem 1.2rem;
      border: none;
  }}
  .stTabs [aria-selected="true"] {{
      background-color: {PURPLE} !important;
      color: white !important;
  }}
  .stTabs [data-baseweb="tab-panel"] {{
      padding-top: 1.5rem;
  }}

  /* Cards */
  .metric-card {{
      background: {CARD_BG};
      border: 1px solid {BORDER};
      border-radius: 12px;
      padding: 1.2rem 1.5rem;
      margin-bottom: 1rem;
  }}
  .metric-card h4 {{
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.75rem;
      color: #64748b;
      margin: 0 0 0.4rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
  }}
  .metric-card .value {{
      font-size: 2rem;
      font-weight: 700;
      color: {PURPLE};
      line-height: 1;
  }}
  .metric-card .label {{
      font-size: 0.8rem;
      color: #94a3b8;
      margin-top: 0.3rem;
  }}

  /* Speaker cards */
  .speaker-card {{
      background: {CARD_BG};
      border: 1px solid {BORDER};
      border-radius: 12px;
      padding: 1.2rem 1.5rem;
      margin-bottom: 0.8rem;
      border-left: 4px solid {PURPLE};
  }}
  .speaker-name {{
      font-weight: 600;
      font-size: 1rem;
      color: {TEXT_LIGHT};
  }}
  .speaker-role {{
      font-size: 0.8rem;
      color: #9333ea;
      font-family: 'JetBrains Mono', monospace;
      margin-bottom: 0.6rem;
  }}
  .sentiment-bar-container {{
      background: #21262d;
      border-radius: 6px;
      height: 8px;
      width: 100%;
      margin: 0.4rem 0;
  }}
  .quote-text {{
      font-size: 0.82rem;
      color: #94a3b8;
      font-style: italic;
      border-left: 2px solid {PURPLE_DIM};
      padding-left: 0.6rem;
      margin: 0.3rem 0;
  }}

  /* Theme tags */
  .theme-tag {{
      display: inline-block;
      background: rgba(147,51,234,0.15);
      border: 1px solid rgba(147,51,234,0.4);
      color: #c084fc;
      border-radius: 20px;
      padding: 3px 12px;
      font-size: 0.78rem;
      font-weight: 500;
      margin: 2px;
  }}
  .risk-tag {{
      display: inline-block;
      background: rgba(239,68,68,0.1);
      border: 1px solid rgba(239,68,68,0.35);
      color: #f87171;
      border-radius: 20px;
      padding: 3px 12px;
      font-size: 0.78rem;
      font-weight: 500;
      margin: 2px;
  }}

  /* Inputs */
  .stTextInput input, .stSelectbox select, .stNumberInput input {{
      background-color: {CARD_BG} !important;
      border: 1px solid {BORDER} !important;
      color: {TEXT_LIGHT} !important;
      border-radius: 8px !important;
  }}
  .stTextArea textarea {{
      background-color: {CARD_BG} !important;
      border: 1px solid {BORDER} !important;
      color: {TEXT_LIGHT} !important;
      border-radius: 8px !important;
      font-family: 'JetBrains Mono', monospace !important;
      font-size: 0.82rem !important;
  }}
  .stButton > button {{
      background: linear-gradient(135deg, {PURPLE}, {PURPLE_DIM});
      color: white;
      border: none;
      border-radius: 8px;
      font-weight: 600;
      padding: 0.6rem 1.8rem;
      font-size: 0.95rem;
      transition: opacity 0.2s;
  }}
  .stButton > button:hover {{ opacity: 0.88; }}

  /* Divider */
  hr {{ border-color: {BORDER}; margin: 1.5rem 0; }}

  /* Table */
  .stDataFrame {{ border-radius: 10px; overflow: hidden; }}
  .stDataFrame table {{ background: {CARD_BG}; color: {TEXT_LIGHT}; }}
  .stDataFrame th {{ background: {BORDER}; color: {PURPLE}; font-family: 'JetBrains Mono', monospace; }}

  /* Guidance badge */
  .guidance-positive {{ color: #34d399; font-weight: 600; }}
  .guidance-neutral  {{ color: #94a3b8; font-weight: 600; }}
  .guidance-cautious {{ color: #fbbf24; font-weight: 600; }}
  .guidance-negative {{ color: #f87171; font-weight: 600; }}

  /* Info / warning overrides */
  .stAlert {{ border-radius: 10px !important; }}
</style>
""", unsafe_allow_html=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def load_calls() -> list[dict]:
    if CALLS_FILE.exists():
        try:
            return json.loads(CALLS_FILE.read_text())
        except json.JSONDecodeError:
            return []
    return []


def save_calls(calls: list[dict]) -> None:
    CALLS_FILE.parent.mkdir(parents=True, exist_ok=True)
    CALLS_FILE.write_text(json.dumps(calls, indent=2, default=str))


def sentiment_color(score: float) -> str:
    if score >= 0.4:
        return "#34d399"
    elif score >= 0.1:
        return "#6ee7b7"
    elif score >= -0.1:
        return "#94a3b8"
    elif score >= -0.4:
        return "#fbbf24"
    else:
        return "#f87171"


def render_sentiment_bar(score: float) -> str:
    """Render an inline HTML sentiment bar."""
    pct = int((score + 1) / 2 * 100)
    color = sentiment_color(score)
    return (
        f'<div class="sentiment-bar-container">'
        f'<div style="width:{pct}%;height:100%;background:{color};border-radius:6px;"></div>'
        f'</div>'
    )


def guidance_badge(tone: str) -> str:
    cls = f"guidance-{tone.lower()}" if tone.lower() in ("positive", "neutral", "cautious", "negative") else "guidance-neutral"
    icons = {"positive": "▲", "neutral": "→", "cautious": "⚠", "negative": "▼"}
    icon = icons.get(tone.lower(), "•")
    return f'<span class="{cls}">{icon} {tone.capitalize()}</span>'


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
  <h1>🎙️ Earnings Call Sentiment Tracker</h1>
  <p>SEC EDGAR · Claude AI · Speaker-Level Sentiment · yFinance Price Data</p>
</div>
""", unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["🎙️ Analyse Call", "📊 Sentiment vs Price", "📋 History"])


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Analyse Call
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("### Analyse an Earnings Call")
    st.markdown(
        "Enter a ticker and quarter to auto-fetch from SEC EDGAR, "
        "or paste the transcript manually."
    )

    col_a, col_b, col_c = st.columns([2, 1, 1])
    with col_a:
        ticker_input = st.text_input("Ticker Symbol", placeholder="e.g. AAPL, MSFT, NVDA", max_chars=10)
    with col_b:
        year_input = st.number_input("Year", min_value=2010, max_value=date.today().year, value=date.today().year - 1, step=1)
    with col_c:
        quarter_input = st.selectbox("Quarter", [1, 2, 3, 4], index=3, format_func=lambda x: f"Q{x}")

    earnings_date_input = st.text_input(
        "Earnings Date (for price data, YYYY-MM-DD)",
        placeholder="e.g. 2024-01-25",
        value="",
    )

    st.markdown("**Transcript Source**")
    fetch_col, _ = st.columns([3, 1])
    with fetch_col:
        auto_fetch = st.checkbox("Auto-fetch from SEC EDGAR", value=True)

    transcript_text = ""
    if not auto_fetch:
        transcript_text = st.text_area(
            "Paste transcript text here",
            height=300,
            placeholder="Paste the full earnings call transcript...",
        )

    st.markdown("")
    run_btn = st.button("🔍 Analyse Transcript", use_container_width=False)

    if run_btn:
        if not ticker_input.strip():
            st.error("Please enter a ticker symbol.")
        elif not os.environ.get("ANTHROPIC_API_KEY"):
            st.error("ANTHROPIC_API_KEY environment variable is not set.")
        else:
            ticker = ticker_input.strip().upper()

            # ── Step 1: get transcript ───────────────────────────────────────
            if auto_fetch:
                with st.spinner(f"Fetching transcript for {ticker} Q{quarter_input} {year_input} from SEC EDGAR…"):
                    fetched = fetch_transcript(ticker, int(year_input), int(quarter_input))
                if fetched:
                    transcript_text = fetched
                    st.success(f"Transcript fetched ({len(fetched):,} characters)")
                else:
                    st.warning(
                        "Could not automatically retrieve the transcript from SEC EDGAR. "
                        "Paste the transcript below and re-run with auto-fetch unchecked."
                    )
                    transcript_text = ""

            if not transcript_text.strip():
                st.error("No transcript available. Please paste the text manually.")
            else:
                # ── Step 2: analyse ──────────────────────────────────────────
                with st.spinner("Analysing transcript with Claude…"):
                    try:
                        result = analyse_transcript(transcript_text, ticker)
                    except Exception as exc:
                        st.error(f"Analysis failed: {exc}")
                        result = None

                if result:
                    # ── Attach price data ──────────────────────────────────
                    price_data = {}
                    if earnings_date_input.strip():
                        with st.spinner("Fetching price data…"):
                            price_data = get_post_earnings_return(ticker, earnings_date_input.strip())

                    # ── Persist ────────────────────────────────────────────
                    record = {
                        **result,
                        "year": int(year_input),
                        "quarter": int(quarter_input),
                        "earnings_date": earnings_date_input.strip() or None,
                        "price_data": price_data,
                        "analysed_at": datetime.utcnow().isoformat(),
                    }
                    calls = load_calls()
                    calls.append(record)
                    save_calls(calls)
                    st.session_state["last_result"] = record

                    # ── Render results ─────────────────────────────────────
                    st.markdown("---")
                    st.markdown(f"### Results — {ticker} Q{quarter_input} {year_input}")

                    # Top metrics
                    m1, m2, m3, m4 = st.columns(4)
                    overall = result.get("overall_sentiment", 0)
                    fwd = result.get("forward_looking_score", 0)
                    guidance = result.get("guidance_tone", "neutral")
                    n_speakers = len(result.get("speakers", []))

                    with m1:
                        st.markdown(f"""
                        <div class="metric-card">
                          <h4>Overall Sentiment</h4>
                          <div class="value" style="color:{sentiment_color(overall)}">{overall:+.2f}</div>
                          <div class="label">-1.0 (bearish) → +1.0 (bullish)</div>
                        </div>""", unsafe_allow_html=True)
                    with m2:
                        st.markdown(f"""
                        <div class="metric-card">
                          <h4>Forward-Looking Score</h4>
                          <div class="value" style="color:{sentiment_color(fwd)}">{fwd:+.2f}</div>
                          <div class="label">Guidance optimism</div>
                        </div>""", unsafe_allow_html=True)
                    with m3:
                        st.markdown(f"""
                        <div class="metric-card">
                          <h4>Guidance Tone</h4>
                          <div class="value" style="font-size:1.4rem;">{guidance_badge(guidance)}</div>
                          <div class="label">&nbsp;</div>
                        </div>""", unsafe_allow_html=True)
                    with m4:
                        st.markdown(f"""
                        <div class="metric-card">
                          <h4>Speakers Identified</h4>
                          <div class="value">{n_speakers}</div>
                          <div class="label">Named participants</div>
                        </div>""", unsafe_allow_html=True)

                    # Summary
                    summary = result.get("summary", "")
                    if summary:
                        st.info(summary)

                    # Themes & Risks
                    st.markdown("#### Key Themes")
                    themes_html = " ".join(
                        f'<span class="theme-tag">{t}</span>'
                        for t in result.get("key_themes", [])
                    )
                    st.markdown(themes_html, unsafe_allow_html=True)

                    risks = result.get("risk_mentions", [])
                    if risks:
                        st.markdown("#### Risk Mentions")
                        risks_html = " ".join(
                            f'<span class="risk-tag">⚠ {r}</span>'
                            for r in risks
                        )
                        st.markdown(risks_html, unsafe_allow_html=True)

                    # Speaker breakdown
                    st.markdown("#### Speaker Sentiment Breakdown")
                    for spk in result.get("speakers", []):
                        score = spk.get("sentiment_score", 0)
                        quotes = spk.get("key_quotes", [])
                        quotes_html = "".join(
                            f'<div class="quote-text">"{q}"</div>' for q in quotes[:3]
                        )
                        bar_html = render_sentiment_bar(score)
                        st.markdown(f"""
                        <div class="speaker-card">
                          <div class="speaker-name">{spk.get('name', 'Unknown')}</div>
                          <div class="speaker-role">{spk.get('role', '')} · {spk.get('statements_count', 0)} statements</div>
                          <div style="display:flex;align-items:center;gap:0.8rem;margin:0.5rem 0;">
                            <div style="flex:1">{bar_html}</div>
                            <div style="color:{sentiment_color(score)};font-weight:700;font-family:'JetBrains Mono',monospace;min-width:4rem;text-align:right">{score:+.2f}</div>
                          </div>
                          {quotes_html}
                        </div>""", unsafe_allow_html=True)

                    # Price data if available
                    if price_data and price_data.get("return_1d") is not None:
                        st.markdown("#### Post-Earnings Price Movement")
                        pc1, pc2 = st.columns(2)
                        r1 = price_data.get("return_1d")
                        r5 = price_data.get("return_5d")
                        with pc1:
                            color1 = "#34d399" if r1 >= 0 else "#f87171"
                            st.markdown(f"""
                            <div class="metric-card">
                              <h4>1-Day Return</h4>
                              <div class="value" style="color:{color1}">{r1:+.2f}%</div>
                            </div>""", unsafe_allow_html=True)
                        with pc2:
                            r5v = r5 if r5 is not None else 0
                            color5 = "#34d399" if r5v >= 0 else "#f87171"
                            st.markdown(f"""
                            <div class="metric-card">
                              <h4>5-Day Return</h4>
                              <div class="value" style="color:{color5}">{r5v:+.2f}%</div>
                            </div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Sentiment vs Price
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("### Sentiment Score vs Post-Earnings Price Movement")

    calls = load_calls()
    plottable = [
        c for c in calls
        if c.get("overall_sentiment") is not None
        and c.get("price_data", {}).get("return_1d") is not None
    ]

    # ── Custom ticker lookup ────────────────────────────────────────────────
    st.markdown("#### Quick Price Chart")
    qc1, qc2, qc3 = st.columns([2, 2, 1])
    with qc1:
        qt = st.text_input("Ticker for price chart", placeholder="e.g. AAPL", key="price_ticker")
    with qc2:
        qd = st.text_input("Earnings Date (YYYY-MM-DD)", placeholder="e.g. 2024-01-25", key="price_date")
    with qc3:
        st.markdown("<br>", unsafe_allow_html=True)
        fetch_price_btn = st.button("Fetch", key="fetch_price_btn")

    if fetch_price_btn and qt.strip() and qd.strip():
        with st.spinner(f"Fetching price data for {qt.upper()}…"):
            pd_result = get_post_earnings_return(qt.strip().upper(), qd.strip())

        series = pd_result.get("price_series", [])
        if series:
            df_price = pd.DataFrame(series)
            base_price = df_price["close"].iloc[0]
            df_price["pct_change"] = (df_price["close"] - base_price) / base_price * 100

            fig_price = go.Figure()
            fig_price.add_trace(go.Scatter(
                x=df_price["date"],
                y=df_price["pct_change"],
                mode="lines+markers",
                line=dict(color=PURPLE, width=2.5),
                marker=dict(size=8, color=PURPLE),
                fill="tozeroy",
                fillcolor="rgba(147,51,234,0.08)",
                name="Price % Change",
            ))
            fig_price.update_layout(
                title=dict(text=f"{qt.upper()} — 5-Day Price Movement Post Earnings", font=dict(color=TEXT_LIGHT)),
                plot_bgcolor=CARD_BG,
                paper_bgcolor=BG_DARK,
                font=dict(color=TEXT_LIGHT),
                xaxis=dict(gridcolor=BORDER, title="Date"),
                yaxis=dict(gridcolor=BORDER, title="% Change from Open", ticksuffix="%"),
                hovermode="x unified",
            )
            st.plotly_chart(fig_price, use_container_width=True)

            r1 = pd_result.get("return_1d")
            r5 = pd_result.get("return_5d")
            if r1 is not None:
                col_r1, col_r5 = st.columns(2)
                with col_r1:
                    c = "#34d399" if r1 >= 0 else "#f87171"
                    st.markdown(f'<div class="metric-card"><h4>1-Day Return</h4><div class="value" style="color:{c}">{r1:+.2f}%</div></div>', unsafe_allow_html=True)
                with col_r5:
                    r5v = r5 or 0
                    c = "#34d399" if r5v >= 0 else "#f87171"
                    st.markdown(f'<div class="metric-card"><h4>5-Day Return</h4><div class="value" style="color:{c}">{r5v:+.2f}%</div></div>', unsafe_allow_html=True)
        else:
            st.warning("No price data found. Check ticker and date.")

    st.markdown("---")
    st.markdown("#### Sentiment Score vs 1-Day Price Return (All Analysed Calls)")

    if not plottable:
        st.info(
            "No analysed calls with price data yet. "
            "Run an analysis with an earnings date in the **🎙️ Analyse Call** tab first."
        )
    else:
        df = pd.DataFrame([
            {
                "Ticker": c["ticker"],
                "Quarter": f"Q{c.get('quarter', '?')} {c.get('year', '')}",
                "Sentiment": c["overall_sentiment"],
                "1-Day Return (%)": c["price_data"]["return_1d"],
                "5-Day Return (%)": c["price_data"].get("return_5d"),
                "Guidance": c.get("guidance_tone", "neutral"),
            }
            for c in plottable
        ])

        # Colour map for guidance
        color_map = {
            "positive": "#34d399",
            "neutral":  "#818cf8",
            "cautious": "#fbbf24",
            "negative": "#f87171",
        }

        fig = go.Figure()
        for guidance_tone, group in df.groupby("Guidance"):
            color = color_map.get(guidance_tone.lower(), PURPLE)
            fig.add_trace(go.Scatter(
                x=group["Sentiment"],
                y=group["1-Day Return (%)"],
                mode="markers+text",
                marker=dict(size=14, color=color, opacity=0.85, line=dict(color="white", width=1)),
                text=group["Ticker"] + "<br>" + group["Quarter"],
                textposition="top center",
                textfont=dict(size=10, color=TEXT_LIGHT),
                name=guidance_tone.capitalize(),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Sentiment: %{x:.2f}<br>"
                    "1-Day Return: %{y:.2f}%<extra></extra>"
                ),
            ))

        # Add quadrant shading
        fig.add_shape(type="rect", x0=-1, x1=0, y0=0, y1=df["1-Day Return (%)"].max() * 1.2 if not df.empty else 10,
                      fillcolor="rgba(251,191,36,0.04)", line=dict(width=0))
        fig.add_shape(type="rect", x0=0, x1=1, y0=0, y1=df["1-Day Return (%)"].max() * 1.2 if not df.empty else 10,
                      fillcolor="rgba(52,211,153,0.04)", line=dict(width=0))
        fig.add_shape(type="line", x0=0, x1=0, y0=df["1-Day Return (%)"].min() * 1.2 if not df.empty else -10,
                      y1=df["1-Day Return (%)"].max() * 1.2 if not df.empty else 10,
                      line=dict(color=BORDER, dash="dash"))
        fig.add_shape(type="line", x0=-1, x1=1, y0=0, y1=0,
                      line=dict(color=BORDER, dash="dash"))

        fig.update_layout(
            title=dict(text="Earnings Call Sentiment vs Post-Earnings Price Return", font=dict(color=TEXT_LIGHT, size=16)),
            plot_bgcolor=CARD_BG,
            paper_bgcolor=BG_DARK,
            font=dict(color=TEXT_LIGHT),
            xaxis=dict(gridcolor=BORDER, title="Sentiment Score", range=[-1.1, 1.1], zeroline=False),
            yaxis=dict(gridcolor=BORDER, title="1-Day Price Return (%)", zeroline=False),
            legend=dict(bgcolor=CARD_BG, bordercolor=BORDER, borderwidth=1, title="Guidance Tone"),
            hovermode="closest",
            height=520,
        )
        st.plotly_chart(fig, use_container_width=True)

        # 5-day return chart
        if df["5-Day Return (%)"].notna().any():
            fig5 = go.Figure()
            df_sorted = df.sort_values("Sentiment")
            fig5.add_trace(go.Bar(
                x=df_sorted["Ticker"] + " " + df_sorted["Quarter"],
                y=df_sorted["5-Day Return (%)"],
                marker_color=[
                    "#34d399" if v >= 0 else "#f87171"
                    for v in df_sorted["5-Day Return (%)"].fillna(0)
                ],
                text=df_sorted["5-Day Return (%)"].apply(lambda v: f"{v:+.1f}%" if pd.notna(v) else "N/A"),
                textposition="outside",
            ))
            fig5.update_layout(
                title=dict(text="5-Day Post-Earnings Return by Call", font=dict(color=TEXT_LIGHT)),
                plot_bgcolor=CARD_BG,
                paper_bgcolor=BG_DARK,
                font=dict(color=TEXT_LIGHT),
                xaxis=dict(gridcolor=BORDER, tickangle=-30),
                yaxis=dict(gridcolor=BORDER, title="5-Day Return (%)", ticksuffix="%"),
                height=400,
            )
            st.plotly_chart(fig5, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — History
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("### Analysed Calls History")

    calls_all = load_calls()
    if not calls_all:
        st.info("No calls analysed yet. Run your first analysis in the **🎙️ Analyse Call** tab.")
    else:
        rows = []
        for c in reversed(calls_all):  # Most recent first
            pd_info = c.get("price_data", {})
            rows.append({
                "Ticker":         c.get("ticker", "—"),
                "Year":           c.get("year", "—"),
                "Quarter":        f"Q{c.get('quarter', '?')}",
                "Earnings Date":  c.get("earnings_date") or "—",
                "Overall Sentiment": c.get("overall_sentiment"),
                "Guidance":       c.get("guidance_tone", "—").capitalize(),
                "Fwd Score":      c.get("forward_looking_score"),
                "1D Return %":    pd_info.get("return_1d"),
                "5D Return %":    pd_info.get("return_5d"),
                "Analysed At":    c.get("analysed_at", "—")[:19].replace("T", " "),
            })

        df_hist = pd.DataFrame(rows)

        # Colour map for display
        def colour_sentiment(val):
            if val is None or not isinstance(val, float):
                return ""
            if val >= 0.3:
                return "color: #34d399"
            elif val <= -0.3:
                return "color: #f87171"
            return "color: #fbbf24"

        def colour_return(val):
            if val is None or not isinstance(val, float):
                return ""
            return "color: #34d399" if val >= 0 else "color: #f87171"

        st.dataframe(
            df_hist.style
                .applymap(colour_sentiment, subset=["Overall Sentiment", "Fwd Score"])
                .applymap(colour_return, subset=["1D Return %", "5D Return %"])
                .format({
                    "Overall Sentiment": lambda v: f"{v:+.2f}" if isinstance(v, float) else "—",
                    "Fwd Score":         lambda v: f"{v:+.2f}" if isinstance(v, float) else "—",
                    "1D Return %":       lambda v: f"{v:+.2f}%" if isinstance(v, float) else "—",
                    "5D Return %":       lambda v: f"{v:+.2f}%" if isinstance(v, float) else "—",
                }),
            use_container_width=True,
            hide_index=True,
        )

        # ── Detail expander ──────────────────────────────────────────────────
        st.markdown("---")
        st.markdown("#### Detailed View")
        tickers_list = [f"{c.get('ticker')} — Q{c.get('quarter')} {c.get('year')}" for c in reversed(calls_all)]
        selected = st.selectbox("Select a call", tickers_list, key="history_select")

        if selected:
            sel_idx = tickers_list.index(selected)
            sel_call = list(reversed(calls_all))[sel_idx]
            st.markdown(f"**Summary:** {sel_call.get('summary', 'N/A')}")

            themes_html = " ".join(
                f'<span class="theme-tag">{t}</span>'
                for t in sel_call.get("key_themes", [])
            )
            st.markdown("**Themes:** " + (themes_html or "—"), unsafe_allow_html=True)

            risks_html = " ".join(
                f'<span class="risk-tag">⚠ {r}</span>'
                for r in sel_call.get("risk_mentions", [])
            )
            st.markdown("**Risks:** " + (risks_html or "—"), unsafe_allow_html=True)

            st.markdown("**Speakers:**")
            for spk in sel_call.get("speakers", []):
                score = spk.get("sentiment_score", 0)
                bar = render_sentiment_bar(score)
                st.markdown(f"""
                <div class="speaker-card">
                  <div class="speaker-name">{spk.get('name', '—')}</div>
                  <div class="speaker-role">{spk.get('role', '')} · {spk.get('statements_count', 0)} statements</div>
                  <div style="display:flex;align-items:center;gap:0.8rem;margin:0.4rem 0;">
                    <div style="flex:1">{bar}</div>
                    <div style="color:{sentiment_color(score)};font-weight:700;font-family:'JetBrains Mono',monospace">{score:+.2f}</div>
                  </div>
                </div>""", unsafe_allow_html=True)

        # ── Export ──────────────────────────────────────────────────────────
        st.markdown("---")
        export_json = json.dumps(calls_all, indent=2, default=str)
        st.download_button(
            label="⬇ Export All as JSON",
            data=export_json,
            file_name="earnings_call_sentiment_history.json",
            mime="application/json",
        )
