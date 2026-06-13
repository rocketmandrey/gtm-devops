"""Fill `{{placeholder}}` email templates from a scored Lead.

Templates are plain Markdown in ./templates/. Unknown placeholders are left blank so
a human reviewer can spot and finish them (we never auto-send — see docs/PLAYBOOK.md).
"""
from __future__ import annotations

import os
import re
from typing import Optional

from ..config import Config
from ..models import Lead

_DIR = os.path.join(os.path.dirname(__file__), "templates")
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")

SEQUENCE = ["01_first_touch", "02_followup_value", "03_incident_trigger", "04_breakup"]
_NON_FINDING = ("Recently raised", "Hiring infra")


def available_templates() -> list[str]:
    return [f[:-3] for f in sorted(os.listdir(_DIR)) if f.endswith(".md")]


def _context(cfg: Config, lead: Lead, contact: Optional[dict],
             incident_summary: str = "") -> dict[str, str]:
    contact = contact or {}
    c, r, a = lead.company, lead.company.round, lead.audit
    tps = lead.talking_points
    findings = [p for p in tps if not p.startswith(_NON_FINDING)]
    # Audit issue count if we have one; else count "finding-like" talking points.
    issue_count = len(a.issues) if a else len(findings)
    # Opener: the researched line if present, else the top finding.
    opener = lead.opener or (findings[0] if findings else (tps[0] if tps else ""))
    ctx = {
        "opener": opener,
        "first_name": contact.get("first_name", "there"),
        "company": c.name,
        "role": (lead.hiring.matched_titles[0] if lead.hiring.matched_titles else "DevOps/SRE"),
        "round_type": (r.round_type if r else "") or "round",
        "round_amount": (f"${int(r.amount_usd):,}" if r and r.amount_usd else ""),
        "issue_count": str(issue_count),
        "incident_summary": incident_summary or "a brief availability dip",
        "sender_name": cfg.sender_name,
        "sender_company": cfg.sender_company,
        "sender_address": cfg.sender_address,
        "calendar_link": cfg.calendar_link,
    }
    for idx in range(1, 7):
        ctx[f"talking_point_{idx}"] = tps[idx - 1] if idx - 1 < len(tps) else ""
    return ctx


def render(cfg: Config, lead: Lead, template: str, contact: Optional[dict] = None,
           incident_summary: str = "") -> str:
    # Default to the top decision-maker found during enrichment, if any.
    if contact is None and lead.contacts:
        c0 = lead.contacts[0]
        contact = {"first_name": c0.first_name or c0.name or "there"}
    path = os.path.join(_DIR, f"{template}.md")
    with open(path, "r", encoding="utf-8") as fh:
        body = fh.read()
    ctx = _context(cfg, lead, contact, incident_summary)
    return _PLACEHOLDER.sub(lambda m: ctx.get(m.group(1), ""), body)


def render_sequence(cfg: Config, lead: Lead, contact: Optional[dict] = None) -> dict[str, str]:
    """Render the full sequence. The incident email is included but should be sent
    only if a real incident is later observed (see docs/FUNNEL.md)."""
    return {t: render(cfg, lead, t, contact) for t in SEQUENCE}
