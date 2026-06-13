"""Find the decision-maker (ЛПР) at a company — via data providers, NOT scraping.

Why not a LinkedIn scraper: it violates LinkedIn's ToS (the hiQ v. LinkedIn case
turned on breach-of-contract; LinkedIn enforces with account bans + suit), and you'd
be racing the best anti-bot team in the industry. Providers (Hunter, Apollo, Clay,
Cognism) absorb that risk and expose people-by-title at a domain. See docs/STRATEGY_REVIEW.md.

This module ships a working Hunter.io implementation and a `Provider` protocol so
Clay/Apollo slot in. It also sizes multi-threading to company size (small startup =
one contact; emailing five people at a 15-person company reads as spam).
"""
from __future__ import annotations

import re
from typing import Callable, Optional

from ..config import Config
from ..http import get
from ..models import Contact

Provider = Callable[[Config, str], list]  # (cfg, domain) -> list[Contact]

HUNTER = "https://api.hunter.io/v2/domain-search?domain={d}&limit=25&api_key={k}"

# Titles that own/influence a DevOps/SRE buy, with base relevance. Matched as
# substrings against the person's position (case-insensitive).
_TITLE_WEIGHTS = [
    ("head of platform", 96), ("head of infrastructure", 96), ("head of devops", 96),
    ("head of sre", 96), ("director of platform", 90), ("director of infrastructure", 90),
    ("chief technology officer", 92), ("cto", 92),
    ("vp of engineering", 88), ("vp engineering", 88), ("head of engineering", 84),
    ("director of engineering", 80), ("platform", 72), ("infrastructure", 72),
    ("engineering manager", 60), ("co-founder", 64), ("founder", 62), ("ceo", 48),
]
_SENIORITY_BONUS = {"executive": 12, "senior": 6, "junior": -10}


def _relevance(position: Optional[str], seniority: Optional[str], dept: Optional[str]) -> int:
    pos = (position or "").lower()
    score = 0
    for needle, w in _TITLE_WEIGHTS:
        if needle in pos:
            score = max(score, w)
    if (dept or "").lower() in ("it", "engineering", "developer", "devops"):
        score += 6
    score += _SENIORITY_BONUS.get((seniority or "").lower(), 0)
    return max(0, min(100, score))


def hunter_provider(cfg: Config, domain: str) -> list[Contact]:
    """Hunter.io domain search. Returns [] without an API key (no-op, never raises)."""
    if not cfg.hunter_api_key:
        return []
    try:
        resp = get(HUNTER.format(d=domain, k=cfg.hunter_api_key), cfg.user_agent,
                   cfg.request_timeout)
        if resp.status_code != 200:
            return []
        emails = resp.json().get("data", {}).get("emails", [])
    except (ValueError, OSError):
        return []

    out: list[Contact] = []
    for e in emails:
        first = e.get("first_name")
        last = e.get("last_name")
        name = " ".join(x for x in (first, last) if x) or None
        out.append(Contact(
            name=name, first_name=first, title=e.get("position"),
            email=e.get("value"), seniority=e.get("seniority"),
            relevance=_relevance(e.get("position"), e.get("seniority"), e.get("department")),
            source="hunter",
        ))
    return out


def _thread_count(total_jobs: int) -> int:
    """How many people to contact, scaled to company size (open-role proxy)."""
    if total_jobs >= 60:
        return 3
    if total_jobs >= 15:
        return 2
    return 1


def pick_decision_makers(contacts: list, total_jobs: int = 0,
                         min_relevance: int = 50) -> list:
    """Sort by relevance, keep the buyers, and cap thread count by company size."""
    ranked = sorted((c for c in contacts if getattr(c, "email", None)),
                    key=lambda c: c.relevance, reverse=True)
    qualified = [c for c in ranked if c.relevance >= min_relevance] or ranked[:1]
    return qualified[:_thread_count(total_jobs)]


def find_decision_makers(cfg: Config, domain: str, total_jobs: int = 0,
                         provider: Optional[Provider] = None) -> list:
    """End-to-end: provider lookup -> ranked, size-capped decision-makers."""
    provider = provider or hunter_provider
    return pick_decision_makers(provider(cfg, domain), total_jobs)
