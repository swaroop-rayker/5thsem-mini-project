"""Schemas and constants for skin fungal infection diagnosis, skin framing, and cure plans."""

from typing import Literal

from pydantic import BaseModel, Field

# Canonical fungal infection class mapping
CLASS_LABELS: dict[int, str] = {
    0: "Healthy Skin (Normal Control)",
    1: "Tinea Corporis (Body Ringworm)",
    2: "Tinea Pedis (Athlete's Foot)",
    3: "Tinea Cruris (Jock Itch)",
    4: "Cutaneous Candidiasis",
    5: "Tinea Versicolor (Pityriasis Versicolor)",
}

# Clinical advisory descriptions for verified categories
CLINICAL_ADVICE: dict[str, str] = {
    "Healthy Skin (Normal Control)": (
        "No apparent signs of superficial fungal lesion or active dermatophytosis observed. "
        "Standard dermatological hygiene is recommended."
    ),
    "Tinea Corporis (Body Ringworm)": (
        "Erythematous annular lesion displaying active scaly margins with central clearing, "
        "characteristic of dermatophytosis (Tinea Corporis). Clinical correlation and "
        "10–20% potassium hydroxide (KOH) microscopy recommended before starting therapy."
    ),
    "Tinea Pedis (Athlete's Foot)": (
        "Interdigital maceration, scaling, and pruritic erythema affecting the foot surface, "
        "consistent with Tinea Pedis. Keep feet clean, dry, aerated, and initiate topical "
        "antifungal care."
    ),
    "Tinea Cruris (Jock Itch)": (
        "Sharply demarcated pruritic erythematous plaques along skin folds and groin creases, "
        "consistent with dermatophyte Tinea Cruris. Avoid tight occlusive clothing."
    ),
    "Cutaneous Candidiasis": (
        "Bright erythematous patches with maceration and characteristic peripheral satellite "
        "papules/pustules, typical of Candida albicans superficial infection."
    ),
    "Tinea Versicolor (Pityriasis Versicolor)": (
        "Hypopigmented or hyperpigmented finely scaly macules along the trunk, neck, or chest, "
        "typical of Malassezia yeast proliferation."
    ),
}


class SkinAnalysisDTO(BaseModel):
    """Skin presence and framing detail assessment telemetry."""

    skin_detected: bool = Field(
        ...,
        description="True if human skin tissue is present; False for unrelated images",
    )
    detail_level: Literal["NONE", "LOW_DETAIL", "CLOSE_UP_DETAILED"] = Field(
        ...,
        description="Framing and surface detail level of uploaded skin image",
    )
    detail_label: str = Field(..., description="Human-readable framing detail classification")
    closeness_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Normalized closeness/detail score [0.00, 1.00]",
    )
    closeness_percentage: str = Field(..., description="Formatted closeness percentage string")
    skin_coverage_percentage: str = Field(
        ...,
        description="Estimated percentage of frame containing skin pixels",
    )
    assessment_message: str = Field(
        ...,
        description="Actionable user guidance regarding skin presence and photo framing",
    )


class CureStepDTO(BaseModel):
    """Single ordered phase inside a structured fungal treatment sequence."""

    step_number: int = Field(..., ge=1)
    phase: str
    action: str
    duration: str


PatientFactor = Literal[
    "pregnant_or_breastfeeding",
    "liver_disease",
    "diabetes",
    "child_under_12",
    "other_medication",
]
PlanSection = Literal[
    "summary",
    "topical_ointments",
    "oral_pills",
    "home_remedies_and_hygiene",
    "treatment_sequence",
    "medical_disclaimer",
]


class PatientNotesDTO(BaseModel):
    """Optional patient context supplied with a diagnosis request."""

    pregnant_or_breastfeeding: bool = False
    liver_disease: bool = False
    diabetes: bool = False
    child_under_12: bool = False
    other_medication: bool = False

    def active_factors(self) -> list[PatientFactor]:
        factors: list[PatientFactor] = [
            "pregnant_or_breastfeeding",
            "liver_disease",
            "diabetes",
            "child_under_12",
            "other_medication",
        ]
        return [f for f in factors if getattr(self, f)]


class PlanHighlightDTO(BaseModel):
    """An existing cure-plan line that is relevant to one of the patient's notes.

    `text` is always copied verbatim from the curated plan: no new medical text is generated.
    """

    factor: PatientFactor
    factor_label: str
    section: PlanSection
    index: int = Field(..., ge=0, description="Position of the line within its section")
    text: str


class DrugInfoLinkDTO(BaseModel):
    """Official MedlinePlus drug-information page for a medicine named in the plan."""

    drug: str = Field(..., description="Medicine as named in the plan, e.g. 'Clotrimazole'")
    rxcui: str = Field(..., description="RxNorm ingredient code used for the lookup")
    routes: list[Literal["topical", "oral"]] = Field(
        ..., description="How the curated plan uses it"
    )
    title: str = Field(..., description="MedlinePlus page title, e.g. 'Clotrimazole Topical'")
    url: str = Field(..., description="https://medlineplus.gov/druginfo/... page")
    retrieved_at: str


class CurePlanDTO(BaseModel):
    """Structured preliminary treatment and hygiene plan for a detected fungal infection."""

    condition_name: str
    summary: str
    topical_ointments: list[str]
    oral_pills: list[str]
    home_remedies_and_hygiene: list[str]
    total_duration: str
    treatment_sequence: list[CureStepDTO]
    medical_disclaimer: str

    # Live patient-education attribution (MedlinePlus Connect); absent when offline.
    icd10_code: str | None = Field(default=None, description="ICD-10-CM code, e.g. B35.4")
    source_name: str | None = Field(default=None, description="Publisher of source_summary")
    source_title: str | None = Field(default=None, description="Title of the source topic page")
    source_url: str | None = Field(default=None, description="Link to the full source article")
    source_summary: str | None = Field(
        default=None,
        description="Sanitised HTML summary (p, ul, ol, li, strong, em, br only)",
    )
    retrieved_at: str | None = Field(
        default=None, description="ISO-8601 UTC time the summary was fetched"
    )

    # Official drug pages (MedlinePlus, by RxNorm code) for medicines the plan names.
    # Doses and schedules in the plan text stay curated by the project.
    drug_links: list[DrugInfoLinkDTO] = Field(default_factory=list)

    # Patient-specific notes (rule-based; highlights point at existing plan lines only).
    patient_notes: PatientNotesDTO | None = None
    patient_highlights: list[PlanHighlightDTO] = Field(default_factory=list)


class ExecutionMetadataDTO(BaseModel):
    """Execution telemetry for model inference forward pass."""

    latency_ms: float
    device: str
    model_version: str


class DiagnosticResultDTO(BaseModel):
    """Primary clinical diagnostic response payload adhering to API-001 specification."""

    diagnosis_id: str
    verdict: str = Field(
        ...,
        description=(
            "Categorical outcome: HEALTHY, INFECTED, NON_FUNGAL (abnormal lesion without "
            "convincing fungal evidence), NON_SKIN, or NEEDS_CLOSEUP"
        ),
    )
    diagnosis_performed: bool = Field(
        ...,
        description="True if skin quality allowed fungal screening; False if gated",
    )
    infection_subtype: str = Field(..., description="Specific fungal classification name or None")
    confidence_score: float = Field(
        ...,
        description="Normalized confidence probability [0.00, 1.00]",
    )
    confidence_percentage: str = Field(..., description="Formatted percentage string")
    is_uncertain: bool = Field(..., description="True if top-1 confidence falls below threshold")
    skin_analysis: SkinAnalysisDTO
    probability_breakdown: dict[str, float] = Field(
        ...,
        description="Probability distribution across candidate classes (empty if not diagnosed)",
    )
    clinical_summary: str = Field(..., description="Diagnostic clinical guidance snippet")
    cure_plan: CurePlanDTO | None = Field(
        default=None,
        description="Recommended cure plan populated when fungal infection is detected",
    )
    execution_metadata: ExecutionMetadataDTO
    possible_condition: str | None = Field(
        default=None,
        description="For NON_FUNGAL: the closer non-fungal match named by the models",
    )
    body_site: str | None = Field(
        default=None,
        description="Body site recognised with >= 80% zero-shot confidence (e.g. 'foot')",
    )
    site_adjusted_subtypes: list[str] = Field(
        default_factory=list,
        description="Location-defined subtypes down-weighted because they don't occur at body_site",
    )
    quality_warnings: list[str] = Field(
        default_factory=list,
        description=(
            "Capture-quality warnings the user chose to override (IMAGE_RESOLUTION_TOO_LOW, "
            "IMAGE_TOO_DARK, IMAGE_OVEREXPOSED, IMAGE_TOO_BLURRY); results may be less reliable"
        ),
    )


class DiagnosisHistoryItemDTO(BaseModel):
    """Historical diagnosis summary entry."""

    id: str
    verdict: str
    infection_subtype: str | None
    confidence_score: float
    created_at: str


class ClearHistoryResponseData(BaseModel):
    """Result of clearing the caller's audit log."""

    deleted_records: int


class DiagnosisHistoryResponseData(BaseModel):
    """Paginated list of historical user diagnoses."""

    total_records: int
    items: list[DiagnosisHistoryItemDTO]
