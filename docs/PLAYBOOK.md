# Outreach Playbook

How to turn a scored `Lead` into a sent sequence. The templates live in
`gtm/outreach/templates/` and are filled by `gtm/outreach/templates.py`.

## Principles

1. **Lead with their win, then your evidence.** Congratulate the round, then show
   the specific things you found. Never open with "you're down."
2. **One concrete ask.** A 30-minute teardown, not "let's hop on a call to explore
   synergies."
3. **Proof you did homework.** Reference the actual talking points (cert expiry,
   missing status page, slow TTFB) — generic = deleted.
4. **Short.** First touch ≤ 90 words. Mobile-readable. No attachments.
5. **Human-sent.** Drafts are reviewed before sending. The tool never auto-sends.

## Placeholder reference

| Placeholder | Source |
|---|---|
| `{{first_name}}` | contact enrichment |
| `{{company}}` | `Company.name` |
| `{{round_type}}` `{{round_amount}}` | `Round` |
| `{{role}}` | matched hiring title (e.g. "Senior SRE") |
| `{{talking_point_1..3}}` | `Lead.talking_points` |
| `{{issue_count}}` | len(audit issues) |
| `{{sender_name}}` `{{calendar_link}}` | config |

## Picking the template

- **HOT + hiring + ≥3 issues** → `01_first_touch`.
- **Opened, no reply (T+3d)** → `02_followup_value` (add a 4th talking point or a
  short relevant case result).
- **Already contacted + real incident observed** → `03_incident_trigger`.
- **No reply (T+12d)** → `04_breakup`.

## Discovery call (after a reply)

1. Confirm the pain behind the hire (why are they hiring SRE *now*?).
2. Walk the audit findings live — make them real.
3. Scope a small paid engagement (audit → fix → retainer), not a giant contract.
4. Next step + date before you hang up.

## Do / Don't

- ✅ Reference public, verifiable facts only.
- ✅ Offer to send the full audit as a PDF (a good reply magnet).
- ❌ Claim you scanned their infra. You observed the public surface. Say so.
- ❌ Mass-CC, fake "re:" subjects, or scrape personal emails.
