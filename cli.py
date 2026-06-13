#!/usr/bin/env python3
"""GTM-DevOps CLI.

Examples:
  python cli.py run --limit 25 --no-pagespeed     # full pipeline -> leads.csv + Telegram
  python cli.py funding --limit 10                # just list recent Form D rounds
  python cli.py audit example.com                 # audit one domain
  python cli.py hiring "Acme" --domain acme.com   # check ATS for infra roles
  python cli.py draft --company "Acme" --template 01_first_touch
"""
from __future__ import annotations

import argparse
import json
import sys

from gtm.alerts import append_sheet, notify_telegram, write_csv
from gtm.audit import run_audit
from gtm.config import Config
from gtm.enrich import check_hiring
from gtm.funding.edgar import recent_form_d
from gtm.models import Company, HiringSignal, Round
from gtm.outreach import available_templates, render
from gtm.pipeline import enrich_hot_leads, run as run_pipeline
from gtm.enrich.contacts import find_decision_makers
from gtm.scoring import build_lead


def _cfg(args) -> Config:
    return Config.load(args.config)


def cmd_run(args):
    cfg = _cfg(args)

    def progress(i, total, company):
        print(f"[{i}/{total}] {company.name}", file=sys.stderr)

    leads = run_pipeline(cfg, limit=args.limit, with_pagespeed=not args.no_pagespeed,
                         on_progress=progress)
    if args.enrich_hot:
        print("enriching HOT leads (contacts + JD research)...", file=sys.stderr)
        enrich_hot_leads(cfg, leads, use_llm=args.llm_opener)
    path = write_csv(cfg, leads)
    sent = notify_telegram(cfg, leads, only_tier="HOT")
    rows = append_sheet(cfg, leads)
    hot = sum(1 for l in leads if l.tier == "HOT")
    print(f"\n{len(leads)} leads ({hot} HOT) -> {path} | telegram: {sent} | sheet: {rows}")
    for l in leads[:args.limit or 10]:
        who = f" | {l.contacts[0].first_name or l.contacts[0].name}" if l.contacts else ""
        print(f"  {l.score:>3} {l.tier:<4} {l.company.name} ({l.company.domain or '?'}){who}")


def cmd_funding(args):
    cfg = _cfg(args)
    rounds = recent_form_d(cfg, enrich=not args.fast)
    rounds = rounds[:args.limit] if args.limit else rounds
    for r in rounds:
        amt = f"${int(r.amount_usd):,}" if r.amount_usd else "—"
        print(f"{r.date}  {amt:>14}  {r.round_type or '':<14}  {r.company_name}")
    print(f"\n{len(rounds)} rounds", file=sys.stderr)


def cmd_audit(args):
    cfg = _cfg(args)
    res = run_audit(cfg, args.domain, with_pagespeed=not args.no_pagespeed)
    print(json.dumps({
        "domain": res.domain, "reachable": res.reachable,
        "status": res.status_code, "ttfb_ms": res.ttfb_ms,
        "ssl_days_left": res.ssl_days_left, "pagespeed": res.pagespeed_score,
        "has_status_page": res.has_status_page,
        "missing_headers": res.missing_security_headers,
        "issues": [i.message for i in res.issues],
    }, indent=2))


def cmd_hiring(args):
    cfg = _cfg(args)
    h = check_hiring(cfg, args.company, args.domain)
    print(json.dumps({
        "is_hiring_infra": h.is_hiring_infra, "ats": h.ats,
        "matched_titles": h.matched_titles, "careers_url": h.careers_url,
    }, indent=2))


def cmd_draft(args):
    cfg = _cfg(args)
    company = Company(name=args.company, domain=args.domain,
                      round=Round(company_name=args.company, source="manual",
                                  date="", round_type=args.round))
    hiring = HiringSignal(is_hiring_infra=bool(args.role),
                          matched_titles=[args.role] if args.role else [])
    lead = build_lead(cfg, company, hiring, None)
    lead.talking_points = (args.points.split("|") if args.points else lead.talking_points)
    print(render(cfg, lead, args.template, contact={"first_name": args.first_name}))


def cmd_contacts(args):
    cfg = _cfg(args)
    people = find_decision_makers(cfg, args.domain, total_jobs=args.total_jobs)
    if not people:
        print("(no contacts — set HUNTER_API_KEY, or plug in Clay/Apollo)", file=sys.stderr)
    for c in people:
        print(f"{c.relevance:>3}  {c.email or '?':<34}  {c.title or ''}")


def cmd_templates(args):
    print("\n".join(available_templates()))


def main(argv=None):
    p = argparse.ArgumentParser(description="GTM-DevOps lead engine")
    p.add_argument("--config", default="config.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="full pipeline -> CSV/Telegram/Sheet")
    r.add_argument("--limit", type=int, default=None)
    r.add_argument("--no-pagespeed", action="store_true")
    r.add_argument("--enrich-hot", action="store_true",
                   help="find contacts + JD deep-research for HOT leads")
    r.add_argument("--llm-opener", action="store_true",
                   help="use the LLM opener (needs ANTHROPIC_API_KEY)")
    r.set_defaults(func=cmd_run)

    f = sub.add_parser("funding", help="list recent Form D rounds")
    f.add_argument("--limit", type=int, default=None)
    f.add_argument("--fast", action="store_true", help="skip per-filing amount fetch")
    f.set_defaults(func=cmd_funding)

    a = sub.add_parser("audit", help="audit one domain")
    a.add_argument("domain")
    a.add_argument("--no-pagespeed", action="store_true")
    a.set_defaults(func=cmd_audit)

    h = sub.add_parser("hiring", help="check ATS for infra roles")
    h.add_argument("company")
    h.add_argument("--domain", default=None)
    h.set_defaults(func=cmd_hiring)

    d = sub.add_parser("draft", help="render an outreach email")
    d.add_argument("--company", required=True)
    d.add_argument("--domain", default=None)
    d.add_argument("--first-name", default="there")
    d.add_argument("--role", default=None)
    d.add_argument("--round", default="round")
    d.add_argument("--points", default=None, help="pipe-separated talking points")
    d.add_argument("--template", default="01_first_touch")
    d.set_defaults(func=cmd_draft)

    k = sub.add_parser("contacts", help="find decision-makers at a domain (needs provider key)")
    k.add_argument("domain")
    k.add_argument("--total-jobs", type=int, default=0, help="open-role count (sizes thread)")
    k.set_defaults(func=cmd_contacts)

    t = sub.add_parser("templates", help="list templates")
    t.set_defaults(func=cmd_templates)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
