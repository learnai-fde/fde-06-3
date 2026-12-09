"""Strict Pydantic v2 schemas for Northwind Freight FDE capstone verification."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DeliverablePillar = Literal[
    "discovery_brief",
    "integrations_connector",
    "governance_and_audit",
    "observability_runbook",
    "operator_adoption_guide",
    "roi_tco_model",
]


def _non_blank(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be blank")
    return cleaned


class CapstoneDeliveryConfig(BaseModel):
    """Readiness booleans are owner attestations, not independently proven controls."""

    model_config = ConfigDict(extra="forbid", strict=True)

    customer_name: str = Field(min_length=1)
    solution_name: str = Field(min_length=1)
    discovery_brief_ready: bool
    integrations_and_governance_ready: bool
    observability_and_runbook_ready: bool
    champion_rollout_ready: bool
    economically_viable: bool
    horizon_net_benefit_usd: Decimal
    verification_max_age_days: int = Field(default=90, ge=1)

    @field_validator("customer_name", "solution_name")
    @classmethod
    def validate_names(cls, value: str, info) -> str:
        return _non_blank(value, info.field_name)

    @field_validator("horizon_net_benefit_usd")
    @classmethod
    def validate_net_benefit(cls, value: Decimal) -> Decimal:
        if isinstance(value, bool) or not isinstance(value, Decimal) or not value.is_finite():
            raise ValueError("horizon_net_benefit_usd must be a finite Decimal")
        return value

    @model_validator(mode="after")
    def validate_economic_attestation(self) -> "CapstoneDeliveryConfig":
        if self.economically_viable != (self.horizon_net_benefit_usd > Decimal("0")):
            raise ValueError(
                "economically_viable must match whether horizon_net_benefit_usd is positive"
            )
        return self


class CapstoneDeliverableArtifact(BaseModel):
    """Artifact reference with attributable verification evidence."""

    model_config = ConfigDict(extra="forbid", strict=True)

    artifact_id: str = Field(min_length=1)
    pillar: DeliverablePillar
    path_or_ref: str = Field(min_length=1)
    verified: bool = False
    verified_by: str | None = None
    verified_at: datetime | None = None
    evidence_ref: str | None = None

    @field_validator("artifact_id", "path_or_ref", "verified_by", "evidence_ref")
    @classmethod
    def validate_strings(cls, value: str | None, info):
        return None if value is None else _non_blank(value, info.field_name)

    @field_validator("verified_at")
    @classmethod
    def validate_timestamp(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("verified_at must be timezone-aware")
        return value

    @model_validator(mode="after")
    def validate_evidence(self) -> "CapstoneDeliverableArtifact":
        evidence = (self.verified_by, self.verified_at, self.evidence_ref)
        if self.verified and any(item is None for item in evidence):
            raise ValueError(
                "verified artifacts require verified_by, timezone-aware verified_at, and evidence_ref"
            )
        if not self.verified and any(item is not None for item in evidence):
            raise ValueError("unverified artifacts must not claim verification evidence")
        return self


class CapstoneRunInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    config: CapstoneDeliveryConfig
    artifacts: list[CapstoneDeliverableArtifact] = Field(min_length=1)
    evaluated_at: datetime

    @field_validator("evaluated_at")
    @classmethod
    def validate_evaluated_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("evaluated_at must be timezone-aware")
        return value


class CapstoneReadinessReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    customer_name: str = Field(min_length=1)
    solution_name: str = Field(min_length=1)
    ready_for_handoff: bool
    evaluated_at: datetime
    out_of_window_artifact_count: int = Field(ge=0)
    attested_artifact_count: int = Field(ge=0)
    verified_artifact_count: int = Field(ge=0)
    total_artifact_count: int = Field(ge=1)
    verified_pillar_count: int = Field(ge=0)
    required_pillar_count: int = Field(ge=1)
    blockers: list[str] = Field(default_factory=list)

    @field_validator("customer_name", "solution_name")
    @classmethod
    def validate_names(cls, value: str, info) -> str:
        return _non_blank(value, info.field_name)

    @field_validator("evaluated_at")
    @classmethod
    def validate_report_timestamp(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("evaluated_at must be timezone-aware")
        return value

    @field_validator("blockers")
    @classmethod
    def validate_blockers(cls, values: list[str]) -> list[str]:
        cleaned = [_non_blank(item, "blocker") for item in values]
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("blockers must be unique")
        return cleaned

    @model_validator(mode="after")
    def validate_consistency(self) -> "CapstoneReadinessReport":
        if self.out_of_window_artifact_count > self.attested_artifact_count:
            raise ValueError("out_of_window_artifact_count cannot exceed attested_artifact_count")
        if self.verified_artifact_count > self.attested_artifact_count:
            raise ValueError("verified_artifact_count cannot exceed attested_artifact_count")
        if self.attested_artifact_count > self.total_artifact_count:
            raise ValueError("attested_artifact_count cannot exceed total_artifact_count")
        if self.verified_artifact_count != (
            self.attested_artifact_count - self.out_of_window_artifact_count
        ):
            raise ValueError(
                "verified_artifact_count must equal attested_artifact_count minus out_of_window_artifact_count"
            )
        if self.verified_pillar_count > self.required_pillar_count:
            raise ValueError("verified_pillar_count cannot exceed required_pillar_count")
        if self.verified_pillar_count > self.verified_artifact_count:
            raise ValueError("verified_pillar_count cannot exceed verified_artifact_count")
        if self.ready_for_handoff and self.out_of_window_artifact_count:
            raise ValueError("ready report cannot contain out-of-window artifacts")
        if self.ready_for_handoff and self.blockers:
            raise ValueError("ready report cannot contain blockers")
        if not self.ready_for_handoff and not self.blockers:
            raise ValueError("blocked report must contain at least one blocker")
        if self.ready_for_handoff and (
            self.verified_artifact_count != self.total_artifact_count
            or self.verified_pillar_count != self.required_pillar_count
        ):
            raise ValueError("ready report requires all artifacts and required pillars verified")
        return self
