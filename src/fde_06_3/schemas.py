"""Strict Pydantic v2 schemas for Northwind Freight FDE capstone delivery verification."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

DeliverablePillar = Literal[
    "discovery_brief",
    "integrations_connector",
    "governance_and_audit",
    "observability_runbook",
    "operator_adoption_guide",
    "roi_tco_model",
]


def _require_non_blank(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be blank")
    return cleaned


class CapstoneDeliveryConfig(BaseModel):
    """Pillar readiness gates across the Northwind Freight solution."""

    model_config = ConfigDict(extra="forbid", strict=True)

    customer_name: str = Field(min_length=1)
    solution_name: str = Field(min_length=1)
    discovery_brief_ready: bool
    integrations_and_governance_ready: bool
    observability_and_runbook_ready: bool
    champion_rollout_ready: bool
    economically_viable: bool
    horizon_net_benefit_usd: Decimal

    @field_validator("customer_name", "solution_name")
    @classmethod
    def _validate_names(cls, value: str, info) -> str:
        return _require_non_blank(value, info.field_name)

    @field_validator("horizon_net_benefit_usd")
    @classmethod
    def _validate_net_benefit(cls, value: Decimal) -> Decimal:
        if isinstance(value, bool) or not isinstance(value, Decimal) or not value.is_finite():
            raise ValueError("horizon_net_benefit_usd must be a finite Decimal")
        return value


class CapstoneDeliverableArtifact(BaseModel):
    """Named deliverable artifact linked to a capstone pillar."""

    model_config = ConfigDict(extra="forbid", strict=True)

    artifact_id: str = Field(min_length=1)
    pillar: DeliverablePillar
    path_or_ref: str = Field(min_length=1)
    verified: bool = False

    @field_validator("artifact_id", "path_or_ref")
    @classmethod
    def _validate_strings(cls, value: str, info) -> str:
        return _require_non_blank(value, info.field_name)


class CapstoneRunInput(BaseModel):
    """Combined delivery config and artifact checklist for capstone evaluation."""

    model_config = ConfigDict(extra="forbid", strict=True)

    config: CapstoneDeliveryConfig
    artifacts: list[CapstoneDeliverableArtifact] = Field(min_length=1)


class CapstoneReadinessReport(BaseModel):
    """Final capstone readiness outcome and itemized blockers."""

    model_config = ConfigDict(extra="forbid", strict=True)

    customer_name: str = Field(min_length=1)
    solution_name: str = Field(min_length=1)
    ready_for_handoff: bool
    verified_artifact_count: int = Field(ge=0)
    total_artifact_count: int = Field(ge=0)
    blockers: list[str] = Field(default_factory=list)
