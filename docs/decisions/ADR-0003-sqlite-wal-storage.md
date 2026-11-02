# ADR-0003: Selection of SQLite with Write-Ahead Logging (WAL) Mode

**Date:** 2026-11-02  
**Status:** Accepted  

---

## 1. Context & Problem Statement
The application requires persistent storage for user credentials, password recovery tokens, and diagnostic audit logs. The application must run on a developer laptop (16 GB RAM, Windows 11 with WSL2, Docker Desktop) alongside PyTorch model memory and Docker containers. The budget is strictly free tier, and startup/shutdown must be controlled by a single Docker command.

## 2. Decision
Adopt **SQLite 3 with Write-Ahead Logging (WAL) Mode**, accessed through **SQLAlchemy 2.0 (Asyncio)** and `aiosqlite`.

Key configurations:
* Database file stored on a persistent Docker named volume (`skin_fungal_data`).
* WAL mode enabled (`PRAGMA journal_mode=WAL;`), permitting concurrent readers alongside an active writer without table locking.
* Foreign keys strictly enforced (`PRAGMA foreign_keys=ON;`).
* Managed schema migrations via **Alembic**.

## 3. Alternatives Considered
* **PostgreSQL (Containerized):**
  * *Pros:* Native concurrent write scalability and enterprise reputation.
  * *Cons:* Requires an independent background container consuming 150 MB–250 MB idle RAM; adds extra network hops and healthcheck dependencies during single-command startup.
* **In-Memory Storage / Flat JSON Files:**
  * *Pros:* Trivial setup.
  * *Cons:* Non-transactional, risk of data corruption, non-compliant with standard relational database mini-project requirements.

## 4. Consequences
* **Positive:**
  * Zero memory and CPU footprint when idle.
  * Sub-millisecond local disk queries (zero network hop latency).
  * Simple, atomic backup (single `.sqlite3` file).
  * Layered ORM design ensures that switching to PostgreSQL requires only updating the `DATABASE_URL` connection string.
* **Negative:**
  * Single-writer concurrency limit (entirely acceptable for a single-user local clinic workflow and academic demonstration).

