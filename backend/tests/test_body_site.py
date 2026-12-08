"""Body-site plausibility: location-defined subtypes can't win where they don't occur."""

import pytest
import torch

from app.schemas.diagnosis import CLASS_LABELS
from app.services import model_engine as me

PEDIS = CLASS_LABELS[2]
CRURIS = CLASS_LABELS[3]


def _scores() -> list[float]:
    # Corporis, Pedis, Cruris, Candidiasis, Versicolor
    return [0.10, 0.60, 0.40, 0.05, 0.05]


@pytest.mark.parametrize(
    ("site", "pedis_kept", "cruris_kept"),
    [
        ("foot", True, False),
        ("hand", True, False),
        ("trunk", False, True),
        ("groin", False, True),
        ("limb", False, True),
        ("face_neck", False, False),
    ],
)
def test_site_prior_down_weights_only_implausible_subtypes(
    site: str, pedis_kept: bool, cruris_kept: bool
) -> None:
    scores = _scores()
    adjusted = me.ModelInferenceEngine._apply_site_prior(scores, site)
    assert (scores[1] == 0.60) is pedis_kept
    assert (scores[2] == 0.40) is cruris_kept
    assert (PEDIS in adjusted) is not pedis_kept
    assert (CRURIS in adjusted) is not cruris_kept
    # Site-independent subtypes are never touched.
    assert scores[0] == 0.10 and scores[3] == 0.05 and scores[4] == 0.05


def test_unknown_site_changes_nothing() -> None:
    scores = _scores()
    assert me.ModelInferenceEngine._apply_site_prior(scores, None) == []
    assert scores == _scores()


def test_pedis_cannot_win_on_a_confident_trunk_photo() -> None:
    scores = _scores()  # Pedis leads before the prior
    me.ModelInferenceEngine._apply_site_prior(scores, "trunk")
    assert max(range(5), key=lambda i: scores[i]) != 1


def _stub_engine(image_direction: torch.Tensor) -> tuple[me.ModelInferenceEngine, torch.Tensor]:
    """Engine with fake site embeddings: one unit vector per prompt."""
    engine = object.__new__(me.ModelInferenceEngine)
    owners = [site for site, prompts in me._BODY_SITE_PROTOS.items() for _ in prompts]
    dim = len(owners)
    engine._clip_site_features = torch.eye(dim)
    engine._clip_site_owner = owners
    return engine, image_direction.view(1, dim)


def test_detect_body_site_confident_vs_unsure() -> None:
    owners = [site for site, prompts in me._BODY_SITE_PROTOS.items() for _ in prompts]
    trunk_idx = owners.index("trunk")

    clear = torch.zeros(len(owners))
    clear[trunk_idx] = 1.0  # image embedding aligned with a trunk prompt
    engine, feat = _stub_engine(clear)
    site, prob = engine._detect_body_site(feat)
    assert site == "trunk" and prob >= me.BODY_SITE_CONFIDENCE_MIN

    vague = torch.full((len(owners),), 0.3)  # equally similar to every site
    engine, feat = _stub_engine(vague)
    site, prob = engine._detect_body_site(feat)
    assert site is None and prob < me.BODY_SITE_CONFIDENCE_MIN


def test_detect_body_site_without_clip_is_none() -> None:
    engine = object.__new__(me.ModelInferenceEngine)
    engine._clip_site_features = None
    engine._clip_site_owner = []
    assert engine._detect_body_site(None) == (None, 0.0)
