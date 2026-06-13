# Legal & ethics

This tool observes only the **public surface** of a company and sends **B2B**
outreach. Stay inside these lines.

## Passive-only audit — hard rule

Allowed (publicly observable, no authentication, no intrusion):
- HTTP(S) requests to public pages; status codes, timing, redirects, response headers.
- TLS certificate metadata (expiry, issuer) from the public handshake.
- Google PageSpeed Insights / Lighthouse on public URLs.
- Public ATS job boards (Greenhouse/Lever/Ashby JSON).
- Public status pages and their published incident history.

**Forbidden** (crosses into unauthorized access — illegal in the US under the CFAA
and equivalents elsewhere):
- Port scanning, service/version probing of non-web ports.
- Vulnerability scanning, fuzzing, brute force, directory busting beyond what a normal
  browser fetches.
- Any attempt to access non-public endpoints, admin panels, or data.
- Login attempts, credential testing, scraping behind auth.

If a finding requires anything beyond a normal browser request, **don't collect it.**
Frame every claim as "based on publicly available data."

## Outreach / anti-spam

- **US (CAN-SPAM):** B2B cold email is generally permitted, but you must include a
  valid physical postal address and a working opt-out, and honor opt-outs promptly.
- **EU/UK (GDPR / PECR):** stricter; corporate-role addresses are lower-risk than
  personal ones, but document a legitimate-interest basis and offer opt-out. When in
  doubt for EU contacts, get advice.
- Keep volume low, warm your domains, and suppress on reply/unsubscribe/bounce.

## Rate-limiting & politeness

- Respect `robots.txt` for crawling beyond single-page fetches.
- Throttle requests; identify with a real User-Agent and a contact URL.
- Cache aggressively — never hammer EDGAR or PageSpeed.
- SEC EDGAR requires a descriptive `User-Agent` with contact info; set it in config.

## Data handling

- Store only business-relevant, public data + business-role contacts.
- Provide opt-out and deletion on request.
- Don't sell or share the collected data; it's for our own outreach only.

> This document is operational guidance, not legal advice. For EU outreach or any
> ambiguous case, consult a lawyer.
