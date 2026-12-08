"""Flat skin-coloured graphics (logos, posters) must not slip past the skin gate."""

import io

from PIL import Image, ImageDraw

from app.services import model_engine as me
from app.services.image_processor import process_image_full
from app.services.model_engine import get_inference_engine


def _flat_orange_logo() -> bytes:
    """A generic logo-like graphic: flat orange field, bold black letterform, white star."""
    img = Image.new("RGB", (1000, 920), (255, 174, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(355, 165), (560, 165), (470, 540), (280, 540)], fill=(5, 5, 5))  # stem
    d.rectangle([420, 165, 660, 260], fill=(5, 5, 5))  # bowl top
    d.rectangle([560, 165, 665, 420], fill=(5, 5, 5))  # bowl right
    d.rectangle([420, 330, 665, 420], fill=(5, 5, 5))  # bowl bottom
    d.polygon([(520, 420), (610, 420), (640, 560), (560, 560)], fill=(5, 5, 5))  # leg
    star = [(710, 420), (735, 545), (855, 548), (755, 615), (790, 740),
            (700, 665), (590, 750), (640, 620), (540, 550), (680, 545)]
    d.polygon(star, fill=(255, 255, 255), outline=(0, 0, 0), width=14)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_flat_logo_takes_the_sample_shortcut_but_is_vetoed() -> None:
    tensor, pil, _ = process_image_full(_flat_orange_logo())
    spatial = me._compute_spatial_metrics(pil)
    # Precondition: this is exactly the case that used to bypass TinyCLIP.
    assert spatial.is_synthetic_skin_sample

    result = get_inference_engine().predict(tensor, pil_image=pil)
    assert result.verdict == "NON_SKIN"
    assert result.diagnosis_performed is False
    assert result.cure_plan is None


def test_veto_needs_tinyclip() -> None:
    """Without TinyCLIP (offline fallback) the veto stays silent rather than guessing."""
    engine = object.__new__(me.ModelInferenceEngine)
    engine._transformers_ready = False
    engine._clip_text_features = None
    assert engine._clip_says_not_skin(Image.new("RGB", (64, 64))) is False
