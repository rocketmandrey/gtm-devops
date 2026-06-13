"""Google PageSpeed Insights (Lighthouse) performance score on a public URL.

Keyless at low volume; set PAGESPEED_API_KEY for higher quota. Returns 0..100.
"""
from __future__ import annotations

from typing import Optional

from ..config import Config
from ..http import get

PSI = ("https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
       "?url={url}&strategy={strategy}&category=performance")


def perf_score(cfg: Config, domain: str, strategy: str = "mobile") -> Optional[int]:
    url = PSI.format(url=f"https://{domain}", strategy=strategy)
    if cfg.pagespeed_api_key:
        url += f"&key={cfg.pagespeed_api_key}"
    try:
        # PSI is slow; give it a longer timeout than the default.
        resp = get(url, cfg.user_agent, timeout=max(cfg.request_timeout, 60.0), retries=1)
        if resp.status_code != 200:
            return None
        score = (resp.json()
                 .get("lighthouseResult", {})
                 .get("categories", {})
                 .get("performance", {})
                 .get("score"))
        return int(round(score * 100)) if isinstance(score, (int, float)) else None
    except (ValueError, OSError):
        return None
