"""Uptime / latency probe — a single public GET. No intrusion (see LEGAL.md)."""
from __future__ import annotations

import time
from typing import Optional

from ..config import Config
from ..http import session


def probe(cfg: Config, domain: str) -> dict:
    """Return {reachable, status_code, ttfb_ms, redirects, final_url}."""
    url = f"https://{domain}"
    s = session(cfg.user_agent)
    t0 = time.perf_counter()
    try:
        resp = s.get(url, timeout=cfg.request_timeout, allow_redirects=True, stream=True)
        # TTFB ~ time to headers; read a byte to be safe then close.
        ttfb_ms = (time.perf_counter() - t0) * 1000.0
        status = resp.status_code
        redirects = len(resp.history)
        final_url = resp.url
        resp.close()
        return {
            "reachable": True, "status_code": status, "ttfb_ms": round(ttfb_ms, 1),
            "redirects": redirects, "final_url": final_url,
        }
    except Exception as exc:  # noqa: BLE001 - any network failure == unreachable
        return {"reachable": False, "status_code": None, "ttfb_ms": None,
                "redirects": 0, "final_url": url, "error": str(exc)}
