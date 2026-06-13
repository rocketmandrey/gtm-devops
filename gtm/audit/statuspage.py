"""Detect whether a company runs a public status page.

A *missing* status page is a useful talking point for a scaling, just-funded team.
Probes the common `status.<domain>` host and known providers; non-intrusive.
"""
from __future__ import annotations

from ..config import Config
from ..http import get

_CANDIDATES = ("status.{d}", "{d}/status", "{d}/status.html")
_PROVIDER_NEEDLES = ("statuspage.io", "betteruptime", "instatus", "status.io",
                     "uptime.com", "incident.io", "All Systems Operational")


def has_status_page(cfg: Config, domain: str) -> bool:
    for tpl in _CANDIDATES:
        host = tpl.format(d=domain)
        url = host if host.startswith(domain + "/") else f"https://{host}"
        if "/" in host and not host.startswith("status."):
            url = f"https://{host}"
        try:
            resp = get(url, cfg.user_agent, cfg.request_timeout, retries=0,
                       allow_redirects=True)
        except OSError:
            continue
        if resp.status_code < 400:
            body = resp.text[:30000].lower()
            if any(n.lower() in body for n in _PROVIDER_NEEDLES) or "status." in resp.url:
                return True
    return False
