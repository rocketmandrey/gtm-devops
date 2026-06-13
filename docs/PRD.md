# PRD — GTM-DevOps

**Product:** An internal lead-generation engine that finds recently-funded Western
startups with observable reliability gaps and an explicit infra hiring need, then
produces personalized, evidence-backed outbound for selling DevOps/SRE services.

**Status:** v0.1 (MVP). Internal tool — single-tenant, used by our own sales motion.
We are *not* selling this software; we use it to sell services.

---

## 1. Problem & thesis

Selling outsourced DevOps/SRE cold is hard: long trust-based cycle, low reply rates,
and most competitors blast generic "we do DevOps" emails. The differentiator is
**targeting + personalization backed by evidence**.

### The signal stack (ordered by strength)

1. **Hiring intent (strongest).** A company posting DevOps / SRE / Platform / Infra
   roles has *self-declared* the need. Public ATS APIs (Greenhouse, Lever, Ashby)
   expose these as JSON for free.
2. **Fresh funding (budget + scaling pressure).** A round means money to spend and
   pressure to scale fast — infra pain is coming. US private rounds are filed as
   **SEC EDGAR Form D** (free, structured, public).
3. **Observable reliability gaps (personalization fuel).** A passive audit of the
   public surface (SSL expiry, missing status page, slow TTFB, no CDN, weak security
   headers, low Lighthouse) yields concrete talking points that prove we did homework.

> **Anti-thesis we explicitly reject:** "downtime as the primary trigger." Downtime
> is transient, mistimed for a long sales cycle, and "I was watching your site"
> reads as surveillance. Uptime monitoring is a *follow-up* tool for already-warm
> leads, not a first-touch trigger. See [LEGAL.md](LEGAL.md).

### Reframed offer

Not *"you went down"* but *"congrats on the round — we ran your domain through our
pre-scale reliability checklist and found N things that usually break under growth
traffic; want a free 30-min teardown?"* Value-forward, not ambulance-chasing.

---

## 2. Goals & non-goals

**Goals**
- Daily ingest of fresh US funding events → enriched, scored lead list.
- Each qualified lead ships with 3–6 human-readable talking points.
- High-score leads + incidents pushed to Telegram and a Google Sheet / CRM.
- Outreach templates that map to a defined funnel.

**Non-goals (v0.1)**
- No multi-tenant SaaS, billing, or UI. CLI + config + sheet only.
- No active scanning, port scanning, or vuln probing (illegal; see LEGAL.md).
- No automated sending — drafts go to a human; we control deliverability manually.
- No EU/CIS funding sources yet (EDGAR is US-only). Audit layer is geography-agnostic.

---

## 3. Users & jobs-to-be-done

| User | Job |
|---|---|
| Founder / SDR (us) | "Give me 10–30 warm, well-researched leads/week I can email today." |
| Same | "Tell me *why* each lead is worth contacting, in one sentence." |
| Same | "Tell me *who* to email and give me a personalized opener." |
| Same | "Ping me when a tracked lead has a real incident so I can follow up." |

**ICP (primary):** post-Series A, ~10–40 engineers, **no platform/SRE team yet** —
load and budget exist, an in-house SRE doesn't. Tune scoring weights to this segment.

---

## 4. Functional requirements

### 4.1 Funding ingestion (`gtm/funding`)
- `edgar.py`: pull recent Form D filings from SEC EDGAR full-text/submissions API,
  parse issuer name, amount raised/offered, industry, date.
- `news.py`: parse funding-announcement RSS; optional LLM extraction of
  company/amount/round. LLM is pluggable and off by default.
- Output: `Round` records (company, amount, round_type, date, sector, source).

### 4.2 Resolution & enrichment (`gtm/enrich`)
- `domain.py`: company name → primary website domain.
- `stack.py`: passive tech-stack fingerprint from public headers / HTML.
- `hiring.py`: detect DevOps/SRE/Platform/Infra roles via Greenhouse, Lever, Ashby
  public board APIs. Returns matched job titles (the strongest signal) + open-role count.

### 4.2b Contact & deep research (`gtm/enrich`) — HOT leads only (tiered, expensive)
- `contacts.py`: find the decision-maker via a data **provider** (Hunter shipped;
  Clay/Apollo pluggable) — never LinkedIn scraping (ToS/ban risk; see LEGAL/STRATEGY).
  Ranks by title fit and **sizes multi-threading to company size**.
- `research.py`: mine the matched **job descriptions** (the richest free pain source)
  into pains, build a personalization brief + one opener line (LLM optional).

### 4.3 Reliability audit (`gtm/audit`) — passive only
- `uptime.py`: HTTP status + TTFB + redirect chain.
- `ssl_check.py`: certificate expiry, issuer, days remaining.
- `headers.py`: security headers (HSTS, CSP, X-Frame-Options, …) + server banners.
- `pagespeed.py`: Google PageSpeed Insights (Lighthouse) performance score.
- `statuspage.py`: detect presence/absence of a public status page.

### 4.4 Scoring (`gtm/scoring.py`)
- `score = w_funding·funding_recency + w_hiring·hiring_intent + w_issues·issue_count`
- Emits a 0–100 score, a tier (HOT/WARM/COLD), and a list of `talking_points`.

### 4.5 Alerts & sink (`gtm/alerts`)
- `telegram.py`: push HOT leads + incidents to a chat.
- `sheets.py`: append leads to a Google Sheet (or CSV fallback).

### 4.6 Outreach (`gtm/outreach`)
- Markdown templates with `{{placeholders}}` filled from the lead's talking points.
- Sequence: first-touch → value follow-up → incident-trigger → break-up.

### 4.7 Orchestration (`gtm/pipeline.py`, `cli.py`)
- `ingest → resolve → enrich → audit → score → sink` with per-stage caching.

---

## 5. Data model (see `gtm/models.py`)

`Round` → `Company` → `AuditResult` + `HiringSignal` → `Lead{score, tier, talking_points}`

---

## 6. Architecture

```
[EDGAR Form D]  [News RSS]
        \         /
      funding ingest
            |
     domain resolve  ──► stack fingerprint
            |
   ┌────────┴─────────┐
 hiring (ATS)     audit (ssl/headers/pagespeed/uptime/statuspage)
   └────────┬─────────┘
         scoring  ──► talking_points
            |
   ┌────────┴────────┐
 Telegram        Sheets/CSV
            |
       outreach drafts (human-sent)
```

Runs as a daily cron (GitHub Actions / VPS / Cloudflare Workers). Infra cost is
near-zero; the only paid pieces are contact enrichment and the email-sending stack.

---

## 7. Cost

| Item | Free / cheap | Paid (at scale) |
|---|---|---|
| Funding (EDGAR, news RSS) | $0 | Crunchbase/Harmonic |
| Hiring (Greenhouse/Lever/Ashby) | $0 | — |
| Audit (PageSpeed, SSL, headers, uptime) | $0 | — |
| Hosting | $0–20/mo | — |
| Contact enrichment | Clay/Hunter/Apollo free tiers | $50–150/mo |
| Email sending + warmup | — | $30–100/mo |
| **Total in prod** | **~$50–300/mo** | + outreach time |

---

## 8. Success metrics

- **Leading:** qualified leads/week, % with ≥3 talking points, reply rate.
- **Lagging:** meetings booked, pipeline $, closed deals.
- **Kill criterion (Phase 0):** judge on **50–100 sends**, not 10. At a 3% reply rate,
  0 replies in 10 happens ~74% of the time *with a working offer* — too noisy to
  decide on. 0/50 (P≈22%) or 0/100 (P≈5%) is a real signal to rework the offer.
  See [STRATEGY_REVIEW.md](STRATEGY_REVIEW.md) §Defect 1.

---

## 9. Risks

| Risk | Mitigation |
|---|---|
| "Surveillance" perception | Lead with value (free audit), never "you went down". |
| Low cold-outbound conversion | Volume + strong signal stack + tight personalization. |
| Deliverability / spam | Warmed domains, opt-out, low daily volume, human review. |
| Legal (active scanning) | Passive-only. No port/vuln scanning. See LEGAL.md. |
| Name→domain mismatch | Confidence threshold; low-confidence rows flagged for review. |

---

## 10. Roadmap

- **Phase 0** — 10 hand-built leads, validate offer.
- **Phase 1** — EDGAR + news ingest.
- **Phase 2** — resolve + hiring/stack enrichment.
- **Phase 3** — audit engine.
- **Phase 4** — scoring + Telegram/Sheets.
- **Phase 5** — outreach sequences, domain warmup, reply tracking.
- **Later** — uptime watch for warm leads, EU/CIS funding sources, CRM sync.
