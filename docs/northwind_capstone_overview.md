# Northwind Freight Exception Triage Copilot: Capstone Delivery Overview

## 1. End-to-End Architecture Summary
- **Discovery & Scope (`05.1`):** Targets high-volume shipment exception triage while keeping upstream ERP/carrier rule fixes and autonomous financial/customs release actions out of scope for phase one.
- **Integrations & Governance (`05.2`, `05.3`):** Verifies signed warehouse webhook envelopes, maps SSO groups to RBAC scopes, enforces regional inference/storage residency, redacts PII before logging/inference, persists append-only audit records, and tracks post-July 2026 EU AI Act (`Regulation (EU) 2026/1744`) milestones.
- **Observability & Runbooks (`05.4`):** Separates root request spans from child/model spans, alerts above minimum request volume on error/fallback/P95/citation thresholds, and pairs incident templates with approval- and health-checked routing controls.
- **Adoption & ROI (`06.1`, `06.2`):** Gates expansion on a complete champion observation window, weekly active coverage, non-abstained draft acceptance, resolved high/critical feedback, and champion sign-off, backed by exact `Decimal` TCO/ROI and sensitivity modeling.

## 2. Walkthrough Highlights by Stakeholder
- **VP of Engineering (5 min):** Strict Pydantic v2 contracts, fail-closed auth/residency/audit/routing guards, `pytest` + GitHub Actions CI, and rollback runbooks.
- **Ops Lead (5 min):** Dispatcher workflow speed, inline SOP/tariff citations, clear abstention escalation, champion feedback closure, and net time/rework savings.
