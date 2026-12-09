"""Deterministic readiness verifier for the Northwind Freight FDE capstone."""

from __future__ import annotations

from decimal import Decimal
from fde_06_3.schemas import (
    CapstoneDeliverableArtifact,
    CapstoneReadinessReport,
    CapstoneRunInput,
)

REQUIRED_PILLARS = {
    "discovery_brief",
    "integrations_connector",
    "governance_and_audit",
    "observability_runbook",
    "operator_adoption_guide",
    "roi_tco_model",
}


def evaluate_capstone_readiness(run_input: CapstoneRunInput) -> CapstoneReadinessReport:
    """Evaluate all capstone pillars, artifact completeness, and economic viability."""
    cfg = run_input.config
    artifacts: list[CapstoneDeliverableArtifact] = run_input.artifacts

    artifact_ids = [a.artifact_id for a in artifacts]
    if len(artifact_ids) != len(set(artifact_ids)):
        raise ValueError("Duplicate artifact_id values are not allowed")

    blockers: list[str] = []

    if not cfg.discovery_brief_ready:
        blockers.append("Discovery brief and pilot scope gate is not ready")
    if not cfg.integrations_and_governance_ready:
        blockers.append("Integrations, data residency, PII/audit, or AI Act gate is not ready")
    if not cfg.observability_and_runbook_ready:
        blockers.append("Tracing, alerts, and incident rollback runbook gate is not ready")
    if not cfg.champion_rollout_ready:
        blockers.append("Champion cohort rollout and operator enablement gate is not ready")
    if not cfg.economically_viable or cfg.horizon_net_benefit_usd <= Decimal("0"):
        blockers.append("Business case is not economically viable over the modeled horizon")

    present_pillars = {a.pillar for a in artifacts}
    missing_pillars = sorted(REQUIRED_PILLARS - present_pillars)
    if missing_pillars:
        blockers.append(f"Missing capstone deliverable pillar(s): {', '.join(missing_pillars)}")

    unverified = [a.artifact_id for a in artifacts if not a.verified]
    if unverified:
        blockers.append(f"Unverified artifact(s): {', '.join(unverified)}")

    verified_count = sum(1 for a in artifacts if a.verified)

    return CapstoneReadinessReport(
        customer_name=cfg.customer_name,
        solution_name=cfg.solution_name,
        ready_for_handoff=len(blockers) == 0,
        verified_artifact_count=verified_count,
        total_artifact_count=len(artifacts),
        blockers=blockers,
    )
