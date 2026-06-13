"""Core data model for the GTM-DevOps pipeline.

Flow:  Round  ->  Company  ->  (AuditResult + HiringSignal)  ->  Lead
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Optional


@dataclass
class Round:
    """A funding event sourced from EDGAR Form D or a news feed."""
    company_name: str
    source: str                       # "edgar" | "news" | ...
    date: str                         # ISO date of the filing / announcement
    amount_usd: Optional[float] = None
    round_type: Optional[str] = None  # "Seed" | "Series A" | ... (best-effort)
    sector: Optional[str] = None
    raw_url: Optional[str] = None
    cik: Optional[str] = None         # SEC issuer id, when from EDGAR


@dataclass
class Company:
    name: str
    domain: Optional[str] = None
    domain_confidence: float = 0.0    # 0..1, low values are flagged for review
    round: Optional[Round] = None


@dataclass
class HiringSignal:
    """Result of checking public ATS boards for infra roles."""
    is_hiring_infra: bool = False
    ats: Optional[str] = None         # "greenhouse" | "lever" | "ashby"
    slug: Optional[str] = None        # the board slug that resolved (for JD fetch)
    matched_titles: list[str] = field(default_factory=list)
    total_jobs: int = 0               # all open roles — a rough company-size proxy
    careers_url: Optional[str] = None


@dataclass
class Contact:
    """A decision-maker found via a data provider (never LinkedIn scraping)."""
    name: Optional[str] = None
    first_name: Optional[str] = None
    title: Optional[str] = None
    email: Optional[str] = None
    seniority: Optional[str] = None
    relevance: int = 0                # 0..100 — fit as the DevOps/SRE buyer
    source: Optional[str] = None      # "hunter" | "apollo" | "clay" | ...


@dataclass
class Issue:
    """A single observable reliability gap. `weight` feeds the score."""
    key: str
    severity: str                     # "high" | "medium" | "low"
    message: str                      # human-readable talking point
    weight: int = 1


@dataclass
class AuditResult:
    domain: str
    reachable: bool = True
    status_code: Optional[int] = None
    ttfb_ms: Optional[float] = None
    has_cdn: Optional[bool] = None
    ssl_days_left: Optional[int] = None
    has_status_page: Optional[bool] = None
    pagespeed_score: Optional[int] = None      # 0..100, Lighthouse perf
    server_banner: Optional[str] = None
    missing_security_headers: list[str] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class Lead:
    company: Company
    hiring: HiringSignal
    audit: Optional[AuditResult] = None
    score: int = 0
    tier: str = "COLD"                # "HOT" | "WARM" | "COLD"
    talking_points: list[str] = field(default_factory=list)
    contacts: list = field(default_factory=list)   # list[Contact], top-N HOT only
    brief: Optional[str] = None       # human-readable research brief (HOT only)
    opener: Optional[str] = None      # one personalized first line (HOT only)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_row(self) -> dict[str, Any]:
        """Flat row for Sheets/CSV."""
        c, r, a = self.company, (self.company.round if self.company else None), self.audit
        return {
            "company": c.name,
            "domain": c.domain or "",
            "round_type": (r.round_type if r else "") or "",
            "amount_usd": (r.amount_usd if r else "") or "",
            "round_date": (r.date if r else "") or "",
            "hiring_infra": self.hiring.is_hiring_infra,
            "hiring_titles": "; ".join(self.hiring.matched_titles),
            "ssl_days_left": (a.ssl_days_left if a else "") if a else "",
            "pagespeed": (a.pagespeed_score if a else "") if a else "",
            "has_status_page": (a.has_status_page if a else "") if a else "",
            "issues": len(a.issues) if a else 0,
            "score": self.score,
            "tier": self.tier,
            "contacts": "; ".join(
                f"{c.first_name or c.name or ''} <{c.email}>".strip()
                for c in self.contacts if getattr(c, "email", None)),
            "opener": self.opener or "",
            "talking_points": " | ".join(self.talking_points),
        }
