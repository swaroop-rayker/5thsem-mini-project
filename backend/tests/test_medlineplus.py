"""MedlinePlus Connect client tests. All HTTP is mocked: no real network."""

import json
import time
from pathlib import Path

import httpx
import pytest

from app.core.config import get_settings
from app.services import medlineplus
from app.services.cure_plans import get_cure_plan

TINEA = "Tinea Corporis (Body Ringworm)"
CANDIDA = "Cutaneous Candidiasis"


def _feed(*entries: tuple[str, str, str]) -> dict:
    return {
        "feed": {
            "entry": [
                {
                    "title": {"_value": title, "type": "text"},
                    "link": [{"href": url, "rel": "alternate"}],
                    "summary": {"_value": summary, "type": "html"},
                }
                for title, url, summary in entries
            ]
        }
    }


GOOD_FEED = _feed(
    (
        "Tinea Infections",
        "https://medlineplus.gov/tineainfections.html",
        "<p>Tinea is a group of diseases caused by a <b>fungus</b>.</p>"
        "<ul><li>Ringworm</li></ul>"
        '<script>alert("x")</script><a href="javascript:evil()" onclick="x">link text</a>'
        '<img src="x" onerror="alert(1)">',
    )
)


@pytest.fixture
def enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "MEDLINEPLUS_ENABLED", True)


def _install(monkeypatch: pytest.MonkeyPatch, handler) -> list[httpx.Request]:
    calls: list[httpx.Request] = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return handler(request)

    monkeypatch.setattr(medlineplus, "_transport", httpx.MockTransport(wrapped))
    return calls


def _condition_calls(calls: list[httpx.Request]) -> list[httpx.Request]:
    """Only the ICD-10 condition lookups (drug lookups use RxNorm)."""
    return [
        c for c in calls if c.url.params["mainSearchCriteria.v.cs"] == medlineplus.ICD10_CM_SYSTEM
    ]


@pytest.mark.asyncio
async def test_enriches_plan_with_sanitised_attributed_summary(
    enabled: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _install(monkeypatch, lambda r: httpx.Response(200, json=GOOD_FEED))
    plan = get_cure_plan(TINEA)
    assert plan is not None

    enriched = await medlineplus.enrich_cure_plan(plan)

    params = _condition_calls(calls)[0].url.params
    assert params["mainSearchCriteria.v.cs"] == "2.16.840.1.113883.6.90"
    assert params["mainSearchCriteria.v.c"] == "B35.4"
    assert params["knowledgeResponseType"] == "application/json"
    assert params["informationRecipient.languageCode.c"] == "en"

    assert enriched.icd10_code == "B35.4"
    assert enriched.source_name and "MedlinePlus" in enriched.source_name
    assert enriched.source_url == "https://medlineplus.gov/tineainfections.html"
    assert enriched.retrieved_at
    summary = enriched.source_summary or ""
    assert "<p>" in summary and "<b>fungus</b>" in summary and "<li>Ringworm</li>" in summary
    for forbidden in ("<script", "alert", "<a", "href", "onclick", "<img", "onerror"):
        assert forbidden not in summary
    assert "link text" in summary  # text of dropped tags survives, escaped
    # Curated drug and dosing lines are untouched.
    assert enriched.oral_pills == plan.oral_pills
    assert enriched.topical_ointments == plan.topical_ointments


@pytest.mark.asyncio
async def test_prefers_matching_topic_when_several_returned(
    enabled: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    feed = _feed(
        ("Nail Diseases", "https://medlineplus.gov/naildiseases.html", "<p>Nails</p>"),
        ("Yeast Infections", "https://medlineplus.gov/yeastinfections.html", "<p>Yeast</p>"),
    )
    _install(monkeypatch, lambda r: httpx.Response(200, json=feed))
    plan = get_cure_plan(CANDIDA)
    assert plan is not None
    enriched = await medlineplus.enrich_cure_plan(plan)
    assert enriched.icd10_code == "B37.2"
    assert enriched.source_title == "Yeast Infections"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "handler",
    [
        lambda r: httpx.Response(503, text="down"),
        lambda r: httpx.Response(200, text="not json"),
        lambda r: httpx.Response(200, json={"feed": {"entry": []}}),
        lambda r: (_ for _ in ()).throw(httpx.ConnectTimeout("timed out")),
        lambda r: httpx.Response(
            200, json=_feed(("Evil", "http://evil.example/x", "<p>phishing</p>"))
        ),
    ],
    ids=["http-503", "bad-json", "no-entries", "timeout", "untrusted-link"],
)
async def test_falls_back_silently_to_curated_plan(
    enabled: None, monkeypatch: pytest.MonkeyPatch, handler
) -> None:
    _install(monkeypatch, handler)
    plan = get_cure_plan(TINEA)
    assert plan is not None
    enriched = await medlineplus.enrich_cure_plan(plan)
    assert enriched.icd10_code == "B35.4"
    assert enriched.source_summary is None and enriched.source_url is None
    assert enriched.summary == plan.summary


@pytest.mark.asyncio
async def test_cache_serves_repeat_requests_and_persists_to_file(
    enabled: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _install(monkeypatch, lambda r: httpx.Response(200, json=GOOD_FEED))
    plan = get_cure_plan(TINEA)
    assert plan is not None

    await medlineplus.enrich_cure_plan(plan)
    await medlineplus.enrich_cure_plan(plan)
    assert len(_condition_calls(calls)) == 1  # second call served from memory

    cache_file = Path(get_settings().MEDLINEPLUS_CACHE_FILE)
    stored = json.loads(cache_file.read_text(encoding="utf-8"))
    assert "B35.4" in stored

    # A fresh process (empty memory) reads the file instead of the network.
    medlineplus.reset_cache()
    await medlineplus.enrich_cure_plan(plan)
    assert len(_condition_calls(calls)) == 1


@pytest.mark.asyncio
async def test_expired_cache_refetches_but_stale_copy_survives_outage(
    enabled: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, lambda r: httpx.Response(200, json=GOOD_FEED))
    plan = get_cure_plan(TINEA)
    assert plan is not None
    await medlineplus.enrich_cure_plan(plan)

    # Age the entry past the 7-day TTL, then make the service fail.
    entry = medlineplus._memory_cache["B35.4"]
    entry.fetched_epoch = time.time() - medlineplus.CACHE_TTL_SECONDS - 1
    calls = _install(monkeypatch, lambda r: httpx.Response(503))

    enriched = await medlineplus.enrich_cure_plan(plan)
    assert len(_condition_calls(calls)) == 1  # it did try to refresh
    assert enriched.source_url == "https://medlineplus.gov/tineainfections.html"


@pytest.mark.asyncio
async def test_disabled_setting_skips_network(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _install(monkeypatch, lambda r: httpx.Response(200, json=GOOD_FEED))
    plan = get_cure_plan(TINEA)
    assert plan is not None
    enriched = await medlineplus.enrich_cure_plan(plan)
    assert calls == []
    assert enriched.icd10_code == "B35.4" and enriched.source_summary is None


def test_every_curated_condition_has_an_icd10_code() -> None:
    for condition in medlineplus.ICD10_BY_CONDITION:
        assert get_cure_plan(condition) is not None, condition
