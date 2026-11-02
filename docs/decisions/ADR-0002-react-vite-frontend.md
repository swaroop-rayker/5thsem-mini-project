# ADR-0002: Selection of React + TypeScript + Vite for Frontend Application

**Date:** 2026-11-02  
**Status:** Accepted  

---

## 1. Context & Problem Statement
The user requirements explicitly mandate a polished, non-generic frontend UI that provides:
1. Drag-and-drop skin image uploading with instantaneous client-side previews.
2. Synchronous diagnosis triggering with responsive loading states.
3. Clean medical verdict presentation with interactive probability disclosure bars.
4. Settings page supporting profile management, security, and appearance themes (Dark, Light, Clinical High-Contrast).
5. Strict prohibition of generic AI dashboard templates or cookie-cutter SaaS themes.

## 2. Decision
Adopt **React 18 + TypeScript + Vite + Tailwind CSS + Lucide Icons**.

Implementation details:
* Build tool: Vite for near-instant Hot Module Replacement (<50ms) and optimized production rollup bundles.
* Strict TypeScript: `"strict": true` and `"noImplicitAny": true`.
* Custom clinical utility design tokens (Deep Slate `#0f172a`, Clinical Teal `#0d9488`, Alert Amber `#d97706`, Healthy Emerald `#059669`).
* Zero off-the-shelf monolithic component libraries (e.g. no standard Bootstrap themes or canned Material UI templates).

## 3. Alternatives Considered
* **Server-Rendered Jinja2 Templates (with HTML/CSS):**
  * *Pros:* No Node.js build step needed.
  * *Cons:* Full-page reloads disrupt smooth image inspection and probability toggling; clunky client-side file upload previews; fails the requirement for a modern, polished application.
* **Svelte / SvelteKit:**
  * *Pros:* Minimal runtime bundle size.
  * *Cons:* Smaller ecosystem for specialized medical visualization components; less familiar to standard VTU university evaluators during project defense.

## 4. Consequences
* **Positive:**
  * Highly responsive, reactive user experience with instantaneous client-side image validation.
  * Full type synchronization between backend Pydantic models and frontend TypeScript DTOs.
  * Modular component architecture enabling high maintainability.
* **Negative:**
  * Requires a separate Node.js build stage in Docker (addressed cleanly via Docker multi-stage builds serving static assets through Nginx).

