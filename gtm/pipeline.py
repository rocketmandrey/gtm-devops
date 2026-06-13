"""End-to-end pipeline: ingest -> resolve -> enrich -> audit -> score -> sink.

Designed to run as a daily job. Network-bound stages are wrapped so one bad company
never kills the batch. Returns the scored, sorted list of Leads.
"""
from __future__ import annotations

from typing import Callable, Optional

from .audit import run_audit
from .config import Config
from .enrich import check_hiring, resolve_domain
from .funding import parse_news_feeds
from .funding.edgar import recent_form_d, to_companies
from .models import Company, Lead
from .scoring import build_lead


def gather_companies(cfg: Config, use_edgar: bool = True, use_news: bool = True) -> list[Company]:
    companies: list[Company] = []
    if use_edgar:
        companies.extend(to_companies(recent_form_d(cfg)))
    if use_news and cfg.news_feeds:
        companies.extend(to_companies(parse_news_feeds(cfg)))
    # De-dup by lowercased name, keep the first (EDGAR-first ordering).
    seen: set[str] = set()
    unique: list[Company] = []
    for c in companies:
        key = c.name.lower()
        if key and key not in seen:
            seen.add(key)
            unique.append(c)
    return unique


def process_company(cfg: Config, company: Company, with_pagespeed: bool = True) -> Optional[Lead]:
    """Resolve, enrich and audit a single company into a scored Lead."""
    domain, conf = resolve_domain(cfg, company.name)
    company.domain, company.domain_confidence = domain, conf

    hiring = check_hiring(cfg, company.name, domain)

    audit = None
    if domain:
        try:
            audit = run_audit(cfg, domain, with_pagespeed=with_pagespeed)
        except Exception:  # noqa: BLE001 - never let one audit kill the batch
            audit = None

    return build_lead(cfg, company, hiring, audit)


def run(cfg: Config, limit: Optional[int] = None, with_pagespeed: bool = True,
        on_progress: Optional[Callable[[int, int, Company], None]] = None) -> list[Lead]:
    companies = gather_companies(cfg)
    if limit:
        companies = companies[:limit]

    leads: list[Lead] = []
    total = len(companies)
    for i, company in enumerate(companies, 1):
        if on_progress:
            on_progress(i, total, company)
        try:
            lead = process_company(cfg, company, with_pagespeed=with_pagespeed)
            if lead:
                leads.append(lead)
        except Exception:  # noqa: BLE001
            continue

    leads.sort(key=lambda l: l.score, reverse=True)
    return leads
