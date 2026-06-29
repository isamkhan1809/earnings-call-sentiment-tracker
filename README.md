<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&height=220&color=gradient&customColorList=6,8,12,14,20&text=Earnings%20Call%20Sentiment%20Tracker&fontColor=ffffff&fontSize=36&fontAlignY=38&animation=fadeIn&desc=SEC%20EDGAR%20%7C%20Claude%20AI%20%7C%20yFinance%20%7C%20Speaker-Level%20Analysis&descAlignY=58&descSize=15" />
</p>

<p align="center">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=22&pause=1000&color=9333EA&center=true&vCenter=true&multiline=true&repeat=true&width=700&height=120&lines=Earnings+Call+Sentiment+Tracker;SEC+EDGAR+%7C+Claude+AI+%7C+yFinance;Speaker-Level+Sentiment+Analysis;CEO%2FCFO+Tone+vs+Stock+Price+Movement" alt="Typing SVG" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Anthropic-191919?style=for-the-badge&logo=anthropic&logoColor=white" />
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" />
  <img src="https://img.shields.io/badge/License-MIT-9333EA?style=for-the-badge" />
</p>

---

## Overview

**Earnings Call Sentiment Tracker** is a financial intelligence tool that automatically fetches earnings call transcripts from the SEC EDGAR database, runs speaker-level sentiment analysis using Claude AI, and correlates the tone of executives (CEO, CFO) against actual post-earnings stock price movements.

Whether you are a quant researcher, a fund analyst, or a retail investor studying management communication patterns, this tool turns raw earnings call language into structured, quantitative signals.

---

## Features

- **Auto-fetch transcripts** from SEC EDGAR's full-text search API (8-K filings)
- **Speaker-level sentiment scoring** — separate sentiment scores for CEO, CFO, analysts, and others
- **Claude-powered analysis** — extracts themes, risk language, guidance tone, and key quotes
- **Post-earnings price tracking** via yFinance (1-day and 5-day returns)
- **Interactive scatter plots** — sentiment score vs. price return across all analysed calls
- **Persistent history** — all analysed calls stored locally in `data/calls.json`
- **Dark purple UI** — built with Streamlit, styled for financial professionals
- **Manual paste fallback** — paste any transcript when EDGAR auto-fetch is unavailable

---

## Data Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                     EARNINGS CALL SENTIMENT TRACKER                 │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
        ┌───────────────────▼───────────────────┐
        │           SEC EDGAR API               │
        │  efts.sec.gov · 8-K · full-text       │
        │  search by ticker + quarter + date     │
        └───────────────────┬───────────────────┘
                            │  raw transcript text
        ┌───────────────────▼───────────────────┐
        │         Claude claude-3-5-sonnet       │
        │  · Speaker identification              │
        │  · Per-speaker sentiment (-1 → +1)     │
        │  · Key quotes extraction               │
        │  · Guidance tone classification        │
        │  · Risk & theme detection              │
        │  · Forward-looking score               │
        └───────────────────┬───────────────────┘
                            │  structured JSON
        ┌───────────────────▼───────────────────┐
        │           yFinance                     │
        │  · 1-day post-earnings return          │
        │  · 5-day post-earnings return          │
        │  · Price series for charts             │
        └───────────────────┬───────────────────┘
                            │
        ┌───────────────────▼───────────────────┐
        │         Streamlit Dashboard            │
        │  · Speaker sentiment cards             │
        │  · Sentiment vs price scatter          │
        │  · History table with export           │
        └───────────────────────────────────────┘
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/isamkhan1809/earnings-call-sentiment-tracker.git
cd earnings-call-sentiment-tracker
pip install -r requirements.txt
```

### 2. Set your API key

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### 3. Run the app

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`.

---

## Metrics Extracted

| Metric | Description | Range |
|--------|-------------|-------|
| **Overall Sentiment** | Weighted aggregate sentiment of all speakers | -1.0 → +1.0 |
| **Speaker Sentiment** | Individual score per CEO / CFO / analyst | -1.0 → +1.0 |
| **Forward-Looking Score** | Optimism of guidance language | -1.0 → +1.0 |
| **Guidance Tone** | Categorical tone of forward guidance | positive / neutral / cautious / negative |
| **Key Themes** | Top 5 topics discussed on the call | list of strings |
| **Risk Mentions** | Specific named risks (macro, regulatory, competitive) | list of strings |
| **Key Quotes** | 3 most sentiment-revealing quotes per speaker | list of strings |
| **1-Day Return** | Stock price % change the day after earnings | percentage |
| **5-Day Return** | Stock price % change 5 trading days after earnings | percentage |

---

## Project Structure

```
earnings-call-sentiment-tracker/
├── app.py                   # Streamlit application (3 tabs)
├── requirements.txt
├── data/
│   └── calls.json           # Persistent analysis history
└── analyser/
    ├── __init__.py
    ├── edgar.py             # SEC EDGAR transcript fetcher
    ├── sentiment.py         # Claude sentiment analysis engine
    └── price_data.py        # yFinance post-earnings price data
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Your Anthropic API key |

---

## License

MIT — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&height=120&color=gradient&customColorList=6,8,12,14,20&section=footer" />
</p>
