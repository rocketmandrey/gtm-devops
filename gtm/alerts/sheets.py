"""Lead sink: CSV always; Google Sheets if gspread + a service account are set up.

CSV is the zero-dependency default. Sheets is optional — point GTM_SHEET_ID at a
sheet shared with your service account and set GOOGLE_APPLICATION_CREDENTIALS.
"""
from __future__ import annotations

import csv
import os
from typing import Iterable

from ..config import Config
from ..models import Lead

COLUMNS = ["company", "domain", "round_type", "amount_usd", "round_date",
           "hiring_infra", "hiring_titles", "ssl_days_left", "pagespeed",
           "has_status_page", "issues", "score", "tier", "talking_points"]


def write_csv(cfg: Config, leads: Iterable[Lead], path: str | None = None) -> str:
    path = path or cfg.csv_path
    leads = sorted(leads, key=lambda l: l.score, reverse=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead.to_row())
    return path


def append_sheet(cfg: Config, leads: Iterable[Lead]) -> int:
    """Append rows to a Google Sheet via gspread. Returns rows written (0 if unconfigured)."""
    if not cfg.sheet_id:
        return 0
    try:
        import gspread  # type: ignore
    except Exception:
        return 0
    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if not creds or not os.path.exists(creds):
        return 0
    gc = gspread.service_account(filename=creds)
    ws = gc.open_by_key(cfg.sheet_id).sheet1
    if not ws.row_values(1):
        ws.append_row(COLUMNS)
    rows = 0
    for lead in sorted(leads, key=lambda l: l.score, reverse=True):
        row = lead.to_row()
        ws.append_row([str(row[c]) for c in COLUMNS])
        rows += 1
    return rows
