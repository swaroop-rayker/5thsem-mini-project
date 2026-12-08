"""NON_FUNGAL verdict: abnormal lesions without fungal evidence never get a fungal label or plan."""

import torch

from app.schemas.diagnosis import CLASS_LABELS, SkinAnalysisDTO
from app.services import model_engine as me


class _Gate:
    outcome = "CLOSE_UP_DETAILED"
    use_biomarker_fallback = False
    clip_img_feat = None
    skin_analysis = SkinAnalysisDTO(
        skin_detected=True,
        detail_level="CLOSE_UP_DETAILED",
        detail_label="Close-up",
        closeness_score=0.9,
        closeness_percentage="90%",
        skin_coverage_percentage="95%",
        assessment_message="ok",
    )


def _engine_returning(outcome: me.ClassificationOutcome) -> me.ModelInferenceEngine:
    """Engine whose classification stage returns a fixed outcome (no models loaded)."""
    engine = object.__new__(me.ModelInferenceEngine)
    engine.device = torch.device("cpu")
    engine._transformers_ready = True
    engine._evaluate_skin_gate = lambda rgb, spatial: _Gate()  # type: ignore[method-assign]
    engine._run_transformer_classification = (  # type: ignore[method-assign]
        lambda *args, **kwargs: outcome
    )
    return engine


def _probs(top_idx: int) -> torch.Tensor:
    p = torch.full((6,), 0.02)
    p[top_idx] = 0.90
    return p / p.sum()


def _predict(outcome: me.ClassificationOutcome):
    from PIL import Image

    image = Image.new("RGB", (64, 64), (200, 150, 130))
    return _engine_returning(outcome).predict(torch.zeros(1, 3, 224, 224), pil_image=image)


def test_no_fungal_evidence_gives_non_fungal_verdict_without_plan() -> None:
    result = _predict(
        me.ClassificationOutcome(
            _probs(2),  # Tinea Pedis leads numerically...
            strong_fungal=False,  # ...but no model found real fungal evidence
            non_fungal_note="closer to Psoriasis",
            possible_condition="Psoriasis",
        )
    )
    assert result.verdict == "NON_FUNGAL"
    assert result.infection_subtype == "None"
    assert result.cure_plan is None
    assert result.is_uncertain is True
    assert result.possible_condition == "Psoriasis"
    assert result.clinical_summary == "closer to Psoriasis"
    # The differential stays visible for reference.
    assert set(result.probability_breakdown) == set(CLASS_LABELS.values())


def test_real_fungal_evidence_keeps_infected_verdict_and_plan() -> None:
    result = _predict(me.ClassificationOutcome(_probs(1), strong_fungal=True))
    assert result.verdict == "INFECTED"
    assert result.infection_subtype == CLASS_LABELS[1]
    assert result.cure_plan is not None
    assert result.possible_condition is None


def test_healthy_is_unaffected() -> None:
    result = _predict(me.ClassificationOutcome(_probs(0), strong_fungal=True))
    assert result.verdict == "HEALTHY"
    assert result.cure_plan is None
