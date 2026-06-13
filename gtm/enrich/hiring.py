"""Hiring-intent detection via public ATS job boards — the strongest buy signal.

Greenhouse, Lever and Ashby expose public JSON job boards. We derive candidate
board slugs from the company name/domain, probe each ATS, and scan titles for
infra/SRE/DevOps roles. All endpoints are public and unauthenticated.
"""
from __future__ import annotations

import re
from typing import Optional

from ..config import Config
from ..http import get
from ..models import HiringSignal

GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
LEVER = "https://api.lever.co/v0/postings/{slug}?mode=json"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/{slug}"

# No trailing \b: "engineer" must also match "engineering" (e.g. "Production Engineering").
_INFRA_RE = re.compile(
    r"\b(devops|sre\b|site\s+reliability|platform\s+engineer|infrastructure|"
    r"cloud\s+engineer|kubernetes|observability|reliability\s+engineer|"
    r"systems\s+engineer|production\s+engineer)",
    re.I,
)


def _candidate_slugs(name: str, domain: Optional[str]) -> list[str]:
    slugs: list[str] = []
    if domain:
        slugs.append(domain.split(".")[0])
    base = re.sub(r"[^a-z0-9]+", "", name.lower())
    if base:
        slugs.append(base)
    hyphen = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if hyphen and hyphen not in slugs:
        slugs.append(hyphen)
    # de-dup, keep order
    seen: set[str] = set()
    return [s for s in slugs if s and not (s in seen or seen.add(s))]


def _greenhouse(cfg: Config, slug: str) -> Optional[list[str]]:
    resp = get(GREENHOUSE.format(slug=slug), cfg.user_agent, cfg.request_timeout)
    if resp.status_code != 200:
        return None
    jobs = resp.json().get("jobs", [])
    return [j.get("title", "") for j in jobs]


def _lever(cfg: Config, slug: str) -> Optional[list[str]]:
    resp = get(LEVER.format(slug=slug), cfg.user_agent, cfg.request_timeout)
    if resp.status_code != 200:
        return None
    data = resp.json()
    if not isinstance(data, list):
        return None
    return [j.get("text", "") for j in data]


def _ashby(cfg: Config, slug: str) -> Optional[list[str]]:
    resp = get(ASHBY.format(slug=slug), cfg.user_agent, cfg.request_timeout)
    if resp.status_code != 200:
        return None
    jobs = resp.json().get("jobs", [])
    return [j.get("title", "") for j in jobs]


_ATS = (("greenhouse", _greenhouse, "https://boards.greenhouse.io/{slug}"),
        ("lever", _lever, "https://jobs.lever.co/{slug}"),
        ("ashby", _ashby, "https://jobs.ashbyhq.com/{slug}"))


def check_hiring(cfg: Config, name: str, domain: Optional[str] = None) -> HiringSignal:
    """Probe ATS boards; return the first that resolves, flagging infra roles."""
    slugs = cfg.ats_slugs_hint.get(name)
    slug_list = [slugs] if isinstance(slugs, str) else _candidate_slugs(name, domain)

    for slug in slug_list:
        for ats_name, fetch, careers_tpl in _ATS:
            try:
                titles = fetch(cfg, slug)
            except (ValueError, OSError):
                titles = None
            if titles is None:
                continue
            matched = [t.strip() for t in titles if t and _INFRA_RE.search(t)]
            return HiringSignal(
                is_hiring_infra=bool(matched),
                ats=ats_name,
                slug=slug,
                matched_titles=matched,
                total_jobs=len(titles),
                careers_url=careers_tpl.format(slug=slug),
            )
    return HiringSignal(is_hiring_infra=False)
