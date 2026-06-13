# Strategy Review

A critical review of GTM-DevOps *as a go-to-market strategy* (not just as a lead
engine). Verdict: the lead-gen mechanics are strong; the strategy around them has
three load-bearing defects and several gaps. Fix the defects before scaling spend.

## Verdict

| Dimension | Assessment |
|---|---|
| Lead-gen mechanics / timing edge | Strong |
| Personalization quality (evidence-first) | Strong |
| Top-of-funnel volume (EDGAR-only) | **Doesn't add up — must fix** |
| Positioning vs. the in-house hire | Gap — must fix |
| Multichannel / trust / inbound | Missing |
| ICP, offer ladder, unit economics | Underdeveloped |

## Defect 1 — the kill-criterion is statistically broken

PRD originally said: *"10 emails → 0 replies ⇒ rework the offer."* At a normal cold
reply rate of 3%, the chance of 0 replies in 10 sends **even with a working offer** is
0.97¹⁰ ≈ **74%**. The test would kill a good offer 3 times out of 4.

**Fix:** judge on **50–100 sends**, not 10. 0/50 at an expected 3% has P ≈ 22%; 0/100
≈ 5% — *that's* a real signal. (Applied in PRD §8.)

## Defect 2 — channel math vs. funnel throughput don't reconcile

Work backwards from "1 customer/month": reply 2% × reply→call 30% × call→deal 25%
⇒ ~**670 qualified emails/month** (~150 leads/week).

Top of funnel from our own test run: of 60 fresh Form D filings, after the fund
filter ~6 were operating companies, ~1–2 tech, and those at $20k rounds. After
"domain found + hiring infra + audit issues," HOT leads/week is a *handful*. That's an
order of magnitude short. **EDGAR-only will not feed even one deal a month.**

**Fix — widen the top of funnel:**
1. **Hiring-only trigger.** An open SRE/DevOps role qualifies a company *without* a
   fresh round. It's a self-sufficient buy signal. (This is the single biggest volume
   unlock.)
2. **Turn on the news funding source** (`gtm/funding/news.py` — the stub exists). Not
   optional; necessary for volume.
3. **Lower the HOT bar / nurture WARM** instead of discarding.

## Defect 3 — the main signal is a paradox

"Hiring an SRE" is the strongest *need* signal — but it's also evidence the company
**chose in-house over outsourcing.** The original opener ignored this conflict.

**Fix — position *against* the open req, not next to it:** hiring + onboarding an SRE
is 2–3 months; the pain under load is *now*. Offer to **bridge the gap while they
hire** (or even help them hire the right person). Otherwise the default reply is
"thanks, we're already hiring for this." (Reflected in the rewritten templates.)

## Gaps (strategy-as-a-document)

- **ICP undefined.** No stage / team-size / industry / geo. The highest-value segment
  here is **post-Series A, ~10–40 engineers, no platform team yet** — load + budget
  exist, in-house SRE doesn't. Tune scoring to that. (Added to PRD §3.)
- **No pre-send ICP/budget qualification** — the audit is technical, but the company
  may be off-ICP (agency, dev-tool with no prod traffic, OSS).
- **Single channel = fragile.** Cold email degrades (2026 bulk-sender rules, warmup,
  filters). Add at least a second touch (LinkedIn on the same buyer) and a light
  inbound asset — e.g. a public *"State of post-funding reliability"* report built from
  your own aggregated audit data: lead magnet + proof + inbound in one.
- **No offer ladder.** "Free teardown → big outsourcing contract" is a chasm. Use:
  free audit → **paid audit ($1–3k, low-friction yes)** → fix project → retainer.
- **No competitive positioning.** Why you vs. their future in-house SRE, vs. a
  Datadog-style consultancy, vs. an Upwork freelancer? Answer it explicitly.
- **LTV/CAC not estimated.** Strategy without unit economics is tactics. Even a rough
  cut: avg retainer × lifetime vs. cost (your outreach time + tooling).

## Contact & research layer (added in v0.1.x)

The earlier version had no answer to **"who do we email"** or **trust**. Added:

### Finding the decision-maker — don't scrape LinkedIn
Building your own LinkedIn scraper is the wrong move: it violates LinkedIn's ToS
(the hiQ v. LinkedIn case turned on breach-of-contract; LinkedIn enforces via bans +
suit), and you'd be fighting the best anti-bot team in the industry. **Use providers
that absorb that risk** — Clay (already connected), Apollo, Hunter, Cognism. You don't
need "a LinkedIn parser," you need **people-by-title at a domain**: CTO / VP Eng /
Head of Platform / Head of Infrastructure / whoever the JD reports to.
See `gtm/enrich/contacts.py`.

### Deep research — tiered, not on everything
Deep research is expensive per lead, so run it **only on the top-N HOT leads**, not the
whole stream. The richest *free* source is **the job description itself** — an SRE JD
literally lists their pain ("reduce on-call load", "scale Postgres", "build
observability"). `gtm/enrich/research.py` mines matched JDs into pains and builds a
personalization brief + opener line.

### Multi-threading — scale to company size
Emailing 5 people at a 15-person startup reads as spam (they sit next to each other).
- **Small (Seed/A, <~15 open roles):** single-thread the right person.
- **Bigger (Series B+):** CTO + hiring manager + VP Eng, *different angles each*.
`pick_decision_makers()` sizes the thread count off the company's open-role count.

### "Congrats on the round" — frame, not payload
A bare "congrats on the raise" is the most generic line in cold outreach; announcement
week is the **worst** signal-to-noise window (every VC/recruiter/banker sends it).
Congrats **humanizes**; the **audit finding earns the reply**. Never send congrats
without a payload. Two timing plays off the EDGAR edge:
- **Ahead of the wave:** EDGAR sees Form D before the press release → reach out before
  the inbox floods.
- **After the wave:** wait 3–4 weeks until the congrats storm dies → "saw you raised
  last month — now that the dust has settled…" — you're the only one still paying
  attention. (Template `05_post_wave.md`.)

Keep person-research professional and public only (their eng blog = fine; their
marathon time = creepy, and GDPR-risky for EU contacts).

## Action list

1. ✅ Kill-criterion → 50–100 sends (PRD §8).
2. ✅ Reposition opener vs. the in-house hire (templates).
3. ✅ Contact-finding stage via providers, not LinkedIn scraping (`contacts.py`).
4. ✅ Tiered JD-mining deep research (`research.py`).
5. ✅ Post-wave timing variant (`05_post_wave.md`).
6. ⬜ Turn on news funding feeds + add a hiring-only trigger (volume).
7. ⬜ Define ICP in config and tune scoring weights to it.
8. ⬜ Build the offer ladder (paid audit SKU) and a second channel + inbound report.
9. ⬜ Sketch LTV/CAC before scaling spend.
