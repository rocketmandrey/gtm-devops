"""Tiered deep research — run on top-N HOT leads only (it's expensive per lead).

The richest *free* source is the job description itself: an SRE/DevOps JD literally
lists the team's pain ("reduce on-call load", "scale Postgres", "build observability").
We re-fetch the matched roles' full text from the ATS, mine pains, and assemble a
personalization brief + a single opener line. The LLM opener is optional; a
deterministic opener is the default so this works with zero API keys.
"""
from __future__ import annotations

import html
import re
from typing import Optional

from ..config import Config
from ..http import get
from ..models import AuditResult, Company, HiringSignal

GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
LEVER = "https://api.lever.co/v0/postings/{slug}?mode=json"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/{slug}"

_TAG_RE = re.compile(r"<[^>]+>")

# JD phrase -> readable pain. Order matters (first match wins per category).
_PAINS = [
    (r"on-?call|pager", "reducing on-call/pager load"),
    (r"observability|monitoring|tracing|telemetry", "observability & monitoring"),
    (r"incident|postmortem|outage", "incident response"),
    (r"reliabilit|uptime|availabilit|\bSLA\b|\bSLO\b", "reliability/SLOs"),
    (r"kubernetes|k8s|container", "Kubernetes operations"),
    (r"scal(e|ing|able|ability)", "scaling the platform"),
    (r"postgres|database|sharding|replica", "database scaling"),
    (r"latency|throughput|performance", "latency/performance"),
    (r"ci/?cd|deploy|release pipeline", "deploy/CI-CD"),
    (r"terraform|iac|infrastructure as code|pulumi", "infra-as-code"),
    (r"cost|spend|finops|cloud bill", "cloud cost"),
    (r"security|compliance|soc ?2|iso ?27001", "security/compliance"),
]


def _strip(text: str) -> str:
    return html.unescape(_TAG_RE.sub(" ", text or "")).strip()


def _fetch_jds(cfg: Config, hiring: HiringSignal) -> list[tuple[str, str]]:
    """Return [(title, plaintext)] for the infra-matched roles. Best-effort."""
    if not hiring.ats or not hiring.slug:
        return []
    wanted = {t.lower() for t in hiring.matched_titles}
    out: list[tuple[str, str]] = []
    try:
        if hiring.ats == "greenhouse":
            jobs = get(GREENHOUSE.format(slug=hiring.slug), cfg.user_agent,
                       cfg.request_timeout).json().get("jobs", [])
            for j in jobs:
                if j.get("title", "").lower() in wanted:
                    out.append((j["title"], _strip(j.get("content", ""))))
        elif hiring.ats == "lever":
            data = get(LEVER.format(slug=hiring.slug), cfg.user_agent,
                       cfg.request_timeout).json()
            for j in data if isinstance(data, list) else []:
                if j.get("text", "").lower() in wanted:
                    out.append((j["text"], _strip(j.get("descriptionPlain", ""))))
        elif hiring.ats == "ashby":
            jobs = get(ASHBY.format(slug=hiring.slug), cfg.user_agent,
                       cfg.request_timeout).json().get("jobs", [])
            for j in jobs:
                if j.get("title", "").strip().lower() in wanted:
                    txt = j.get("descriptionPlain") or _strip(j.get("descriptionHtml", ""))
                    out.append((j["title"].strip(), txt))
    except (ValueError, OSError, KeyError):
        return out
    return out


def extract_pains(text: str) -> list[str]:
    low = (text or "").lower()
    pains: list[str] = []
    for pattern, label in _PAINS:
        if re.search(pattern, low) and label not in pains:
            pains.append(label)
    return pains


def _deterministic_opener(company: Company, pains: list[str],
                          audit: Optional[AuditResult]) -> str:
    """One factual line tying their stated JD pain to an observed finding."""
    name = company.name
    top_pain = pains[0] if pains else None
    finding = None
    if audit and audit.issues:
        order = {"high": 0, "medium": 1, "low": 2}
        finding = sorted(audit.issues, key=lambda i: order.get(i.severity, 3))[0].message
    if top_pain and finding:
        return (f"Your open role calls out {top_pain}; from the outside one thing already "
                f"stands out — {finding[0].lower() + finding[1:]}.")
    if top_pain:
        return f"Your open role calls out {top_pain} — that's squarely what we do."
    if finding:
        return f"Quick heads-up on {name}: {finding[0].lower() + finding[1:]}."
    return f"Saw {name}'s recent raise and infra hiring — wanted to reach out."


def _llm_opener(cfg: Config, company: Company, pains: list[str],
                audit: Optional[AuditResult]) -> Optional[str]:
    if not cfg.anthropic_api_key:
        return None
    try:
        import anthropic  # type: ignore
    except Exception:
        return None
    findings = "; ".join(i.message for i in (audit.issues if audit else []))
    prompt = (
        "Write ONE sentence (<28 words) to open a cold email to a just-funded startup "
        "selling DevOps/SRE help. Lead with a specific, factual observation; no flattery, "
        "no 'I hope this finds you well'. Reference their JD pains and an audit finding.\n"
        f"Company: {company.name}\nJD pains: {', '.join(pains) or 'n/a'}\n"
        f"Audit findings: {findings or 'n/a'}")
    try:
        client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)
        msg = client.messages.create(model="claude-haiku-4-5-20251001", max_tokens=120,
                                      messages=[{"role": "user", "content": prompt}])
        return msg.content[0].text.strip().strip('"')
    except Exception:
        return None


def research_lead(cfg: Config, company: Company, hiring: HiringSignal,
                  audit: Optional[AuditResult], use_llm: bool = False) -> tuple[str, str]:
    """Return (brief, opener) for a HOT lead. Brief is for the human reviewer."""
    jds = _fetch_jds(cfg, hiring)
    pains: list[str] = []
    for _, text in jds:
        for p in extract_pains(text):
            if p not in pains:
                pains.append(p)

    opener = (_llm_opener(cfg, company, pains, audit) if use_llm else None) \
        or _deterministic_opener(company, pains, audit)

    lines = [f"# {company.name} — research brief", ""]
    r = company.round
    if r and r.round_type:
        amt = f" (${int(r.amount_usd):,})" if r.amount_usd else ""
        lines.append(f"- Round: {r.round_type}{amt} on {r.date}")
    if hiring.matched_titles:
        lines.append(f"- Hiring ({hiring.ats}): " + ", ".join(hiring.matched_titles))
    if pains:
        lines.append("- JD pains: " + ", ".join(pains))
    if audit and audit.issues:
        lines.append("- Audit findings: " + "; ".join(i.message for i in audit.issues))
    lines += ["", f"Opener: {opener}"]
    return "\n".join(lines), opener
