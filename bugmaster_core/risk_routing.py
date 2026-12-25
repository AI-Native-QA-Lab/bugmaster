"""Deterministic risk ranking and bounded, non-dispatching experiment plans."""

import hashlib
import json
import re
from collections.abc import Mapping
from urllib.parse import urlsplit

from bugmaster_core.schema_registry import get_schema_validator
from bugmaster_core.target_urls import _has_dot_segment, canonical_http_url


_RISK_WEIGHTS = {
    "businessImpact": 0.30,
    "failureRisk": 0.25,
    "complexity": 0.20,
    "observability": 0.15,
    "unknown": 0.10,
}
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_MUTATING_METHODS = frozenset({"DELETE", "PATCH", "POST", "PUT"})
_PATTERN_ID = re.compile(r"^BP-[A-Z]+-[0-9]{3}$")


def score_risk(factors):
    """Calculate the frozen 0..5 weighted heuristic, not defect probability."""
    if not isinstance(factors, Mapping) or set(factors) != set(_RISK_WEIGHTS):
        raise ValueError("risk-factors-invalid")
    score = 0.0
    for name, weight in _RISK_WEIGHTS.items():
        value = factors[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value > 5:
            raise ValueError("risk-factor-out-of-range:{}".format(name))
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("risk-factor-not-finite:{}".format(name))
        score += value * weight
    return score


def rank_features(features):
    """Return risk-ranked copies with stable feature-ID tie breaking."""
    if not isinstance(features, list):
        raise ValueError("features-invalid")
    ranked = []
    seen_ids = set()
    for feature in features:
        if not isinstance(feature, Mapping):
            raise ValueError("feature-invalid")
        feature_id = feature.get("featureId")
        if not isinstance(feature_id, str) or not feature_id.strip():
            raise ValueError("feature-id-invalid")
        if feature_id in seen_ids:
            raise ValueError("duplicate-feature-id:{}".format(feature_id))
        seen_ids.add(feature_id)
        item = dict(feature)
        item["riskScore"] = score_risk(feature.get("riskFactors"))
        ranked.append(item)
    return sorted(ranked, key=lambda feature: (-feature["riskScore"], feature["featureId"]))


def _required_text(record, key, error_code):
    value = record.get(key) if isinstance(record, Mapping) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(error_code)
    return value.strip()


def _validate_budget(budget):
    if not isinstance(budget, Mapping) or set(budget) != {"maxActions", "maxDurationSeconds"}:
        raise ValueError("budget-invalid")
    for name, maximum in (("maxActions", 1000), ("maxDurationSeconds", 86400)):
        value = budget[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > maximum:
            raise ValueError("budget-out-of-range:{}".format(name))
    return dict(budget)


def _path_is_within_scope(scope_path, candidate_path):
    scope_path = scope_path.rstrip("/")
    return (
        not scope_path
        or candidate_path == scope_path
        or candidate_path.startswith(scope_path + "/")
    )


def _scope_target(target_scope, feature, feature_path):
    if not isinstance(target_scope, Mapping):
        raise ValueError("target-scope-invalid")
    if "targets" in target_scope:
        targets = target_scope.get("targets")
        if (
            not isinstance(targets, list)
            or not targets
            or any(not isinstance(target, Mapping) for target in targets)
        ):
            raise ValueError("target-scope-ambiguous")
        declared = feature.get("targetRef")
        if declared is None and feature.get("surface") == "api":
            bases = {}
            for target in targets:
                if target.get("surface") != "api" or target.get("decision") != "in_scope":
                    continue
                target_origin, target_url = canonical_http_url(
                    _required_text(target, "targetRef", "scope-target-missing")
                )
                bases[target_url] = target
            if not bases:
                return None, target_scope, "target-scope-not-found", None
            if len(bases) != 1:
                return None, target_scope, "target-scope-ambiguous", None
            base_url = next(iter(bases))
            base_origin, _ = canonical_http_url(base_url)
            final_path = urlsplit(base_url).path.rstrip("/") + feature_path
            governing = []
            for target in targets:
                if target.get("surface") != "api":
                    continue
                target_origin, target_url = canonical_http_url(
                    _required_text(target, "targetRef", "scope-target-missing")
                )
                if target_origin != base_origin:
                    continue
                target_path = urlsplit(target_url).path.rstrip("/")
                if _path_is_within_scope(target_path, final_path):
                    governing.append((len(target_path), target))
            most_specific = max(match[0] for match in governing)
            best_matches = [target for specificity, target in governing if specificity == most_specific]
            if len(best_matches) != 1:
                return None, target_scope, "target-scope-ambiguous", None
            return best_matches[0], target_scope, None, base_url
        declared_origin = None
        declared_path = None
        if declared is not None:
            declared_origin, declared_url = canonical_http_url(declared)
            declared_path = urlsplit(declared_url).path
        matches = []
        for target in targets:
            if target.get("surface") != feature.get("surface"):
                continue
            target_origin, target_url = canonical_http_url(
                _required_text(target, "targetRef", "scope-target-missing")
            )
            if declared_origin is not None and target_origin != declared_origin:
                continue
            target_path = urlsplit(target_url).path.rstrip("/")
            base_path = declared_path if declared_path is not None else target_path
            expected_path = (
                base_path.rstrip("/") + feature_path
                if feature.get("surface") == "api"
                else base_path
            )
            if _path_is_within_scope(target_path, expected_path):
                matches.append((len(target_path), target))
        if not matches:
            return None, target_scope, "target-scope-not-found", None
        most_specific = max(match[0] for match in matches)
        best_matches = [target for specificity, target in matches if specificity == most_specific]
        if len(best_matches) != 1:
            return None, target_scope, "target-scope-ambiguous", None
        return best_matches[0], target_scope, None, None
    return target_scope, target_scope, None, None


def _feature_path(feature):
    path = _required_text(feature, "path", "feature-path-invalid")
    parsed = urlsplit(path)
    if (
        not path.startswith("/")
        or path.startswith("//")
        or parsed.scheme
        or parsed.netloc
        or "?" in path
        or "#" in path
        or "\\" in path
        or any(char.isspace() for char in path)
        or _has_dot_segment(path)
    ):
        raise ValueError("feature-path-invalid")
    return path


def _feature_target(feature, scope_target, feature_path, base_url=None):
    scope_origin, scope_url = canonical_http_url(
        _required_text(scope_target, "targetRef", "scope-target-missing")
    )
    declared = feature.get("targetRef")
    surface = feature.get("surface")
    if surface == "web" and declared is None:
        raise ValueError("feature-target-missing")
    if declared is None:
        declared_url = base_url or scope_url
    else:
        declared_origin, declared_url = canonical_http_url(declared)
        if declared_origin != scope_origin:
            return (
                declared_url,
                False,
                surface != "web" or urlsplit(declared_url).path == feature_path,
            )
    if surface == "api":
        declared_url = declared_url.rstrip("/") + feature_path
    feature_origin, target_url = canonical_http_url(declared_url)
    scope_path = urlsplit(scope_url).path.rstrip("/")
    target_path = urlsplit(target_url).path
    within_path = _path_is_within_scope(scope_path, target_path)
    path_matches_feature = surface != "web" or target_path == feature_path
    return target_url, feature_origin == scope_origin and within_path, path_matches_feature


def _experiment_id(session_id, feature_id, pattern_id, target_ref):
    stable_input = json.dumps(
        [session_id, feature_id, pattern_id, target_ref],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return "EXP-{}".format(hashlib.sha256(stable_input).hexdigest()[:16].upper())


def build_experiment_plan(
    feature,
    pattern,
    oracle,
    target_scope,
    *,
    session_id,
    test_surface_ref,
    created_at,
    budget,
):
    """Build a proposal only; this function has no dispatcher or authorization hook."""
    if (
        not isinstance(feature, Mapping)
        or not isinstance(pattern, Mapping)
        or not isinstance(oracle, Mapping)
    ):
        raise ValueError("experiment-input-invalid")
    feature_id = _required_text(feature, "featureId", "feature-id-invalid")
    pattern_id = pattern.get("id", pattern.get("patternId"))
    if not isinstance(pattern_id, str) or _PATTERN_ID.fullmatch(pattern_id) is None:
        raise ValueError("pattern-id-invalid")
    hypothesis = pattern.get("hypothesis")
    if isinstance(hypothesis, Mapping):
        hypothesis = hypothesis.get("statement")
    if not isinstance(hypothesis, str) or not hypothesis.strip():
        raise ValueError("pattern-hypothesis-invalid")
    oracle_id = _required_text(oracle, "oracleId", "oracle-id-invalid")
    revision = oracle.get("revision")
    digest = oracle.get("sha256")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise ValueError("oracle-revision-invalid")
    if not isinstance(digest, str) or re.fullmatch(r"[a-f0-9]{64}", digest) is None:
        raise ValueError("oracle-digest-invalid")
    session_id = _required_text({"value": session_id}, "value", "session-id-invalid")
    test_surface_ref = _required_text(
        {"value": test_surface_ref}, "value", "test-surface-ref-invalid"
    )
    created_at = _required_text({"value": created_at}, "value", "created-at-invalid")
    budget = _validate_budget(budget)

    method = _required_text(feature, "method", "feature-method-invalid").upper()
    if method not in _SAFE_METHODS | _MUTATING_METHODS | {"TRACE"}:
        raise ValueError("feature-method-invalid")
    surface = _required_text(feature, "surface", "feature-surface-invalid")
    if surface not in {"api", "web"}:
        raise ValueError("feature-surface-unsupported")
    feature_path = _feature_path(feature)
    target_scope, scope_controls, scope_selection_reason, api_base_url = _scope_target(
        target_scope, feature, feature_path
    )
    if target_scope is None:
        return {
            "status": "blocked",
            "stopReasons": [scope_selection_reason],
            "experiment": None,
        }
    target_ref, target_matches_scope, path_matches_feature = _feature_target(
        feature, target_scope, feature_path, api_base_url
    )
    mutates = method in _MUTATING_METHODS or (surface == "web" and method == "POST")
    risk = "R3" if method == "TRACE" else "R2" if mutates else "R1"
    action = "{} {}".format(method, feature_path)

    stop_reasons = []
    if method in _SAFE_METHODS:
        stop_reasons.append("read-only-semantics-unverified")
    decision = target_scope.get("decision")
    if decision == "pending_authorization":
        stop_reasons.append("target-pending-authorization")
    elif decision != "in_scope":
        stop_reasons.append("target-out-of-scope")
    approval_ref = target_scope.get("approvalRef")
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        stop_reasons.append("approval-reference-missing")
    scope_surface = target_scope.get("surface")
    if scope_surface not in (None, surface):
        stop_reasons.append("surface-scope-mismatch")
    if not target_matches_scope:
        stop_reasons.append("target-scope-mismatch")
    if not path_matches_feature:
        stop_reasons.append("feature-target-path-mismatch")
    feature_surface_ref = feature.get("testSurfaceRef")
    if feature_surface_ref is not None and feature_surface_ref != test_surface_ref:
        stop_reasons.append("test-surface-mismatch")
    allowed_risks = scope_controls.get("allowedRisks")
    if allowed_risks is not None:
        if not isinstance(allowed_risks, list):
            raise ValueError("scope-risk-ceiling-invalid")
        if risk not in allowed_risks:
            stop_reasons.append("risk-exceeds-scope")
    scope_budget = scope_controls.get("actionBudget")
    if scope_budget is not None:
        if not isinstance(scope_budget, Mapping) or "maxActions" not in scope_budget:
            raise ValueError("scope-budget-invalid")
        plan_budget = dict(budget)
        for name in ("maxActions", "maxDurationSeconds"):
            if name not in scope_budget:
                continue
            limit = scope_budget[name]
            if (
                isinstance(limit, bool)
                or not isinstance(limit, int)
                or limit < 0
            ):
                raise ValueError("scope-budget-invalid")
            if budget[name] > limit:
                stop_reasons.append("scope-budget-exceeded")
                plan_budget[name] = limit
        if "maxRequests" in scope_budget:
            max_requests = scope_budget["maxRequests"]
            if (
                isinstance(max_requests, bool)
                or not isinstance(max_requests, int)
                or max_requests < 0
            ):
                raise ValueError("scope-budget-invalid")
            if max_requests < 1:
                stop_reasons.append("scope-budget-exceeded")
                plan_budget["maxActions"] = 0
        budget = plan_budget
    if oracle.get("status") != "validated":
        stop_reasons.append("oracle-unvalidated")
    if budget["maxActions"] == 0:
        stop_reasons.append("action-budget-exhausted")
    if budget["maxDurationSeconds"] == 0:
        stop_reasons.append("duration-budget-exhausted")
    if risk == "R3":
        stop_reasons.append("risk-r3-forbidden")

    experiment = {
        "schemaVersion": "1.0",
        "experimentId": _experiment_id(session_id, feature_id, pattern_id, target_ref),
        "sessionId": session_id,
        "featureRef": feature_id,
        "patternId": pattern_id,
        "testSurfaceRef": test_surface_ref,
        "oracleRef": {"oracleId": oracle_id, "revision": revision, "sha256": digest},
        "hypothesis": hypothesis.strip(),
        "steps": [
            {
                "action": action,
                "targetRef": target_ref,
                "risk": risk,
                "mutates": mutates,
                "expectedObservation": "Compare the observed result with the validated Oracle.",
            }
        ],
        "budget": budget,
        "status": "blocked" if stop_reasons else "planned",
        "createdAt": created_at,
    }
    if budget["maxActions"] == 0 or budget["maxDurationSeconds"] == 0:
        experiment = None
    elif not get_schema_validator("experiment.schema.json").is_valid(experiment):
        raise ValueError("experiment-plan-invalid")
    return {
        "status": "blocked" if stop_reasons else "planned",
        "stopReasons": stop_reasons,
        "experiment": experiment,
    }
