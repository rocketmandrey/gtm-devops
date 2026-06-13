"""Company name -> primary website domain.

Primary: Clearbit's free autocomplete endpoint (no auth, public). Fallback: guess
`<slug>.com` and verify it resolves and references the company. Returns a confidence
in 0..1; low-confidence rows should be flagged for human review (see PRD risks).
"""
from __future__ import annotations

import difflib
import re
from typing import Optional

from ..config import Config
from ..http import get

CLEARBIT = "https://autocomplete.clearbit.com/v1/companies/suggest?query={q}"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _similar(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()


def resolve_domain(cfg: Config, name: str) -> tuple[Optional[str], float]:
    """Return (domain, confidence)."""
    # 1) Clearbit autocomplete — best signal, free.
    try:
        resp = get(CLEARBIT.format(q=name), cfg.user_agent, cfg.request_timeout)
        if resp.status_code == 200:
            for item in resp.json():
                cand_name = item.get("name", "")
                domain = item.get("domain")
                if domain:
                    sim = _similar(name, cand_name)
                    # exact-ish name match -> high confidence
                    conf = 0.9 if sim >= 0.8 else max(0.5, sim)
                    return domain, round(conf, 2)
    except (ValueError, OSError):
        pass

    # 2) Guess <slug>.com and verify.
    slug = _slug(name)
    if not slug:
        return None, 0.0
    guess = f"{slug}.com"
    try:
        resp = get(f"https://{guess}", cfg.user_agent, cfg.request_timeout,
                   allow_redirects=True)
        if resp.status_code < 400:
            body = resp.text[:20000].lower()
            mentions = name.lower().split()[0] in body
            return guess, 0.6 if mentions else 0.35
    except OSError:
        pass
    return None, 0.0
