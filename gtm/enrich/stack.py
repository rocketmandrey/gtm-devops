"""Passive tech-stack fingerprint from public response headers + HTML.

Strictly what a normal browser sees on one GET (see LEGAL.md). Used both as a
talking point ("running an old nginx") and to detect CDN presence.
"""
from __future__ import annotations

import re
from typing import Optional

from ..config import Config
from ..http import get

_CDN_HINTS = {
    "cloudflare": ("server", "cloudflare"),
    "fastly": ("x-served-by", "cache"),
    "cloudfront": ("via", "cloudfront"),
    "akamai": ("server", "akamaighost"),
    "vercel": ("server", "vercel"),
    "netlify": ("server", "netlify"),
}
_JS_HINTS = {
    "Next.js": re.compile(r"/_next/|__NEXT_DATA__", re.I),
    "Nuxt": re.compile(r"__NUXT__|/_nuxt/", re.I),
    "React": re.compile(r"data-reactroot|react(?:-dom)?\.production", re.I),
    "Vue": re.compile(r"data-v-[0-9a-f]{8}", re.I),
    "WordPress": re.compile(r"/wp-content/|/wp-includes/", re.I),
}


def fingerprint_stack(cfg: Config, domain: str) -> dict:
    """Return {server, x_powered_by, cdn, frameworks[]}. Best-effort, never raises."""
    out: dict = {"server": None, "x_powered_by": None, "cdn": None, "frameworks": []}
    try:
        resp = get(f"https://{domain}", cfg.user_agent, cfg.request_timeout,
                   allow_redirects=True)
    except OSError:
        return out

    headers = {k.lower(): v for k, v in resp.headers.items()}
    out["server"] = headers.get("server")
    out["x_powered_by"] = headers.get("x-powered-by")

    for cdn, (hkey, needle) in _CDN_HINTS.items():
        if needle in (headers.get(hkey, "") or "").lower():
            out["cdn"] = cdn
            break

    body = resp.text[:60000]
    out["frameworks"] = [name for name, rx in _JS_HINTS.items() if rx.search(body)]
    return out


def server_is_outdated(server_banner: Optional[str]) -> Optional[str]:
    """If the Server header leaks an old version, return a talking point else None."""
    if not server_banner:
        return None
    m = re.search(r"nginx/(\d+)\.(\d+)", server_banner.lower())
    if m and (int(m.group(1)), int(m.group(2))) < (1, 25):
        return f"Server header advertises {server_banner} (dated; consider hiding the version)"
    m = re.search(r"apache/(\d+)\.(\d+)", server_banner.lower())
    if m and (int(m.group(1)), int(m.group(2))) < (2, 4):
        return f"Server header advertises {server_banner} (dated)"
    return None
