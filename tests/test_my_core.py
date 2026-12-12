"""Unit tests for core release-gate modules (bundle, gate, release)."""

import json
import re

import pytest

from lab.bundle import compute_digest
from lab.gate import EPS, QUALITY_CHECKS, REQUIRED_METRICS, decide
from lab.release import AUDIT_FIELDS, decide_and_record


# ---------- bundle.compute_digest ----------
def test_digest_order_independent_including_nested():
    a = {
        "model": "logix-mini",
        "params": {"temperature": 0.2, "nested": {"b": 2, "a": 1}, "max_tokens": 256},
        "prompt": "Trả về JSON",
        "tools": [{"parameters": {"z": "int", "a": "str"}, "name": "lookup"}],
    }
    b = {
        "tools": [{"name": "lookup", "parameters": {"a": "str", "z": "int"}}],
        "prompt": "Trả về JSON",
        "params": {"max_tokens": 256, "nested": {"a": 1, "b": 2}, "temperature": 0.2},
        "model": "logix-mini",
    }
    assert compute_digest(a) == compute_digest(b)
    assert re.fullmatch(r"sha256:[0-9a-f]{16}", compute_digest(a))


def test_digest_ignores_unpinned_and_picks_only_present_pinned():
    base = {"model": "logix-mini", "prompt": "hi"}
    with_unpinned = {
        **base,
        "name": "v1",
        "description": "desc",
        "commit_message": "msg",
        "extra": {"foo": "bar"},
    }
    assert compute_digest(base) == compute_digest(with_unpinned)

    with_params = {**base, "params": {"temperature": 0.2}}
    assert compute_digest(with_params) != compute_digest(base)


# ---------- gate.decide ----------
@pytest.mark.parametrize("side", ["baseline", "candidate"])
@pytest.mark.parametrize("missing_key", REQUIRED_METRICS)
def test_gate_inconclusive_on_missing_or_none_metric(policy, metrics, side, missing_key):
    base = metrics()
    cand = metrics()
    target = base if side == "baseline" else cand
    del target[missing_key]
    res = decide(base, cand, policy)
    assert res["decision"] == "INCONCLUSIVE"
    assert res["checks"] == []
    assert res["policy_version"] == policy["policy_version"]
    assert any(missing_key in r for r in res["reasons"])

    target[missing_key] = None
    res_none = decide(base, cand, policy)
    assert res_none["decision"] == "INCONCLUSIVE"
    assert res_none["checks"] == []
    assert any(missing_key in r for r in res_none["reasons"])


@pytest.mark.parametrize("zero_key", ["p95_latency_ms", "cost_per_item_usd"])
def test_gate_inconclusive_on_nonpositive_baseline_denominator(policy, metrics, zero_key):
    res = decide(metrics(**{zero_key: 0}), metrics(), policy)
    assert res["decision"] == "INCONCLUSIVE"
    assert res["checks"] == []
    assert any(zero_key in r for r in res["reasons"])


def test_gate_inconclusive_collects_all_reasons_and_overrides_fail(policy, metrics):
    # Both too few samples & low coverage AND severe quality failures -> INCONCLUSIVE wins
    base = metrics(n=3, p95_latency_ms=0.0)
    cand = metrics(n=4, judge_coverage=0.5, tool_error_rate=0.9, json_valid_rate=0.1)
    res = decide(base, cand, policy)
    assert res["decision"] == "INCONCLUSIVE"
    assert res["checks"] == []
    assert len(res["reasons"]) >= 4


def test_gate_judge_coverage_boundary_eps(policy, metrics):
    cov_min = policy["min_judge_coverage"]
    ok_res = decide(metrics(), metrics(judge_coverage=cov_min - EPS / 2), policy)
    assert ok_res["decision"] == "PASS"

    low_res = decide(metrics(), metrics(judge_coverage=cov_min - 1e-6), policy)
    assert low_res["decision"] == "INCONCLUSIVE"


def test_gate_computes_all_5_checks_without_short_circuit(policy, metrics):
    base = metrics(score=0.85, p95_latency_ms=1000.0, cost_per_item_usd=0.0001)
    cand = metrics(
        json_valid_rate=0.80,       # fail
        tool_error_rate=0.20,       # fail
        score=0.81,                 # fail: drop 0.04 > 0.02
        p95_latency_ms=1500.0,      # fail: ratio 1.5 > 1.3
        cost_per_item_usd=0.0003,   # fail: ratio 3.0 > 2.0
    )
    res = decide(base, cand, policy)
    assert res["decision"] == "FAIL"
    assert [c["name"] for c in res["checks"]] == list(QUALITY_CHECKS)
    assert all(not c["ok"] for c in res["checks"])
    assert len(res["reasons"]) == 5


def test_gate_subtle_score_drop_fails_and_eps_boundary_passes(policy, metrics):
    base = metrics(score=0.85)
    # Drop of 0.021 > 0.02 must FAIL even though candidate score 0.829 looks high
    fail_res = decide(base, metrics(score=0.829), policy)
    assert fail_res["decision"] == "FAIL"
    assert [c["name"] for c in fail_res["checks"]] == list(QUALITY_CHECKS)
    assert any("score_drop" in r for r in fail_res["reasons"])

    # Exact threshold 0.02 drop must PASS
    pass_res = decide(base, metrics(score=0.83), policy)
    assert pass_res["decision"] == "PASS"
    assert pass_res["reasons"] == []


# ---------- release.decide_and_record ----------
class SpyRegistry:
    def __init__(self):
        self.labels = {"production": 1}
        self.versions = {1: {"version": 1, "digest": "sha256:aaaa"}}
        self.register_calls = 0
        self.set_label_calls = 0

    def register(self, bundle):
        self.register_calls += 1
        for entry in self.versions.values():
            if entry["digest"] == bundle.digest:
                return entry
        ver = max(self.versions) + 1
        self.versions[ver] = {"version": ver, "digest": bundle.digest}
        return self.versions[ver]

    def set_label(self, version, label="production", reason=""):
        self.set_label_calls += 1
        self.labels[label] = version
        return self.versions[version]

    def by_label(self, label="production"):
        return self.versions[self.labels[label]]


class DummyBundle:
    digest = "sha256:bbbb"
    data = {}
    path = None


def _call_release(tmp_path, policy, decision, override=None, reg=None):
    reg = reg or SpyRegistry()
    audit_path = tmp_path / "audit.jsonl"
    rec = decide_and_record(
        release_id="rel-001",
        gate_result={"decision": decision},  # intentionally omit policy_version like test_public
        candidate=DummyBundle(),
        baseline_entry=reg.by_label("production"),
        registry=reg,
        audit_path=audit_path,
        policy=policy,
        dataset_version="ds-v1",
        evidence={"gate": "reports/rel-001-gate.json"},
        actor="tester",
        override=override,
    )
    return reg, audit_path, rec


@pytest.mark.parametrize(
    "decision,override,expected_action,expected_prod",
    [
        ("PASS", None, "promoted", 2),
        ("FAIL", None, "blocked", 1),
        ("INCONCLUSIVE", None, "paused", 1),
        (
            "FAIL",
            {"name": "emergency-promotion-v1", "reason": "hotfix", "ticket": "INC-42"},
            "override-promoted",
            2,
        ),
        (
            "INCONCLUSIVE",
            {"name": "emergency-promotion-v1", "reason": "peak traffic", "ticket": "INC-43"},
            "override-promoted",
            2,
        ),
    ],
)
def test_release_actions_and_exact_audit_fields(
    tmp_path, policy, decision, override, expected_action, expected_prod
):
    reg, audit_path, rec = _call_release(tmp_path, policy, decision, override=override)
    assert rec["action"] == expected_action
    assert rec["decision"] == decision
    assert rec["policy_version"] == policy["policy_version"]
    assert rec["production_version_after"] == expected_prod
    assert reg.labels["production"] == expected_prod
    assert reg.register_calls == 1
    assert set(rec.keys()) == set(AUDIT_FIELDS)

    lines = audit_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    logged = json.loads(lines[0])
    assert set(logged.keys()) == set(AUDIT_FIELDS)
    assert logged == rec


@pytest.mark.parametrize(
    "bad_override",
    [
        "not-a-dict",
        {"name": "unknown-override", "reason": "ok", "ticket": "INC-1"},
        {"name": "emergency-promotion-v1", "reason": "   ", "ticket": "INC-1"},
        {"name": "emergency-promotion-v1", "reason": "ok", "ticket": "   "},
        {"name": "emergency-promotion-v1", "reason": 123, "ticket": "INC-1"},
        {"name": "emergency-promotion-v1", "reason": "ok", "ticket": None},
    ],
)
def test_release_invalid_override_raises_with_zero_side_effects(tmp_path, policy, bad_override):
    reg = SpyRegistry()
    audit_path = tmp_path / "audit.jsonl"
    with pytest.raises(ValueError):
        _call_release(tmp_path, policy, "FAIL", override=bad_override, reg=reg)
    assert reg.register_calls == 0
    assert reg.set_label_calls == 0
    assert reg.labels["production"] == 1
    assert not audit_path.exists()


def test_release_invalid_decision_raises_with_zero_side_effects(tmp_path, policy):
    reg = SpyRegistry()
    audit_path = tmp_path / "audit.jsonl"
    with pytest.raises(ValueError):
        _call_release(tmp_path, policy, "INVALID", reg=reg)
    assert reg.register_calls == 0
    assert reg.set_label_calls == 0
    assert not audit_path.exists()
