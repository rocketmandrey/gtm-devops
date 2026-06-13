# GTM-DevOps

A lead-generation engine for selling **DevOps / SRE services** to recently-funded
Western startups. It finds companies that (1) just raised money, (2) are **hiring
infra roles**, and (3) have **observable reliability gaps** — then hands you a scored
lead with concrete, evidence-backed talking points for outreach.

> It's an internal sales tool, not a SaaS. You use it to sell your services.
> Everything it collects is from the **public surface** — no scanning, no intrusion.
> See [`docs/LEGAL.md`](docs/LEGAL.md).

## Why this works (and the trap it avoids)

The naive idea — "watch sites, email them when they go down" — fails: downtime is
transient, mistimed for a long sales cycle, and "I was watching your site" reads as
surveillance. So we **invert the signal stack**:

1. **Hiring intent** (strongest) — a public DevOps/SRE job post = self-declared need.
2. **Fresh funding** — budget + scaling pressure (US rounds = free SEC Form D).
3. **A passive reliability audit** — personalization fuel: SSL expiry, missing status
   page, slow TTFB, weak headers, low Lighthouse.

The offer becomes *"congrats on the round — we found N reliability things that bite
under scale, want a free teardown?"* — value-forward, not ambulance-chasing.
Full rationale in [`docs/PRD.md`](docs/PRD.md).

## Pipeline

```
EDGAR Form D + News ─► resolve domain ─► hiring (Greenhouse/Lever/Ashby)
                                     └─► passive audit (ssl/headers/pagespeed/uptime/status)
                                              └─► score ─► talking points ─► Telegram + CSV/Sheet ─► outreach
```

## Quickstart

```bash
pip install -r requirements.txt
cp config.example.yaml config.yaml      # edit user_agent + sender details

# list fresh US funding rounds (free SEC EDGAR)
python cli.py funding --limit 10

# passive reliability audit of one domain
python cli.py audit stripe.com --no-pagespeed

# check a company's public job boards for infra roles
python cli.py hiring "Vercel" --domain vercel.com

# full pipeline -> leads.csv (+ Telegram HOT alerts if configured)
python cli.py run --limit 25

# ...plus find the decision-maker + mine job descriptions for HOT leads
python cli.py run --limit 25 --enrich-hot      # contacts need HUNTER_API_KEY (or plug in Clay)

# render a personalized first-touch email
python cli.py draft --company "Acme" --role "Senior SRE" --round "Series A" \
  --first-name "Sam" \
  --points "Recently raised: Series A ($12,000,000)|Hiring infra roles: Senior SRE|TLS certificate expires in 14 days" \
  --template 01_first_touch
```

## What's in here

| Path | What |
|---|---|
| `gtm/funding/` | SEC EDGAR Form D + news-RSS ingestion |
| `gtm/enrich/` | domain, tech-stack, ATS hiring, **contacts** (decision-maker) + **deep research** (JD mining) |
| `gtm/audit/` | passive audit: uptime, SSL, security headers, PageSpeed, status page |
| `gtm/scoring.py` | weighted score → HOT/WARM/COLD + talking points |
| `gtm/alerts/` | Telegram alerts + CSV / Google Sheets sink |
| `gtm/outreach/` | `{{placeholder}}` email templates + renderer |
| `docs/` | [PRD](docs/PRD.md) · [Strategy Review](docs/STRATEGY_REVIEW.md) · [Funnel](docs/FUNNEL.md) · [Playbook](docs/PLAYBOOK.md) · [Legal](docs/LEGAL.md) |
| `ci/daily.github-actions.yml` | daily-cron template (copy to `.github/workflows/`) |

## Configuration

Non-secret settings live in `config.yaml`. Secrets come from env vars:

| Env var | Used for |
|---|---|
| `GTM_USER_AGENT` | descriptive UA for SEC (required for polite EDGAR access) |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | HOT-lead alerts |
| `PAGESPEED_API_KEY` | higher PageSpeed quota (optional) |
| `HUNTER_API_KEY` | decision-maker contact lookup (`--enrich-hot`; or plug in Clay/Apollo) |
| `ANTHROPIC_API_KEY` | optional LLM opener line (`--llm-opener`) |
| `GTM_SHEET_ID`, `GOOGLE_APPLICATION_CREDENTIALS` | Google Sheets sink (optional) |

## Cost to run

Funding (EDGAR), hiring (Greenhouse/Lever/Ashby) and audit (PageSpeed/SSL/headers)
are all **free**. Hosting is **$0–20/mo** (GitHub Actions cron included here). The
only real spend is contact enrichment and the email-sending stack:
**~$50–300/mo total.** Full breakdown in the PRD.

## Scope & limits (v0.1)

- US funding only (EDGAR). The audit layer is geography-agnostic; EU/CIS funding
  sources are future work.
- No auto-sending — drafts go to a human. Deliverability (warmup, opt-out, volume)
  is your responsibility; see [`docs/LEGAL.md`](docs/LEGAL.md).
- Name→domain resolution is best-effort; low-confidence rows are flagged for review.

## License

MIT — see [LICENSE](LICENSE).
