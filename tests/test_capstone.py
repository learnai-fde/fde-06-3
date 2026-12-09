"""Tests for Northwind Freight end-to-end capstone readiness verification."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from pydantic import ValidationError
import pytest

from fde_06_3.capstone import evaluate_capstone_readiness
from fde_06_3.schemas import (
    CapstoneDeliverableArtifact,
    CapstoneDeliveryConfig,
    CapstoneReadinessReport,
    CapstoneRunInput,
)

EVALUATED_AT = datetime(2026, 12, 9, 4, 0, tzinfo=timezone.utc)


def artifact(artifact_id, pillar, path, verified=True, verified_at=None, evidence_ref=None):
    evidence = {}
    if verified:
        evidence = {
            "verified_by": "reviewer@example.test",
            "verified_at": verified_at or datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc),
            "evidence_ref": evidence_ref or f"evidence/{artifact_id}.md",
        }
    return CapstoneDeliverableArtifact(
        artifact_id=artifact_id,
        pillar=pillar,
        path_or_ref=path,
        verified=verified,
        **evidence,
    )


def all_artifacts():
    return [
        artifact("art-disc", "discovery_brief", "docs/discovery.md"),
        artifact("art-int", "integrations_connector", "evidence/integration.md"),
        artifact("art-gov", "governance_and_audit", "evidence/governance.md"),
        artifact("art-obs", "observability_runbook", "evidence/observability.md"),
        artifact("art-adopt", "operator_adoption_guide", "evidence/adoption.md"),
        artifact("art-roi", "roi_tco_model", "evidence/roi.md"),
    ]


def config(**overrides):
    values = dict(
        customer_name="Northwind Freight & Logistics",
        solution_name="Shipping Exception Triage Copilot",
        discovery_brief_ready=True,
        integrations_and_governance_ready=True,
        observability_and_runbook_ready=True,
        champion_rollout_ready=True,
        economically_viable=True,
        horizon_net_benefit_usd=Decimal("233112.00"),
    )
    values.update(overrides)
    return CapstoneDeliveryConfig(**values)


def run(artifacts=None, cfg=None, evaluated_at=EVALUATED_AT):
    return CapstoneRunInput(
        config=cfg or config(),
        artifacts=all_artifacts() if artifacts is None else artifacts,
        evaluated_at=evaluated_at,
    )


def report(**overrides):
    values = dict(
        customer_name="Northwind Freight",
        solution_name="Exception Triage Copilot",
        ready_for_handoff=True,
        evaluated_at=EVALUATED_AT,
        out_of_window_artifact_count=0,
        attested_artifact_count=6,
        verified_artifact_count=6,
        total_artifact_count=6,
        verified_pillar_count=6,
        required_pillar_count=6,
        blockers=[],
    )
    values.update(overrides)
    return CapstoneReadinessReport(**values)


def test_approves_complete_evidence_backed_capstone():
    result = evaluate_capstone_readiness(run())
    assert result.ready_for_handoff
    assert result.verified_artifact_count == result.total_artifact_count == 6
    assert result.verified_pillar_count == result.required_pillar_count == 6


@pytest.mark.parametrize(
    "field",
    [
        "discovery_brief_ready",
        "integrations_and_governance_ready",
        "observability_and_runbook_ready",
        "champion_rollout_ready",
    ],
)
def test_each_owner_gate_blocks_handoff(field):
    result = evaluate_capstone_readiness(run(cfg=config(**{field: False})))
    assert not result.ready_for_handoff
    assert result.blockers


@pytest.mark.parametrize("net", [Decimal("-1"), Decimal("0")])
def test_nonpositive_net_benefit_cannot_be_marked_viable(net):
    with pytest.raises(ValidationError):
        config(horizon_net_benefit_usd=net)


def test_positive_net_benefit_cannot_be_marked_not_viable():
    with pytest.raises(ValidationError):
        config(economically_viable=False)


def test_missing_required_pillar_blocks_handoff():
    result = evaluate_capstone_readiness(run(artifacts=all_artifacts()[:-1]))
    assert not result.ready_for_handoff
    assert result.verified_pillar_count == 5


def test_unverified_artifact_does_not_satisfy_pillar():
    items = all_artifacts()
    items[-1] = artifact("art-roi", "roi_tco_model", "evidence/roi.md", False)
    result = evaluate_capstone_readiness(run(artifacts=items))
    assert not result.ready_for_handoff
    assert result.verified_pillar_count == 5


def test_duplicate_artifact_ids_are_case_insensitive():
    items = all_artifacts()
    items[1] = items[1].model_copy(update={"artifact_id": "ART-DISC"})
    with pytest.raises(ValueError, match="Duplicate artifact_id"):
        evaluate_capstone_readiness(run(artifacts=items))


def test_duplicate_local_paths_are_normalized_but_case_is_preserved():
    items = all_artifacts()
    items[1] = items[1].model_copy(update={"path_or_ref": r"docs\\discovery.md"})
    with pytest.raises(ValueError, match="Duplicate normalized path_or_ref"):
        evaluate_capstone_readiness(run(artifacts=items))


def test_local_path_case_is_not_folded():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("docs/Discovery.md") != _normalized_reference(
        "docs/discovery.md"
    )


def test_url_host_is_case_insensitive_but_path_case_is_preserved():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("HTTPS://EXAMPLE.TEST/Docs/A") == _normalized_reference(
        "https://example.test/Docs/A"
    )
    assert _normalized_reference("https://example.test/Docs/A") != _normalized_reference(
        "https://example.test/docs/a"
    )


def test_url_normalization_preserves_case_sensitive_user_info():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("https://User:Pass@EXAMPLE.TEST/a") != (
        _normalized_reference("https://user:pass@example.test/a")
    )
    assert _normalized_reference("https://User:Pass@EXAMPLE.TEST/a") == (
        _normalized_reference("https://User:Pass@example.test/a")
    )


def test_url_normalization_preserves_server_defined_path_distinctions():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("https://example.test/a//b") != (
        _normalized_reference("https://example.test/a/b")
    )
    assert _normalized_reference("https://example.test/a") != (
        _normalized_reference("https://example.test/a/")
    )


def test_url_normalization_collapses_explicit_default_ports():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("https://EXAMPLE.TEST:443/a") == (
        _normalized_reference("https://example.test/a")
    )
    assert _normalized_reference("http://example.test:80/a") == (
        _normalized_reference("http://EXAMPLE.TEST/a")
    )
    assert _normalized_reference("https://example.test:8443/a") != (
        _normalized_reference("https://example.test/a")
    )


def test_single_windows_path_separators_are_normalized_locally():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference(r"docs\reviews\capstone.md") == (
        "docs/reviews/capstone.md"
    )


def test_repeated_windows_path_separators_are_normalized_locally():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference(r"docs\\reviews\\capstone.md") == (
        "docs/reviews/capstone.md"
    )


def test_url_fragments_remain_part_of_reference_identity():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference("https://example.test/guide#setup") != (
        _normalized_reference("https://example.test/guide#validation")
    )


def test_backslashes_in_url_query_are_not_rewritten():
    from fde_06_3.capstone import _normalized_reference

    assert _normalized_reference(r"https://example.test/search?q=one\\two") == (
        r"https://example.test/search?q=one\\two"
    )


def test_duplicate_evidence_refs_are_rejected():
    items = all_artifacts()
    items[1] = items[1].model_copy(update={"evidence_ref": items[0].evidence_ref})
    with pytest.raises(ValueError, match="Duplicate normalized evidence_ref"):
        evaluate_capstone_readiness(run(artifacts=items))


def test_duplicate_evidence_refs_are_normalized():
    items = all_artifacts()
    items[1] = items[1].model_copy(update={"evidence_ref": r"evidence\\art-disc.md"})
    with pytest.raises(ValueError, match="Duplicate normalized evidence_ref"):
        evaluate_capstone_readiness(run(artifacts=items))


def test_stale_evidence_blocks_and_counts_attested_separately():
    items = all_artifacts()
    items[0] = items[0].model_copy(
        update={"verified_at": datetime(2026, 8, 1, 10, 0, tzinfo=timezone.utc)}
    )
    result = evaluate_capstone_readiness(run(artifacts=items))
    assert not result.ready_for_handoff
    assert result.attested_artifact_count == 6
    assert result.verified_artifact_count == 5
    assert result.out_of_window_artifact_count == 1


def test_future_dated_evidence_blocks_handoff():
    items = all_artifacts()
    items[0] = items[0].model_copy(
        update={"verified_at": datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)}
    )
    result = evaluate_capstone_readiness(run(artifacts=items))
    assert not result.ready_for_handoff
    assert result.verified_artifact_count == 5


def test_freshness_window_is_configurable():
    items = all_artifacts()
    items[0] = items[0].model_copy(
        update={"verified_at": datetime(2026, 10, 1, 10, 0, tzinfo=timezone.utc)}
    )
    result = evaluate_capstone_readiness(
        run(artifacts=items, cfg=config(verification_max_age_days=45))
    )
    assert result.out_of_window_artifact_count == 1


def test_evidence_exactly_at_freshness_boundary_is_accepted():
    items = all_artifacts()
    items[0] = items[0].model_copy(
        update={"verified_at": EVALUATED_AT - timedelta(days=90)}
    )
    result = evaluate_capstone_readiness(run(artifacts=items))
    assert result.out_of_window_artifact_count == 0


def test_run_input_requires_timezone_aware_evaluation_timestamp():
    with pytest.raises(ValidationError, match="timezone-aware"):
        run(evaluated_at=datetime(2026, 12, 9, 4, 0))


def test_verified_artifact_requires_complete_evidence():
    with pytest.raises(ValidationError, match="require verified_by"):
        CapstoneDeliverableArtifact(
            artifact_id="x",
            pillar="discovery_brief",
            path_or_ref="docs/x",
            verified=True,
        )


def test_unverified_artifact_cannot_claim_evidence():
    with pytest.raises(ValidationError, match="must not claim"):
        CapstoneDeliverableArtifact(
            artifact_id="x",
            pillar="discovery_brief",
            path_or_ref="docs/x",
            verified=False,
            verified_by="reviewer",
        )


def test_report_rejects_inconsistent_attested_and_fresh_counts():
    with pytest.raises(ValidationError, match="must equal"):
        report(
            attested_artifact_count=6,
            verified_artifact_count=5,
            out_of_window_artifact_count=0,
        )


def test_report_rejects_more_verified_pillars_than_artifacts():
    with pytest.raises(ValidationError, match="verified_pillar_count"):
        report(
            verified_artifact_count=1,
            attested_artifact_count=1,
            total_artifact_count=6,
            verified_pillar_count=2,
            ready_for_handoff=False,
            blockers=["blocked"],
        )


def test_ready_report_cannot_contain_blockers_or_stale_evidence():
    with pytest.raises(ValidationError, match="blockers"):
        report(blockers=["not ready"])
    with pytest.raises(ValidationError, match="out-of-window"):
        report(
            out_of_window_artifact_count=1,
            attested_artifact_count=6,
            verified_artifact_count=5,
            verified_pillar_count=5,
        )


def test_blocked_report_requires_a_blocker():
    with pytest.raises(ValidationError, match="at least one blocker"):
        report(ready_for_handoff=False)


def test_report_requires_timezone_aware_timestamp():
    with pytest.raises(ValidationError, match="timezone-aware"):
        report(evaluated_at=datetime(2026, 12, 9, 4, 0))


def test_malformed_url_like_reference_is_kept_opaque():
    from fde_06_3.capstone import _normalized_reference

    malformed = "https://example.test:bad/path"
    assert _normalized_reference(malformed) == malformed


def test_unmatched_url_bracket_is_kept_opaque():
    from fde_06_3.capstone import _normalized_reference

    malformed = "https://[example.test/path"
    assert _normalized_reference(malformed) == malformed


def test_freshness_days_must_be_positive_integer_not_bool():
    with pytest.raises(ValidationError):
        config(verification_max_age_days=0)
    with pytest.raises(ValidationError):
        config(verification_max_age_days=True)
