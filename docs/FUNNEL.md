# Funnel

The engine feeds a human-run outbound funnel. Each stage has an entry signal, an
asset, and an exit criterion. Keep daily volume low and personalization high.

```
  EDGAR + News                Greenhouse/Lever/Ashby           Passive audit
  (fresh round)        +      (hiring DevOps/SRE)        +      (issues found)
        └──────────────────────────┬──────────────────────────────┘
                                 SCORING
                                    │
              ┌─────────────────────┼─────────────────────┐
            HOT (≥70)            WARM (40–69)            COLD (<40)
              │                     │                       │
        first-touch now      nurture / wait for       drop or re-score
        (free teardown)      a stronger signal        next week
              │
        ┌─────┴─────┐
     reply?       no reply
        │             │
    book call    follow-up #2 (value)
        │             │
    discovery    no reply → incident-trigger (if a real incident occurs)
        │             │
    proposal     no reply → break-up email → close lead
```

## Stages

| # | Stage | Entry | Asset | Exit |
|---|---|---|---|---|
| 0 | Source | Fresh Form D / news round | `Round` record | Domain resolved |
| 1 | Qualify | Hiring signal + ≥1 audit issue, score ≥70 | `Lead` w/ talking points | HOT |
| 1b | Enrich (HOT only) | HOT lead | decision-maker contact + JD research brief + opener | Contact found |
| 2 | First touch | HOT lead + verified contact | `01_first_touch` / `05_post_wave` | Reply or T+3d |
| 3 | Value follow-up | No reply at T+3d | `02_followup_value` | Reply or T+7d |
| 4 | Incident trigger | A *real* monitored incident on a warm lead | `03_incident_trigger` | Reply or skip |
| 5 | Break-up | No reply at T+12d | `04_breakup` | Close lead |
| 6 | Booked | Reply → call | Discovery script | Proposal |

## Cadence rules

- **One persona per company** (usually CTO / VP Eng / Head of Platform). No blasting.
- **Max ~20–30 first-touches/day per sending domain**, warmed.
- **Always opt-out** in the footer (CAN-SPAM). Suppress on reply/unsubscribe.
- **Evidence or don't send.** If a lead has <3 concrete talking points, it's not ready.
- The **incident-trigger email is opt-in by context only** — use it sparingly and only
  for leads you've already contacted, never as a first touch (see PRD anti-thesis).

## Metrics to track per step

- Sent → Open → Reply → Positive reply → Meeting → Opportunity → Won.
- Watch reply-rate by talking-point type to learn which signals actually convert.
