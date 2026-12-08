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
import re
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings
from app.schemas.diagnosis import CurePlanDTO, DrugInfoLinkDTO

logger = logging.getLogger("medlineplus")

SERVICE_URL = "https://connect.medlineplus.gov/service"
ICD10_CM_SYSTEM = "2.16.840.1.113883.6.90"
RXNORM_SYSTEM = "2.16.840.1.113883.6.88"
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
    _failed_until.clear()
    _cache_loaded = False


# --- Drugs (RxNorm) ----------------------------------------------------------------------------


@dataclass(frozen=True)
class DrugSpec:
    """A medicine named in the curated plans and its official MedlinePlus drug page.

    rxcui is the RxNorm *ingredient* code (resolved once via NLM RxNav). preferred_title
    selects the dosage form the plans actually use (e.g. the topical page, not the lozenge).
    """

    name: str
    rxcui: str
    preferred_title: str
    routes: tuple[Literal["topical", "oral"], ...]  # as used in cure_plans.py


DRUGS: tuple[DrugSpec, ...] = (
    DrugSpec("Terbinafine", "37801", "Terbinafine", ("topical", "oral")),
    DrugSpec("Clotrimazole", "2623", "Clotrimazole Topical", ("topical",)),
    DrugSpec("Ketoconazole", "6135", "Ketoconazole Topical", ("topical",)),
    DrugSpec("Miconazole", "6932", "Miconazole Topical", ("topical",)),
    DrugSpec("Econazole", "3743", "Econazole Topical", ("topical",)),
    DrugSpec("Ciclopirox", "21090", "Ciclopirox Topical", ("topical",)),
    DrugSpec("Nystatin", "7597", "Nystatin Topical", ("topical",)),
    DrugSpec("Selenium Sulfide", "36345", "Selenium Sulfide", ("topical",)),
    DrugSpec("Fluconazole", "4450", "Fluconazole", ("oral",)),
    DrugSpec("Itraconazole", "28031", "Itraconazole", ("oral",)),
)
# Never link these forms when the plans mean something else.
_EXCLUDED_FORMS = ("injection", "vaginal", "lozenge", "buccal")


def drugs_in_plan(plan: CurePlanDTO) -> list[DrugSpec]:
    """Medicines the curated plan text mentions (steroids named only as 'avoid' aren't listed)."""
    corpus = " ".join(
        [plan.summary, *plan.topical_ointments, *plan.oral_pills, *plan.home_remedies_and_hygiene]
        + [step.action for step in plan.treatment_sequence]
    ).lower()
    return [d for d in DRUGS if re.search(rf"\b{re.escape(d.name.lower())}\b", corpus)]


# --- Fetching ----------------------------------------------------------------------------------

# Short memory of failed or empty lookups so an outage doesn't add a timeout to every request.
NEGATIVE_CACHE_SECONDS = 10 * 60
_failed_until: dict[str, float] = {}


def _entries(payload: dict[str, Any]) -> list[dict[str, Any]]:
    entries = payload.get("feed", {}).get("entry") or []
    return [entries] if isinstance(entries, dict) else list(entries)


def _title(entry: dict[str, Any]) -> str:
    return str(entry.get("title", {}).get("_value", "")).strip()


def _pick_entry(code: str, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    preferred = _PREFERRED_TITLE_WORDS.get(code, ())
    for word in preferred:
        for entry in entries:
            if word in _title(entry).lower():
                return entry
    return entries[0] if entries else None


def _pick_drug_entry(spec: DrugSpec, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Exact preferred page first, else a page for this drug in an acceptable form.

    Never returns a page about another drug (combination products can list e.g.
    hydrocortisone first for miconazole).
    """
    for entry in entries:
        if _title(entry).lower() == spec.preferred_title.lower():
            return entry
    name = spec.name.lower()
    for entry in entries:
        title = _title(entry).lower()
        if title.startswith(name) and not any(form in title for form in _EXCLUDED_FORMS):
            return entry
    return None


def _build_info(key: str, entry: dict[str, Any] | None, require_summary: bool) -> (
    MedlinePlusInfo | None
):
    if entry is None:
        return None
    title = _title(entry)
    links = entry.get("link") or []
    if isinstance(links, dict):
        links = [links]
    url = next((str(link.get("href", "")) for link in links if link.get("href")), "")
    summary = sanitize_summary_html(str(entry.get("summary", {}).get("_value", "")))
    if not title or not _is_trusted_url(url) or (require_summary and not summary):
        return None
    now = time.time()
    return MedlinePlusInfo(
        code=key,
        title=title[:200],
        url=url,
        summary_html=summary,
        retrieved_at=datetime.fromtimestamp(now, UTC).isoformat(),
        fetched_epoch=now,
    )


def _parse_response(code: str, payload: dict[str, Any]) -> MedlinePlusInfo | None:
    return _build_info(code, _pick_entry(code, _entries(payload)), require_summary=True)


async def _query(code_system: str, code: str) -> dict[str, Any]:
    params = {
        "mainSearchCriteria.v.cs": code_system,
        "mainSearchCriteria.v.c": code,
        "knowledgeResponseType": "application/json",
        "informationRecipient.languageCode.c": "en",
    }
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS, transport=_transport) as client:
        response = await client.get(SERVICE_URL, params=params)
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        return payload


async def _fetch_remote(code: str) -> MedlinePlusInfo | None:
    return _parse_response(code, await _query(ICD10_CM_SYSTEM, code))


async def _fetch_drug(spec: DrugSpec) -> MedlinePlusInfo | None:
    payload = await _query(RXNORM_SYSTEM, spec.rxcui)
    return _build_info(
        f"rx:{spec.rxcui}", _pick_drug_entry(spec, _entries(payload)), require_summary=False
    )


async def _get_cached(
    key: str, fetch: Callable[[], Awaitable[MedlinePlusInfo | None]]
) -> MedlinePlusInfo | None:
    """Fresh cache hit, else fetch (network outside the lock), else stale cache, else None."""
    async with _lock:
        if not _cache_loaded:
            _load_file_cache()
        cached = _memory_cache.get(key)
        if cached and time.time() - cached.fetched_epoch < CACHE_TTL_SECONDS:
            return cached
        if _failed_until.get(key, 0.0) > time.time():
            return cached

    try:
        fresh = await fetch()
    except Exception as exc:  # network, timeout, HTTP or JSON errors
        logger.info("MedlinePlus lookup for %s failed (%s); using fallback.", key, exc)
        fresh = None

    async with _lock:
        if fresh is None:
            _failed_until[key] = time.time() + NEGATIVE_CACHE_SECONDS
            return cached  # stale cache beats nothing; None means curated-only
        _failed_until.pop(key, None)
        _memory_cache[key] = fresh
        _save_file_cache()
        return fresh


async def get_condition_info(code: str) -> MedlinePlusInfo | None:
    """Returns a fresh-or-cached summary for an ICD-10 code, or None if nothing is available."""
    return await _get_cached(code, lambda: _fetch_remote(code))


async def get_drug_info(spec: DrugSpec) -> MedlinePlusInfo | None:
    """Returns the official MedlinePlus drug page for a medicine, or None."""
    return await _get_cached(f"rx:{spec.rxcui}", lambda: _fetch_drug(spec))


async def enrich_cure_plan(plan: CurePlanDTO) -> CurePlanDTO:
    """Adds ICD-10 code, condition summary and drug-page links to a curated plan; never raises."""
    code = ICD10_BY_CONDITION.get(plan.condition_name)
    if code is None:
        return plan
    update: dict[str, Any] = {"icd10_code": code}

    if get_settings().MEDLINEPLUS_ENABLED:
        drugs = drugs_in_plan(plan)
        results = await asyncio.gather(
            get_condition_info(code),
            *(get_drug_info(d) for d in drugs),
            return_exceptions=True,
        )
        info = results[0] if isinstance(results[0], MedlinePlusInfo) else None
        if info is not None:
            update.update(
                source_name=SOURCE_NAME,
                source_title=info.title,
                source_url=info.url,
                source_summary=info.summary_html,
                retrieved_at=info.retrieved_at,
            )
        update["drug_links"] = [
            DrugInfoLinkDTO(
                drug=spec.name,
                rxcui=spec.rxcui,
                routes=list(spec.routes),
                title=drug_info.title,
                url=drug_info.url,
                retrieved_at=drug_info.retrieved_at,
            )
            for spec, drug_info in zip(drugs, results[1:], strict=True)
            if isinstance(drug_info, MedlinePlusInfo)
        ]
    return plan.model_copy(update=update)
