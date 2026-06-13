"""Funding-announcement ingestion from RSS/Atom feeds.

News feeds carry the *round name* and often the amount, which EDGAR doesn't state
cleanly. Parsing is regex-based by default; an optional LLM extractor (Anthropic)
can be plugged in for messier headlines.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Optional

from ..config import Config
from ..http import get
from ..models import Round

# "Acme raises $12M Series A", "Foo lands $5 million seed round", etc.
_AMOUNT_RE = re.compile(r"\$\s?(\d+(?:\.\d+)?)\s?(k|m|b|million|billion|thousand)?", re.I)
_ROUND_RE = re.compile(r"\b(pre-seed|seed|series\s+[a-f]|growth|bridge)\b", re.I)
_RAISES_RE = re.compile(
    r"^(?P<company>[A-Z0-9][\w&.\- ]{1,40}?)\s+"
    r"(?:raises|lands|secures|closes|nabs|banks|picks up|scores)\b",
    re.I,
)
_MULT = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}


def _parse_amount(text: str) -> Optional[float]:
    m = _AMOUNT_RE.search(text)
    if not m:
        return None
    val = float(m.group(1))
    unit = (m.group(2) or "").lower()
    return val * _MULT.get(unit, 1.0)


def _parse_round(text: str) -> Optional[str]:
    m = _ROUND_RE.search(text)
    return m.group(1).title() if m else None


def _parse_company(title: str) -> Optional[str]:
    m = _RAISES_RE.match(title.strip())
    return m.group("company").strip() if m else None


def _iter_items(content: bytes):
    """Yield (title, link, date) from RSS or Atom bytes."""
    root = ET.fromstring(content)
    # RSS 2.0
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        date = (item.findtext("pubDate") or "").strip()
        yield title, link, date
    # Atom
    for entry in root.iter("{http://www.w3.org/2005/Atom}entry"):
        title = (entry.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
        link_el = entry.find("{http://www.w3.org/2005/Atom}link")
        link = link_el.get("href", "") if link_el is not None else ""
        date = (entry.findtext("{http://www.w3.org/2005/Atom}updated") or "").strip()
        yield title, link, date


def parse_news_feeds(cfg: Config, llm_extract=None) -> list[Round]:
    """Parse all `cfg.news_feeds`. `llm_extract(title)->dict|None` is optional."""
    rounds: list[Round] = []
    for feed_url in cfg.news_feeds:
        try:
            resp = get(feed_url, cfg.user_agent, cfg.request_timeout)
            if resp.status_code != 200:
                continue
            for title, link, date in _iter_items(resp.content):
                company = _parse_company(title)
                amount = _parse_amount(title)
                round_type = _parse_round(title)
                if not company and llm_extract is not None:
                    info = llm_extract(title) or {}
                    company = info.get("company")
                    amount = amount or info.get("amount_usd")
                    round_type = round_type or info.get("round_type")
                if not company:
                    continue
                rounds.append(Round(
                    company_name=company, source="news", date=date or "",
                    amount_usd=amount, round_type=round_type, raw_url=link,
                ))
        except (ET.ParseError, OSError):
            continue
    return rounds


def anthropic_extractor(api_key: str, model: str = "claude-haiku-4-5-20251001"):
    """Return an `llm_extract` callable backed by Anthropic, or None if unavailable.

    Haiku is the right tier for cheap, high-volume headline extraction.
    """
    try:
        import anthropic  # type: ignore
    except Exception:
        return None
    client = anthropic.Anthropic(api_key=api_key)
    schema_hint = (
        'Extract funding info from the headline as JSON with keys '
        '"company", "amount_usd" (number or null), "round_type" (string or null). '
        'If it is not a funding announcement, return {"company": null}.'
    )

    def _extract(title: str) -> Optional[dict]:
        try:
            msg = client.messages.create(
                model=model, max_tokens=200,
                messages=[{"role": "user", "content": f"{schema_hint}\n\nHeadline: {title}"}],
            )
            import json
            text = msg.content[0].text
            start, end = text.find("{"), text.rfind("}")
            return json.loads(text[start:end + 1]) if start >= 0 else None
        except Exception:
            return None

    return _extract
