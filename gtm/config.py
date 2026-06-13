"""Configuration loading. Reads config.yaml (or env) with safe defaults.

Nothing here is secret-by-default; real secrets (tokens) come from env vars so the
repo stays clean. See config.example.yaml.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover - yaml is optional
    yaml = None


# SEC requires a descriptive UA with contact info. Override in config.
DEFAULT_UA = "gtm-devops/0.1 (contact: you@example.com)"


@dataclass
class Config:
    user_agent: str = DEFAULT_UA
    request_timeout: float = 15.0
    # funding
    edgar_lookback_days: int = 7
    news_feeds: list[str] = field(default_factory=list)
    min_amount_usd: float = 1_000_000
    # enrichment
    ats_slugs_hint: dict = field(default_factory=dict)  # {company: slug} overrides
    hunter_api_key: str = ""           # contact finder (env: HUNTER_API_KEY)
    anthropic_api_key: str = ""        # optional LLM opener (env: ANTHROPIC_API_KEY)
    # audit
    pagespeed_api_key: str = ""        # optional; PSI works keyless at low volume
    security_headers: list[str] = field(default_factory=lambda: [
        "strict-transport-security",
        "content-security-policy",
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
    ])
    # scoring weights
    w_funding: float = 0.3
    w_hiring: float = 0.45
    w_issues: float = 0.25
    hot_threshold: int = 70
    warm_threshold: int = 40
    # alerts
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    sheet_id: str = ""
    csv_path: str = "leads.csv"
    # outreach
    sender_name: str = "Andrei"
    sender_company: str = "Your DevOps Co"
    sender_address: str = "123 Example St, City, Country"
    calendar_link: str = "https://cal.com/you/30min"

    @classmethod
    def load(cls, path: str = "config.yaml") -> "Config":
        data: dict = {}
        if yaml and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh) or {}
        cfg = cls(**{k: v for k, v in data.items() if k in cls.__annotations__})
        # secrets / overrides from env always win
        cfg.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", cfg.telegram_bot_token)
        cfg.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", cfg.telegram_chat_id)
        cfg.pagespeed_api_key = os.getenv("PAGESPEED_API_KEY", cfg.pagespeed_api_key)
        cfg.hunter_api_key = os.getenv("HUNTER_API_KEY", cfg.hunter_api_key)
        cfg.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY", cfg.anthropic_api_key)
        cfg.sheet_id = os.getenv("GTM_SHEET_ID", cfg.sheet_id)
        if os.getenv("GTM_USER_AGENT"):
            cfg.user_agent = os.environ["GTM_USER_AGENT"]
        return cfg
