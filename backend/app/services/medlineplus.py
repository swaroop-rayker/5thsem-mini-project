"""MedlinePlus Connect client: live, attributed patient-education summaries for cure plans.

MedlinePlus Connect (U.S. National Library of Medicine) is a free service with no API key.
It is queried by ICD-10-CM code. Responses are cached for 7 days in memory and in a JSON
file under data/. Any failure falls back silently to the curated plan (stale cache first).
Drug and dosing lines are never taken from here: they stay curated in cure_plans.py.
"""

import asyncio
import html
import json
import logging
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.schemas.diagnosis import CurePlanDTO

logger = logging.getLogger("medlineplus")

SERVICE_URL = "https://connect.medlineplus.gov/service"
ICD10_CM_SYSTEM = "2.16.840.1.113883.6.90"
SOURCE_NAME = "MedlinePlus (U.S. National Library of Medicine)"
REQUEST_TIMEOUT_SECONDS = 5.0
CACHE_TTL_SECONDS = 7 * 24 * 60 * 60
MAX_SUMMARY_CHARS = 6000

ICD10_BY_CONDITION: dict[str, str] = {
    "Tinea Corporis (Body Ringworm)": "B35.4",
    "Tinea Pedis (Athlete's Foot)": "B35.3",
    "Tinea Cruris (Jock Itch)": "B35.6",
    "Cutaneous Candidiasis": "B37.2",
    "Tinea Versicolor (Pityriasis Versicolor)": "B36.0",
}

# Some codes return several topics; prefer the one whose title matches the condition.
_PREFERRED_TITLE_WORDS: dict[str, tuple[str, ...]] = {
    "B37.2": ("yeast", "skin infection"),
    "B36.0": ("fungal", "skin infection"),
}

# Tests inject an httpx.MockTransport here; production uses the real network.
_transport: httpx.AsyncBaseTransport | None = None


@dataclass
class MedlinePlusInfo:
    """One attributed summary for an ICD-10 code."""

    code: str
    title: str
    url: str
    summary_html: str
    retrieved_at: str  # ISO-8601 UTC
    fetched_epoch: float


# --- HTML sanitising ---------------------------------------------------------------------------

_ALLOWED_TAGS = frozenset({"p", "ul", "ol", "li", "strong", "em", "b", "i", "br"})
_DROP_CONTENT_TAGS = frozenset({"script", "style", "iframe", "object", "embed", "template"})


class _AllowListSanitizer(HTMLParser):
    """Keeps only allow-listed tags with no attributes; escapes all text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _DROP_CONTENT_TAGS:
            self._skip_depth += 1
        elif not self._skip_depth and tag in _ALLOWED_TAGS:
            self._out.append(f"<{tag}>" if tag != "br" else "<br>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if not self._skip_depth and tag == "br":
            self._out.append("<br>")

    def handle_endtag(self, tag: str) -> None:
        if tag in _DROP_CONTENT_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        elif not self._skip_depth and tag in _ALLOWED_TAGS and tag != "br":
            self._out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth:
            self._out.append(html.escape(data, quote=False))

    def result(self) -> str:
        return " ".join("".join(self._out).split())


def sanitize_summary_html(raw: str) -> str:
    """Reduces untrusted HTML to a safe subset (p, lists, emphasis, br) without attributes."""
    parser = _AllowListSanitizer()
    parser.feed(raw)
    parser.close()
    return parser.result()[:MAX_SUMMARY_CHARS]


def _is_trusted_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    trusted_host = host == "medlineplus.gov" or host.endswith(".medlineplus.gov")
    return parsed.scheme == "https" and trusted_host


# --- Cache -------------------------------------------------------------------------------------

_memory_cache: dict[str, MedlinePlusInfo] = {}
_cache_loaded = False
_lock = asyncio.Lock()


def _cache_path() -> Path:
    return Path(get_settings().MEDLINEPLUS_CACHE_FILE)


def _load_file_cache() -> None:
    global _cache_loaded
    _cache_loaded = True
    path = _cache_path()
    try:
        raw: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
        for code, entry in raw.items():
            _memory_cache[code] = MedlinePlusInfo(**entry)
    except FileNotFoundError:
        return
    except Exception:
        logger.warning("Ignoring unreadable MedlinePlus cache file %s", path, exc_info=True)


def _save_file_cache() -> None:
    path = _cache_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({code: asdict(info) for code, info in _memory_cache.items()}, indent=2),
            encoding="utf-8",
        )
        tmp.replace(path)
    except Exception:
        logger.warning("Could not write MedlinePlus cache file %s", path, exc_info=True)


def reset_cache() -> None:
    """Clears the in-memory cache (used by tests)."""
    global _cache_loaded
    _memory_cache.clear()
    _cache_loaded = False


# --- Fetching ----------------------------------------------------------------------------------


def _pick_entry(code: str, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    preferred = _PREFERRED_TITLE_WORDS.get(code, ())
    for word in preferred:
        for entry in entries:
            if word in str(entry.get("title", {}).get("_value", "")).lower():
                return entry
    return entries[0] if entries else None


def _parse_response(code: str, payload: dict[str, Any]) -> MedlinePlusInfo | None:
    entries = payload.get("feed", {}).get("entry") or []
    if isinstance(entries, dict):
        entries = [entries]
    entry = _pick_entry(code, entries)
    if entry is None:
        return None

    title = str(entry.get("title", {}).get("_value", "")).strip()
    links = entry.get("link") or []
    if isinstance(links, dict):
        links = [links]
    url = next((str(link.get("href", "")) for link in links if link.get("href")), "")
    summary = sanitize_summary_html(str(entry.get("summary", {}).get("_value", "")))

    if not title or not summary or not _is_trusted_url(url):
        return None

    now = time.time()
    return MedlinePlusInfo(
        code=code,
        title=title[:200],
        url=url,
        summary_html=summary,
        retrieved_at=datetime.fromtimestamp(now, UTC).isoformat(),
        fetched_epoch=now,
    )


async def _fetch_remote(code: str) -> MedlinePlusInfo | None:
    params = {
        "mainSearchCriteria.v.cs": ICD10_CM_SYSTEM,
        "mainSearchCriteria.v.c": code,
        "knowledgeResponseType": "application/json",
        "informationRecipient.languageCode.c": "en",
    }
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, transport=_transport) as client:
        response = await client.get(SERVICE_URL, params=params)
        response.raise_for_status()
        return _parse_response(code, response.json())


async def get_condition_info(code: str) -> MedlinePlusInfo | None:
    """Returns a fresh-or-cached summary for an ICD-10 code, or None if nothing is available."""
    async with _lock:
        if not _cache_loaded:
            _load_file_cache()
        cached = _memory_cache.get(code)
        if cached and time.time() - cached.fetched_epoch < CACHE_TTL_SECONDS:
            return cached

        try:
            fresh = await _fetch_remote(code)
        except Exception as exc:  # network, timeout, HTTP or JSON errors
            logger.info("MedlinePlus lookup for %s failed (%s); using fallback.", code, exc)
            fresh = None

        if fresh is not None:
            _memory_cache[code] = fresh
            _save_file_cache()
            return fresh
        return cached  # stale cache beats nothing; None means curated-only


async def enrich_cure_plan(plan: CurePlanDTO) -> CurePlanDTO:
    """Adds ICD-10 code and MedlinePlus attribution to a curated plan; never raises."""
    code = ICD10_BY_CONDITION.get(plan.condition_name)
    if code is None:
        return plan
    update: dict[str, Any] = {"icd10_code": code}

    if get_settings().MEDLINEPLUS_ENABLED:
        try:
            info = await get_condition_info(code)
        except Exception:
            logger.warning("Unexpected MedlinePlus enrichment failure", exc_info=True)
            info = None
        if info is not None:
            update.update(
                source_name=SOURCE_NAME,
                source_title=info.title,
                source_url=info.url,
                source_summary=info.summary_html,
                retrieved_at=info.retrieved_at,
            )
    return plan.model_copy(update=update)
