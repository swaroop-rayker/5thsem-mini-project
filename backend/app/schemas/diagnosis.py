"""Schemas and constants for skin fungal infection diagnosis and clinical telemetry."""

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
        "Erythematous annular lesion displaying active erythematous scaly margins with central "
        "clearing, characteristic of dermatophytosis (Tinea Corporis). Clinical correlation and "
        "potassium hydroxide (KOH) direct examination recommended before topical terbinafine."
    ),
    "Tinea Pedis (Athlete's Foot)": (
        "Interdigital maceration, scaling, and pruritic erythema affecting the plantar foot "
        "surface, consistent with Tinea Pedis. Keep feet dry, aerated, and use topical allylamines."
    ),
    "Tinea Cruris (Jock Itch)": (
        "Sharply demarcated pruritic erythematous plaques located along the groin and upper inner "
        "thighs, consistent with dermatophyte Tinea Cruris. Avoid occlusive clothing."
    ),
    "Cutaneous Candidiasis": (
        "Macerated erythematous patches with distinct satellite pustules and peripheral "
        "collarette of scales, characteristic of Candida albicans infection."
    ),
    "Tinea Versicolor (Pityriasis Versicolor)": (
        "Hypopigmented or hyperpigmented finely scaly macules along the trunk and chest, "
        "typical of Malassezia proliferation. Topical selenium sulfide or ketoconazole indicated."
    ),
}


class ExecutionMetadataDTO(BaseModel):
    """Execution telemetry for model inference forward pass."""

    latency_ms: float
    device: str
    model_version: str


class DiagnosticResultDTO(BaseModel):
    """Primary clinical diagnostic response payload adhering to API-001 specification."""

    diagnosis_id: str
    verdict: str = Field(..., description="Categorical outcome: HEALTHY or INFECTED")
    infection_subtype: str = Field(..., description="Specific fungal classification name or None")
    confidence_score: float = Field(
        ..., description="Normalized confidence probability [0.00, 1.00]"
    )
    confidence_percentage: str = Field(..., description="Formatted percentage string")
    is_uncertain: bool = Field(..., description="True if top-1 confidence falls below threshold")
    probability_breakdown: dict[str, float] = Field(
        ...,
        description="Probability distribution across all candidate classes",
    )
    clinical_summary: str = Field(..., description="Diagnostic clinical guidance snippet")
    execution_metadata: ExecutionMetadataDTO


class DiagnosisHistoryItemDTO(BaseModel):
    """Historical diagnosis summary entry."""

    id: str
    verdict: str
    infection_subtype: str | None
    confidence_score: float
    created_at: str


class DiagnosisHistoryResponseData(BaseModel):
    """Paginated list of historical user diagnoses."""

    total_records: int
    items: list[DiagnosisHistoryItemDTO]
