"""Push HOT leads (and, for warm leads, real incidents) to a Telegram chat."""
from __future__ import annotations

from typing import Iterable

import requests

from ..config import Config
from ..models import Lead

API = "https://api.telegram.org/bot{token}/sendMessage"


def _format(lead: Lead) -> str:
    c = lead.company
    head = f"🔥 *{lead.tier}* {lead.score}/100 — {c.name}"
    if c.domain:
        head += f"  ({c.domain})"
    lines = [head, ""]
    for p in lead.talking_points[:6]:
        lines.append(f"• {p}")
    if lead.hiring.careers_url:
        lines.append(f"\nCareers: {lead.hiring.careers_url}")
    if c.round and c.round.raw_url:
        lines.append(f"Filing: {c.round.raw_url}")
    return "\n".join(lines)


def notify_telegram(cfg: Config, leads: Iterable[Lead], only_tier: str = "HOT") -> int:
    """Send one message per matching lead. Returns count sent. No-op without creds."""
    if not cfg.telegram_bot_token or not cfg.telegram_chat_id:
        return 0
    sent = 0
    url = API.format(token=cfg.telegram_bot_token)
    for lead in leads:
        if only_tier and lead.tier != only_tier:
            continue
        try:
            resp = requests.post(url, timeout=cfg.request_timeout, json={
                "chat_id": cfg.telegram_chat_id,
                "text": _format(lead),
                "parse_mode": "Markdown",
                "disable_web_page_preview": True,
            })
            if resp.status_code == 200:
                sent += 1
        except requests.RequestException:
            continue
    return sent
