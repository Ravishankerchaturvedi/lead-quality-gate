"""Rules for deciding whether a lead is ready for outreach."""

from __future__ import annotations

import datetime as dt
import re
import urllib.error
import urllib.request
from collections import defaultdict
from typing import Iterable, Mapping

BANNED_SIGNAL = re.compile(
    r"\b(reviews?|rating|stars?|no website|without a website|no whatsapp|no wa\b|"
    r"inactive (instagram|social)|only web presence|google listing is the only)\b", re.I
)
REAL_TRIGGER = re.compile(
    r"\b(rais(ed|es|ing)|funded|funding|seed|series [a-e]|pre-series|investment|"
    r"hiring|job post|vacanc|recruit|launch(ed|es|ing)?|new (outlet|store|branch|"
    r"city|product|collection)|expan(d|sion|ding)|opening|festive|sale campaign|"
    r"looking for (an? )?(agency|editor|marketer|video)|need(s)? (an? )?(agency|editor|video))\b",
    re.I,
)
NON_BUYER = re.compile(
    r"\b(government|govt|ordnance|gun carriage|defence|defense|army|navy|air force|"
    r"railway|municipal|nagar nigam|panchayat|ministry|department of|psu|public sector|"
    r"kendriya|navodaya|government (school|college|hospital)|trust hospital|ngo|"
    r"foundation for)\b",
    re.I,
)
DIRECTORY = re.compile(
    r"(internshala|cutshort|apna\.co|naukri|indeed|foundit|monster|shine\.com|"
    r"linkedin|glassdoor|wellfound|instahyre|hirist|workindia|timesjobs|"
    r"freshersworld|justdial|indiamart|sulekha)",
    re.I,
)
PAY = re.compile(
    r"\b(" + "r" + "s" + r"\.?|" + "i" + "nr" + r"|crore|lakh|\$|usd|funded|funding|raised|series|seed|hiring|"
    r"outlets?|stores?|branches|ads?|revenue|turnover|team of|employees|premium)\b",
    re.I,
)


def value(row: Mapping[str, str], *keys: str) -> str:
    for key in keys:
        item = str(row.get(key) or "").strip()
        if item:
            return item
    return ""


def parse_date(raw: str) -> dt.date | None:
    """Parse common research-date formats, returning None for bad input."""
    raw = raw.strip()
    match = re.search(r"(20\d\d)-(\d\d)-(\d\d)", raw)
    if match:
        try:
            return dt.date(int(match[1]), int(match[2]), int(match[3]))
        except ValueError:
            return None
    for fmt in ("%d %b %Y", "%d %B %Y", "%b %Y", "%B %Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m"):
        for candidate in (raw, raw[:11], raw[:10], raw[:8], raw[:7]):
            try:
                return dt.datetime.strptime(candidate.strip(), fmt).date()
            except ValueError:
                continue
    return None


def _phone_key(phone: str) -> str:
    return re.sub(r"\D", "", phone)[-10:]


def check_row(row: Mapping[str, str], today: dt.date, live: bool = False) -> list[str]:
    """Return human-readable failure reasons for one row."""
    reasons: list[str] = []
    signal = value(row, "signal")
    trigger_type = value(row, "trigger_type")
    if not (signal or trigger_type):
        reasons.append("no trigger")
    elif BANNED_SIGNAL.search(signal) and not REAL_TRIGGER.search(f"{signal} {trigger_type}"):
        reasons.append("signal is only reviews/rating/no-website")
    elif not REAL_TRIGGER.search(f"{signal} {trigger_type}"):
        reasons.append("no real buying trigger")
    signal_date = parse_date(value(row, "signal_date"))
    if signal_date is None:
        reasons.append("no signal date")
    elif (today - signal_date).days > 60:
        reasons.append(f"trigger older than 60 days ({signal_date})")
    if NON_BUYER.search(value(row, "business", "company", "brand")):
        reasons.append("government/non-buyer")
    if not (value(row, "pay_evidence") or PAY.search(signal)):
        reasons.append("no pay evidence")
    phone = value(row, "phone")
    if not phone:
        reasons.append("no phone")
    elif DIRECTORY.search(value(row, "phone_source_url")):
        reasons.append("phone came from a directory or job board")
    if live:
        # Live fetching is deliberately isolated in cli.py so offline checks stay deterministic.
        reasons.append("live checks require the CLI")
    return reasons


def check_rows(rows: Iterable[Mapping[str, str]], today: dt.date | None = None) -> list[tuple[Mapping[str, str], list[str]]]:
    """Check rows and add duplicate-phone failures across different businesses."""
    today = today or dt.date.today()
    materialized = list(rows)
    owners: dict[str, set[str]] = defaultdict(set)
    for row in materialized:
        phone = _phone_key(value(row, "phone"))
        if phone:
            owners[phone].add(value(row, "business", "company", "brand").lower()[:80])
    results = []
    for row in materialized:
        reasons = check_row(row, today)
        phone = _phone_key(value(row, "phone"))
        if phone and len(owners[phone]) > 1:
            reasons.insert(0, f"phone shared by {len(owners[phone])} different businesses")
        results.append((row, reasons))
    return results


def live_ok(url: str, quote: str) -> tuple[bool, str]:
    """Check that a public page loads and contains words from the quote."""
    if not url or "google.com/maps" in url or "maps.app.goo.gl" in url:
        return True, "maps page (not checked)"
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "lead-quality-gate/0.1"})
        with urllib.request.urlopen(request, timeout=15) as response:
            page = response.read(500_000).decode("utf-8", errors="ignore").lower()
    except (OSError, urllib.error.URLError, ValueError):
        return False, "source did not load"
    if len(page) < 500:
        return False, "source did not load"
    words = re.findall(r"[a-z0-9]{4,}", quote.lower())[:8]
    if not words:
        return False, "no quote to check"
    hits = sum(word in page for word in words)
    return hits * 2 >= len(words), f"quote words on page {hits}/{len(words)}"
