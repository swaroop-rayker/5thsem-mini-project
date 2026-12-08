"""Patient-notes highlighting: rule-based, verbatim plan lines only."""

import io

import numpy as np
import pytest
from httpx import AsyncClient
from PIL import Image

from app.api.v1.endpoints import diagnose as diagnose_endpoint
from app.schemas.diagnosis import (
    DiagnosticResultDTO,
    ExecutionMetadataDTO,
    PatientNotesDTO,
    SkinAnalysisDTO,
)
from app.services.cure_plans import get_cure_plan
from app.services.patient_notes import apply_patient_notes, find_highlights

TINEA = "Tinea Corporis (Body Ringworm)"
CANDIDA = "Cutaneous Candidiasis"


def _plan(name: str):
    plan = get_cure_plan(name)
    assert plan is not None
    return plan


def test_no_notes_leaves_plan_untouched() -> None:
    plan = _plan(TINEA)
    assert apply_patient_notes(plan, PatientNotesDTO()) is plan


def test_liver_disease_highlights_oral_pills_and_liver_lines() -> None:
    plan = _plan(TINEA)
    hits = find_highlights(plan, PatientNotesDTO(liver_disease=True))
    sections = {h.section for h in hits}
    assert "oral_pills" in sections
    assert "medical_disclaimer" in sections  # "...liver conditions..."
    assert len([h for h in hits if h.section == "oral_pills"]) == len(plan.oral_pills)
    assert all(h.factor == "liver_disease" for h in hits)


def test_diabetes_matches_only_lines_that_mention_it() -> None:
    candida = find_highlights(_plan(CANDIDA), PatientNotesDTO(diabetes=True))
    assert candida, "candidiasis plan mentions diabetic patients and glucose checks"
    assert all(("diabet" in h.text.lower()) or ("glucose" in h.text.lower()) for h in candida)
    # The ringworm plan never mentions diabetes, so nothing is invented for it.
    assert find_highlights(_plan(TINEA), PatientNotesDTO(diabetes=True)) == []


def test_other_medication_targets_systemic_azoles_and_interaction_warnings() -> None:
    hits = find_highlights(_plan(TINEA), PatientNotesDTO(other_medication=True))
    oral = [h for h in hits if h.section == "oral_pills"]
    assert oral and all(
        any(d in h.text.lower() for d in ("itraconazole", "fluconazole", "ketoconazole"))
        for h in oral
    )
    assert any(h.section == "medical_disclaimer" for h in hits)


def test_highlight_text_is_always_verbatim_from_the_plan() -> None:
    notes = PatientNotesDTO(
        pregnant_or_breastfeeding=True,
        liver_disease=True,
        diabetes=True,
        child_under_12=True,
        other_medication=True,
    )
    for name in (TINEA, CANDIDA):
        plan = _plan(name)
        corpus = (
            [plan.summary, plan.medical_disclaimer]
            + plan.topical_ointments
            + plan.oral_pills
            + plan.home_remedies_and_hygiene
            + [s.action for s in plan.treatment_sequence]
        )
        hits = find_highlights(plan, notes)
        assert hits
        for h in hits:
            assert h.text in corpus
        # No duplicates per factor/section/line.
        keys = [(h.factor, h.section, h.index) for h in hits]
        assert len(keys) == len(set(keys))


def _jpeg() -> bytes:
    """A 300x300 skin-toned photo with mild noise, so it passes the capture-quality gate."""
    rng = np.random.default_rng(3)
    arr = np.full((300, 300, 3), (200, 150, 130), dtype=np.int16)
    arr += rng.integers(-10, 11, size=arr.shape, dtype=np.int16)
    buf = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").save(buf, format="JPEG")
    return buf.getvalue()


class _FakeEngine:
    def predict(self, tensor, pil_image=None) -> DiagnosticResultDTO:
        return DiagnosticResultDTO(
            diagnosis_id="test-diagnosis",
            verdict="INFECTED",
            diagnosis_performed=True,
            infection_subtype=TINEA,
            confidence_score=0.9,
            confidence_percentage="90.00%",
            is_uncertain=False,
            skin_analysis=SkinAnalysisDTO(
                skin_detected=True,
                detail_level="CLOSE_UP_DETAILED",
                detail_label="Close-up",
                closeness_score=0.9,
                closeness_percentage="90%",
                skin_coverage_percentage="80%",
                assessment_message="ok",
            ),
            probability_breakdown={TINEA: 0.9},
            clinical_summary="summary",
            cure_plan=get_cure_plan(TINEA),
            execution_metadata=ExecutionMetadataDTO(
                latency_ms=1.0, device="cpu", model_version="t"
            ),
        )


@pytest.mark.asyncio
async def test_diagnose_endpoint_accepts_notes_and_returns_highlights(
    async_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(diagnose_endpoint, "get_inference_engine", lambda: _FakeEngine())
    files = {"image": ("skin.jpg", _jpeg(), "image/jpeg")}

    res = await async_client.post(
        "/api/v1/diagnose",
        files=files,
        data={"liver_disease": "true", "pregnant_or_breastfeeding": "true"},
    )
    assert res.status_code == 200, res.text
    plan = res.json()["data"]["cure_plan"]
    assert plan["patient_notes"]["liver_disease"] is True
    assert plan["patient_notes"]["diabetes"] is False
    factors = {h["factor"] for h in plan["patient_highlights"]}
    assert factors == {"liver_disease", "pregnant_or_breastfeeding"}

    # Without notes, the response carries no highlights.
    res2 = await async_client.post("/api/v1/diagnose", files=files)
    plan2 = res2.json()["data"]["cure_plan"]
    assert plan2["patient_highlights"] == [] and plan2["patient_notes"] is None
