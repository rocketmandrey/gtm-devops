"""Thin HTTP helper: a shared session, polite UA, timeouts, light retry.

Keeps every module honest about being a normal browser-like client (see LEGAL.md).
"""
from __future__ import annotations

import time
from typing import Optional

import requests

_session: Optional[requests.Session] = None


def session(user_agent: str) -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        s.headers.update({"User-Agent": user_agent, "Accept-Encoding": "gzip"})
        _session = s
    else:
        _session.headers["User-Agent"] = user_agent
    return _session


def get(url: str, user_agent: str, timeout: float = 15.0, retries: int = 2,
        **kwargs) -> requests.Response:
    s = session(user_agent)
    last_exc: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            return s.get(url, timeout=timeout, **kwargs)
        except requests.RequestException as exc:  # network hiccup -> backoff
            last_exc = exc
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    assert last_exc is not None
    raise last_exc
