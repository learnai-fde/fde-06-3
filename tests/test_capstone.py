"""Tests for Northwind Freight end-to-end FDE capstone readiness verification."""

from __future__ import annotations

from decimal import Decimal
import pytest
from pydantic import ValidationError

from fde_06_3.capstone import evaluate_capstone_readiness
from fde_06_3.schemas import (
    CapstoneDeliverableArtifact,
    CapstoneDeliveryConfig,
    CapstoneRunInput,
)


def _all_artifacts() -> list[CapstoneDeliverableArtifact]:
    return [
        CapstoneDeliverableArtifact(
            artifact_id="art-disc",
            pillar="discovery_brief",
            path_or_ref="docs/northwind_discovery_brief.md",
            verified=True,
        ),
        CapstoneDeliverableArtifact(
            artifact_id="art-int",
            pillar="integrations_connector",
            path_or_ref="learnai-fde/fde-05-2",
            verified=True,
        ),
        CapstoneDeliverableArtifact(
            artifact_id="art-gov",
            pillar="governance_and_audit",
            path_or_ref="learnai-fde/fde-05-3",
            verified=True,
        ),
        CapstoneDeliverableArtifact(
            artifact_id="art-obs",
            pillar="observability_runbook",
            path_or_ref="learnai-fde/fde-05-4",
            verified=True,
        ),
        CapstoneDeliverableArtifact(
            artifact_id="art-adopt",
            pillar="operator_adoption_guide",
            path_or_ref="learnai-fde/fde-06-1",
            verified=True,
        ),
        CapstoneDeliverableArtifact(
            artifact_id="art-roi",
            pillar="roi_tco_model",
            path_or_ref="learnai-fde/fde-06-2",
            verified=True,
        ),
    ]


def _ready_config() -> CapstoneDeliveryConfig:
    return CapstoneDeliveryConfig(
        customer_name="Northwind Freight & Logistics",
        solution_name="Shipping Exception Triage Copilot",
        discovery_brief_ready=True,
        integrations_and_governance_ready=True,
        observability_and_runbook_ready=True,
        champion_rollout_ready=True,
        economically_viable=True,
        horizon_net_benefit_usd=Decimal("233112.00"),
    )


def test_approves_complete_verified_northwind_capstone() -> None:
    report = evaluate_capstone_readiness(
        CapstoneRunInput(config=_ready_config(), artifacts=_all_artifacts())
    )
    assert report.ready_for_handoff is True
    assert report.blockers == []
    assert report.verified_artifact_count == 6
    assert report.total_artifact_count == 6


def test_blocks_when_pillar_not_ready_or_artifact_unverified() -> None:
    cfg = _ready_config().model_copy(update={"champion_rollout_ready": False})
    artifacts = _all_artifacts()
    artifacts[-1] = artifacts[-1].model_copy(update={"verified": False})

    report = evaluate_capstone_readiness(CapstoneRunInput(config=cfg, artifacts=artifacts))
    assert report.ready_for_handoff is False
    assert report.verified_artifact_count == 5
    assert len(report.blockers) == 2


def test_rejects_duplicate_artifact_ids() -&gt; None:
    dup = _all_artifacts()
    dup[1] = dup[0].model_copy()
    with pytest.raises(ValueError, match="Duplicate artifact_id"):
        evaluate_capstone_readiness(CapstoneRunInput(config=_ready_config(), artifacts=dup))


def test_rejects_extra_fields_on_delivery_config() -&gt; None:
    with pytest.raises(ValidationError):
        CapstoneDeliveryConfig(
            customer_name="Northwind",
            solution_name="Copilot",
            discovery_brief_ready=True,
            integrations_and_governance_ready=True,
            observability_and_runbook_ready=True,
            champion_rollout_ready=True,
            economically_viable=True,
            horizon_net_benefit_usd=Decimal("100.00"),
            extra_field="invalid",  # type: ignore[call-arg]
        )
