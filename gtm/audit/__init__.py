"""Run the full passive reliability audit and turn findings into Issues.

Each Issue carries a human-readable `message` that becomes an outreach talking point.
Everything here is observed from public requests only (see ../docs/LEGAL.md).
"""
from __future__ import annotations

from ..config import Config
from ..models import AuditResult, Issue
from . import headers as _headers
from . import pagespeed as _pagespeed
from . import ssl_check as _ssl
from . import statuspage as _statuspage
from . import uptime as _uptime
from ..enrich.stack import server_is_outdated


def run_audit(cfg: Config, domain: str, with_pagespeed: bool = True) -> AuditResult:
    up = _uptime.probe(cfg, domain)
    if not up["reachable"]:
        return AuditResult(domain=domain, reachable=False,
                           error=up.get("error", "unreachable"),
                           issues=[Issue("unreachable", "high",
                                         "Homepage did not respond to a public request", 3)])

    res = AuditResult(
        domain=domain, reachable=True,
        status_code=up["status_code"], ttfb_ms=up["ttfb_ms"],
    )

    hdr = _headers.check_headers(cfg, domain)
    res.server_banner = hdr.get("server")
    res.missing_security_headers = hdr.get("missing", [])

    ssl_info = _ssl.cert_info(domain, cfg.request_timeout)
    res.ssl_days_left = ssl_info.get("days_left")

    res.has_status_page = _statuspage.has_status_page(cfg, domain)

    if with_pagespeed:
        res.pagespeed_score = _pagespeed.perf_score(cfg, domain)

    res.issues = _build_issues(res)
    return res


def _build_issues(r: AuditResult) -> list[Issue]:
    issues: list[Issue] = []

    if r.status_code and r.status_code >= 400:
        issues.append(Issue("bad_status", "high",
                            f"Homepage returns HTTP {r.status_code}", 3))

    if r.ttfb_ms is not None and r.ttfb_ms > 1500:
        issues.append(Issue("slow_ttfb", "medium",
                            f"Slow time-to-first-byte (~{int(r.ttfb_ms)} ms) from a cold request", 2))

    if r.ssl_days_left is not None:
        if r.ssl_days_left < 0:
            issues.append(Issue("ssl_expired", "high", "TLS certificate has EXPIRED", 3))
        elif r.ssl_days_left < 21:
            issues.append(Issue("ssl_expiring", "high",
                                f"TLS certificate expires in {r.ssl_days_left} days", 2))

    if r.has_status_page is False:
        issues.append(Issue("no_status_page", "low",
                            "No public status page found — worth having before scaling", 1))

    if r.pagespeed_score is not None and r.pagespeed_score < 50:
        issues.append(Issue("low_pagespeed", "medium",
                            f"Lighthouse performance score is {r.pagespeed_score}/100 (mobile)", 2))

    if r.missing_security_headers:
        miss = ", ".join(r.missing_security_headers[:4])
        issues.append(Issue("missing_headers", "low",
                            f"Missing security headers: {miss}", 1))

    outdated = server_is_outdated(r.server_banner)
    if outdated:
        issues.append(Issue("old_server", "low", outdated, 1))

    return issues
