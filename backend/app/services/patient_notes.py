"""Rule-based mapping from patient notes to warnings that already exist in a cure plan.

Each rule says "for this patient factor, these plan lines are relevant". The output only
points at curated lines (copied verbatim); it never writes new medical advice.
"""

import re
from dataclasses import dataclass

from app.schemas.diagnosis import (
    CurePlanDTO,
    PatientFactor,
    PatientNotesDTO,
    PlanHighlightDTO,
    PlanSection,
)

FACTOR_LABELS: dict[PatientFactor, str] = {
    "pregnant_or_breastfeeding": "Pregnant or breastfeeding",
    "liver_disease": "Liver disease",
    "diabetes": "Diabetes",
    "child_under_12": "Child under 12",
    "other_medication": "Takes other regular medication",
}


@dataclass(frozen=True)
class _Rule:
    sections: tuple[PlanSection, ...]
    pattern: re.Pattern[str]


def _rx(expr: str) -> re.Pattern[str]:
    return re.compile(expr, re.IGNORECASE)


# Oral (systemic) antifungal lines: physician-only, and the lines the disclaimer warns about.
_ORAL = _Rule(("oral_pills",), _rx(r"."))
_SYSTEMIC_AZOLE = _rx(r"itraconazole|fluconazole|ketoconazole|interaction")

RULES: dict[PatientFactor, tuple[_Rule, ...]] = {
    "liver_disease": (
        _ORAL,
        _Rule(
            ("summary", "home_remedies_and_hygiene", "treatment_sequence", "medical_disclaimer"),
            _rx(r"liver|hepat"),
        ),
    ),
    "pregnant_or_breastfeeding": (
        _ORAL,
        _Rule(
            ("summary", "home_remedies_and_hygiene", "treatment_sequence", "medical_disclaimer"),
            _rx(r"pregnan|lactation|breastfeed"),
        ),
    ),
    "diabetes": (
        _Rule(
            (
                "summary",
                "topical_ointments",
                "oral_pills",
                "home_remedies_and_hygiene",
                "treatment_sequence",
                "medical_disclaimer",
            ),
            _rx(r"diabet|glucose|blood sugar"),
        ),
    ),
    "child_under_12": (
        _ORAL,  # listed doses are adult doses
        _Rule(
            ("summary", "home_remedies_and_hygiene", "treatment_sequence", "medical_disclaimer"),
            _rx(r"child|paediatric|pediatric|infant"),
        ),
    ),
    "other_medication": (
        _Rule(("oral_pills",), _SYSTEMIC_AZOLE),
        _Rule(
            ("summary", "treatment_sequence", "medical_disclaimer"),
            _rx(r"concurrent medication|drug interaction|interaction"),
        ),
    ),
}


def _section_lines(plan: CurePlanDTO, section: PlanSection) -> list[str]:
    if section == "summary":
        return [plan.summary]
    if section == "medical_disclaimer":
        return [plan.medical_disclaimer]
    if section == "treatment_sequence":
        return [step.action for step in plan.treatment_sequence]
    lines: list[str] = getattr(plan, section)
    return lines


def find_highlights(plan: CurePlanDTO, notes: PatientNotesDTO) -> list[PlanHighlightDTO]:
    """Returns the plan lines relevant to each active patient factor (deduplicated)."""
    highlights: list[PlanHighlightDTO] = []
    seen: set[tuple[str, str, int]] = set()
    for factor in notes.active_factors():
        for rule in RULES[factor]:
            for section in rule.sections:
                for index, line in enumerate(_section_lines(plan, section)):
                    key = (factor, section, index)
                    if key in seen or not rule.pattern.search(line):
                        continue
                    seen.add(key)
                    highlights.append(
                        PlanHighlightDTO(
                            factor=factor,
                            factor_label=FACTOR_LABELS[factor],
                            section=section,
                            index=index,
                            text=line,
                        )
                    )
    return highlights


def apply_patient_notes(plan: CurePlanDTO, notes: PatientNotesDTO) -> CurePlanDTO:
    """Attaches the notes and their highlights to the plan; plan text is never modified."""
    if not notes.active_factors():
        return plan
    return plan.model_copy(
        update={"patient_notes": notes, "patient_highlights": find_highlights(plan, notes)}
    )
