from copy import deepcopy
import unittest

from bugmaster_core.schema_registry import get_schema_validator


REQUIRED_V01_CONTRACTS = (
    "test-surface.schema.json",
    "scope-proposal.schema.json",
    "experiment.schema.json",
    "evidence-manifest.schema.json",
    "session-summary.schema.json",
    "report.schema.json",
    "regression-recommendation.schema.json",
    "release-manifest.schema.json",
    "release-approval.schema.json",
)

CONTRACT_EXAMPLES = {
    "test-surface.schema.json": {
        "schemaVersion": "1.0",
        "surfaceId": "TS-API-ORDERS",
        "kind": "api",
        "targetRef": "https://orders.example.test",
        "environmentRef": "env-test-isolated",
        "sourceRefs": ["openapi#/paths/~1orders/get"],
        "discoveredAt": "2026-12-07T09:00:00Z",
    },
    "scope-proposal.schema.json": {
        "schemaVersion": "1.0",
        "proposalId": "SP-ORDERS-READ",
        "sessionId": "SESSION-001",
        "revision": 1,
        "targetRef": "https://orders.example.test",
        "identityRef": "identity://test-account",
        "environmentRef": "env-isolated-test",
        "testSurfaceRef": "TS-API-ORDERS",
        "requestedRisk": "R0",
        "requestedActions": ["GET /orders/{id}"],
        "requestedBudget": {"maxActions": 1, "maxDurationSeconds": 30},
        "sourceRefs": ["openapi#/paths/~1orders/get"],
        "reason": "Inspect the declared order endpoint.",
        "status": "pending_authorization",
        "proposedAt": "2026-12-07T09:01:00Z",
    },
    "experiment.schema.json": {
        "schemaVersion": "1.0",
        "experimentId": "EXP-ORDER-READ",
        "sessionId": "SESSION-001",
        "featureRef": "F-API",
        "patternId": "BP-API-003",
        "testSurfaceRef": "TS-API-ORDERS",
        "oracleRef": {
            "oracleId": "OR-ORDER-READ",
            "revision": 1,
            "sha256": "a" * 64,
        },
        "hypothesis": "The endpoint returns a schema-conforming order.",
        "steps": [
            {
                "action": "GET /orders/{id}",
                "targetRef": "https://orders.example.test",
                "risk": "R0",
                "mutates": False,
                "expectedObservation": "A response matching the declared schema.",
            }
        ],
        "budget": {"maxActions": 1, "maxDurationSeconds": 30},
        "status": "planned",
        "createdAt": "2026-12-07T09:02:00Z",
    },
    "evidence-manifest.schema.json": {
        "schemaVersion": "1.0",
        "manifestId": "EVM-SESSION-001",
        "sessionId": "SESSION-001",
        "revision": 1,
        "artifacts": [
            {
                "evidenceId": "EV-ORDER-RESPONSE",
                "sha256": "b" * 64,
                "byteLength": 18,
                "mediaType": "application/json",
                "storageRef": "evidence/EV-ORDER-RESPONSE.blob",
                "authenticityStatus": "unverified",
            }
        ],
        "createdAt": "2026-12-07T09:03:00Z",
    },
    "session-summary.schema.json": {
        "schemaVersion": "1.0",
        "summaryId": "SUM-SESSION-001",
        "sessionId": "SESSION-001",
        "sessionRevision": 2,
        "generatedAt": "2026-12-07T09:04:00Z",
        "environmentRef": "env-test-isolated",
        "hostRef": "codex",
        "scope": {
            "revision": 1,
            "inScopeTargets": ["https://orders.example.test"],
            "pendingTargets": [],
            "excludedTargets": [],
        },
        "features": [
            {
                "featureId": "F-API",
                "executionStatus": "explored",
                "actionRefs": ["ACTION-001"],
                "sourceRefs": ["openapi#/paths/~1orders/get"],
            }
        ],
        "findingRefs": [],
        "limitations": [],
        "remainingRisks": [],
        "nextSteps": [],
    },
    "report.schema.json": {
        "schemaVersion": "1.0",
        "reportId": "RPT-SESSION-001",
        "reportType": "session",
        "locale": "en",
        "generatedAt": "2026-12-07T09:05:00Z",
        "sourceRef": {"recordType": "session-summary", "recordId": "SUM-SESSION-001", "revision": 1},
        "title": "Exploration session summary",
        "content": "Only the declared read-only endpoint was inspected.",
        "redactionStatus": "checked",
        "redactions": [],
    },
    "regression-recommendation.schema.json": {
        "schemaVersion": "1.0",
        "recommendationId": "REG-ORDER-001",
        "findingRef": {"findingId": "FND-ORDER-001", "revision": 1},
        "status": "proposed",
        "rationale": "Retain a check for the confirmed state transition defect.",
        "scenarios": [
            {
                "scenarioId": "REG-ORDER-001-01",
                "preconditions": ["An isolated order is paid."],
                "actions": ["Request cancellation."],
                "expectedOutcome": "The order remains paid or follows the documented cancellation policy.",
                "oracleRef": "OR-ORDER-CANCEL",
            }
        ],
        "createdAt": "2026-12-07T09:06:00Z",
    },
    "release-manifest.schema.json": {
        "schemaVersion": "1.0",
        "releaseId": "REL-0-1-0",
        "releaseVersion": "0.1.0",
        "sourceCommit": "c" * 40,
        "createdAt": "2026-12-07T09:07:00Z",
        "artifactSetSha256": "d" * 64,
        "artifacts": [
            {
                "path": "dist/bugmaster-bundle.tar.gz",
                "sha256": "e" * 64,
                "byteLength": 1024,
            }
        ],
        "build": {
            "builder": "github-actions",
            "runRef": "https://github.com/example/bugmaster/actions/runs/1",
            "reproducible": False,
        },
        "approvalRefs": [],
    },
    "release-approval.schema.json": {
        "schemaVersion": "1.0",
        "approvalId": "RELAPP-001",
        "role": "RI",
        "decision": "approved",
        "reviewerRef": "identity://org/user/owner",
        "sourceCommit": "c" * 40,
        "manifestSha256": "f" * 64,
        "artifactSetSha256": "d" * 64,
        "signedAt": "2026-12-07T09:08:00Z",
        "signature": {"algorithm": "ed25519", "keyRef": "key://release/owner", "value": "A" * 86 + "=="},
    },
}


class CompleteContractBundleTests(unittest.TestCase):
    def test_registry_contains_all_v01_first_class_contracts(self):
        for schema_name in REQUIRED_V01_CONTRACTS:
            with self.subTest(schema=schema_name):
                self.assertIsNotNone(get_schema_validator(schema_name))

    def test_each_first_class_contract_accepts_a_valid_versioned_example(self):
        self.assertEqual(set(CONTRACT_EXAMPLES), set(REQUIRED_V01_CONTRACTS))
        for schema_name, example in CONTRACT_EXAMPLES.items():
            with self.subTest(schema=schema_name):
                validator = get_schema_validator(schema_name)
                self.assertTrue(validator.is_valid(example))

    def test_first_class_contracts_reject_unknown_fields_and_versions(self):
        for schema_name, example in CONTRACT_EXAMPLES.items():
            with self.subTest(schema=schema_name, invalid="unknown-field"):
                invalid = deepcopy(example)
                invalid["unexpectedAuthority"] = True
                self.assertFalse(get_schema_validator(schema_name).is_valid(invalid))
            with self.subTest(schema=schema_name, invalid="unknown-version"):
                invalid = deepcopy(example)
                invalid["schemaVersion"] = "9.9"
                self.assertFalse(get_schema_validator(schema_name).is_valid(invalid))

    def test_scope_proposal_cannot_claim_authorization(self):
        invalid = deepcopy(CONTRACT_EXAMPLES["scope-proposal.schema.json"])
        invalid["status"] = "approved"
        self.assertFalse(get_schema_validator("scope-proposal.schema.json").is_valid(invalid))

    def test_scope_proposal_requires_target_identity_actions_budget_environment_and_revision(self):
        validator = get_schema_validator("scope-proposal.schema.json")
        for field in ("targetRef", "identityRef", "requestedActions", "requestedBudget", "environmentRef", "revision"):
            with self.subTest(missing=field):
                invalid = deepcopy(CONTRACT_EXAMPLES["scope-proposal.schema.json"])
                invalid.pop(field)
                self.assertFalse(validator.is_valid(invalid))

    def test_session_summary_execution_status_requires_action_evidence(self):
        validator = get_schema_validator("session-summary.schema.json")
        for status in ("explored", "partially_explored"):
            with self.subTest(status=status):
                invalid = deepcopy(CONTRACT_EXAMPLES["session-summary.schema.json"])
                invalid["features"][0]["executionStatus"] = status
                invalid["features"][0]["actionRefs"] = []
                self.assertFalse(validator.is_valid(invalid))

        blocked_without_actions = deepcopy(CONTRACT_EXAMPLES["session-summary.schema.json"])
        blocked_without_actions["features"][0]["executionStatus"] = "blocked"
        blocked_without_actions["features"][0]["actionRefs"] = []
        self.assertTrue(validator.is_valid(blocked_without_actions))

    def test_verified_evidence_requires_an_attestation_reference(self):
        invalid = deepcopy(CONTRACT_EXAMPLES["evidence-manifest.schema.json"])
        invalid["artifacts"][0]["authenticityStatus"] = "verified"
        self.assertFalse(get_schema_validator("evidence-manifest.schema.json").is_valid(invalid))

    def test_regression_recommendation_does_not_accept_generated_test_code(self):
        invalid = deepcopy(CONTRACT_EXAMPLES["regression-recommendation.schema.json"])
        invalid["generatedTestCode"] = "assert True"
        self.assertFalse(
            get_schema_validator("regression-recommendation.schema.json").is_valid(invalid)
        )

    def test_release_approval_requires_one_of_the_release_roles(self):
        validator = get_schema_validator("release-approval.schema.json")
        invalid = deepcopy(CONTRACT_EXAMPLES["release-approval.schema.json"])
        invalid["role"] = "REVIEWER"
        self.assertFalse(validator.is_valid(invalid))

    def test_release_approval_signature_contract_does_not_select_an_algorithm_or_encoding(self):
        validator = get_schema_validator("release-approval.schema.json")
        candidate = deepcopy(CONTRACT_EXAMPLES["release-approval.schema.json"])
        candidate["signature"] = {
            "algorithm": "organization-configured-signature-v1",
            "keyRef": "key://release/reviewer",
            "value": "opaque-provider-signature",
        }
        self.assertTrue(validator.is_valid(candidate))

    def test_session_summary_action_references_must_be_non_blank(self):
        invalid = deepcopy(CONTRACT_EXAMPLES["session-summary.schema.json"])
        invalid["features"][0]["executionStatus"] = "explored"
        invalid["features"][0]["actionRefs"] = [" "]
        self.assertFalse(
            get_schema_validator("session-summary.schema.json").is_valid(invalid)
        )

    def test_verified_evidence_attestation_reference_must_be_non_blank(self):
        invalid = deepcopy(CONTRACT_EXAMPLES["evidence-manifest.schema.json"])
        invalid["artifacts"][0]["authenticityStatus"] = "verified"
        invalid["artifacts"][0]["attestationRef"] = " "
        self.assertFalse(
            get_schema_validator("evidence-manifest.schema.json").is_valid(invalid)
        )


if __name__ == "__main__":
    unittest.main()
