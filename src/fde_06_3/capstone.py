"""Deterministic, offline readiness verifier for the Northwind Freight capstone."""

from __future__ import annotations

from datetime import timedelta
import posixpath
from urllib.parse import urlsplit, urlunsplit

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


def _normalized_reference(value: str) -> str:
    """Normalize identity without changing case-sensitive path segments.

    URL scheme/host are case-insensitive; URL paths and local path references
    retain case. This is a duplicate-detection key, not path/URL validation.
    """
    cleaned = value.strip()
    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        return cleaned
    if parsed.scheme and parsed.netloc:
        userinfo, separator, _hostport = parsed.netloc.rpartition("@")
        authority_prefix = f"{userinfo}@" if separator else ""
        hostname = parsed.hostname
        if hostname is None:
            normalized_authority = parsed.netloc
        else:
            host = hostname.casefold()
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            try:
                port_number = parsed.port
            except ValueError:
                return cleaned
            default_port = {"http": 80, "https": 443}.get(parsed.scheme.casefold())
            port = (
                f":{port_number}"
                if port_number is not None and port_number != default_port
                else ""
            )
            normalized_authority = authority_prefix + host + port
        return urlunsplit(
            (
                parsed.scheme.casefold(),
                normalized_authority,
                parsed.path,
                parsed.query,
                parsed.fragment,
            )
        )
    return posixpath.normpath(cleaned.replace("\\", "/"))


def evaluate_capstone_readiness(run_input: CapstoneRunInput) -> CapstoneReadinessReport:
    """Evaluate owner attestations and evidence-backed artifacts.

    Rejects verification evidence that is future-dated or older than the configured
    freshness window. Does not open/hash files, validate signatures, execute connectors, inspect
    cloud regions, run load/security tests, or independently certify controls.
    """
    if not isinstance(run_input, CapstoneRunInput):
        raise TypeError("run_input must be a CapstoneRunInput")

    cfg = run_input.config
    artifacts: list[CapstoneDeliverableArtifact] = run_input.artifacts

    ids = [item.artifact_id.strip().casefold() for item in artifacts]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate artifact_id values are not allowed")

    refs = [_normalized_reference(item.path_or_ref) for item in artifacts]
    if len(refs) != len(set(refs)):
        raise ValueError("Duplicate normalized path_or_ref values are not allowed")

    evidence_refs = [
        _normalized_reference(item.evidence_ref)
        for item in artifacts
        if item.verified and item.evidence_ref is not None
    ]
    if len(evidence_refs) != len(set(evidence_refs)):
        raise ValueError("Duplicate normalized evidence_ref values are not allowed")

    blockers: list[str] = []
    gates = (
        (
            cfg.discovery_brief_ready,
            "Discovery brief and pilot scope owner attestation is not ready",
        ),
        (
            cfg.integrations_and_governance_ready,
            "Integrations, data residency, PII/audit, or AI Act owner attestation is not ready",
        ),
        (
            cfg.observability_and_runbook_ready,
            "Tracing, alerts, and incident rollback runbook owner attestation is not ready",
        ),
        (
            cfg.champion_rollout_ready,
            "Champion cohort rollout and operator enablement owner attestation is not ready",
        ),
        (
            cfg.economically_viable,
            "Business case is not economically viable over the modeled horizon",
        ),
    )
    blockers.extend(message for ready, message in gates if not ready)

    out_of_window = [
        item
        for item in artifacts
        if item.verified
        and (
            item.verified_at > run_input.evaluated_at
            or run_input.evaluated_at - item.verified_at
            > timedelta(days=cfg.verification_max_age_days)
        )
    ]
    if out_of_window:
        blockers.append(
            "Verification evidence outside the allowed freshness window: "
            + ", ".join(item.artifact_id for item in out_of_window)
        )

    verified_pillars = {
        item.pillar
        for item in artifacts
        if item.verified and item not in out_of_window
    }
    missing = sorted(REQUIRED_PILLARS - verified_pillars)
    if missing:
        blockers.append("Missing verified deliverable pillar(s): " + ", ".join(missing))

    unverified = [
        item.artifact_id
        for item in artifacts
        if not item.verified or item in out_of_window
    ]
    if unverified:
        blockers.append("Unverified artifact(s): " + ", ".join(unverified))

    return CapstoneReadinessReport(
        customer_name=cfg.customer_name,
        solution_name=cfg.solution_name,
        ready_for_handoff=not blockers,
        evaluated_at=run_input.evaluated_at,
        out_of_window_artifact_count=len(out_of_window),
        attested_artifact_count=sum(item.verified for item in artifacts),
        verified_artifact_count=sum(
            item.verified and item not in out_of_window for item in artifacts
        ),
        total_artifact_count=len(artifacts),
        verified_pillar_count=len(verified_pillars & REQUIRED_PILLARS),
        required_pillar_count=len(REQUIRED_PILLARS),
        blockers=blockers,
    )
