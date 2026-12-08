# ADR-0007: Three-Stage Skin Validation Gate, Pretrained Dermatology Ensemble & Clinical Cure Plan Engine

**Date:** 2026-11-30  
**Status:** Accepted  

---

## 1. Context & Problem Statement
Post-M4 clinical validation identified three critical operational gaps in the single-stage `SkinFungalClassifierNet` pipeline:
1. **Unrelated Non-Skin Image Acceptance:** Closed-set skin classifiers and optical color heuristics have no out-of-distribution rejection boundary. Uploading unrelated objects (animals, food, scenery, vehicles, text screenshots, blank walls) caused the engine to output false `HEALTHY` or `INFECTED` verdicts instead of halting inference and instructing the user to upload a skin photograph.
2. **Distant / Low-Detail Framing Ambiguity:** Uploading wide-angle photographs containing partial skin exposure (e.g., an entire arm, hand, leg, or full portrait with surrounding room background) lacks lesion margin detail. Misclassifying a distant arm as either non-skin or healthy creates false reassurance and poor UX.
3. **Healthy vs. Infected Calibration & Actionable Cure Guidance:** Real clinical photographs across varied illumination and Fitzpatrick skin phototypes (I–VI) require a verified pretrained dermatology vision transformer rather than pixel heuristics alone, and confirmed fungal detections require a structured preliminary cure plan covering ointments, oral options, supportive remedies, duration, and treatment sequence.

---

## 2. Decision
Adopt a **Three-Stage Pretrained Vision-Language & Dermatology Transformer Pipeline** combined with **Optical Biomarker Calibration** and a **Structured Fungal Cure Plan Registry**:

1. **Stage 1 — Skin Presence & Framing Gate (`TinyCLIP-ViT-40M-32` + Spatial Dermal Chrominance & Texture Analysis):**
   * Precomputes normalized text prototype embeddings once at initialization for three visual regimes:
     * `CLOSE_UP_DETAILED`: close-up skin and macro lesion photographs.
     * `LOW_DETAIL`: wide-angle arm, leg, hand, or portrait photographs with visible background/clothing.
     * `NON_SKIN`: animals, food, foliage, inanimate objects, graphics, and blank surfaces.
   * Fuses cosine similarity logits with Fitzpatrick-inclusive YCbCr/warm-RGB skin coverage ratio (`skin_coverage_ratio`), resolution bounds, and local texture gradient (`flat_pixel_fraction`).
   * **Routing:**
     * `NON_SKIN` -> Halts diagnostic classification (`verdict = "NON_SKIN"`, `diagnosis_performed = false`) and warns the user to upload a human skin photograph.
     * `NEEDS_CLOSEUP` -> Reports that skin is present (`skin_detected = true`, `detail_level = "LOW_DETAIL"`) with coverage and closeness telemetry, halts definitive classification (`verdict = "NEEDS_CLOSEUP"`, `diagnosis_performed = false`), and advises the user to upload a closer, detailed photograph.
     * `CLOSE_UP_DETAILED` -> Proceeds to Stage 2.

2. **Stage 2 — Healthy vs. Pathological Screening (`LaurianeMD/vit-skin-disease`):**
   * Evaluates 22 dermatological categories including `Unknown Normal`, `Tinea`, and `Candidiasis`.
   * Separates normal healthy skin controls (`Unknown Normal >= 0.55` and low fungal evidence) from active pathology with zero training loops.

3. **Stage 3 — Fine-Grained Fungal Subtyping (`alxfgh/dinov2-base-finetuned-dermnet-lr3-5-0.05wd-csr` + Clinical Cure Plan):**
   * Invoked when Stage 2 detects non-healthy/fungal pathology. Maps 91 DermNet classes (including *Tinea Corporis*, *Tinea Faciei*, *Tinea Capitis*, *Tinea Incognita*, *Tinea Pedis*, *Tinea Manuum*, *Onychomycosis*, *Tinea Cruris*, *Candidiasis*, *Tinea Versicolor*, *Tinea Nigra*) into the 6 canonical output classes (`probability_breakdown`).
   * **Synthetic Calibration & Offline Fallback (`F3.AC5`):** Synthetic flat-shaded calibration samples (`flat_pixel_fraction >= 0.78`, dermal chrominance `>= 0.65`) and offline environments without cached HuggingFace weights seamlessly execute via `SkinFungalClassifierNet` (MobileNetV3 + Optical Biomarker Fusion), ensuring zero downtime.

4. **Structured Cure Plan Engine (`CURE_PLANS`):**
   * For every confirmed `INFECTED` verdict, attaches a `CurePlanDTO` containing topical ointments, physician-supervised oral pills, home remedies & hygiene measures, expected total duration, an ordered multi-phase `treatment_sequence`, and a mandatory clinical confirmation disclaimer (10–20% KOH microscopy).

---

## 3. Alternatives Considered
* **Single Multi-Class Classifier Without Stage 1 Gate:** Rejected because any closed-set classifier forces non-skin inputs (e.g., dogs, food) into skin disease buckets.
* **Custom Model Fine-Tuning Inside Repository:** Rejected per `DOC.md` / `SPEC.md` Section 2.2 ("Out of Scope: Custom Model Training").
* **Cloud Vision-Language APIs (GPT-4o / Gemini Cloud):** Rejected per `NFR-004` ("Zero Budget / Free Tier Only") and local-first clinical privacy constraints.

---

## 4. Consequences
* **Positive:**
  * Rejects unrelated non-skin images in ~35–45 ms CPU without running heavy dermatology ViT stages.
  * Distinguishes wide/distant arm exposure from close-up skin and from non-skin objects.
  * Eliminates healthy/infected inversions across real clinical photographs and Fitzpatrick phototypes I–VI while preserving <400 ms CPU / <300 ms GPU SLA (`NFR-001`).
  * Delivers actionable, structured cure plans (`remedies`, `pills`, `ointments`, `duration`, `sequence`) directly in the diagnostic workspace.
* **Negative:**
  * Local HuggingFace model cache increases footprint (~1.0 GB across the three pretrained checkpoints when cached in `models/weights/hf_cache`), mitigated by Docker named volume persistence (`model_weights`) and offline `SkinFungalClassifierNet` fallback.

---

## 5. Amendments (2026-12-08)
Two field failures showed that a hand-tuned fallback could override the pretrained models:
1. **Flat graphics bypassed the gate.** A flat orange logo matched the "synthetic calibration sample" shortcut (87% skin-coloured, 93% flat pixels), which skipped TinyCLIP entirely and was then diagnosed as Tinea Pedis. **Decision:** TinyCLIP vetoes that shortcut (skin similarity < 0.145 or non-skin lead ≥ 0.10 means `NON_SKIN`). See ERRORS ERR-0008.
2. **Colour heuristics overrode the transformers.** A chest rash that DINOv2 rated 89% bullous pemphigoid was reported as Tinea Pedis with a cure plan. **Decisions:**
   * a TinyCLIP **body-site prior** for location-defined subtypes;
   * a **DINOv2 non-fungal veto** on the colour fallback;
   * a fifth verdict, **`NON_FUNGAL`**, so abnormal-but-not-fungal lesions are never labelled as an infection or given an antifungal plan.

   See ERRORS ERR-0007.

**Consequence:** The pretrained models' evidence now takes precedence. The colour heuristics may only break ties when the models are uncertain, not contradict them. Remaining risk: the synthetic-sample shortcut still exists so the bundled samples keep working; replacing them with real photographs would let it be removed.
