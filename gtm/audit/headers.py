"""Security-header check from public response headers."""
from __future__ import annotations

from ..config import Config
from ..http import get

# Friendly names for talking points.
_NICE = {
    "strict-transport-security": "HSTS",
    "content-security-policy": "Content-Security-Policy",
    "x-content-type-options": "X-Content-Type-Options",
    "x-frame-options": "X-Frame-Options",
    "referrer-policy": "Referrer-Policy",
}


def check_headers(cfg: Config, domain: str) -> dict:
    """Return {missing[], server, x_powered_by}."""
    try:
        resp = get(f"https://{domain}", cfg.user_agent, cfg.request_timeout,
                   allow_redirects=True)
    except OSError as exc:
        return {"missing": [], "server": None, "x_powered_by": None, "error": str(exc)}

    present = {k.lower() for k in resp.headers}
    missing = [_NICE.get(h, h) for h in cfg.security_headers if h not in present]
    return {
        "missing": missing,
        "server": resp.headers.get("Server"),
        "x_powered_by": resp.headers.get("X-Powered-By"),
        "error": None,
    }
