"""TLS certificate metadata from the public handshake — expiry + issuer.

Reads only what the server presents during a normal TLS connection. No probing.
"""
from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone
from typing import Optional


def cert_info(domain: str, timeout: float = 10.0) -> dict:
    """Return {days_left, not_after, issuer, error}."""
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((domain, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
    except (socket.gaierror, socket.timeout, ssl.SSLError, ConnectionError, OSError) as exc:
        return {"days_left": None, "not_after": None, "issuer": None, "error": str(exc)}

    not_after = cert.get("notAfter")
    days_left: Optional[int] = None
    if not_after:
        try:
            exp = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(
                tzinfo=timezone.utc)
            days_left = (exp - datetime.now(timezone.utc)).days
        except ValueError:
            pass

    issuer = None
    for tup in cert.get("issuer", ()):  # tuple of ((key,val),)
        for k, v in tup:
            if k == "organizationName":
                issuer = v
    return {"days_left": days_left, "not_after": not_after, "issuer": issuer, "error": None}
