"""
Speaker-level sentiment analysis of earnings call transcripts using Claude.
"""
from __future__ import annotations

import json
import os
import re

import anthropic


_MODEL = "claude-3-5-sonnet-20241022"

_SYSTEM_PROMPT = """\
You are an expert financial analyst specialising in earnings call sentiment analysis.
Your task is to analyse earnings call transcripts and extract structured, quantitative
sentiment data at the speaker level. You focus on:
- Identifying each unique speaker (name and role)
- Scoring sentiment on a continuous scale from -1.0 (very negative) to +1.0 (very positive)
- Extracting forward guidance tone and key business themes
- Flagging risk language and cautionary statements
- Measuring forward-looking optimism vs. hedging

Be precise, objective, and ground every score in specific language from the transcript.
"""

_ANALYSIS_PROMPT = """\
Analyse the following earnings call transcript for {ticker}.

Return ONLY a valid JSON object — no markdown, no prose — with this exact structure:

{{
  "ticker": "{ticker}",
  "speakers": [
    {{
      "name": "Full Name",
      "role": "CEO | CFO | COO | President | Analyst | Operator | Other",
      "statements_count": <integer>,
      "sentiment_score": <float -1.0 to 1.0>,
      "key_quotes": ["quote1", "quote2", "quote3"]
    }}
  ],
  "overall_sentiment": <float -1.0 to 1.0>,
  "guidance_tone": "positive | neutral | cautious | negative",
  "key_themes": ["theme1", "theme2", "theme3", "theme4", "theme5"],
  "risk_mentions": ["risk1", "risk2", "risk3"],
  "forward_looking_score": <float -1.0 to 1.0>,
  "summary": "2-3 sentence executive summary of the call sentiment."
}}

Rules:
- Include all named speakers with >= 2 statements.
- sentiment_score: weight heavily towards factual language; penalise hedging language.
- forward_looking_score: +1 = very bullish guidance, -1 = profit warnings / guidance withdrawal.
- key_quotes: pick the 3 most sentiment-revealing quotes per speaker (max 120 chars each).
- key_themes: top 5 business themes discussed.
- risk_mentions: specific risks named (macro, regulatory, competitive, operational).

TRANSCRIPT:
{transcript}
"""


def analyse_transcript(text: str, ticker: str) -> dict:
    """
    Analyse an earnings call transcript with Claude and return structured sentiment data.

    Parameters
    ----------
    text : str
        Raw earnings call transcript text.
    ticker : str
        Stock ticker symbol.

    Returns
    -------
    dict matching the schema described in the prompt above.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY environment variable is not set. "
            "Please set it before running the application."
        )

    client = anthropic.Anthropic(api_key=api_key)

    # Truncate transcript to ~80k characters to stay within context limits
    max_chars = 80_000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[TRANSCRIPT TRUNCATED FOR ANALYSIS]"

    prompt = _ANALYSIS_PROMPT.format(
        ticker=ticker.upper(),
        transcript=text,
    )

    message = client.messages.create(
        model=_MODEL,
        max_tokens=4096,
        system=_SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": prompt}
        ],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Claude returned invalid JSON: {exc}\n\nRaw response:\n{raw[:500]}"
        ) from exc

    # Ensure ticker is set correctly
    result["ticker"] = ticker.upper()
    return result
