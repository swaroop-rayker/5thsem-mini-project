# UI/UX Architecture & Design System Specification (DESIGN-001)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** DESIGN-001  
**Version:** 2.0.0 (Post-M4 Clinical Instrument Redesign)  
**Target Standard:** Bespoke Clinical Utility & Precision Optical Instrument Aesthetic (`NFR-006`, `NFR-007`)  

---

## 1. Design Philosophy & Anti-Generic Guardrails

This redesign replaces generic dark-slate SaaS card stacks with a **Precision Dermatoscope & Clinical Dossier** interface inspired by laboratory diagnostic instruments, Braun/Dieter Rams industrial hardware controls, and Swiss medical typography.

### Strict Non-Negotiables (Zero AI/Template Clichés)
1. **No AI Decorative Tropes:** Zero `Sparkles` icons, zero neon cyan/purple glow gradients, zero floating pill clouds, and zero generic marketing hero cards.
2. **Instrument Geometry Over Puffy SaaS Cards:** Crisp `1px` architectural hairline borders (`#DCD9D0` in Daylight, `#242B33` in Dark) and restrained radii (`4px–8px`) instead of oversized `rounded-2xl shadow-xl` containers.
3. **True Optical Color Accuracy for Skin Evaluation:** Even in Daylight mode, the uploaded specimen sits inside an isolated matte neutral-black optical chamber (`#0E1115`) so surrounding UI colors never bias human perception of erythema, scaling, or skin tone.
4. **Zero Bottom Telemetry Bloat:** The three large static status cards (`Hardware Compute`, `Persistence Store`, `Inference Backbone`) are retired from the main viewport and consolidated into an inline instrument strip in the top header and dossier footer.
5. **Progressive Disclosure Without Endless Scrolling:** The diagnostic workspace uses a desktop `5 : 7` split grid paired with structured dossier tabs (`Screening & Probabilities` | `Cure Plan & Sequence`) so all critical clinical data fits comfortably in a single viewport.

---

## 2. Color System & Two-Theme Token Matrix

### 2.1 Theme 1 — `Clinical Daylight` (Default)
Designed for bright outpatient clinics and VTU lab demonstration projectors; avoids harsh `#FFFFFF` page glare by pairing warm medical-chart paper with crisp white dossier sheets.

| Token | Hex | Role |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F5F4EF` | Warm alabaster clinical paper background |
| `--bg-surface` | `#FFFFFF` | Primary diagnostic dossier panels & modals |
| `--bg-subtle` | `#ECEAE2` | Secondary inset wells, segmented controls, progress tracks |
| `--bg-chamber` | `#0E1115` | Neutral dark optical specimen frame (prevents color cast on skin photos) |
| `--border-hairline` | `#D8D5CA` | Crisp 1px architectural dividers |
| `--text-primary` | `#14171A` | Primary carbon ink |
| `--text-secondary` | `#525B66` | Secondary labels & metadata |
| `--accent-primary` | `#0B6E5D` | Surgical forest teal (primary CTAs, active tabs, focus rings) |
| `--accent-hover` | `#08584A` | Hover/pressed primary action state |

### 2.2 Theme 2 — `Dermatoscope Dark`
Designed for low-light clinical reading rooms; uses neutral matte obsidian rather than blue-tinted Tailwind slate.

| Token | Hex | Role |
| :--- | :--- | :--- |
| `--bg-canvas` | `#0B0E11` | Matte carbon-black workspace canvas |
| `--bg-surface` | `#13171C` | Elevated instrument panels |
| `--bg-subtle` | `#1B2129` | Inset wells & bar tracks |
| `--bg-chamber` | `#07090B` | Deep optical viewer chamber |
| `--border-hairline` | `#242B33` | Subtle machined-edge borders |
| `--text-primary` | `#F1F3F5` | Crisp off-white text |
| `--text-secondary` | `#8E99A4` | Muted telemetry labels |
| `--accent-primary` | `#149E8A` | Calibrated optical cyan-teal |
| `--accent-hover` | `#1FB69F` | Hover/active state |

### 2.3 Semantic Diagnostic Status Tokens (All Themes)

| Verdict / Gate State | Meaning | Daylight Surface / Ink | Dark Surface / Ink |
| :--- | :--- | :--- | :--- |
| `HEALTHY` | Normal skin control | `#ECFDF3` / `#0E7C47` | `#062819` / `#34D399` |
| `INFECTED` | Probable fungal infection | `#FFFBEB` / `#B45309` | `#291A05` / `#FBBF24` |
| `NON_SKIN` | Halted: unrelated object/diagram/game | `#FEF2F2` / `#B91C1C` | `#2B0A0D` / `#FB7185` |
| `NEEDS_CLOSEUP` | Warning: wide/distant skin exposure | `#EFF6FF` / `#1D4ED8` | `#0A1E3A` / `#60A5FA` |

---

## 3. Typography & Numeric Precision

* **Offline-Safe Font Stack:**
  * **Display & UI Sans:** `'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system, sans-serif`
  * **Clinical Telemetry & Tabular Data:** `'JetBrains Mono', 'Cascadia Mono', ui-monospace, monospace`
* **Scale & Discipline:**
  * Page / Specimen Titles: `20px–24px`, `font-weight: 700`, `letter-spacing: -0.02em`
  * Section / Gate Headers: `11px`, `font-mono`, `uppercase`, `letter-spacing: 0.08em`
  * Numeric Readouts (confidence %, closeness %, latency ms, coverage %): mandatory `font-variant-numeric: tabular-nums` so columns never jitter during updates.

---

## 4. Layout Architecture & Screen Blueprints

### 4.1 Top Instrument Bar (`56px` fixed height)
* **Left:** Custom minimal SVG Dermatoscope Crosshair Emblem + Title `"Skin Fungal Infection Detection"` + muted `[VTU-CSE]` spec stamp.
* **Center:** Segmented view tabs:
  * `Screening Lab`
  * `Audit Log` (visible when signed in, showing total count badge)
  * `Settings`
* **Right:** Compact inline engine pill (`Engine Ready · CPU / CUDA`), plus `Sign In` button or authenticated clinician chip (`email` + Sign Out icon).

### 4.2 Primary Screening Console (`12-Column Split Grid: 5 Cols Left / 7 Cols Right`)

#### Left Column (`5 Cols`) — Optical Specimen Viewport
1. **Empty Capture Zone:**
   * Architectural registration crosshairs (`┌ ┐ └ ┘`) at corners with thin dashed inner reticle.
   * Clean instruction hierarchy: **Upload Skin Specimen**, supported formats (`JPEG, PNG, WebP <= 10 MB`), and a concise 3-item capture standard (`Close-up 10–15 cm`, `Indirect bright lighting`, `Focus on lesion border`).
   * **Quick Reference Samples Strip (Optional One-Click Demo Helper):** Compact bar below dropzone allowing evaluators to load `Healthy Control`, `Tinea Corporis`, `Tinea Pedis`, or `Candidiasis` from `data/sample_images/` or upload their own file. *(Wait: keeping standard file explorer + drag-and-drop primary, with optional sample chips kept subtle).*
2. **Loaded Specimen Preview:**
   * Matte dark optical chamber (`#0E1115`, `min-h-[320px]`) displaying the image cleanly without distortion.
   * **Chamber Toolbar (Top-right overlay):** Toggle between `Clean View` and `Reticle Overlay` (toggleable crosshair guide).
   * **Specimen Spec Strip:** `Filename · Width × Height · Size · Format` in tabular mono, with compact `Replace` and `Clear` controls.
   * **Primary CTA:** Full-width tactile surgical-teal button (`Run Clinical Screening`), showing a crisp linear progress bar and spinner state during inference.

#### Right Column (`7 Cols`) — Structured Clinical Dossier
1. **Standby State (Before Inference):**
   * Numbered 3-stage pipeline readiness card explaining what the system checks in order:
     * `01 / Skin & Framing Gate` — Rejects non-skin uploads; verifies close-up detail.
     * `02 / Pathology Triage` — Separates healthy tissue from fungal lesions.
     * `03 / Subtype & Cure Plan` — Computes 6-class percentages and treatment sequence.
2. **Stage 1 Gate Bar (Top of Every Result):**
   * Three crisp horizontal cells divided by `1px` rules:
     * `SKIN PRESENCE`: `Detected` / `Not Detected`
     * `FRAMING DETAIL`: `Close-Up (96.0%)` / `Low Detail (31.2%)` / `None`
     * `DERMAL COVERAGE`: `88.4%` with subtle micro-bar.
3. **Verdict Banner:**
   * Left: Unambiguous status badge + crisp disease or warning title.
   * Right: Large `tabular-nums` confidence score (when diagnosed) or detail score (when gated).
   * **`NON_FUNGAL` state (amber):** title *"Not a Convincing Fungal Infection"*, with *"Pattern is closer to {condition}. See a dermatologist; don't start antifungal treatment on this result."* underneath. The right side reads **Fungal Evidence: LOW** instead of a percentage, and there is no cure-plan tab.
   * **Disclosure strips** under the header, shown only when they apply:
     * *Body site:* "chest / back / abdomen. Tinea Pedis was down-weighted because it does not occur there."
     * *Photo warnings overridden:* "Screened despite photo warnings: washed out…".
4. **Gate Rejection / Recapture States (`NON_SKIN` & `NEEDS_CLOSEUP`):**
   * Clear explanation of why fungal diagnosis was halted (`NON_SKIN`) or paused (`NEEDS_CLOSEUP`).
   * Visual 3-point framing correction checklist so the user knows immediately how to retake or pick the right skin photo.
   * Probability bars and cure plans are **hidden** (never shown for non-skin or low-detail inputs).
5. **Completed Diagnosis Dossier (`HEALTHY` & `INFECTED`):**
   * Clean underline tab bar inside the dossier:
     * **Tab A: `Diagnosis & Probabilities`**
       * Clinical Screening Guidance paragraph + KOH microscopy note.
       * Interactive probability distribution panel (expanded by default when `INFECTED`, toggleable when `HEALTHY`) showing all 6 candidate classes sorted by probability with crisp horizontal meter bars.
     * **Tab B: `Recommended Cure Plan`** *(enabled & surfaced prominently when `INFECTED`)*
       * Expected Total Duration callout bar.
       * **Ordered Treatment Sequence (`Step 1 -> 4`):** Numbered vertical timeline rail with phase title, step duration pill, and concise clinical instruction.
       * **Structured 2-Column Regimen Grid:**
         * `Topical Ointments & Washes`
         * `Oral Pills` (with amber `Physician / Rx Required` badge)
       * `Supportive Remedies & Hygiene` checklist (including explicit warning against OTC topical steroids).
       * Clinical disclaimer footer.
       * **Provenance (M5 and later):**
         * An attributed *"About this condition"* box (live MedlinePlus summary, source link, retrieval date).
         * A plain note that medicines, doses and schedules are **curated by the project team**.
         * Under each medication box, an *"Official drug information · MedlinePlus"* row of links (e.g. *Clotrimazole Topical ↗*).
       * **Patient-notes highlights:** amber banner listing ticked notes with match counts; matching plan lines are ringed in amber and tagged (e.g. `⚠ LIVER DISEASE`).
   * **Compact Telemetry Footer:** Single `11px` mono strip (`Forward Pass: 184 ms · Device: AMD Ryzen Host CPU · Model: tinyclip-vit-dinov2-derm-v2.0`).

### 4.3 Audit Log, Settings & Authentication Views
* **Audit Log View / Drawer:** Clean tabular clinical ledger (`Timestamp`, `Classification`, `Verdict`, `Confidence %`) with refresh trigger.
  * `NON_FUNGAL` rows read *"Non-fungal lesion (see a dermatologist)"* with `—` instead of a confidence.
  * A red **Clear all** action (shown only when records exist) opens an inline confirmation strip: *"Delete all N records permanently? This can't be undone."* with **Delete all** / **Cancel**.
* **Upload Dropzone (capture quality):** after a photo is chosen, an amber *"Please retake this photo"* box lists each failed check (too small, too dark, washed out, blurry) with a specific hint. The main **Run Clinical Screening** button stays held, and a secondary **Run screening anyway** button lets the user proceed knowingly. Below the dropzone, an optional **Patient Notes** checkbox panel.
* **Workspace Settings:**
  * `Clinical Profile` summary grid (`Email`, `Name`, `Completed Screenings`).
  * `Appearance` visual swatch cards showing live mini-wireframe previews for **Clinical Daylight** and **Dermatoscope Dark**.
  * `Security` password update form (`Argon2id` indicator).
* **Authentication Modal:** Crisp framed modal with segmented mode tabs (`Sign In` | `Create Account` | `Recover Password`), accessible contrast across both themes, an inline `dev_reset_token` banner shown only in development builds, client-side password-policy feedback, and an "I already have a reset token" link for production, where the token comes from the server log.
  * Every password field (sign-in, register, reset, and the Settings change form) has an **eye button** to show or hide the text. It starts hidden, and autocorrect and spell-check are off while shown.
  * With email delivery configured: after sign-up, a "we emailed a confirmation link" message and a **Resend confirmation email** action. Emailed `/?verify=` and `/?reset=` links are handled on load, and the token is removed from the address bar.

---

## 5. Implementation Mapping (Post-Approval Scope)

Once approved by the user, implementation will touch only frontend presentation & styling files while preserving all verified backend API contracts:
* [frontend/index.html](file:///d:/Mini_project%205th%20sem/frontend/index.html) & [frontend/tailwind.config.js](file:///d:/Mini_project%205th%20sem/frontend/tailwind.config.js) & [frontend/src/index.css](file:///d:/Mini_project%205th%20sem/frontend/src/index.css)
* [frontend/src/components/Navbar.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/Navbar.tsx)
* [frontend/src/components/Dropzone.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/Dropzone.tsx)
* [frontend/src/components/DiagnosticCard.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/DiagnosticCard.tsx)
* [frontend/src/components/HistoryDrawer.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/HistoryDrawer.tsx)
* [frontend/src/components/AuthModal.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/components/AuthModal.tsx)
* [frontend/src/App.tsx](file:///d:/Mini_project%205th%20sem/frontend/src/App.tsx)
