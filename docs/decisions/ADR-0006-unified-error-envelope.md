# ADR-0006: Unified Typed Application Error Envelope Pattern

**Date:** 2026-11-02  
**Status:** Accepted  

---

## 1. Context & Problem Statement
A common failure mode in academic software projects is inconsistent error handling—raw stack traces leaking into client views, varied JSON error shapes across different routes, and generic HTTP 500 statuses for client-induced input errors. The project requires clean exception handling, typed domain errors, and graceful degradation.

## 2. Decision
Implement a **Unified Typed Error Envelope Pattern** across the entire backend and frontend boundaries.

Key implementation rules:
1. **Domain Exception Hierarchy:** Define a base `AppError(Exception)` class from which all business exceptions inherit:
   * `ValidationError(AppError)` (HTTP 422)
   * `AuthenticationError(AppError)` (HTTP 401)
   * `NotFoundError(AppError)` (HTTP 404)
   * `InferenceError(AppError)` (HTTP 502 / 503)
2. **Centralized Interceptor:** Register global FastAPI exception handlers for `AppError`, Pydantic's `RequestValidationError`, and unexpected `Exception` classes.
3. **Canonical JSON Error Shape:** Every error returned by the API adheres strictly to:
   ```json
   {
     "success": false,
     "error": {
       "code": "TYPED_ERROR_ENUM",
       "message": "Human-readable explanation.",
       "details": {},
       "timestamp": "ISO-8601 UTC string"
     }
   }
   ```
4. **Client-Side Boundary:** Frontend uses a unified API client wrapper that extracts `error.message` and `error.code` to trigger user-friendly banner notifications or inline field alerts without crashing the UI.

## 3. Alternatives Considered
* **FastAPI Default Error Format (`{"detail": ...}`):**
  * *Pros:* Zero custom code.
  * *Cons:* Inconsistent schema between validation errors (array of objects) and standard `HTTPException` (string or dict); poor client parsing ergonomics.
* **Returning Raw Python Tracebacks in JSON:**
  * *Pros:* Quick debugging during local development.
  * *Cons:* Severe security risk; unprofessional presentation during university evaluations.

## 4. Consequences
* **Positive:**
  * 100% predictable error structure across all endpoints.
  * Eliminates unhandled 500 internal server error crashes in the browser.
  * Client easily differentiates actionable user errors (e.g. invalid file format) from operational failures (e.g. model inference timeout).
* **Negative:**
  * Requires explicit domain exception mapping across all service classes.

