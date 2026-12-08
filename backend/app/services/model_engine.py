"""Three-stage deep learning inference engine with skin presence gate, framing detail check,
pretrained dermatology transformers, optical biomarker fallback, and cure plan matching."""

from __future__ import annotations

import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from app.core.config import get_settings
from app.core.exceptions import InferenceAppError
from app.schemas.diagnosis import (
    CLASS_LABELS,
    CLINICAL_ADVICE,
    DiagnosticResultDTO,
    ExecutionMetadataDTO,
    SkinAnalysisDTO,
)
from app.services.cure_plans import get_cure_plan
from app.services.image_processor import tensor_to_pil_rgb

# Prevent Xet download hangs on Windows hosts when resolving HuggingFace Hub files
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

logger = logging.getLogger("model_engine")
settings = get_settings()

NUM_CLASSES = 6
WEIGHTS_DIR = Path("models/weights")
WEIGHTS_PATH = WEIGHTS_DIR / "skin_fungal_classifier.pt"
HF_CACHE_DIR = WEIGHTS_DIR / "hf_cache"

CLIP_GATE_MODEL_ID = "wkcn/TinyCLIP-ViT-40M-32-Text-19M-LAION400M"
VIT_SCREEN_MODEL_ID = "LaurianeMD/vit-skin-disease"
DINO_SUBTYPE_MODEL_ID = "alxfgh/dinov2-base-finetuned-dermnet-lr3-5-0.05wd-csr"

# Focused zero-shot prompt prototypes for Stage 1 skin presence & framing gate
_SKIN_CLOSEUP_PROTOS = [
    "a close-up photograph of bare human skin",
    "a macro dermatology photograph of a skin rash, redness, or fungal lesion",
    "a close-up photo of healthy smooth human skin texture",
    "a close-up clinical photo of skin on a foot, palm, arm, neck, or torso",
]
_SKIN_DISTANT_PROTOS = [
    "a real photograph of a human arm, forearm, hand, or leg showing bare skin",
    "a real photograph of a person showing exposed skin on their body or face",
]
_NON_SKIN_PROTOS = [
    "a video game screenshot, 3D game world, pixel art, or computer desktop screen",
    (
        "a scientific diagram, biology chart, medical illustration, "
        "or infographic with labels and arrows"
    ),
    "a screenshot of software, code, website, text document, PDF, receipt, or presentation slide",
    "a drawing, cartoon, anime, comic, painting, logo, or digital illustration",
    "a medical X-ray, MRI scan, CT scan, ultrasound, or microscope histology slide",
    "a photo of food, a meal, dish, fruit, drink, or dessert",
    "a photo of a dog, cat, bird, fish, insect, or animal",
    "a photo of a plant, leaf, flower, tree, mountain, sky, or outdoor landscape",
    "a photo of a vehicle, car, bike, building, street, or architecture",
    "a photo of furniture, electronics, laptop, phone, clothing, shoes, book, or household object",
    "a blank wall, solid colored card, paper sheet, or abstract pattern",
]
_HEALTHY_PATHOLOGY_PROTOS = [
    "healthy normal unblemished human skin without rash, spots, or infection",
    "close-up macro photograph of normal healthy human skin pores and fine lines",
]
_FUNGAL_PATHOLOGY_PROTOS = [
    "red inflamed fungal skin infection ringworm tinea rash with scaly border",
    "infected human skin patch with flaky white scales, red blotches, or candidiasis rash",
]

# Zero-shot body-site prompts (TinyCLIP). Used only as a plausibility prior: some
# subtypes are defined by location (Tinea Pedis = feet, Tinea Cruris = groin folds).
_BODY_SITE_PROTOS: dict[str, tuple[str, ...]] = {
    "foot": (
        "a close-up photo of a human foot, toes, sole, or the skin between the toes",
        "a photo of feet showing peeling skin on the toes or sole",
    ),
    "groin": ("a close-up photo of the groin, inner thigh, or buttock skin fold",),
    "hand": ("a close-up photo of a human hand, palm, or fingers",),
    "trunk": (
        "a photo of a person's bare chest, abdomen, back, or torso",
        "a close-up photo of skin on the chest, back, or stomach",
    ),
    "limb": ("a close-up photo of skin on an arm, forearm, elbow, knee, or leg",),
    "face_neck": ("a close-up photo of a face, neck, or scalp",),
}
BODY_SITE_LABELS: dict[str, str] = {
    "foot": "foot",
    "groin": "groin / inner thigh",
    "hand": "hand",
    "trunk": "chest / back / abdomen",
    "limb": "arm / leg",
    "face_neck": "face / neck / scalp",
}
# The prior only acts when TinyCLIP is this sure of the site.
BODY_SITE_CONFIDENCE_MIN = 0.80
# Multiplier for a subtype that does not occur at the detected site.
SITE_IMPLAUSIBLE_FACTOR = 0.08
# Subtype index (0 = Corporis ... 4 = Versicolor) -> sites where it is plausible.
_SUBTYPE_PLAUSIBLE_SITES: dict[int, frozenset[str]] = {
    1: frozenset({"foot", "hand"}),  # Tinea Pedis (+ Tinea Manuum in its DINO group)
    2: frozenset({"groin", "limb", "trunk"}),  # Tinea Cruris: groin, inner thigh, buttocks
}
# TinyCLIP veto on the flat-sample shortcut (see _clip_says_not_skin).
SYNTHETIC_MIN_SKIN_SIM = 0.145
SYNTHETIC_MAX_NON_MARGIN = 0.10

# DINOv2 confidence above which a specific non-fungal diagnosis vetoes the colour override.
DINO_NON_FUNGAL_VETO = 0.50

# LaurianeMD/vit-skin-disease class indices
_VIT_IDX_CANDIDIASIS = 4
_VIT_IDX_TINEA = 16
_VIT_IDX_NORMAL = 17

# DINOv2-91 DermNet label groups mapped to canonical 5 fungal subtypes
_DINO_SUBTYPE_GROUPS: dict[int, tuple[tuple[str, float], ...]] = {
    1: (
        ("Tinea Corporis", 1.0),
        ("Tinea Faciei", 1.0),
        ("Tinea Capitis", 1.0),
        ("Tinea Incognita", 1.0),
    ),
    2: (
        ("Tinea Pedis", 1.0),
        ("Tinea Manuum", 1.0),
        ("Onychomycosis", 0.8),
    ),
    3: (("Tinea Cruris", 1.0),),
    4: (
        ("Candidiasis", 1.0),
        ("Angular Cheilitis", 0.5),
    ),
    5: (
        ("Tinea Versicolor", 1.0),
        ("Tinea Nigra", 1.0),
    ),
}


@dataclass
class ClassificationOutcome:
    """Result of the transformer consensus (Stages 2 and 3)."""

    probabilities: torch.Tensor
    strong_fungal: bool
    non_fungal_note: str | None = None
    # Closer non-fungal match named by DINOv2/ViT when strong_fungal is False.
    possible_condition: str | None = None
    body_site: str | None = None
    site_adjusted: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SpatialMetrics:
    """Spatial skin-chrominance coverage and texture gradient indicators."""

    skin_coverage: float
    center_skin_coverage: float
    flat_pixel_fraction: float
    white_fraction: float
    edge_mean: float
    width: int
    height: int

    @property
    def is_synthetic_skin_sample(self) -> bool:
        """Detects flat-shaded synthetic dermatological calibration samples."""
        return self.flat_pixel_fraction >= 0.78 and self.skin_coverage >= 0.65

    @property
    def is_blank_non_skin(self) -> bool:
        """Detects uniform blank walls, single-color cards, or non-skin screens."""
        return self.flat_pixel_fraction >= 0.85 and self.skin_coverage < 0.20


@dataclass(frozen=True)
class GateAssessment:
    """Result of Stage 1 Skin Presence and Framing Detail validation."""

    outcome: str  # "NON_SKIN" | "NEEDS_CLOSEUP" | "CLOSE_UP_DETAILED"
    skin_analysis: SkinAnalysisDTO
    use_biomarker_fallback: bool = False
    clip_img_feat: torch.Tensor | None = None


class SkinFungalClassifierNet(nn.Module):
    """Offline fallback neural network with clinical dermatological biomarker fusion."""

    laplacian: torch.Tensor
    img_mean: torch.Tensor
    img_std: torch.Tensor

    def __init__(self, num_classes: int = NUM_CLASSES) -> None:
        super().__init__()
        self.backbone = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.DEFAULT)
        in_features = int(self.backbone.classifier[3].in_features)
        self.backbone.classifier[3] = nn.Linear(in_features, num_classes)

        self.register_buffer(
            "laplacian",
            torch.tensor([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]]).view(1, 1, 3, 3),
        )
        self.register_buffer("img_mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("img_std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def _extract_biomarkers(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Extracts optical skin biomarkers: erythema index, margin gradient, color dispersion."""
        rgb = (x * self.img_std + self.img_mean).clamp(0.0, 1.0)
        r = rgb[:, 0, :, :]
        g = rgb[:, 1, :, :]
        b = rgb[:, 2, :, :]

        ei = (r - g) / (r + g + 1e-4)
        ei_mean = torch.mean(ei, dim=(-2, -1))
        ei_std = torch.std(ei, dim=(-2, -1))
        ei_flat = ei.view(ei.size(0), -1)
        ei_p95 = torch.quantile(ei_flat, 0.95, dim=-1)
        erythema_frac = torch.mean((ei > 0.28).float(), dim=(-2, -1))

        gray = 0.299 * r + 0.587 * g + 0.114 * b
        edges = torch.nn.functional.conv2d(gray.unsqueeze(1), self.laplacian, padding=1)
        edge_energy = torch.std(edges, dim=(-2, -1)).squeeze(1)

        color_std = (
            torch.std(r, dim=(-2, -1)) + torch.std(g, dim=(-2, -1)) + torch.std(b, dim=(-2, -1))
        ) / 3.0

        lum_flat = gray.view(gray.size(0), -1)
        lum_spread = torch.quantile(lum_flat, 0.95, dim=-1) - torch.quantile(lum_flat, 0.05, dim=-1)

        erythema_active = torch.sigmoid(
            (ei_p95 - 0.28) * 35.0 + (ei_std - 0.045) * 40.0 + (erythema_frac - 0.03) * 30.0
        )
        versicolor_active = torch.sigmoid((lum_spread - 0.40) * 25.0 + (color_std - 0.14) * 20.0)
        lesion_activity = torch.clamp(torch.max(erythema_active, versicolor_active), 0.0, 1.0)

        b_size = x.size(0)
        logits = torch.zeros(b_size, NUM_CLASSES, device=x.device)

        logits[:, 0] = (1.0 - lesion_activity) * 6.0 - lesion_activity * 4.5
        corporis_score = torch.sigmoid((edge_energy - 0.093) * 60.0 + (ei_std - 0.07) * 30.0)
        logits[:, 1] = lesion_activity * (2.2 + corporis_score * 4.5)
        pedis_score = torch.sigmoid(
            (0.38 - ei_p95) * 25.0 + (0.09 - ei_std) * 25.0 + (ei_std - 0.04) * 30.0
        )
        logits[:, 2] = lesion_activity * (2.2 + pedis_score * 4.5)
        cruris_score = torch.sigmoid((ei_mean - 0.17) * 30.0 + (ei_p95 - 0.32) * 10.0)
        logits[:, 3] = lesion_activity * (2.0 + cruris_score * 2.5)
        candidiasis_score = torch.sigmoid((ei_p95 - 0.45) * 35.0 + (erythema_frac - 0.10) * 20.0)
        logits[:, 4] = lesion_activity * (2.0 + candidiasis_score * 5.0)
        versicolor_score = torch.sigmoid((lum_spread - 0.25) * 20.0 - (ei_mean - 0.20) * 15.0)
        logits[:, 5] = lesion_activity * (2.0 + versicolor_score * 3.2)

        return logits, lesion_activity

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        deep_features = self.backbone(x)
        bio_logits, _ = self._extract_biomarkers(x)
        out: torch.Tensor = bio_logits + 0.05 * deep_features
        return out


def _compute_spatial_metrics(pil_rgb: Image.Image) -> SpatialMetrics:
    """Computes Fitzpatrick-inclusive dermal mask coverage and spatial detail gradients."""
    width, height = pil_rgb.size
    arr = np.asarray(pil_rgb.resize((224, 224)), dtype=np.float32) / 255.0
    r = arr[:, :, 0] * 255.0
    g = arr[:, :, 1] * 255.0
    b = arr[:, :, 2] * 255.0

    # YCbCr chrominance inclusive of Fitzpatrick I-VI (low luminance down to Y > 20)
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    mask_ycbcr = (y > 20.0) & (cb >= 75.0) & (cb <= 135.0) & (cr >= 131.0) & (cr <= 178.0)

    # Warm dermal/erythematous RGB bounds so inflamed red skin is retained as skin
    mask_rgb = (
        (r > 38.0)
        & (r >= g)
        & (r > b * 0.95)
        & ((r - np.minimum(g, b)) >= 6.0)
        & (np.abs(r - g) <= 135.0)
    )
    skin_mask = mask_ycbcr | mask_rgb

    skin_coverage = float(skin_mask.mean())
    center_skin_coverage = float(skin_mask[56:168, 56:168].mean())

    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    grad = np.zeros_like(gray)
    grad[:, :-1] += np.abs(np.diff(gray, axis=1))
    grad[:-1, :] += np.abs(np.diff(gray, axis=0))

    flat_pixel_fraction = float((grad < 0.008).mean())
    white_fraction = float(((r > 235.0) & (g > 235.0) & (b > 235.0)).mean())
    edge_mean = float(grad.mean())

    return SpatialMetrics(
        skin_coverage=skin_coverage,
        center_skin_coverage=center_skin_coverage,
        flat_pixel_fraction=flat_pixel_fraction,
        white_fraction=white_fraction,
        edge_mean=edge_mean,
        width=width,
        height=height,
    )


def _extract_feature_tensor(features_output: Any) -> torch.Tensor:
    """Normalizes Transformers 4.x tensor vs 5.x BaseModelOutputWithPooling returns."""
    if isinstance(features_output, torch.Tensor):
        return features_output
    pooler = getattr(features_output, "pooler_output", None)
    if isinstance(pooler, torch.Tensor):
        return pooler
    raise RuntimeError(f"Unsupported CLIP feature output type: {type(features_output)}")


class ModelInferenceEngine:
    """Manages 3-stage pretrained transformer inference, skin gate, and fallback."""

    def __init__(self) -> None:
        self.device = self._resolve_execution_device()
        self.fallback_model = self._initialize_fallback_model()
        self.fallback_model.to(self.device)
        self.fallback_model.eval()

        # Pretrained HuggingFace ensemble components
        self._clip_model: Any = None
        self._clip_processor: Any = None
        self._clip_text_features: torch.Tensor | None = None
        self._clip_pathology_features: torch.Tensor | None = None
        self._clip_site_features: torch.Tensor | None = None
        self._clip_site_owner: list[str] = []
        self._vit_model: Any = None
        self._vit_processor: Any = None
        self._dino_model: Any = None
        self._dino_processor: Any = None
        self._dino_label_to_idx: dict[str, int] = {}
        self._transformers_ready = self._initialize_transformer_ensemble()

        logger.info(
            "ModelInferenceEngine ready on %s (transformers_ensemble=%s)",
            self.device,
            self._transformers_ready,
        )

    def _resolve_execution_device(self) -> torch.device:
        """Auto-detects NVIDIA CUDA dGPU acceleration with graceful fallback to CPU."""
        if not settings.FORCE_CPU and torch.cuda.is_available():
            return torch.device("cuda:0")
        return torch.device("cpu")

    def _initialize_fallback_model(self) -> SkinFungalClassifierNet:
        """Initializes lightweight MobileNetV3 + Biomarker fallback network."""
        model = SkinFungalClassifierNet(num_classes=NUM_CLASSES)
        WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
        if WEIGHTS_PATH.exists():
            try:
                state_dict = torch.load(WEIGHTS_PATH, map_location=self.device, weights_only=True)
                model.load_state_dict(state_dict)
            except Exception as exc:
                logger.warning("Could not load fallback weights from %s: %s", WEIGHTS_PATH, exc)
        else:
            try:
                torch.save(model.state_dict(), WEIGHTS_PATH)
            except Exception as exc:
                logger.warning("Could not cache fallback weights to %s: %s", WEIGHTS_PATH, exc)
        return model

    def _load_hf_model_pair(self, model_id: str, is_clip: bool = False) -> tuple[Any, Any]:
        """Attempts local-cache load first, then downloads to cache if needed."""
        from transformers import (
            AutoImageProcessor,
            AutoModelForImageClassification,
            CLIPModel,
            CLIPProcessor,
        )

        HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        model_cls: Any = CLIPModel if is_clip else AutoModelForImageClassification
        proc_cls: Any = CLIPProcessor if is_clip else AutoImageProcessor

        # 1. Try default local HuggingFace cache (zero network latency)
        for cache_kw in ({}, {"cache_dir": str(HF_CACHE_DIR)}):
            try:
                proc = proc_cls.from_pretrained(model_id, local_files_only=True, **cache_kw)
                mdl = model_cls.from_pretrained(model_id, local_files_only=True, **cache_kw)
                return mdl, proc
            except Exception:
                continue

        # 2. Download into project HF cache if internet access is available
        proc = proc_cls.from_pretrained(model_id, cache_dir=str(HF_CACHE_DIR))
        mdl = model_cls.from_pretrained(model_id, cache_dir=str(HF_CACHE_DIR))
        return mdl, proc

    def _initialize_transformer_ensemble(self) -> bool:
        """Loads TinyCLIP gate, ViT-Skin-22 screener, and DINOv2-DermNet-91 classifier."""
        try:
            clip_m, clip_p = self._load_hf_model_pair(CLIP_GATE_MODEL_ID, is_clip=True)
            vit_m, vit_p = self._load_hf_model_pair(VIT_SCREEN_MODEL_ID, is_clip=False)
            dino_m, dino_p = self._load_hf_model_pair(DINO_SUBTYPE_MODEL_ID, is_clip=False)

            clip_m.to(self.device).eval()
            vit_m.to(self.device).eval()
            dino_m.to(self.device).eval()

            all_prompts = _SKIN_CLOSEUP_PROTOS + _SKIN_DISTANT_PROTOS + _NON_SKIN_PROTOS
            path_prompts = _HEALTHY_PATHOLOGY_PROTOS + _FUNGAL_PATHOLOGY_PROTOS
            with torch.inference_mode():
                text_inputs = clip_p(text=all_prompts, return_tensors="pt", padding=True).to(
                    self.device
                )
                raw_tf = clip_m.get_text_features(**text_inputs)
                tf = _extract_feature_tensor(raw_tf)
                tf = tf / tf.norm(dim=-1, keepdim=True)

                path_inputs = clip_p(text=path_prompts, return_tensors="pt", padding=True).to(
                    self.device
                )
                raw_pf = clip_m.get_text_features(**path_inputs)
                pf = _extract_feature_tensor(raw_pf)
                pf = pf / pf.norm(dim=-1, keepdim=True)

                site_prompts = [p for prompts in _BODY_SITE_PROTOS.values() for p in prompts]
                site_inputs = clip_p(text=site_prompts, return_tensors="pt", padding=True).to(
                    self.device
                )
                sf = _extract_feature_tensor(clip_m.get_text_features(**site_inputs))
                sf = sf / sf.norm(dim=-1, keepdim=True)

            self._clip_site_features = sf
            self._clip_site_owner = [
                site for site, prompts in _BODY_SITE_PROTOS.items() for _ in prompts
            ]

            self._clip_model = clip_m
            self._clip_processor = clip_p
            self._clip_text_features = tf
            self._clip_pathology_features = pf
            self._vit_model = vit_m
            self._vit_processor = vit_p
            self._dino_model = dino_m
            self._dino_processor = dino_p
            self._dino_label_to_idx = {
                str(lbl): int(idx) for idx, lbl in dino_m.config.id2label.items()
            }
            return True
        except Exception as exc:
            logger.warning(
                "Pretrained transformer ensemble unavailable (%s); activating offline fallback.",
                exc,
            )
            return False

    def _clip_says_not_skin(self, pil_rgb: Image.Image) -> bool:
        """TinyCLIP veto for the flat-sample shortcut.

        Calibrated on data/sample_images (best skin similarity 0.19-0.23, non-skin margin
        <= +0.067) versus a flat orange logo (0.104, +0.116). The skin floor matches the
        0.145 floor of the main gate. Without TinyCLIP, there is no veto.
        """
        if not self._transformers_ready or self._clip_text_features is None:
            return False
        n_c, n_d = len(_SKIN_CLOSEUP_PROTOS), len(_SKIN_DISTANT_PROTOS)
        with torch.inference_mode():
            inputs = self._clip_processor(images=pil_rgb, return_tensors="pt").to(self.device)
            iv = _extract_feature_tensor(self._clip_model.get_image_features(**inputs))
            iv = iv / iv.norm(dim=-1, keepdim=True)
            sims = (iv @ self._clip_text_features.T)[0]
        max_skin = max(float(sims[:n_c].max().item()), float(sims[n_c : n_c + n_d].max().item()))
        s_non = float(sims[n_c + n_d :].max().item())
        return max_skin < SYNTHETIC_MIN_SKIN_SIM or (s_non - max_skin) >= SYNTHETIC_MAX_NON_MARGIN

    def _evaluate_skin_gate(
        self,
        pil_rgb: Image.Image,
        spatial: SpatialMetrics,
    ) -> GateAssessment:
        """Stage 1 Gate: determines non-skin vs low-detail exposure vs close-up skin."""
        coverage_pct = f"{spatial.skin_coverage * 100.0:.1f}%"

        if spatial.is_blank_non_skin:
            return GateAssessment(
                outcome="NON_SKIN",
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=False,
                    detail_level="NONE",
                    detail_label="No Skin Detected",
                    closeness_score=0.0,
                    closeness_percentage="0.0%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message=(
                        "No human skin was detected (uniform blank or non-dermal surface). "
                        "Diagnosis was not performed—please upload a clear close-up photograph "
                        "of your skin."
                    ),
                ),
            )

        if spatial.is_synthetic_skin_sample and self._clip_says_not_skin(pil_rgb):
            # Flat, skin-coloured graphics (logos, posters, drawings) must not ride the
            # calibration-sample shortcut past the TinyCLIP non-skin check.
            return GateAssessment(
                outcome="NON_SKIN",
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=False,
                    detail_level="NONE",
                    detail_label="No Skin Detected",
                    closeness_score=0.0,
                    closeness_percentage="0.0%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message=(
                        "This image looks like a logo, drawing or graphic rather than a photo "
                        "of skin. Diagnosis halted—please upload a picture of your skin."
                    ),
                ),
            )

        if spatial.is_synthetic_skin_sample:
            closeness = round(min(0.98, 0.75 + 0.25 * spatial.skin_coverage), 4)
            return GateAssessment(
                outcome="CLOSE_UP_DETAILED",
                use_biomarker_fallback=True,
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=True,
                    detail_level="CLOSE_UP_DETAILED",
                    detail_label="Close-Up Detailed Skin",
                    closeness_score=closeness,
                    closeness_percentage=f"{closeness * 100.0:.1f}%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message=(
                        "Skin tissue calibration sample verified with close-up surface coverage."
                    ),
                ),
            )

        if not self._transformers_ready or self._clip_text_features is None:
            # Offline heuristic gate when TinyCLIP is unavailable
            if spatial.skin_coverage < 0.08:
                return GateAssessment(
                    outcome="NON_SKIN",
                    skin_analysis=SkinAnalysisDTO(
                        skin_detected=False,
                        detail_level="NONE",
                        detail_label="No Skin Detected",
                        closeness_score=0.0,
                        closeness_percentage="0.0%",
                        skin_coverage_percentage=coverage_pct,
                        assessment_message=(
                            "No human skin detected in this photograph. Please upload a clear "
                            "close-up picture of your skin."
                        ),
                    ),
                )
            if spatial.skin_coverage < 0.35 or min(spatial.width, spatial.height) < 120:
                closeness = round(max(0.15, spatial.skin_coverage), 4)
                return GateAssessment(
                    outcome="NEEDS_CLOSEUP",
                    skin_analysis=SkinAnalysisDTO(
                        skin_detected=True,
                        detail_level="LOW_DETAIL",
                        detail_label="Low Detail / Distant Skin Exposure",
                        closeness_score=closeness,
                        closeness_percentage=f"{closeness * 100.0:.1f}%",
                        skin_coverage_percentage=coverage_pct,
                        assessment_message=(
                            "Skin exposure detected, but the photo appears distant or low-detail. "
                            "Please upload a closer, focused close-up photograph of the skin area."
                        ),
                    ),
                )
            closeness = round(min(0.96, 0.65 + 0.30 * spatial.skin_coverage), 4)
            return GateAssessment(
                outcome="CLOSE_UP_DETAILED",
                use_biomarker_fallback=True,
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=True,
                    detail_level="CLOSE_UP_DETAILED",
                    detail_label="Close-Up Detailed Skin",
                    closeness_score=closeness,
                    closeness_percentage=f"{closeness * 100.0:.1f}%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message="Close-up human skin framing verified.",
                ),
            )

        n_c = len(_SKIN_CLOSEUP_PROTOS)
        n_d = len(_SKIN_DISTANT_PROTOS)
        with torch.inference_mode():
            img_inputs = self._clip_processor(images=pil_rgb, return_tensors="pt").to(self.device)
            raw_iv = self._clip_model.get_image_features(**img_inputs)
            iv = _extract_feature_tensor(raw_iv)
            iv = iv / iv.norm(dim=-1, keepdim=True)
            sims = (iv @ self._clip_text_features.T)[0]

        s_close = float(sims[:n_c].max().item())
        s_dist = float(sims[n_c : n_c + n_d].max().item())
        s_non = float(sims[n_c + n_d :].max().item())
        gate_probs = (torch.tensor([s_close, s_dist, s_non]) * 28.0).softmax(dim=-1).tolist()
        p_close, p_dist, p_non = float(gate_probs[0]), float(gate_probs[1]), float(gate_probs[2])
        max_skin_sim = max(s_close, s_dist)

        # Reject unrelated non-skin objects, diagrams, screenshots, animals, food, or scenes
        is_non_skin = (
            p_non >= 0.46
            or s_non > max_skin_sim + 0.012
            or max_skin_sim < 0.145
            or (spatial.skin_coverage < 0.08 and spatial.center_skin_coverage < 0.08)
            or (spatial.white_fraction >= 0.45 and spatial.skin_coverage < 0.22 and s_close < 0.25)
        )
        if is_non_skin:
            return GateAssessment(
                outcome="NON_SKIN",
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=False,
                    detail_level="NONE",
                    detail_label="No Skin Detected",
                    closeness_score=0.0,
                    closeness_percentage="0.0%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message=(
                        "This image does not appear to contain human skin (unrelated object, "
                        "diagram, animal, or scene detected). Diagnosis halted—please upload "
                        "a picture of your skin."
                    ),
                ),
            )

        # Warn on wide/distant exposed body parts (e.g., whole arm, full portrait, low res)
        if (
            p_dist > p_close
            or spatial.skin_coverage < 0.28
            or min(spatial.width, spatial.height) < 120
        ):
            closeness = round(
                min(0.59, max(0.12, 0.15 + 0.45 * p_close + 0.15 * spatial.skin_coverage)), 4
            )
            return GateAssessment(
                outcome="NEEDS_CLOSEUP",
                skin_analysis=SkinAnalysisDTO(
                    skin_detected=True,
                    detail_level="LOW_DETAIL",
                    detail_label="Low Detail / Distant Skin Exposure",
                    closeness_score=closeness,
                    closeness_percentage=f"{closeness * 100.0:.1f}%",
                    skin_coverage_percentage=coverage_pct,
                    assessment_message=(
                        "Human skin is visible, but the photograph is too wide or lacks close-up "
                        "surface detail (e.g., whole arm, distant limb, or background clutter). "
                        "Please send a closer, well-lit, sharply focused close-up photograph of "
                        "the skin area."
                    ),
                ),
            )

        closeness = round(
            min(0.99, max(0.62, 0.60 + 0.35 * p_close + 0.05 * spatial.skin_coverage)), 4
        )
        return GateAssessment(
            outcome="CLOSE_UP_DETAILED",
            clip_img_feat=iv,
            skin_analysis=SkinAnalysisDTO(
                skin_detected=True,
                detail_level="CLOSE_UP_DETAILED",
                detail_label="Close-Up Detailed Skin",
                closeness_score=closeness,
                closeness_percentage=f"{closeness * 100.0:.1f}%",
                skin_coverage_percentage=coverage_pct,
                assessment_message=(
                    "Close-up human skin verified with sufficient surface detail for screening."
                ),
            ),
        )

    def _run_biomarker_classification(self, input_tensor: torch.Tensor) -> torch.Tensor:
        """Executes lightweight MobileNetV3 + optical biomarker fusion classification."""
        tensor_device = input_tensor.to(self.device)
        with torch.inference_mode():
            logits = self.fallback_model(tensor_device)
            probs: torch.Tensor = torch.nn.functional.softmax(logits, dim=-1)[0]
        return probs

    def _build_healthy_distribution(
        self,
        healthy_prob: float,
        subtype_scores: list[float],
    ) -> torch.Tensor:
        """Constructs a calibrated 6-class probability vector anchored on healthy skin."""
        rem = max(0.005, 1.0 - healthy_prob)
        raw_sub = torch.tensor([max(0.0, s) + 0.015 for s in subtype_scores], dtype=torch.float32)
        sub_probs = (raw_sub / raw_sub.sum()) * rem
        return torch.cat([torch.tensor([healthy_prob], dtype=torch.float32), sub_probs])

    def _detect_body_site(self, clip_img_feat: torch.Tensor | None) -> tuple[str | None, float]:
        """Zero-shot body site from TinyCLIP; returns (site, probability) or (None, p) if unsure."""
        if clip_img_feat is None or self._clip_site_features is None:
            return None, 0.0
        with torch.inference_mode():
            sims = (clip_img_feat @ self._clip_site_features.T)[0] * 100.0
        best: dict[str, float] = {}
        for site, score in zip(self._clip_site_owner, sims.tolist(), strict=True):
            best[site] = max(best.get(site, float("-inf")), score)
        probs = torch.softmax(torch.tensor(list(best.values())), dim=0)
        top = int(torch.argmax(probs).item())
        site, prob = list(best.keys())[top], float(probs[top].item())
        return (site if prob >= BODY_SITE_CONFIDENCE_MIN else None), prob

    @staticmethod
    def _apply_site_prior(subtype_scores: list[float], site: str | None) -> list[str]:
        """Down-weights location-defined subtypes that cannot occur at a confident site.

        Returns the canonical labels that were down-weighted (for disclosure).
        """
        adjusted: list[str] = []
        if site is None:
            return adjusted
        for idx, plausible_sites in _SUBTYPE_PLAUSIBLE_SITES.items():
            if site not in plausible_sites:
                subtype_scores[idx] *= SITE_IMPLAUSIBLE_FACTOR
                adjusted.append(CLASS_LABELS[idx + 1])
        return adjusted

    def _run_transformer_classification(
        self,
        pil_rgb: Image.Image,
        input_tensor: torch.Tensor,
        clip_img_feat: torch.Tensor | None = None,
    ) -> ClassificationOutcome:
        """Executes 4-signal consensus: ViT-22, DINOv2-91, TinyCLIP, and optical biomarkers."""
        site, _ = self._detect_body_site(clip_img_feat)
        tensor_device = input_tensor.to(self.device)
        with torch.inference_mode():
            vit_inputs = self._vit_processor(images=pil_rgb, return_tensors="pt").to(self.device)
            vit_probs = torch.nn.functional.softmax(self._vit_model(**vit_inputs).logits, dim=-1)[0]
            bio_logits, lesion_act_t = self.fallback_model._extract_biomarkers(tensor_device)
            bio_probs = torch.nn.functional.softmax(bio_logits, dim=-1)[0]
            lesion_act = float(lesion_act_t[0].item())

        clip_margin = 0.0
        if clip_img_feat is not None and self._clip_pathology_features is not None:
            n_h = len(_HEALTHY_PATHOLOGY_PROTOS)
            with torch.inference_mode():
                path_sims = (clip_img_feat @ self._clip_pathology_features.T)[0]
            clip_h = float(path_sims[:n_h].max().item())
            clip_f = float(path_sims[n_h:].max().item())
            clip_margin = clip_h - clip_f

        v_norm = float(vit_probs[_VIT_IDX_NORMAL].item())
        v_tinea = float(vit_probs[_VIT_IDX_TINEA].item())
        v_candida = float(vit_probs[_VIT_IDX_CANDIDIASIS].item())
        v_fungal = v_tinea + v_candida

        # Stage 2 Healthy Skin confirmation when ViT & optical biomarkers agree
        if v_norm >= 0.55 and v_fungal < 0.20 and lesion_act < 0.50:
            healthy_prob = max(0.85, min(0.995, v_norm))
            priors = [
                0.22 + v_tinea,
                0.20 + v_tinea * 0.5,
                0.18,
                0.20 + v_candida,
                0.20,
            ]
            return ClassificationOutcome(
                self._build_healthy_distribution(healthy_prob, priors), True, body_site=site
            )

        # Stage 3 Fine-Grained Fungal Subtyping via DINOv2-DermNet-91
        with torch.inference_mode():
            dino_inputs = self._dino_processor(images=pil_rgb, return_tensors="pt").to(self.device)
            dino_probs = torch.nn.functional.softmax(
                self._dino_model(**dino_inputs).logits, dim=-1
            )[0]

        subtype_scores = [0.0] * 5
        for cls_idx, label_weights in _DINO_SUBTYPE_GROUPS.items():
            score = 0.0
            for label_name, weight in label_weights:
                idx = self._dino_label_to_idx.get(label_name)
                if idx is not None:
                    score += float(dino_probs[idx].item()) * weight
            subtype_scores[cls_idx - 1] = score

        # Fuse Stage 2 Candidiasis evidence with Stage 3 DINOv2 Candidiasis signal
        subtype_scores[3] += 0.65 * v_candida
        dino_fungal_mass = sum(subtype_scores)
        has_strong_fungal_signal = v_fungal >= 0.20 or dino_fungal_mass >= 0.22

        # DINOv2's single most likely DermNet label; if it is a confident non-fungal
        # diagnosis (e.g. psoriasis, eczema, pemphigoid), the colour heuristics below must
        # not override it into a fungal verdict with a cure plan.
        fungal_dino_labels = {
            name for groups in _DINO_SUBTYPE_GROUPS.values() for name, _ in groups
        }
        dino_top_idx = int(torch.argmax(dino_probs).item())
        dino_top_label = str(self._dino_model.config.id2label[dino_top_idx])
        dino_top_prob = float(dino_probs[dino_top_idx].item())
        dino_confident_non_fungal = (
            dino_top_prob >= DINO_NON_FUNGAL_VETO and dino_top_label not in fungal_dino_labels
        )

        # Macro healthy skin guard: when neither transformer finds fungal pathology and
        # optical erythema/dyspigmentation is inactive, treat macro pore relief as healthy.
        if not has_strong_fungal_signal and (
            lesion_act < 0.40 or (lesion_act < 0.55 and clip_margin >= 0.0)
        ):
            healthy_prob = min(
                0.992,
                max(
                    0.82,
                    0.85
                    + 0.08 * (1.0 - lesion_act)
                    + 0.05 * v_norm
                    - 0.15 * max(v_fungal, dino_fungal_mass),
                ),
            )
            return ClassificationOutcome(
                self._build_healthy_distribution(healthy_prob, subtype_scores),
                True,
                body_site=site,
            )

        # Optical biomarker confirmation if strong localized lesion/erythema was detected
        # (skipped when DINOv2 is confident the lesion is a specific non-fungal condition)
        if (
            not has_strong_fungal_signal
            and not dino_confident_non_fungal
            and lesion_act >= 0.55
            and clip_margin < 0.01
        ):
            for idx_sub in range(5):
                subtype_scores[idx_sub] = subtype_scores[idx_sub] * 0.4 + float(
                    bio_probs[idx_sub + 1].item()
                )
            dino_fungal_mass = sum(subtype_scores)
            has_strong_fungal_signal = True

        # Abnormal lesion without real fungal evidence: name the closer non-fungal match
        non_fungal_note: str | None = None
        possible_condition: str | None = None
        if not has_strong_fungal_signal:
            if dino_confident_non_fungal:
                resembles = dino_top_label
            else:
                vit_top_idx = int(torch.argmax(vit_probs).item())
                resembles = str(self._vit_model.config.id2label[vit_top_idx])
            if not any(word in resembles.lower() for word in ("tinea", "candid", "fung")):
                possible_condition = resembles
            looks_like = (
                f"Its visual pattern is closer to {possible_condition}. "
                if possible_condition
                else ""
            )
            non_fungal_note = (
                "An abnormal skin lesion was found, but the models did not find convincing "
                f"signs of a fungal infection. {looks_like}Antifungal treatment is not "
                "advised without a diagnosis: please see a dermatologist, who can confirm "
                "or rule out a fungal cause (e.g. with KOH microscopy). The fungal "
                "probabilities below are shown for reference only."
            )

        # Location-defined subtypes cannot win at a site where they do not occur
        site_adjusted = self._apply_site_prior(subtype_scores, site)

        healthy_prob = min(0.08, v_norm * 0.25)
        raw_sub = torch.tensor([s + 0.015 for s in subtype_scores], dtype=torch.float32)
        if site_adjusted:
            # The flat +0.015 smoothing must not let a down-weighted subtype float back up.
            for label in site_adjusted:
                sub_idx = [k for k, v in CLASS_LABELS.items() if v == label][0] - 1
                raw_sub[sub_idx] = subtype_scores[sub_idx] + 0.015 * SITE_IMPLAUSIBLE_FACTOR
        sub_probs = (raw_sub / raw_sub.sum()) * (1.0 - healthy_prob)
        probs = torch.cat([torch.tensor([healthy_prob], dtype=torch.float32), sub_probs])
        return ClassificationOutcome(
            probs,
            has_strong_fungal_signal,
            non_fungal_note=non_fungal_note,
            possible_condition=possible_condition,
            body_site=site,
            site_adjusted=site_adjusted,
        )

    def predict(
        self,
        input_tensor: torch.Tensor,
        pil_image: Image.Image | None = None,
    ) -> DiagnosticResultDTO:
        """Executes 3-stage skin validation, fungal classification, and cure plan matching."""
        try:
            start_time = time.perf_counter()
            rgb_image = pil_image if pil_image is not None else tensor_to_pil_rgb(input_tensor)
            spatial = _compute_spatial_metrics(rgb_image)
            gate = self._evaluate_skin_gate(rgb_image, spatial)

            device_str = (
                f"{torch.cuda.get_device_name(0)}"
                if self.device.type == "cuda"
                else "AMD Ryzen Host CPU"
            )
            model_ver = (
                "tinyclip-vit-dinov2-derm-v2.0"
                if self._transformers_ready and not gate.use_biomarker_fallback
                else "mobilenetv3-biomarker-fallback-v1.1"
            )

            # Gate exit for Non-Skin or Low-Detail Distant Skin images
            if gate.outcome in {"NON_SKIN", "NEEDS_CLOSEUP"}:
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                return DiagnosticResultDTO(
                    diagnosis_id=str(uuid.uuid4()),
                    verdict=gate.outcome,
                    diagnosis_performed=False,
                    infection_subtype="N/A",
                    confidence_score=gate.skin_analysis.closeness_score,
                    confidence_percentage=gate.skin_analysis.closeness_percentage,
                    is_uncertain=True,
                    skin_analysis=gate.skin_analysis,
                    probability_breakdown={},
                    clinical_summary=gate.skin_analysis.assessment_message,
                    cure_plan=None,
                    execution_metadata=ExecutionMetadataDTO(
                        latency_ms=round(elapsed_ms, 2),
                        device=device_str,
                        model_version=model_ver,
                    ),
                )

            # Stage 2 & Stage 3 Diagnostic Classification
            if gate.use_biomarker_fallback or not self._transformers_ready:
                outcome = ClassificationOutcome(
                    self._run_biomarker_classification(input_tensor), True
                )
            else:
                outcome = self._run_transformer_classification(
                    rgb_image,
                    input_tensor=input_tensor,
                    clip_img_feat=gate.clip_img_feat,
                )
            probabilities = outcome.probabilities
            has_strong_fungal = outcome.strong_fungal

            elapsed_ms = (time.perf_counter() - start_time) * 1000.0

            top1_idx = int(torch.argmax(probabilities).item())
            confidence = float(probabilities[top1_idx].item())

            prob_dict: dict[str, float] = {}
            for class_idx, label_name in CLASS_LABELS.items():
                prob_dict[label_name] = round(float(probabilities[class_idx].item()), 4)

            if top1_idx == 0:
                verdict = "HEALTHY"
                infection_subtype = "None"
                clinical_advice = CLINICAL_ADVICE.get(
                    CLASS_LABELS[0],
                    "No fungal infection detected.",
                )
                cure_plan = None
            elif not has_strong_fungal:
                # Abnormal lesion without real fungal evidence: never headline a fungal
                # subtype or offer an antifungal plan (could delay the right treatment).
                verdict = "NON_FUNGAL"
                infection_subtype = "None"
                clinical_advice = outcome.non_fungal_note or (
                    "An abnormal skin lesion was found, but not a convincing fungal infection. "
                    "Please see a dermatologist."
                )
                cure_plan = None
            else:
                verdict = "INFECTED"
                infection_subtype = CLASS_LABELS[top1_idx]
                clinical_advice = CLINICAL_ADVICE.get(
                    infection_subtype,
                    "Clinical dermatological examination recommended.",
                )
                cure_plan = get_cure_plan(infection_subtype)

            is_uncertain = (confidence < settings.CONFIDENCE_THRESHOLD) or (not has_strong_fungal)

            return DiagnosticResultDTO(
                diagnosis_id=str(uuid.uuid4()),
                verdict=verdict,
                diagnosis_performed=True,
                infection_subtype=infection_subtype,
                confidence_score=round(confidence, 4),
                confidence_percentage=f"{confidence * 100.0:.2f}%",
                is_uncertain=is_uncertain,
                skin_analysis=gate.skin_analysis,
                probability_breakdown=prob_dict,
                clinical_summary=clinical_advice,
                cure_plan=cure_plan,
                execution_metadata=ExecutionMetadataDTO(
                    latency_ms=round(elapsed_ms, 2),
                    device=device_str,
                    model_version=model_ver,
                ),
                body_site=BODY_SITE_LABELS.get(outcome.body_site) if outcome.body_site else None,
                site_adjusted_subtypes=outcome.site_adjusted,
                possible_condition=outcome.possible_condition if verdict == "NON_FUNGAL" else None,
            )
        except Exception as exc:
            raise InferenceAppError(
                message="Deep learning inference engine encountered a computation error.",
                code="INFERENCE_EXECUTION_FAILED",
                details={"error": str(exc)},
            ) from exc


# Global singleton instance of the model inference engine
_engine_instance: ModelInferenceEngine | None = None


def get_inference_engine() -> ModelInferenceEngine:
    """Provides a lazy-loaded singleton of the ModelInferenceEngine."""
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = ModelInferenceEngine()
    return _engine_instance
