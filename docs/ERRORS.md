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

