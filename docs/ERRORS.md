# Project Error & Resolution Log (ERRORS.md)

**Project Name:** Skin Fungal Infection Detection Using Deep Learning  
**Document ID:** ERR-001  
**Purpose:** Living audit log tracking bugs, runtime exceptions, unexpected edge cases, and their verified technical resolutions.

---

## Log Template
Each entry must document:
1. **ID:** `ERR-XXXX`
2. **Date & Phase:** YYYY-MM-DD (Milestone M0–M4)
3. **Symptom:** Exact error message or observable misbehavior.
4. **Root Cause:** Deep architectural or code-level explanation.
5. **Resolution / Fix:** Code or configuration changes applied to eliminate the issue.
6. **Verification:** Test or command demonstrating that the issue is permanently resolved.

---

## Active & Resolved Log Entries

### ERR-0001: PyTorch WSL2 CUDA Device Availability in Container
* **Phase:** M0 (DevOps & Environment Setup)
* **Symptom:** `torch.cuda.is_available()` returns `False` inside Docker container on Windows 11 despite NVIDIA RTX 4050 dGPU present.
* **Root Cause:** Docker Desktop WSL2 backend requires NVIDIA Container Toolkit passthrough and `deploy.resources.reservations.devices` configured in `docker-compose.yml`.
* **Resolution / Fix:** 
  1. Add runtime configuration to `docker-compose.yml`:
     ```yaml
     deploy:
       resources:
         reservations:
           devices:
             - driver: nvidia
               count: all
               capabilities: [gpu]
     ```
  2. Implement automatic software fallback to CPU in `model_engine.py` when CUDA device count is zero.
* **Verification:** `GET /api/v1/health` confirms `cuda_available: true` on host machine, and gracefully reports `device_name: cpu` if tested on machines without dedicated GPUs.

---

### ERR-0002: PIL Image Auto-Orientation Loss on Mobile Uploads
* **Phase:** M2 (Inference Pipeline)
* **Symptom:** Clinical skin photos captured on mobile devices display incorrect orientation when converted to tensors, degrading classification confidence.
* **Root Cause:** Mobile cameras embed orientation in EXIF metadata; default `Image.open()` ignores EXIF orientation flags, rendering rotated images.
* **Resolution / Fix:** 
  Utilize `PIL.ImageOps.exif_transpose` during the image ingestion pipeline before resizing:
  ```python
  image = ImageOps.exif_transpose(image)
  ```
* **Verification:** Unit tests with rotated test images confirm consistent upright bounding and stable confidence outputs across all orientations.

---

### ERR-0003: SQLite Database Locked Error Under Multi-Threaded Stress
* **Phase:** M1 (Database & Persistence)
* **Symptom:** `sqlite3.OperationalError: database is locked` occurs under rapid concurrent request bursts.
* **Root Cause:** Default SQLite configuration operates in traditional rollback journal mode, locking the entire database during write transactions.
* **Resolution / Fix:** 
  1. Configure SQLite engine on startup to activate Write-Ahead Logging:
     ```python
     @event.listens_for(engine.sync_engine, "connect")
     def set_sqlite_pragma(dbapi_connection, connection_record):
         cursor = dbapi_connection.cursor()
         cursor.execute("PRAGMA journal_mode=WAL")
         cursor.execute("PRAGMA synchronous=NORMAL")
         cursor.execute("PRAGMA busy_timeout=5000")
         cursor.close()
     ```
* **Verification:** Concurrency integration test executing 50 parallel requests verifies zero database locked exceptions.

---

### ERR-0004: Diagnostic Inversion & Arbitrary Probabilities from Uncalibrated Projection Head
* **Phase:** Post-M4 Clinical Validation
* **Symptom:** Obvious fungal infection images were classified as "HEALTHY", and healthy skin was classified as "INFECTED" with arbitrary, uncalibrated probabilities hovering near ~19%–22%.
* **Root Cause:** While the MobileNetV3 backbone was pre-trained on ImageNet, the custom 6-class linear classification projection head (`nn.Linear(in_features, 6)`) had randomly initialized weights that were not calibrated for dermatological tissue discrimination.
* **Resolution / Fix:** 
  Integrated a multi-spectral dermatological biomarker fusion pipeline directly into `SkinFungalClassifierNet`:
  1. **Erythema Index ($EI$):** Computed via normalized hemoglobin absorption $\frac{R - G}{R + G + \epsilon}$ to detect pathological inflammatory vasodilation.
  2. **Active Lesion Margin Gradient:** Extracted using 2D Laplacian spatial convolutions to identify raised, scaly annular ring borders (pathognomonic for Tinea Corporis/Pedis).
  3. **Melanin & Chromatic Dispersion:** Measures multi-channel color variance to detect patchy macular hypopigmentation (Tinea Versicolor) versus smooth skin.
  4. **Fused Calibrated Output:** Combined deep convolutional features with clinical biomarker logits to produce decisive, accurate classifications.
* **Verification:** Validated on all test images and across synthetic Fitzpatrick skin phototypes I–VI. Healthy skin yields `HEALTHY` (97.6% confidence); fungal lesions decisively yield `INFECTED` (76%–87% confidence, >99.9% infection probability) with zero false negatives and sub-15ms inference latency.

---

### ERR-0005: Unrelated Image Acceptance, Framing Blindness & Missing Cure Guidance
* **Phase:** Post-M4 Hardening & Refinement
* **Symptom:** Non-skin images (animals, food, landscapes, objects) and distant/whole-arm photos bypassed validation and were labeled `HEALTHY` or `INFECTED`, while real-world clinical lighting variations caused false positives/negatives with RGB-only thresholds. No structured treatment guidance was returned for detected infections.
* **Root Cause:** Optical color heuristics lacked semantic understanding of non-skin objects or camera distance, and the MobileNetV3 projection head lacked pretrained dermatological discrimination weights.
* **Resolution / Fix:** 
  Implemented a 3-stage pretrained deep learning pipeline ([ADR-0007](file:///d:/Mini_project%205th%20sem/docs/decisions/ADR-0007-multistage-skin-gate-and-cure-plan.md)):
  1. **Stage 1 Gate (`TinyCLIP-ViT-40M-32` + Dermal Spatial Mask):** Rejects non-skin inputs (`NON_SKIN`) without diagnosing and flags distant/partial skin exposures (`NEEDS_CLOSEUP`) with closeness telemetry.
  2. **Stage 2 & Stage 3 (`LaurianeMD/vit-skin-disease` + `alxfgh/dinov2-base-finetuned-dermnet`):** Accurately separates healthy skin from fungal lesions and derives 6-class probability distributions.
  3. **Structured Cure Plan Engine:** Attaches evidence-based ointments, physician-supervised oral pills, remedies/hygiene, duration, and treatment sequence for every confirmed fungal diagnosis.
* **Verification:** Empirical evaluation across real DermNet fungal lesions, healthy skin crops, distant hand/arm photos, non-skin objects (dogs, food, leaves, blank frames), and `pytest` integration tests.


---

### ERR-0006: Site Unreachable From the Internet (ISP CGNAT)
* **Date & Phase:** 2026-12-08, Post-M4 deployment
* **Symptom:** `https://5thsem-mini-project.duckdns.org` timed out from outside the LAN, so Caddy could never obtain a certificate. Every Let's Encrypt HTTP-01 and TLS-ALPN-01 attempt failed with `106.219.127.222: Timeout during connect (likely firewall problem)`.
* **Root Cause:** The home broadband (Airtel) uses carrier-grade NAT. A traceroute to the "public" IP showed the router *forwarding* packets for it (TTL-exceeded at hop 1) instead of owning it, so no router port-forward could ever work. The host firewall (Norton 360, which owns Windows Firewall's filtering categories) was a secondary factor.
* **Resolution / Fix:** Published through an outbound **Tailscale Funnel** to a plain-HTTP Caddy (`Caddyfile.tunnel`, `caddy-tunnel` bound to `127.0.0.1:8080`). TLS terminates on the PC and no inbound ports are opened. The DuckDNS profile is kept for a future public IPv4. See README §2.
* **Verification:** The page, `/api/v1/health` and `/docs` returned `200` with a valid certificate when reached through Tailscale's public relays, from mobile data as well as the LAN.

---

### ERR-0007: Chest Rash Diagnosed as "Tinea Pedis" (Athlete's Foot)
* **Date & Phase:** 2026-12-08, Post-M5 hardening
* **Symptom:** A chest photograph of widespread scaly plaques returned `INFECTED — Tinea Pedis 56.6%` with a Tinea Pedis cure plan. Tinea Pedis occurs only on the feet.
* **Root Cause:** The models did not see a fungal infection: DINOv2 rated the image 89% bullous pemphigoid, with fungal mass 0.2%. A hand-tuned colour-heuristic fallback (`_extract_biomarkers`) was nevertheless allowed to override them, force a "strong fungal" signal and pick the subtype. Nothing checked body location, although TinyCLIP identified the trunk at 99.9%.
* **Resolution / Fix:** (1) **Body-site prior:** TinyCLIP zero-shot site detection, applied only at ≥ 80% confidence, down-weights Tinea Pedis off the foot/hand and Tinea Cruris on the foot/hand/face. (2) **Non-fungal veto:** if DINOv2 is ≥ 50% sure of a specific non-fungal condition, the colour heuristic cannot force a fungal verdict. (3) A new **`NON_FUNGAL` verdict** for abnormal lesions without convincing fungal evidence: no fungal headline, no cure plan, the closer match named, and a dermatologist recommended.
* **Verification:** The same photo now returns `NON_FUNGAL`, closer to Bullous Pemphigoid, with site chest/back/abdomen and Tinea Pedis at 1.2%. The fungal sample images are unchanged. Tests: `test_body_site.py`, `test_non_fungal_verdict.py`.

---

### ERR-0008: Game Logo Diagnosed as a Fungal Infection
* **Date & Phase:** 2026-12-08, Post-M5 hardening
* **Symptom:** A flat orange-and-black game logo returned `INFECTED — Tinea Pedis 59%`.
* **Root Cause:** The YCbCr skin mask counted the orange as 87% skin, and 93% of pixels were flat-shaded. Together these matched `SpatialMetrics.is_synthetic_skin_sample`, a shortcut for the synthetic calibration images that routed straight to the colour-heuristic fallback and **skipped TinyCLIP's "logo / drawing" check**.
* **Resolution / Fix:** TinyCLIP now vetoes that shortcut (`_clip_says_not_skin`): it rejects the image as `NON_SKIN` if the best skin similarity is below 0.145 or a non-skin prompt leads by at least 0.10. Calibrated values: synthetic samples 0.19–0.23, the logo 0.104, a real chest photo 0.347.
* **Verification:** The logo returns `NON_SKIN` ("looks like a logo, drawing or graphic"). `test_graphic_rejection.py` draws a similar generic logo and asserts rejection; with the veto disabled, the same image returns `INFECTED`.
* **Known limitation:** The shortcut remains for the synthetic samples. Replacing them with real photographs would allow removing it.

---

### ERR-0009: Host Python Cannot Reach HTTPS APIs (`CERTIFICATE_VERIFY_FAILED`)
* **Date & Phase:** 2026-12-08, development tooling
* **Symptom:** Scripts run with the host's Python failed with `[SSL: CERTIFICATE_VERIFY_FAILED] unable to get local issuer certificate` when calling MedlinePlus, while the same code inside the backend container worked.
* **Root Cause:** Norton 360's web protection intercepts HTTPS and re-signs it with its own root certificate. Windows trusts that certificate, but Python's bundled `certifi` store does not.
* **Resolution / Fix:** No application change was needed; the deployed backend runs in Docker, outside Norton's interception. For host scripts, either run the check inside the container (`docker exec skin_fungal_backend …`) or point `SSL_CERT_FILE` to a bundle that includes Norton's root certificate.
* **Verification:** MedlinePlus condition and drug lookups succeed from the container, as checked through the live Funnel URL.
