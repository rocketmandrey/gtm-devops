# Sample run (Phase 0 walkthrough)

A hand-run of the pipeline to validate the offer before automating anything.

## 1. Pull fresh rounds

```bash
$ python cli.py funding --limit 5
2026-06-11        $4,500,000  Seed/Series A   Northwind Labs
2026-06-11        $12,000,000 Series A/B      Acme Data
2026-06-10        $2,000,000  Pre-Seed/Seed   Tinybird Foo
...
```

## 2. Qualify one — hiring + audit

```bash
$ python cli.py hiring "Acme Data" --domain acmedata.com
{
  "is_hiring_infra": true,
  "ats": "greenhouse",
  "matched_titles": ["Senior Site Reliability Engineer", "Platform Engineer"],
  "careers_url": "https://boards.greenhouse.io/acmedata"
}

$ python cli.py audit acmedata.com --no-pagespeed
{
  "domain": "acmedata.com",
  "reachable": true,
  "status": 200,
  "ttfb_ms": 1820.4,
  "ssl_days_left": 14,
  "has_status_page": false,
  "missing_headers": ["Content-Security-Policy", "Referrer-Policy"],
  "issues": [
    "TLS certificate expires in 14 days",
    "Slow time-to-first-byte (~1820 ms) from a cold request",
    "No public status page found — worth having before scaling",
    "Missing security headers: Content-Security-Policy, Referrer-Policy"
  ]
}
```

This company is **HOT**: fresh Series A + hiring two infra roles + four observable
issues. Exactly the profile the scorer rewards.

## 3. Draft the first touch

```bash
$ python cli.py draft --company "Acme Data" --role "Senior Site Reliability Engineer" \
    --round "Series A" --first-name "Sam" \
    --points "Recently raised: Series A (\$12,000,000)|Hiring infra roles: Senior Site Reliability Engineer, Platform Engineer|TLS certificate expires in 14 days|Slow time-to-first-byte (~1820 ms) from a cold request" \
    --template 01_first_touch
```

→ a filled, personalized email referencing the *actual* findings. Review, then send
by hand. If 10 of these get 0 replies, fix the offer before building more (PRD §8).

## 4. Automate

Once the offer converts, copy `ci/daily.github-actions.yml` to
`.github/workflows/daily.yml` to run `cli.py run` daily and push HOT leads to Telegram.
