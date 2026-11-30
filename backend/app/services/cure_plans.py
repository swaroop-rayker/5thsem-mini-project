"""Clinical cure plan and management protocol registry for fungal skin infections."""

from app.schemas.diagnosis import CurePlanDTO, CureStepDTO

_MEDICAL_DISCLAIMER = (
    "Preliminary academic screening guidance only—not a medical prescription. Confirm fungal "
    "etiology via 10–20% KOH direct microscopy or fungal culture and consult a licensed "
    "dermatologist or physician before taking oral antifungal tablets, especially during "
    "pregnancy, lactation, liver conditions, or concurrent medication use."
)

_CURE_PLANS: dict[str, CurePlanDTO] = {
    "Tinea Corporis (Body Ringworm)": CurePlanDTO(
        condition_name="Tinea Corporis (Body Ringworm)",
        summary=(
            "First-line topical allylamine or azole therapy targeting advancing annular borders, "
            "paired with fomite decontamination and strict avoidance of steroid creams."
        ),
        topical_ointments=[
            (
                "Terbinafine 1% Cream (First-Line Allylamine): Apply a thin layer once or twice "
                "daily over the lesion and 2 cm beyond the visible red ring border."
            ),
            (
                "Clotrimazole 1% or Ketoconazole 2% Cream (Azole Alternative): Apply twice daily "
                "across the affected patch and surrounding margin if terbinafine is unavailable."
            ),
            (
                "Ciclopirox 0.77% Cream/Gel: Twice daily alternative for inflamed superficial "
                "dermatophytosis."
            ),
        ],
        oral_pills=[
            (
                "Physician-Supervised Only (widespread plaques, immunocompromised host, or "
                "topical-refractory cases): Oral Terbinafine 250 mg once daily for 2 weeks."
            ),
            (
                "Alternative Oral Regimen (Rx): Itraconazole 100–200 mg once daily for 1–2 weeks "
                "or Fluconazole 150 mg once weekly for 2–4 weeks (baseline liver check advised)."
            ),
        ],
        home_remedies_and_hygiene=[
            (
                "Wash the area gently with mild unscented soap and pat dry with a separate "
                "clean towel."
            ),
            "Wear loose, breathable 100% cotton clothing to minimize friction and sweat trapping.",
            (
                "Launder bedsheets, towels, and worn clothes in hot water (>= 60 C) to "
                "remove spores."
            ),
            (
                "Do NOT apply over-the-counter corticosteroid creams (e.g., hydrocortisone or "
                "betamethasone), as steroids suppress local immunity and trigger Tinea incognito."
            ),
        ],
        total_duration=(
            "2 to 4 weeks total (continue topical ointment for at least 7 days after complete "
            "visible skin clearing to prevent spore relapse)."
        ),
        treatment_sequence=[
            CureStepDTO(
                step_number=1,
                phase="Day 1: Cleansing & Containment",
                action=(
                    "Wash lesion with lukewarm water, dry thoroughly using a dedicated disposable "
                    "or separate towel, and isolate contaminated bedding/clothing."
                ),
                duration="Day 1 onward (daily)",
            ),
            CureStepDTO(
                step_number=2,
                phase="Weeks 1–2: Active Topical Therapy",
                action=(
                    "Apply Terbinafine 1% or Clotrimazole 1% cream onto clean dry skin extending "
                    "2 cm past the active scaly edge; wash hands immediately after application."
                ),
                duration="14 days",
            ),
            CureStepDTO(
                step_number=3,
                phase="Week 2–3: Clinical Reassessment",
                action=(
                    "Check for flattening of the raised border and itch relief. If plaques expand "
                    "or fail to respond by day 14, seek a physician for KOH test and oral therapy."
                ),
                duration="Days 14–21",
            ),
            CureStepDTO(
                step_number=4,
                phase="Weeks 3–4: Consolidation & Relapse Prevention",
                action=(
                    "Continue topical antifungal cream for 7 full days after redness fades to "
                    "eradicate residual dermatophyte hyphae in the stratum corneum."
                ),
                duration="7–10 days post-clearing",
            ),
        ],
        medical_disclaimer=_MEDICAL_DISCLAIMER,
    ),
    "Tinea Pedis (Athlete's Foot)": CurePlanDTO(
        condition_name="Tinea Pedis (Athlete's Foot)",
        summary=(
            "Interdigital moisture eradication combined with topical allylamine/azole therapy "
            "and footwear sanitization to break reinfection cycles."
        ),
        topical_ointments=[
            (
                "Terbinafine 1% Cream or Gel: Apply twice daily between all toe webs and across "
                "the plantar sole/arch."
            ),
            (
                "Miconazole 2% or Clotrimazole 1% Cream: Apply twice daily after drying feet; "
                "use antifungal dusting powder (Miconazole 2%) inside socks during daytime."
            ),
            (
                "Keratolytic Adjunct (Moccasin-type thick scaling): Urea 10–20% or Salicylic "
                "Acid cream once daily at a separate time from antifungal cream."
            ),
        ],
        oral_pills=[
            (
                "Physician-Supervised Only (hyperkeratotic moccasin Tinea Pedis, bullous flares, "
                "or coexisting nail fungus/onychomycosis): Oral Terbinafine 250 mg daily for 2–6 "
                "weeks."
            ),
            (
                "Alternative Oral Regimen (Rx): Itraconazole 200 mg twice daily for 1 week or "
                "Fluconazole 150 mg once weekly for 2–6 weeks."
            ),
        ],
        home_remedies_and_hygiene=[
            (
                "Dry meticulously between every toe after bathing using a dedicated clean "
                "towel or cool dryer."
            ),
            (
                "Switch to moisture-wicking cotton or merino socks and change them twice "
                "daily if sweaty."
            ),
            (
                "Alternate shoes every 24 hours and disinfect footwear interiors with "
                "antifungal spray."
            ),
            (
                "Wear waterproof shower sandals in shared bathrooms, gym locker rooms, "
                "and pool decks."
            ),
        ],
        total_duration=(
            "2 to 4 weeks for interdigital infection; up to 4–6 weeks for thick plantar soles."
        ),
        treatment_sequence=[
            CureStepDTO(
                step_number=1,
                phase="Day 1: Moisture & Footwear Reset",
                action=(
                    "Soak or wash feet with mild cleanser, dry toe spaces completely, discard old "
                    "worn insoles, and dust breathable socks with drying antifungal powder."
                ),
                duration="Day 1 onward",
            ),
            CureStepDTO(
                step_number=2,
                phase="Weeks 1–2: Interdigital & Plantar Ointment",
                action=(
                    "Apply Terbinafine 1% or Clotrimazole 1% cream twice daily over toe clefts "
                    "and soles; wear open sandals at home to keep skin aerated."
                ),
                duration="14 days",
            ),
            CureStepDTO(
                step_number=3,
                phase="Weeks 3–4: Extended Margin & Nail Check",
                action=(
                    "Inspect toenails for thickening or yellowing. If scaling persists on soles "
                    "or nails are involved, consult a doctor for oral antifungal evaluation."
                ),
                duration="Days 15–28",
            ),
            CureStepDTO(
                step_number=4,
                phase="Post-Clearance Maintenance",
                action=(
                    "Continue cream for 1 week past visual resolution and maintain prophylactic "
                    "antifungal foot powder during humid weather."
                ),
                duration="7 days post-clearing + ongoing hygiene",
            ),
        ],
        medical_disclaimer=_MEDICAL_DISCLAIMER,
    ),
    "Tinea Cruris (Jock Itch)": CurePlanDTO(
        condition_name="Tinea Cruris (Jock Itch)",
        summary=(
            "Gentle non-irritating topical antifungal regimen targeting groin creases while "
            "eliminating friction, sweat occlusion, and concomitant foot-to-groin autoinoculation."
        ),
        topical_ointments=[
            (
                "Terbinafine 1% Cream: Apply once or twice daily to groin folds and upper inner "
                "thighs (gentle thin film; avoid harsh alcohol sprays on sensitive skin)."
            ),
            (
                "Clotrimazole 1% or Econazole 1% Cream: Apply twice daily for 2–4 weeks across "
                "the entire erythematous plaque and 2 cm beyond the raised border."
            ),
        ],
        oral_pills=[
            (
                "Physician-Supervised Only (extensive plaques, follicular involvement, or prior "
                "steroid misuse): Oral Terbinafine 250 mg daily for 2–4 weeks or Itraconazole "
                "100–200 mg daily for 1–2 weeks."
            ),
            (
                "Alternative Oral Regimen (Rx): Fluconazole 150 mg once weekly for 2–4 weeks "
                "under medical guidance."
            ),
        ],
        home_remedies_and_hygiene=[
            "Keep groin folds cool and dry; pat dry gently after showering before dressing.",
            "Wear loose cotton boxer shorts/undergarments and avoid tight synthetic athletic gear.",
            (
                "If you also have Athlete's Foot (Tinea Pedis), put socks on BEFORE underwear "
                "so fungal spores do not transfer upward."
            ),
            (
                "Strictly avoid steroid-antifungal combination creams in groin folds (high risk "
                "of skin atrophy and Tinea incognito)."
            ),
        ],
        total_duration="2 to 4 weeks (extend 7 days beyond full redness resolution).",
        treatment_sequence=[
            CureStepDTO(
                step_number=1,
                phase="Day 1: Friction & Sweat Control",
                action=(
                    "Cleanse gently without scrubbing, pat completely dry, switch to loose cotton "
                    "undergarments, and treat any coexisting Athlete's Foot simultaneously."
                ),
                duration="Day 1 onward",
            ),
            CureStepDTO(
                step_number=2,
                phase="Weeks 1–2: Daily Topical Regimen",
                action=(
                    "Apply Terbinafine 1% or Clotrimazole 1% cream morning and evening after "
                    "drying skin folds; optionally use plain zinc oxide barrier only between doses "
                    "if chafing occurs."
                ),
                duration="14 days",
            ),
            CureStepDTO(
                step_number=3,
                phase="Week 3–4: Consolidation & Review",
                action=(
                    "Continue cream for 1 week after plaques clear. Consult a dermatologist if "
                    "satellite pustules, persistent burning, or oozing appears (rule out Candida)."
                ),
                duration="Days 15–28",
            ),
        ],
        medical_disclaimer=_MEDICAL_DISCLAIMER,
    ),
    "Cutaneous Candidiasis": CurePlanDTO(
        condition_name="Cutaneous Candidiasis",
        summary=(
            "Anti-yeast topical therapy (azoles or polyenes; allylamines like terbinafine are "
            "less effective against Candida than azoles/nystatin) with intertriginous drying."
        ),
        topical_ointments=[
            (
                "Clotrimazole 1% or Miconazole 2% Cream (Preferred Topical Azole): Apply twice "
                "daily across the beefy-red plaque and surrounding satellite pustules."
            ),
            (
                "Nystatin 100,000 units/g Cream or Ointment (Polyene): Apply 2–3 times daily "
                "(specifically active against Candida species; useful in tender skin folds)."
            ),
            (
                "Ketoconazole 2% Cream: Apply once or twice daily for macerated intertriginous "
                "candidiasis."
            ),
        ],
        oral_pills=[
            (
                "Physician-Supervised Only (widespread cutaneous candidiasis, recurrent flares, "
                "or immunocompromised/diabetic patients): Oral Fluconazole 150 mg single dose or "
                "weekly / 50–100 mg daily for 7–14 days per physician prescription."
            ),
            (
                "Alternative Oral Regimen (Rx): Itraconazole 100–200 mg daily for 7–14 days "
                "(avoid empirical systemic azoles without physician review of drug interactions)."
            ),
        ],
        home_remedies_and_hygiene=[
            (
                "Keep skin folds (underarms, inframammary, groin, abdominal folds) exposed to "
                "air and dry."
            ),
            (
                "Use soft breathable cotton cloth or absorbent zinc-oxide paste after ointment "
                "dries to reduce skin-on-skin maceration."
            ),
            "Check blood glucose if candidal skin-fold infections recur frequently.",
            "Avoid harsh scented soaps, wet dressings, or unprescribed topical steroid ointments.",
        ],
        total_duration=(
            "2 to 3 weeks (continue 7 days after redness and satellite lesions disappear)."
        ),
        treatment_sequence=[
            CureStepDTO(
                step_number=1,
                phase="Day 1: Gentle Drying & Separation of Folds",
                action=(
                    "Rinse gently with lukewarm water, blot dry without rubbing macerated tissue, "
                    "and keep skin folds separated with clean dry cotton gauze if needed."
                ),
                duration="Day 1 onward",
            ),
            CureStepDTO(
                step_number=2,
                phase="Weeks 1–2: Targeted Anti-Candida Ointment",
                action=(
                    "Apply Clotrimazole 1%, Miconazole 2%, or Nystatin ointment twice daily "
                    "covering both the central plaque and outer satellite spots."
                ),
                duration="14 days",
            ),
            CureStepDTO(
                step_number=3,
                phase="Week 2–3: Resolution & Underlying Risk Check",
                action=(
                    "Continue treatment until 7 days past full clearing. If oozing, fever, or "
                    "rapid spread occurs, seek medical care for oral Fluconazole and glucose check."
                ),
                duration="Days 14–21",
            ),
        ],
        medical_disclaimer=_MEDICAL_DISCLAIMER,
    ),
    "Tinea Versicolor (Pityriasis Versicolor)": CurePlanDTO(
        condition_name="Tinea Versicolor (Pityriasis Versicolor)",
        summary=(
            "Topical anti-Malassezia medicated washes and azole creams targeting trunk, neck, "
            "and upper-arm yeast overgrowth; note pigment recovery lags weeks behind fungal cure."
        ),
        topical_ointments=[
            (
                "Ketoconazole 2% Shampoo/Wash: Lather onto affected chest, back, neck, and upper "
                "arms, leave on skin for 5–10 minutes before rinsing, daily for 5–7 days."
            ),
            (
                "Selenium Sulfide 2.5% Lotion/Shampoo: Apply thin film to affected trunk areas, "
                "leave for 10 minutes daily for 7 days, then rinse thoroughly."
            ),
            (
                "Clotrimazole 1% or Ketoconazole 2% Cream (Localized Macules): Apply once or "
                "twice daily for 2 weeks on smaller discrete patches."
            ),
        ],
        oral_pills=[
            (
                "Physician-Supervised Only (extensive trunk involvement or rapid relapse): Oral "
                "Fluconazole 300 mg once weekly for 2 weeks OR Itraconazole 200 mg once daily "
                "for 5–7 days (note: oral Terbinafine is NOT effective for Tinea Versicolor)."
            ),
        ],
        home_remedies_and_hygiene=[
            (
                "Wear loose breathable cotton shirts and shower promptly after heavy sweating "
                "or exercise."
            ),
            (
                "Avoid heavy oil-based lotions or coconut oil on chest and back, as Malassezia "
                "yeast feeds on skin lipids."
            ),
            (
                "Skin pigmentation (light or dark macules) may take 1–3 months to normalize "
                "after the fungus is completely cured."
            ),
            (
                "In hot humid climates, once-monthly maintenance wash with Ketoconazole 2% "
                "shampoo helps prevent seasonal recurrence."
            ),
        ],
        total_duration=(
            "1 to 2 weeks of active antifungal washes/creams (pigment evening takes 4–12 weeks)."
        ),
        treatment_sequence=[
            CureStepDTO(
                step_number=1,
                phase="Day 1: Oil-Free Skin Preparation",
                action=(
                    "Stop heavy body oils on the trunk/neck and cleanse skin before applying "
                    "medicated antifungal wash or lotion."
                ),
                duration="Day 1 onward",
            ),
            CureStepDTO(
                step_number=2,
                phase="Week 1–2: Medicated Wash & Topical Application",
                action=(
                    "Apply Ketoconazole 2% shampoo or Selenium Sulfide 2.5% wash for 5–10 minutes "
                    "daily during bathing, and apply Clotrimazole/Ketoconazole cream to spots."
                ),
                duration="7–14 days",
            ),
            CureStepDTO(
                step_number=3,
                phase="Weeks 2–4: Clinical Assessment & Pigment Recovery",
                action=(
                    "Fine scaling should resolve by week 2. If scaling continues over broad areas, "
                    "consult a physician for oral Fluconazole/Itraconazole; expect color tone to "
                    "blend back gradually over 1–3 months."
                ),
                duration="Weeks 2–4 (pigment recovery 1–3 months)",
            ),
            CureStepDTO(
                step_number=4,
                phase="Monthly Recurrence Prevention",
                action=(
                    "During humid summer months, optionally use Ketoconazole 2% wash once every "
                    "2–4 weeks for 10 minutes as maintenance prophylaxis."
                ),
                duration="Monthly during warm seasons",
            ),
        ],
        medical_disclaimer=_MEDICAL_DISCLAIMER,
    ),
}


def get_cure_plan(infection_subtype: str) -> CurePlanDTO | None:
    """Returns structured cure plan for a confirmed fungal infection subtype, or None."""
    return _CURE_PLANS.get(infection_subtype)
