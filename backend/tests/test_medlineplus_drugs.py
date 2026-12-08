"""Drug-page links (MedlinePlus Connect by RxNorm code). All HTTP is mocked."""

import re

import httpx
import pytest

from app.core.config import get_settings
from app.services import medlineplus
from app.services.cure_plans import _CURE_PLANS, get_cure_plan

CANDIDA = "Cutaneous Candidiasis"


def _entry(title: str, url: str) -> dict:
    return {
        "title": {"_value": title},
        "link": [{"href": url}],
        "summary": {"_value": f"<p>{title} is used to treat infections.</p>"},
    }


def _page(slug: str) -> str:
    return f"https://medlineplus.gov/druginfo/meds/{slug}.html?utm_source=mplusconnect"


# What MedlinePlus Connect returns per RxNorm code (shapes taken from the live service).
FEEDS: dict[str, list[dict]] = {
    "37801": [_entry("Terbinafine", _page("a699061"))],
    "2623": [  # several dosage forms: the plans need the topical one
        _entry("Clotrimazole Lozenge", _page("a618058")),
        _entry("Clotrimazole Topical", _page("a618059")),
        _entry("Clotrimazole Vaginal", _page("a682753")),
    ],
    "6135": [
        _entry("Ketoconazole", _page("a682816")),
        _entry("Ketoconazole Topical", _page("a605014")),
        _entry("Levoketoconazole", _page("a622025")),
    ],
    "6932": [  # a combination product can list another drug first
        _entry("Hydrocortisone Topical", _page("a682793")),
        _entry("Miconazole Topical", _page("a618061")),
    ],
    "7597": [_entry("Nystatin", _page("a682758")), _entry("Nystatin Topical", _page("a618065"))],
    "4450": [_entry("Fluconazole", _page("a690002")), _entry("Fluconazole Injection", _page("x"))],
    "28031": [_entry("Itraconazole", _page("a692049"))],
}


def _handler(request: httpx.Request) -> httpx.Response:
    params = request.url.params
    if params["mainSearchCriteria.v.cs"] == medlineplus.ICD10_CM_SYSTEM:
        return httpx.Response(200, json={"feed": {"entry": []}})
    return httpx.Response(
        200, json={"feed": {"entry": FEEDS.get(params["mainSearchCriteria.v.c"], [])}}
    )


@pytest.fixture
def live(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    monkeypatch.setattr(get_settings(), "MEDLINEPLUS_ENABLED", True)
    calls: list[httpx.Request] = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _handler(request)

    monkeypatch.setattr(medlineplus, "_transport", httpx.MockTransport(wrapped))
    return calls


@pytest.mark.asyncio
async def test_candidiasis_plan_links_each_drug_to_the_right_dosage_form(live) -> None:
    plan = get_cure_plan(CANDIDA)
    assert plan is not None
    enriched = await medlineplus.enrich_cure_plan(plan)
    links = {link.drug: link for link in enriched.drug_links}

    assert links["Clotrimazole"].title == "Clotrimazole Topical"  # not the lozenge
    assert links["Ketoconazole"].title == "Ketoconazole Topical"
    assert links["Miconazole"].title == "Miconazole Topical"  # not hydrocortisone
    assert links["Nystatin"].title == "Nystatin Topical"
    assert links["Fluconazole"].title == "Fluconazole"  # not the injection
    assert links["Fluconazole"].routes == ["oral"]
    assert links["Terbinafine"].routes == ["topical", "oral"]
    for link in enriched.drug_links:
        assert link.url.startswith("https://medlineplus.gov/druginfo/")
        assert link.rxcui and link.retrieved_at
    # RxNorm code system is used for drug lookups.
    rx_calls = [
        c for c in live if c.url.params["mainSearchCriteria.v.cs"] == "2.16.840.1.113883.6.88"
    ]
    assert {c.url.params["mainSearchCriteria.v.c"] for c in rx_calls} == {
        d.rxcui for d in medlineplus.drugs_in_plan(plan)
    }
    # Curated plan text is untouched.
    assert enriched.oral_pills == plan.oral_pills


@pytest.mark.asyncio
async def test_never_links_a_page_about_another_drug(live, monkeypatch) -> None:
    FEEDS_ONLY_OTHER = {"6932": [_entry("Hydrocortisone Topical", _page("a682793"))]}
    monkeypatch.setattr(
        medlineplus,
        "_transport",
        httpx.MockTransport(
            lambda r: httpx.Response(
                200,
                json={
                    "feed": {
                        "entry": FEEDS_ONLY_OTHER.get(r.url.params["mainSearchCriteria.v.c"], [])
                    }
                },
            )
        ),
    )
    plan = get_cure_plan(CANDIDA)
    assert plan is not None
    enriched = await medlineplus.enrich_cure_plan(plan)
    assert all("hydrocortisone" not in link.title.lower() for link in enriched.drug_links)
    assert "Miconazole" not in {link.drug for link in enriched.drug_links}


@pytest.mark.asyncio
async def test_outage_is_remembered_so_requests_dont_keep_timing_out(live, monkeypatch) -> None:
    calls: list[httpx.Request] = []

    def down(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(medlineplus, "_transport", httpx.MockTransport(down))
    plan = get_cure_plan(CANDIDA)
    assert plan is not None

    first = await medlineplus.enrich_cure_plan(plan)
    attempted = len(calls)
    second = await medlineplus.enrich_cure_plan(plan)

    assert first.drug_links == [] and second.drug_links == []
    assert attempted == 1 + len(medlineplus.drugs_in_plan(plan))
    assert len(calls) == attempted  # nothing retried within the negative-cache window


def test_drug_table_covers_every_antifungal_named_in_the_plans() -> None:
    corpus = " ".join(
        " ".join([p.summary, *p.topical_ointments, *p.oral_pills, *p.home_remedies_and_hygiene])
        + " ".join(s.action for s in p.treatment_sequence)
        for p in _CURE_PLANS.values()
    ).lower()
    named = set(re.findall(r"\b([a-z]+(?:azole|afine|statin|pirox)|selenium sulfide)\b", corpus))
    assert named <= {d.name.lower() for d in medlineplus.DRUGS}
    # ...and every table entry is actually used somewhere.
    for drug in medlineplus.DRUGS:
        assert drug.name.lower() in corpus, drug.name


def test_steroids_named_as_avoid_are_never_linked() -> None:
    for plan in _CURE_PLANS.values():
        names = {d.name.lower() for d in medlineplus.drugs_in_plan(plan)}
        assert not names & {"hydrocortisone", "betamethasone"}
