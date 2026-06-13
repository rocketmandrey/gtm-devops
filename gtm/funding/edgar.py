"""SEC EDGAR Form D ingestion — free, public, structured.

US companies raising a private round must file Form D. We pull the most recent
filings from EDGAR's "current filings" Atom feed, then best-effort enrich each with
the amount sold + industry from the filing's primary_doc.xml via the submissions API.

Docs: https://www.sec.gov/os/accessing-edgar-data
SEC fair-access policy requires a descriptive User-Agent with contact info and a
request rate under 10/s — both handled here.
"""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from ..config import Config
from ..http import get
from ..models import Round

GETCURRENT = (
    "https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent"
    "&type=D&company=&dateb=&owner=include&count={count}&output=atom"
)
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik10}.json"
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"

_ATOM = "{http://www.w3.org/2005/Atom}"
_TITLE_RE = re.compile(r"^\s*(?P<form>D(?:/A)?)\s*-\s*(?P<name>.+?)\s*\((?P<cik>\d{1,10})\)")

# Form D is filed by operating companies AND by investment vehicles (VC funds, SPVs,
# real-estate partnerships). We want operating startups, so filter the vehicles out.
_FUND_SECTORS = {"Pooled Investment Fund", "Other Investment Fund"}
_FUND_NAME_RE = re.compile(
    r"\b(fund|spv|capital\s+partners|ventures?\s+(fund|partners)|"
    r"holdings?|opportunit(y|ies)|partners\s+[ivx]+|\b[ivx]+-[a-z])\b",
    re.I,
)


def _is_fund(name: str, sector: Optional[str]) -> bool:
    if sector and sector in _FUND_SECTORS:
        return True
    return bool(_FUND_NAME_RE.search(name))


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_text(node: ET.Element, name: str) -> Optional[str]:
    """Find the first descendant whose local tag == name and return its text."""
    for el in node.iter():
        if _localname(el.tag) == name and el.text and el.text.strip():
            return el.text.strip()
    return None


def _amount_and_sector(cfg: Config, cik: str) -> tuple[Optional[float], Optional[str], Optional[str]]:
    """Best-effort: resolve the latest Form D filing and read its XML.

    Returns (amount_sold_usd, sector, filing_url). Any failure degrades to (None,...).
    """
    cik10 = cik.zfill(10)
    try:
        resp = get(SUBMISSIONS.format(cik10=cik10), cfg.user_agent, cfg.request_timeout)
        if resp.status_code != 200:
            return None, None, None
        recent = resp.json().get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        accs = recent.get("accessionNumber", [])
        docs = recent.get("primaryDocument", [])
        idx = next((i for i, f in enumerate(forms) if f in ("D", "D/A")), None)
        if idx is None:
            return None, None, None
        acc_nodash = accs[idx].replace("-", "")
        # primaryDocument points at the XSLT-rendered HTML (e.g. "xslFormDX08/primary_doc.xml").
        # The raw XML we can parse always lives at "primary_doc.xml" in the accession folder.
        doc = (docs[idx].split("/")[-1] if docs[idx] else "primary_doc.xml")
        url = ARCHIVE.format(cik=int(cik), acc=acc_nodash, doc=doc)
        time.sleep(0.15)  # be polite to SEC
        xml_resp = get(url, cfg.user_agent, cfg.request_timeout)
        if xml_resp.status_code != 200 or not xml_resp.content:
            return None, None, url
        root = ET.fromstring(xml_resp.content)
        amount_raw = _find_text(root, "totalAmountSold")
        sector = _find_text(root, "industryGroupType")
        amount = float(amount_raw) if amount_raw and amount_raw.isdigit() else None
        return amount, sector, url
    except (ET.ParseError, ValueError, KeyError):
        return None, None, None


def _round_type_from_amount(amount: Optional[float]) -> Optional[str]:
    """Crude heuristic — Form D doesn't state the round name. Refine with news data."""
    if amount is None:
        return None
    if amount < 3_000_000:
        return "Pre-Seed/Seed"
    if amount < 15_000_000:
        return "Seed/Series A"
    if amount < 50_000_000:
        return "Series A/B"
    return "Series B+"


def recent_form_d(cfg: Config, count: int = 100, enrich: bool = True,
                  exclude_funds: bool = True) -> list[Round]:
    """Return recent Form D filings within `cfg.edgar_lookback_days`.

    `enrich=False` skips the per-filing XML fetch (faster, name+date+CIK only).
    `exclude_funds` drops VC funds / SPVs / real-estate partnerships (we want
    operating startups). Sector-based filtering only works when `enrich=True`;
    a name heuristic catches obvious vehicles either way.
    """
    resp = get(GETCURRENT.format(count=count), cfg.user_agent, cfg.request_timeout)
    resp.raise_for_status()
    feed = ET.fromstring(resp.content)
    cutoff = datetime.now(timezone.utc) - timedelta(days=cfg.edgar_lookback_days)

    rounds: list[Round] = []
    seen: set[str] = set()
    for entry in feed.iter(f"{_ATOM}entry"):
        title_el = entry.find(f"{_ATOM}title")
        updated_el = entry.find(f"{_ATOM}updated")
        if title_el is None or not title_el.text:
            continue
        m = _TITLE_RE.match(title_el.text)
        if not m:
            continue
        cik = m.group("cik")
        if cik in seen:
            continue
        seen.add(cik)

        date_str = ""
        if updated_el is not None and updated_el.text:
            try:
                dt = datetime.fromisoformat(updated_el.text.replace("Z", "+00:00"))
                if dt < cutoff:
                    continue
                date_str = dt.date().isoformat()
            except ValueError:
                pass

        name = _clean_name(m.group("name"))
        amount = sector = url = None
        if enrich:
            amount, sector, url = _amount_and_sector(cfg, cik)
            time.sleep(0.15)

        if exclude_funds and _is_fund(name, sector):
            continue
        if cfg.min_amount_usd and amount is not None and amount < cfg.min_amount_usd:
            continue

        rounds.append(Round(
            company_name=name,
            source="edgar",
            date=date_str or datetime.now(timezone.utc).date().isoformat(),
            amount_usd=amount,
            round_type=_round_type_from_amount(amount),
            sector=sector,
            raw_url=url,
            cik=cik,
        ))
    return rounds


def _clean_name(name: str) -> str:
    # Strip common filer suffixes / corp boilerplate for cleaner matching downstream.
    name = re.sub(r"\b(LLC|L\.L\.C\.|Inc\.?|Corp\.?|Ltd\.?|LP|L\.P\.|Co\.)\b", "", name)
    return re.sub(r"\s{2,}", " ", name).strip(" ,.")


def to_companies(rounds: Iterable[Round]):
    from ..models import Company
    return [Company(name=r.company_name, round=r) for r in rounds]
