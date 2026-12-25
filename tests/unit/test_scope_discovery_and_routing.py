import copy
import math
import unittest

from bugmaster_core.risk_routing import build_experiment_plan, rank_features, score_risk
from bugmaster_core.scope_discovery import discover_web_features
from bugmaster_core.schema_registry import get_schema_validator
from bugmaster_core.target_urls import canonical_http_url


FEATURE_RISK = {
    "businessImpact": 5,
    "failureRisk": 4,
    "complexity": 3,
    "observability": 2,
    "unknown": 1,
}

FEATURE = {
    "featureId": "api-0123456789abcdef",
    "name": "Create an order",
    "surface": "api",
    "discoveryStatus": "discovered",
    "observationKind": "openapi-declaration",
    "sourceRef": "orders-openapi#/paths/~1orders/post",
    "method": "POST",
    "path": "/orders",
    "tags": ["Orders"],
    "parameterRefs": [],
    "requestBodyRef": None,
    "responseRefs": ["orders-openapi#/paths/~1orders/post/responses/201"],
    "securityRef": "orders-openapi#/security",
    "targetRef": "https://orders.example.test",
    "riskFactors": FEATURE_RISK,
}

PATTERN = {
    "id": "BP-API-002",
    "hypothesis": {"statement": "A repeated idempotency key creates a second order."},
}

ORACLE = {"oracleId": "OR-ORDER-IDEMPOTENCY", "revision": 1, "sha256": "a" * 64, "status": "validated"}

IN_SCOPE_TARGET = {
    "scopeId": "SCOPE-ORDER-TEST",
    "revision": 2,
    "targetRef": "https://orders.example.test",
    "surface": "api",
    "decision": "in_scope",
    "approvalRef": "APPROVAL-SCOPE-002",
}


class WebScopeDiscoveryTests(unittest.TestCase):
    def test_discovers_same_origin_links_and_forms_without_leaking_query_or_form_values(self):
        html = """
        <a href="/orders?token=private">Orders</a>
        <a href="/orders#history">Orders history</a>
        <a href>Empty link</a>
        <a href="https://other.example.test/admin?token=private">External</a>
        <a href="https://[broken">Malformed</a>
        <a href="javascript:alert(1)">Script</a>
        <form action="/orders?csrf=private" method="post">
          <input name="password" value="private">
        </form>
        <form action="https://other.example.test/pay" method="post"></form>
        """

        inventory = discover_web_features(
            html,
            "browser-snapshot:orders-home",
            "https://orders.example.test/start?session=private#top",
        )

        self.assertEqual(inventory["schemaVersion"], "1.0")
        self.assertEqual(inventory["sourceRef"], "browser-snapshot:orders-home")
        self.assertEqual(len(inventory["features"]), 2)
        link = next(feature for feature in inventory["features"] if feature["observationKind"] == "dom-anchor")
        form = next(feature for feature in inventory["features"] if feature["observationKind"] == "dom-form")
        self.assertEqual(link["targetRef"], "https://orders.example.test/orders")
        self.assertEqual(form["targetRef"], "https://orders.example.test/orders")
        self.assertEqual(form["method"], "POST")
        self.assertTrue(form["mutates"])
        self.assertTrue(get_schema_validator("feature-inventory.schema.json").is_valid(inventory))
        self.assertEqual(inventory["blockedTargets"], [
            {"origin": "https://other.example.test", "reason": "external-origin-requires-authorization"}
        ])
        self.assertNotIn("private", repr(inventory))

    def test_discovery_deduplicates_same_path_and_records_only_same_origin_candidates(self):
        html = '<a href="/orders">one</a><a href="/orders?sort=desc">two</a><a href="/checkout">three</a>'
        inventory = discover_web_features(html, "snapshot:1", "https://orders.example.test/")

        self.assertEqual(len(inventory["features"]), 2)
        self.assertEqual([feature["targetRef"] for feature in inventory["features"]], [
            "https://orders.example.test/checkout",
            "https://orders.example.test/orders",
        ])
        self.assertTrue(all(feature["discoveryStatus"] == "discovered" for feature in inventory["features"]))

    def test_inventory_schema_rejects_paths_and_queries_in_blocked_origin_records(self):
        inventory = discover_web_features(
            '<a href="https://other.example.test/admin?token=private">External</a>',
            "snapshot:1",
            "https://orders.example.test/",
        )
        inventory["blockedTargets"][0]["origin"] = "https://other.example.test/admin?token=private"
        self.assertFalse(get_schema_validator("feature-inventory.schema.json").is_valid(inventory))

    def test_inventory_schema_rejects_feature_ids_with_a_trailing_newline(self):
        inventory = discover_web_features(
            '<a href="/orders">Orders</a>',
            "snapshot:1",
            "https://orders.example.test/",
        )
        inventory["features"][0]["featureId"] += "\n"
        self.assertFalse(get_schema_validator("feature-inventory.schema.json").is_valid(inventory))

    def test_form_without_action_uses_the_snapshot_page_without_its_query(self):
        inventory = discover_web_features(
            '<form method="post"><input name="secret" value="private"></form>',
            "snapshot:1",
            "https://orders.example.test/start?session=private",
        )
        self.assertEqual(len(inventory["features"]), 1)
        self.assertEqual(inventory["features"][0]["targetRef"], "https://orders.example.test/start")
        self.assertTrue(inventory["features"][0]["mutates"])
        self.assertNotIn("private", repr(inventory))

    def test_unrecognized_form_method_is_conservatively_treated_as_post(self):
        inventory = discover_web_features(
            '<form action="/legacy" method="delete"></form>',
            "snapshot:1",
            "https://orders.example.test/",
        )
        self.assertEqual(inventory["features"][0]["method"], "POST")
        self.assertTrue(inventory["features"][0]["mutates"])

    def test_invalid_source_or_page_url_is_rejected(self):
        for html, source_ref, page_url in (
            (None, "snapshot:1", "https://orders.example.test/"),
            ("<a href='/x'>x</a>", "", "https://orders.example.test/"),
            ("<a href='/x'>x</a>", "snapshot:1#fragment", "https://orders.example.test/"),
            ("<a href='/x'>x</a>", "snapshot:1", "file:///etc/passwd"),
            ("<a href='/x'>x</a>", "snapshot:1", None),
            ("<a href='/x'>x</a>", "snapshot:1", "   "),
            ("<a href='/x'>x</a>", "snapshot:1", "http:///missing-host"),
            ("<a href='/x'>x</a>", "snapshot:1", "https://user:secret@orders.example.test/"),
            ("<a href='/x'>x</a>", "snapshot:1", "https://[::1"),
            ("<a href='/x'>x</a>", "snapshot:1", "https://orders.example.test:invalid/"),
        ):
            with self.subTest(page_url=page_url, source_ref=source_ref):
                with self.assertRaises(ValueError):
                    discover_web_features(html, source_ref, page_url)


class RiskRoutingTests(unittest.TestCase):
    def test_risk_score_uses_the_frozen_weighted_factors(self):
        self.assertEqual(score_risk(FEATURE_RISK), 3.5)

    def test_risk_score_rejects_missing_unknown_boolean_nonfinite_and_out_of_range_factors(self):
        for invalid in (
            {"businessImpact": 5, "failureRisk": 4, "complexity": 3, "observability": 2},
            {**FEATURE_RISK, "unknownFactor": 1},
            {**FEATURE_RISK, "unknown": True},
            {**FEATURE_RISK, "unknown": math.nan},
            {**FEATURE_RISK, "unknown": math.inf},
            {**FEATURE_RISK, "unknown": "4"},
            {**FEATURE_RISK, "unknown": 5.1},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    score_risk(invalid)

    def test_risk_helpers_reject_non_collection_and_invalid_identity_inputs(self):
        with self.assertRaisesRegex(ValueError, "risk-factors-invalid"):
            score_risk(None)
        with self.assertRaisesRegex(ValueError, "features-invalid"):
            rank_features(None)
        for invalid in ([None], [{"featureId": 1, "riskFactors": FEATURE_RISK}], [{"featureId": " ", "riskFactors": FEATURE_RISK}]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    rank_features(invalid)

    def test_rank_is_descending_and_ties_break_on_stable_feature_id(self):
        lower_risk = {"businessImpact": 1, "failureRisk": 1, "complexity": 1, "observability": 1, "unknown": 1}
        features = [
            {"featureId": "F-Z", "riskFactors": FEATURE_RISK},
            {"featureId": "F-B", "riskFactors": lower_risk},
            {"featureId": "F-A", "riskFactors": lower_risk},
        ]

        ranked = rank_features(features)

        self.assertEqual([item["featureId"] for item in ranked], ["F-Z", "F-A", "F-B"])
        self.assertEqual(ranked[0]["riskScore"], 3.5)
        self.assertEqual(features[0], {"featureId": "F-Z", "riskFactors": FEATURE_RISK})

    def test_rank_rejects_duplicate_ids_and_invalid_feature_records(self):
        with self.assertRaisesRegex(ValueError, "duplicate-feature-id"):
            rank_features([
                {"featureId": "F-A", "riskFactors": FEATURE_RISK},
                {"featureId": "F-A", "riskFactors": FEATURE_RISK},
            ])
        for invalid in (None, {}, {"featureId": "F-A"}):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    rank_features([invalid])

    def test_experiment_plan_stays_planned_and_validates_against_the_closed_schema(self):
        result = build_experiment_plan(
            copy.deepcopy(FEATURE),
            copy.deepcopy(PATTERN),
            copy.deepcopy(ORACLE),
            copy.deepcopy(IN_SCOPE_TARGET),
            session_id="SESSION-001",
            test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 3, "maxDurationSeconds": 60},
        )

        self.assertEqual(result["status"], "planned")
        self.assertEqual(result["stopReasons"], [])
        self.assertEqual(result["experiment"]["status"], "planned")
        self.assertEqual(result["experiment"]["steps"][0]["risk"], "R2")
        self.assertTrue(result["experiment"]["steps"][0]["mutates"])
        self.assertFalse(any("dispatch" in key.lower() or "authorized" in key.lower() for key in result["experiment"]))
        self.assertTrue(get_schema_validator("experiment.schema.json").is_valid(result["experiment"]))

    def test_safe_http_method_alone_does_not_establish_read_only_semantics(self):
        result = build_experiment_plan(
            {**FEATURE, "method": "GET"},
            PATTERN,
            ORACLE,
            IN_SCOPE_TARGET,
            session_id="SESSION-001",
            test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 30},
        )

        self.assertEqual(result["status"], "blocked")
        self.assertIn("read-only-semantics-unverified", result["stopReasons"])
        self.assertEqual(result["experiment"]["steps"][0]["risk"], "R1")

    def test_pending_scope_unvalidated_oracle_and_exhausted_budget_stop_planning(self):
        pending_scope = {**IN_SCOPE_TARGET, "decision": "pending_authorization"}
        self.assertEqual(
            build_experiment_plan(FEATURE, PATTERN, ORACLE, pending_scope, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1})["stopReasons"],
            ["target-pending-authorization"],
        )
        unvalidated_oracle = {**ORACLE, "status": "needs-review"}
        self.assertEqual(
            build_experiment_plan(FEATURE, PATTERN, unvalidated_oracle, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1})["stopReasons"],
            ["oracle-unvalidated"],
        )
        self.assertEqual(
            build_experiment_plan(FEATURE, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 0, "maxDurationSeconds": 1})["stopReasons"],
            ["action-budget-exhausted"],
        )

    def test_experiment_planner_rejects_invalid_bindings_budgets_and_unsupported_risk(self):
        for target_scope in (
            {**IN_SCOPE_TARGET, "targetRef": "https://other.example.test"},
            {**IN_SCOPE_TARGET, "approvalRef": ""},
        ):
            with self.subTest(target_scope=target_scope):
                result = build_experiment_plan(FEATURE, PATTERN, ORACLE, target_scope, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1})
                self.assertEqual(result["status"], "blocked")
        for budget in ({"maxActions": True, "maxDurationSeconds": 1}, {"maxActions": 1, "maxDurationSeconds": 86401}):
            with self.subTest(budget=budget):
                with self.assertRaises(ValueError):
                    build_experiment_plan(FEATURE, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget=budget)
        r3_feature = {**FEATURE, "method": "TRACE"}
        result = build_experiment_plan(r3_feature, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-1", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1})
        self.assertEqual(result["stopReasons"], ["risk-r3-forbidden"])

    def test_planner_binds_surface_and_web_target_path(self):
        wrong_surface = build_experiment_plan(
            {**FEATURE, "testSurfaceRef": "TS-API-ORDERS"}, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-OTHER",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertIn("test-surface-mismatch", wrong_surface["stopReasons"])

        web_feature = {**FEATURE, "surface": "web", "method": "GET", "path": "/orders", "targetRef": "https://orders.example.test/unrelated"}
        wrong_target = build_experiment_plan(
            web_feature, PATTERN, ORACLE, {**IN_SCOPE_TARGET, "surface": "web"}, session_id="S",
            test_surface_ref="TS-API-ORDERS", created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertIn("feature-target-path-mismatch", wrong_target["stopReasons"])

    def test_full_scope_risk_ceiling_and_budget_constrain_the_proposal(self):
        full_scope = {
            "scopeId": "SCOPE-ORDER-TEST",
            "revision": 2,
            "environmentRef": "test",
            "identityRef": "tester",
            "targets": [IN_SCOPE_TARGET],
            "allowedRisks": ["R0"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 10},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, full_scope, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 2, "maxDurationSeconds": 60},
        )
        self.assertIn("risk-exceeds-scope", result["stopReasons"])
        self.assertIn("scope-budget-exceeded", result["stopReasons"])

    def test_scope_selects_the_matching_target_and_blocks_when_none_match(self):
        full_scope = {
            "scopeId": "SCOPE-ORDER-TEST",
            "revision": 2,
            "environmentRef": "test",
            "identityRef": "tester",
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://other.example.test", "surface": "api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/unrelated"},
                IN_SCOPE_TARGET,
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 3, "maxDurationSeconds": 60, "maxRequests": 2},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, full_scope, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 2, "maxDurationSeconds": 30},
        )
        self.assertEqual(result["status"], "planned")

        unmatched_scope = {**full_scope, "targets": [full_scope["targets"][0]]}
        unmatched = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, unmatched_scope, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 2, "maxDurationSeconds": 30},
        )
        self.assertEqual(unmatched["status"], "blocked")
        self.assertEqual(unmatched["stopReasons"], ["target-scope-not-found"])
        self.assertIsNone(unmatched["experiment"])

    def test_api_path_rejects_authority_or_query_components(self):
        for path in ("orders", "//other.example.test/orders", "/orders?token=private", "/orders#fragment", "/orders\\other", "/orders now"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    build_experiment_plan(
                        {**FEATURE, "path": path}, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S",
                        test_surface_ref="TS-API-ORDERS", created_at="2026-12-07T09:00:00Z",
                        budget={"maxActions": 1, "maxDurationSeconds": 1},
                    )

    def test_invalid_planning_records_and_budgets_are_rejected(self):
        def build_plan(**overrides):
            arguments = {
                "feature": FEATURE,
                "pattern": PATTERN,
                "oracle": ORACLE,
                "target_scope": IN_SCOPE_TARGET,
                "session_id": "SESSION-001",
                "test_surface_ref": "TS-API-ORDERS",
                "created_at": "2026-12-07T09:00:00Z",
                "budget": {"maxActions": 1, "maxDurationSeconds": 1},
            }
            arguments.update(overrides)
            return build_experiment_plan(**arguments)

        for override in (
            {"feature": None},
            {"pattern": {"id": "invalid", "hypothesis": "x"}},
            {"pattern": {"id": "BP-API-002", "hypothesis": " "}},
            {"oracle": {**ORACLE, "revision": True}},
            {"oracle": {**ORACLE, "sha256": "bad"}},
            {"session_id": " "},
            {"test_surface_ref": " "},
            {"created_at": "not-a-date"},
            {"budget": {"maxActions": 1}},
            {"budget": {"maxActions": -1, "maxDurationSeconds": 1}},
            {"budget": {"maxActions": 1.5, "maxDurationSeconds": 1}},
            {"feature": {**FEATURE, "method": "CONNECT"}},
            {"feature": {**FEATURE, "surface": "android"}},
        ):
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    build_plan(**override)

        with self.assertRaisesRegex(ValueError, "target-scope-invalid"):
            build_plan(target_scope=None)
        surface_mismatch = build_plan(
            target_scope={"targetRef": "https://orders.example.test", "decision": "in_scope", "surface": "web", "approvalRef": "A"}
        )
        self.assertIn("surface-scope-mismatch", surface_mismatch["stopReasons"])

        out_of_scope = build_plan(target_scope={**IN_SCOPE_TARGET, "decision": "out_of_scope", "reason": "excluded"})
        self.assertIn("target-out-of-scope", out_of_scope["stopReasons"])
        for targets in (None, [], [None]):
            with self.subTest(targets=targets):
                with self.assertRaisesRegex(ValueError, "target-scope-ambiguous"):
                    build_plan(target_scope={"targets": targets})

    def test_planner_handles_scope_ambiguity_invalid_controls_and_zero_duration(self):
        duplicate_targets = {
            "targets": [IN_SCOPE_TARGET, IN_SCOPE_TARGET],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        ambiguous = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, duplicate_targets, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(ambiguous["stopReasons"], ["target-scope-ambiguous"])
        self.assertIsNone(ambiguous["experiment"])

        for controls in (
            {"allowedRisks": "R2"},
            {"actionBudget": []},
            {"actionBudget": {"maxActions": True}},
            {"actionBudget": {"maxActions": 1, "maxRequests": True}},
        ):
            with self.subTest(controls=controls):
                scope = {"targets": [IN_SCOPE_TARGET], "allowedRisks": ["R0", "R2"], "actionBudget": {"maxActions": 1}}
                scope.update(controls)
                with self.assertRaises(ValueError):
                    build_experiment_plan(
                        FEATURE, PATTERN, ORACLE, scope, session_id="S", test_surface_ref="TS-API-ORDERS",
                        created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
                    )

        zero_duration = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, IN_SCOPE_TARGET, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 0},
        )
        self.assertEqual(zero_duration["stopReasons"], ["duration-budget-exhausted"])
        self.assertIsNone(zero_duration["experiment"])

    def test_scope_matching_supports_api_base_fallback_and_optional_scope_limits(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        scope = {
            "targets": [IN_SCOPE_TARGET, {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/web", "surface": "web"}],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 2},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "planned")

        surface_filtered = {**scope, "targets": [{**IN_SCOPE_TARGET, "surface": "web"}]}
        filtered = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, surface_filtered, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(filtered["stopReasons"], ["target-scope-not-found"])

        web_feature = {**FEATURE, "surface": "web", "method": "GET", "path": "/orders"}
        web_feature.pop("targetRef")
        with self.assertRaisesRegex(ValueError, "feature-target-missing"):
            build_experiment_plan(
                web_feature, PATTERN, ORACLE, {**IN_SCOPE_TARGET, "surface": "web"}, session_id="S",
                test_surface_ref="TS-WEB-ORDERS", created_at="2026-12-07T09:00:00Z",
                budget={"maxActions": 1, "maxDurationSeconds": 1},
            )

    def test_scope_request_limit_zero_blocks_the_experiment(self):
        scope = {
            "targets": [IN_SCOPE_TARGET],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 10, "maxRequests": 0},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, scope, session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("scope-budget-exceeded", result["stopReasons"])
        self.assertIn("action-budget-exhausted", result["stopReasons"])
        self.assertIsNone(result["experiment"])


class TargetUrlTests(unittest.TestCase):
    def test_canonical_urls_normalize_hosts_ports_and_ipv6_without_queries(self):
        self.assertEqual(
            canonical_http_url("HTTP://Orders.Example.Test.:80/orders?token=private#top"),
            ("http://orders.example.test", "http://orders.example.test/orders"),
        )
        self.assertEqual(
            canonical_http_url("https://[::1]:443/orders"),
            ("https://[::1]", "https://[::1]/orders"),
        )
        self.assertEqual(
            canonical_http_url("https://orders.example.test:8443/orders"),
            ("https://orders.example.test:8443", "https://orders.example.test:8443/orders"),
        )

    def test_canonical_url_rejects_non_http_and_credential_or_whitespace_input(self):
        for value in (None, "", " ", "https://example.test/path with space", "file:///etc/passwd", "https://user:pw@example.test/", "https://example.test:invalid/", "https://./"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    canonical_http_url(value)

    def test_canonical_url_rejects_dot_segment_paths(self):
        for value in (
            "https://orders.example.test/api/../admin",
            "https://orders.example.test/api/%2e%2e/admin",
            "https://orders.example.test/api/%2E%2E/admin",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    canonical_http_url(value)

    def test_feature_path_rejects_dot_segments(self):
        for path in ("/api/../admin", "/api/%2e%2e/admin", "/./orders", "/api/."):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    build_experiment_plan(
                        {**FEATURE, "path": path}, PATTERN, ORACLE, IN_SCOPE_TARGET,
                        session_id="S", test_surface_ref="TS-API-ORDERS",
                        created_at="2026-12-07T09:00:00Z",
                        budget={"maxActions": 1, "maxDurationSeconds": 1},
                    )

    def test_ignores_an_external_base_and_blocks_that_origin(self):
        inventory = discover_web_features(
            '<base href="https://other.example.test/base/"><a href="/admin">Admin</a>',
            "snapshot:base", "https://orders.example.test/",
        )
        self.assertEqual(inventory["features"], [])
        self.assertEqual(inventory["blockedTargets"], [
            {"origin": "https://other.example.test", "reason": "external-origin-requires-authorization"}
        ])

    def test_base_href_resolves_relative_links_inside_the_document(self):
        inventory = discover_web_features(
            '<base href="/sub/"><a href="orders">Orders</a>',
            "snapshot:base", "https://orders.example.test/",
        )
        self.assertEqual(len(inventory["features"]), 1)
        self.assertEqual(inventory["features"][0]["targetRef"], "https://orders.example.test/sub/orders")

    def test_form_without_action_still_uses_the_page_url_even_with_a_base(self):
        inventory = discover_web_features(
            '<base href="https://other.example.test/"><form>',
            "snapshot:base", "https://orders.example.test/",
        )
        self.assertEqual(len(inventory["features"]), 1)
        self.assertEqual(inventory["features"][0]["targetRef"], "https://orders.example.test/")

    def test_invalid_or_absent_base_falls_back_to_the_page_url(self):
        for html in (
            '<base href="https://[broken"><a href="/orders">Orders</a>',
            '<base><a href="/orders">Orders</a>',
            '<base href=""><a href="/orders">Orders</a>',
        ):
            with self.subTest(html=html):
                inventory = discover_web_features(
                    html, "snapshot:base-fallback", "https://orders.example.test/"
                )
                self.assertEqual(
                    [feature["targetRef"] for feature in inventory["features"]],
                    ["https://orders.example.test/orders"],
                )

    def test_api_scope_with_a_specific_path_matches_the_feature_target_ref(self):
        scope = {
            "targets": [{**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/orders"}],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "planned")

    def test_api_scope_specific_exclusion_is_not_overridden_by_a_broader_target(self):
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test"},
                {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/orders", "decision": "out_of_scope", "reason": "excluded"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertIn("target-out-of-scope", result["stopReasons"])

    def test_backslash_reference_is_not_recorded_as_a_same_origin_feature(self):
        inventory = discover_web_features(
            '<a href="/\\other.example.test/secret">Secret</a>',
            "snapshot:backslash", "https://orders.example.test/",
        )
        self.assertEqual(inventory["features"], [])
        self.assertEqual(inventory["blockedTargets"], [])

    def test_base_href_with_a_backslash_is_ignored(self):
        inventory = discover_web_features(
            '<base href="/\\base/"><a href="orders">Orders</a>',
            "snapshot:base-backslash", "https://orders.example.test/",
        )
        self.assertEqual(
            [feature["targetRef"] for feature in inventory["features"]],
            ["https://orders.example.test/orders"],
        )

    def test_api_scope_without_target_ref_resolves_base_path_before_matching(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/api/orders"
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/api/api/orders", "decision": "out_of_scope", "reason": "excluded"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("target-out-of-scope", result["stopReasons"])

    def test_ranked_inventory_stays_schema_valid(self):
        validator = get_schema_validator("feature-inventory.schema.json")
        inventory = {"schemaVersion": "1.0", "sourceRef": "orders-openapi", "features": [copy.deepcopy(FEATURE)]}
        self.assertTrue(validator.is_valid(inventory))
        inventory["features"] = rank_features(inventory["features"])
        self.assertTrue(validator.is_valid(inventory))

    def test_api_scope_without_target_ref_blocks_ambiguous_base_targets(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/orders"
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api/admin"},
                {**IN_SCOPE_TARGET, "targetRef": "https://b.test/api"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("target-scope-ambiguous", result["stopReasons"])

    def test_api_scope_without_target_ref_ignores_other_origin_and_nonmatching_targets(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/orders"
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://b.test/api", "decision": "out_of_scope", "reason": "excluded"},
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/other", "decision": "out_of_scope", "reason": "excluded"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "planned")

    def test_api_scope_without_target_ref_blocks_conflicting_duplicate_base_decisions(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/orders"
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api", "decision": "out_of_scope", "reason": "excluded"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("target-scope-ambiguous", result["stopReasons"])

    def test_scope_target_list_skips_other_surfaces_and_requires_web_target_ref(self):
        web_target = {**IN_SCOPE_TARGET, "surface": "web", "targetRef": "https://orders.example.test/web"}
        scope = {
            "targets": [IN_SCOPE_TARGET, web_target],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            FEATURE, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "planned")
        web_feature = {**FEATURE, "surface": "web", "method": "GET", "path": "/orders"}
        web_feature.pop("targetRef")
        with self.assertRaisesRegex(ValueError, "feature-target-missing"):
            build_experiment_plan(
                web_feature, PATTERN, ORACLE, scope,
                session_id="S", test_surface_ref="TS-API-ORDERS",
                created_at="2026-12-07T09:00:00Z",
                budget={"maxActions": 1, "maxDurationSeconds": 1},
            )

    def test_canonical_url_and_planner_reject_backslash_targets(self):
        for value in (
            "https://orders.example.test/api/..\\admin",
            "https://orders.example.test/api\\admin",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    canonical_http_url(value)
        with self.assertRaises(ValueError):
            build_experiment_plan(
                {**FEATURE, "targetRef": "https://orders.example.test/api/..\\admin"},
                PATTERN, ORACLE,
                {"targets": [{**IN_SCOPE_TARGET, "targetRef": "https://orders.example.test/api"}], "allowedRisks": ["R0", "R2"], "actionBudget": {"maxActions": 1}},
                session_id="S", test_surface_ref="TS-API-ORDERS",
                created_at="2026-12-07T09:00:00Z",
                budget={"maxActions": 1, "maxDurationSeconds": 1},
            )

    def test_api_scope_without_target_ref_keeps_resolved_target_address_for_blocked_decision(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/orders"
        scope = {
            "targets": [
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api"},
                {**IN_SCOPE_TARGET, "targetRef": "https://a.test/api/orders", "decision": "pending_authorization", "reason": "pending"},
            ],
            "allowedRisks": ["R0", "R2"],
            "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1},
        }
        result = build_experiment_plan(
            feature_without_target, PATTERN, ORACLE, scope,
            session_id="S", test_surface_ref="TS-API-ORDERS",
            created_at="2026-12-07T09:00:00Z",
            budget={"maxActions": 1, "maxDurationSeconds": 1},
        )
        self.assertEqual(result["status"], "blocked")
        self.assertIn("target-pending-authorization", result["stopReasons"])
        self.assertEqual(result["experiment"]["steps"][0]["targetRef"], "https://a.test/api/orders")

    def test_api_scope_without_target_ref_matches_between_full_scope_and_single_target(self):
        feature_without_target = dict(FEATURE)
        feature_without_target.pop("targetRef")
        feature_without_target["path"] = "/orders"
        target = {"targetRef": "https://orders.example.test/api", "surface": "api", "decision": "in_scope", "approvalRef": "APPROVAL-1"}
        full_scope = {"targets": [target], "allowedRisks": ["R0", "R2"], "actionBudget": {"maxActions": 1, "maxDurationSeconds": 1}}
        args = dict(session_id="S", test_surface_ref="TS-API-ORDERS", created_at="2026-12-07T09:00:00Z", budget={"maxActions": 1, "maxDurationSeconds": 1})
        detailed = build_experiment_plan(feature_without_target, PATTERN, ORACLE, full_scope, **args)
        single = build_experiment_plan(feature_without_target, PATTERN, ORACLE, target, **args)
        self.assertEqual(detailed["status"], "planned")
        self.assertEqual(single["status"], "planned")
        self.assertEqual(detailed["experiment"]["steps"][0]["targetRef"], "https://orders.example.test/api/orders")
        self.assertEqual(single["experiment"]["steps"][0]["targetRef"], detailed["experiment"]["steps"][0]["targetRef"])


if __name__ == "__main__":
    unittest.main()
