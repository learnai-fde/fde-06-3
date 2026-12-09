# Northwind Freight Exception Triage Copilot: Capstone Delivery Overview

## 1. End-to-End Architecture Summary
- **Discovery & Scope (`05.1`):** Targets high-volume shipment exception triage while keeping upstream ERP/carrier rule fixes and autonomous financial/customs release actions out of scope for phase one.
- **Integrations & Governance (`05.2`, `05.3`):** Covers signed webhook verification, SSO-to-RBAC mapping, regional residency, PII redaction, append-only audit records, and applicable AI Act requirements.
- **Observability & Runbooks (`05.4`):** Separates root request spans from child/model spans, defines error/fallback/P95/citation alerts, and pairs incident procedures with rollback controls.
- **Adoption & ROI (`06.1`, `06.2`):** Uses champion observation windows, weekly active coverage, draft acceptance, feedback closure, and Decimal-based TCO/ROI analysis.

## 2. Readiness Evaluator: What It Does and Does Not Prove
The evaluator checks owner attestations, six required deliverable pillars, unique artifact IDs, unique deliverable references, unique evidence references, and attributable verification metadata. `attested_artifact_count` counts all owner-attested artifacts. `verified_artifact_count` counts attested artifacts with fresh evidence. Evidence must be timezone-aware, not future-dated, and no older than the configured freshness window (90 days by default).

The evaluator does **not** open or hash referenced files, validate signatures, execute connectors, inspect cloud regions, run load/security tests, or independently prove controls. The caller supplies the evaluation timestamp, so trusted time is not established. A green offline report is a packaging/readiness check, not production certification or customer acceptance.

## 3. Economic Gate
`horizon_net_benefit_usd` is the modeled horizon net benefit from Module 06.2. The `economically_viable` attestation must agree with whether that value is positive. This evaluator checks consistency; it does not recompute ROI/TCO.

## 4. Stakeholder Walkthrough
- **VP of Engineering:** Strict Pydantic v2 contracts, documented governance controls, automated tests, and rollback runbooks.
- **Ops Lead:** Dispatcher workflow, citations, abstention escalation, champion feedback closure, and net time/rework savings.
