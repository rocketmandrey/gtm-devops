"""Combine funding recency, hiring intent and audit issues into a 0..100 score.

score = 100 * (w_funding*funding + w_hiring*hiring + w_issues*issues_norm)

The weights live in Config; hiring is weighted highest by design (it's the strongest
buy signal — see docs/PRD.md). Also emits human-readable talking points for outreach.
"""
from __future__ import annotations

from datetime import date

from .config import Config
from .models import AuditResult, Company, HiringSignal, Lead


def _funding_recency(company: Company) -> float:
    """1.0 for a round in the last week, decaying to 0 by ~90 days."""
    r = company.round
    if not r or not r.date:
        return 0.0
    try:
        d = date.fromisoformat(r.date[:10])
    except ValueError:
        return 0.5
    age = (date.today() - d).days
    if age <= 7:
        return 1.0
    if age >= 90:
        return 0.0
    return max(0.0, 1.0 - (age - 7) / 83.0)


def _hiring_intent(h: HiringSignal) -> float:
    if not h.is_hiring_infra:
        return 0.0
    # More matched infra roles -> stronger intent, capped.
    return min(1.0, 0.6 + 0.2 * len(h.matched_titles))


def _issues_norm(a: AuditResult | None) -> float:
    if not a or not a.issues:
        return 0.0
    weight = sum(i.weight for i in a.issues)
    return min(1.0, weight / 6.0)  # ~6 weighted points saturates


def build_lead(cfg: Config, company: Company, hiring: HiringSignal,
               audit: AuditResult | None) -> Lead:
    f, h, i = _funding_recency(company), _hiring_intent(hiring), _issues_norm(audit)
    raw = cfg.w_funding * f + cfg.w_hiring * h + cfg.w_issues * i
    score = int(round(100 * raw))

    tier = ("HOT" if score >= cfg.hot_threshold
            else "WARM" if score >= cfg.warm_threshold
            else "COLD")

    lead = Lead(company=company, hiring=hiring, audit=audit, score=score, tier=tier)
    lead.talking_points = _talking_points(company, hiring, audit)
    return lead


def _talking_points(company: Company, hiring: HiringSignal,
                    audit: AuditResult | None) -> list[str]:
    points: list[str] = []
    r = company.round
    if r and r.round_type:
        amt = f" (${int(r.amount_usd):,})" if r.amount_usd else ""
        points.append(f"Recently raised: {r.round_type}{amt}")
    if hiring.is_hiring_infra and hiring.matched_titles:
        points.append("Hiring infra roles: " + ", ".join(hiring.matched_titles[:3]))
    if audit:
        # Surface highest-severity issues first.
        order = {"high": 0, "medium": 1, "low": 2}
        for issue in sorted(audit.issues, key=lambda x: order.get(x.severity, 3)):
            points.append(issue.message)
    return points
