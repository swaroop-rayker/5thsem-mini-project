# ADR-0001: Selection of FastAPI for Backend Application Gateway

**Date:** 2026-11-02  
**Status:** Accepted  

---

## 1. Context & Problem Statement
The application requires an asynchronous Python backend capable of serving REST endpoints, decoding binary image uploads, managing authentication tokens, and dispatching multi-dimensional tensors to a PyTorch deep learning model with minimal latency overhead. The p95 response time target is under 300 ms.

## 2. Decision
Adopt **FastAPI** (Python 3.11+) backed by **Uvicorn** (ASGI).

Key components:
* Strict data validation through Pydantic v2 models.
* Native async handlers for I/O operations (database queries and disk I/O) while maintaining threadpool dispatch for CPU/GPU tensor inference.
* Automated OpenAPI/Swagger documentation generation for API contract verification.

## 3. Alternatives Considered
* **Flask (WSGI):**
  * *Pros:* Simple and ubiquitous in basic student tutorials.
  * *Cons:* Synchronous request handling; requires multiple third-party extensions for validation (`marshmallow`), OpenAPI documentation (`flasgger`), and JWT authentication; slower serialization of JSON payloads.
* **Django + Django REST Framework:**
  * *Pros:* Batteries-included authentication, admin dashboard, and ORM.
  * *Cons:* Heavy memory footprint (>150MB baseline idle); rigid ORM patterns that complicate lightweight tensor processing; slow startup times inside Docker containers.

## 4. Consequences
* **Positive:**
  * Sub-millisecond routing overhead.
  * Compile-time and runtime type safety enforced with `mypy --strict`.
  * Seamless streaming of `UploadFile` buffers directly into PIL image rasters without temporary disk writes.
* **Negative:**
  * Requires discipline when writing async route handlers to prevent blocking the async event loop with heavy PyTorch matrix multiplications (mitigated by offloading inference to threadpools or synchronous inference service methods).

