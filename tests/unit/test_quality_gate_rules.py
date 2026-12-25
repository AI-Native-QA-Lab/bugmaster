import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from quality_gate import validate_functional


def feature(**overrides):
    value = {
        "id": "F-CORE",
        "applicable": True,
        "critical": True,
        "status": "validated",
        "evidenceRefs": ["run-happy", "run-negative", "run-edge"],
        "oracleRef": "oracle-1",
    }
    value.update(overrides)
    return value


def case(kind, **overrides):
    value = {
        "caseId": "CASE-" + kind,
        "featureId": "F-CORE",
        "kind": kind,
        "result": "passed",
        "evidenceRef": "run-" + kind,
        "oracleRef": "oracle-1",
    }
    value.update(overrides)
    return value


def three_cases():
    return [case("happy"), case("negative"), case("edge")]


def ledger(features, **overrides):
    value = {"version": "0.1", "frozen": True, "features": features}
    value.update(overrides)
    return value


def matrix(cases, **overrides):
    value = {"version": "0.1", "cases": cases}
    value.update(overrides)
    return value


class QualityGateRuleTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.directory = Path(self._temporary.name)

    def reasons(self, ledger_doc, matrix_doc):
        ledger_path = self.directory / "feature_coverage.json"
        matrix_path = self.directory / "core_case_matrix.json"
        ledger_path.write_text(json.dumps(ledger_doc, ensure_ascii=False), encoding="utf-8")
        matrix_path.write_text(json.dumps(matrix_doc, ensure_ascii=False), encoding="utf-8")
        return validate_functional(ledger_path, matrix_path)

    def assertReason(self, reasons, code):
        self.assertTrue(
            any(r == code or r.startswith(code + ":") for r in reasons),
            "expected reason %r in %r" % (code, reasons),
        )

    def test_valid_baseline_is_accepted(self):
        self.assertEqual(
            self.reasons(ledger([feature()]), matrix(three_cases())), []
        )

    def test_frozen_must_be_boolean_true(self):
        for bad in ("false", "true", 1, 0, None, [], {}):
            with self.subTest(frozen=bad):
                reasons = self.reasons(
                    ledger([feature()], frozen=bad), matrix(three_cases())
                )
                self.assertIn("unfrozen-or-empty-feature-inventory", reasons)
        missing = ledger([feature()])
        missing.pop("frozen")
        self.assertIn(
            "unfrozen-or-empty-feature-inventory",
            self.reasons(missing, matrix(three_cases())),
        )
        self.assertEqual(
            self.reasons(ledger([feature()], frozen=True), matrix(three_cases())), []
        )

    def test_feature_structure_requires_booleans_and_text_status(self):
        missing_critical = feature()
        missing_critical.pop("critical")
        reasons = self.reasons(ledger([missing_critical]), matrix([]))
        self.assertReason(reasons, "invalid-feature-critical")
        for bad in ("false", 1, None):
            with self.subTest(critical=bad):
                reasons = self.reasons(
                    ledger([feature(critical=bad)]), matrix(three_cases())
                )
                self.assertReason(reasons, "invalid-feature-critical")
        for bad in ("true", 1, None):
            with self.subTest(applicable=bad):
                reasons = self.reasons(
                    ledger([feature(applicable=bad)]), matrix(three_cases())
                )
                self.assertReason(reasons, "invalid-feature-applicable")
        missing_applicable = feature()
        missing_applicable.pop("applicable")
        self.assertReason(
            self.reasons(ledger([missing_applicable]), matrix(three_cases())),
            "invalid-feature-applicable",
        )
        for bad in (1, None, " "):
            with self.subTest(status=bad):
                reasons = self.reasons(
                    ledger([feature(status=bad)]), matrix(three_cases())
                )
                self.assertReason(reasons, "invalid-feature-status")
        non_dict = self.reasons(ledger(["not-a-feature"]), matrix([]))
        self.assertReason(non_dict, "invalid-feature-structure")
        missing_id = feature()
        missing_id.pop("id")
        self.assertReason(
            self.reasons(ledger([missing_id]), matrix(three_cases())),
            "invalid-feature-id",
        )

    def test_case_identity_requires_nonblank_types_and_unique_ids(self):
        for bad in (None, "", " ", 1, ["CASE"]):
            with self.subTest(caseId=bad):
                cases = three_cases()
                cases[0]["caseId"] = bad
                reasons = self.reasons(ledger([feature()]), matrix(cases))
                self.assertReason(reasons, "invalid-case-id")
        missing = three_cases()
        missing[0].pop("caseId")
        self.assertReason(
            self.reasons(ledger([feature()]), matrix(missing)), "invalid-case-id"
        )
        duplicate = three_cases()
        duplicate[1]["caseId"] = duplicate[0]["caseId"]
        reasons = self.reasons(ledger([feature()]), matrix(duplicate))
        self.assertIn("duplicate-case-id", reasons)
        non_dict = self.reasons(ledger([feature()]), matrix(["not-a-case"]))
        self.assertReason(non_dict, "invalid-case-id")
        no_true = three_cases()
        no_true[0].pop("caseId")
        no_true[1]["caseId"] = ""
        no_true[2]["caseId"] = " "
        reasons = self.reasons(ledger([feature()]), matrix(no_true))
        self.assertReason(reasons, "invalid-case-id")
        self.assertReason(reasons, "missing-core-happy")

    def test_blank_or_wrong_type_refs_do_not_count(self):
        for bad in ([" "], [""], [], "run", [1], None):
            with self.subTest(evidenceRefs=bad):
                reasons = self.reasons(
                    ledger([feature(evidenceRefs=bad)]), matrix(three_cases())
                )
                self.assertReason(reasons, "invalid-feature-evidence-refs")
        for bad in (" ", "", 1, []):
            with self.subTest(oracleRef=bad):
                reasons = self.reasons(
                    ledger([feature(oracleRef=bad)]), matrix(three_cases())
                )
                self.assertReason(reasons, "invalid-feature-oracle-ref")
        planned = feature(
            status="planned", evidenceRefs=[], oracleRef=None, critical=False
        )
        reasons = self.reasons(ledger([planned]), matrix([]))
        self.assertIn("functional-coverage-not-above-60-percent", reasons)
        self.assertFalse(any(r.startswith("invalid-feature-") for r in reasons))
        for bad in (" ", None, 1, []):
            with self.subTest(case_evidence_ref=bad):
                cases = three_cases()
                cases[0]["evidenceRef"] = bad
                reasons = self.reasons(ledger([feature()]), matrix(cases))
                self.assertReason(reasons, "invalid-case-evidence-ref")
                self.assertReason(reasons, "missing-core-happy")
        for bad in (" ", None, 1, []):
            with self.subTest(case_oracle_ref=bad):
                cases = three_cases()
                cases[0]["oracleRef"] = bad
                reasons = self.reasons(ledger([feature()]), matrix(cases))
                self.assertReason(reasons, "invalid-case-oracle-ref")
                self.assertReason(reasons, "missing-core-happy")

    def test_cross_ledger_links_version_feature_and_oracle(self):
        self.assertIn(
            "version-mismatch",
            self.reasons(ledger([feature()]), matrix(three_cases(), version="9.9")),
        )
        no_version = matrix(three_cases())
        no_version.pop("version")
        self.assertIn(
            "version-mismatch", self.reasons(ledger([feature()]), no_version)
        )
        no_ledger_version = ledger([feature()])
        no_ledger_version.pop("version")
        self.assertIn(
            "version-mismatch",
            self.reasons(no_ledger_version, matrix(three_cases())),
        )
        unknown = three_cases()
        unknown[0]["featureId"] = "F-UNKNOWN"
        reasons = self.reasons(ledger([feature()]), matrix(unknown))
        self.assertReason(reasons, "unknown-feature-reference")
        self.assertReason(reasons, "missing-core-happy")
        missing_feature = three_cases()
        missing_feature[0].pop("featureId")
        self.assertReason(
            self.reasons(ledger([feature()]), matrix(missing_feature)),
            "invalid-case-feature-ref",
        )
        mismatch = three_cases()
        mismatch[0]["oracleRef"] = "oracle-OTHER"
        reasons = self.reasons(ledger([feature()]), matrix(mismatch))
        self.assertReason(reasons, "mismatched-oracle-reference")
        self.assertReason(reasons, "missing-core-happy")
        changed_oracle = self.reasons(
            ledger([feature(oracleRef="oracle-NEW")]), matrix(three_cases())
        )
        self.assertReason(changed_oracle, "mismatched-oracle-reference")

    def test_denominator_boundary_and_unreviewed_or_empty_inputs(self):
        def n_features(validated_count):
            values = []
            for index in range(5):
                done = index < validated_count
                values.append(
                    feature(
                        id="F-%d" % index,
                        critical=False,
                        status="validated" if done else "planned",
                        evidenceRefs=["run"] if done else [],
                        oracleRef="oracle-1" if done else None,
                    )
                )
            return values

        reasons = self.reasons(ledger(n_features(3)), matrix([]))
        self.assertIn("functional-coverage-not-above-60-percent", reasons)
        reasons = self.reasons(ledger(n_features(4)), matrix([]))
        self.assertNotIn("functional-coverage-not-above-60-percent", reasons)
        self.assertEqual(reasons, [])
        no_applicable = [feature(applicable=False, critical=False) for _ in range(1)]
        self.assertIn(
            "functional-coverage-not-above-60-percent",
            self.reasons(ledger(no_applicable), matrix([])),
        )
        empty = self.reasons(ledger([]), matrix([]))
        self.assertIn("unfrozen-or-empty-feature-inventory", empty)
        self.assertIn("functional-coverage-not-above-60-percent", empty)
        not_list = self.reasons(ledger("features"), matrix([]))
        self.assertIn("unfrozen-or-empty-feature-inventory", not_list)
        self.assertReason(not_list, "invalid-feature-inventory")
        non_list_cases = self.reasons(ledger([feature()]), matrix("cases"))
        self.assertReason(non_list_cases, "invalid-case-matrix")
        self.assertReason(non_list_cases, "missing-core-happy")
        critical_hidden = self.reasons(
            ledger([feature(applicable=False, critical=True)]), matrix(three_cases())
        )
        self.assertReason(critical_hidden, "non-applicable-critical")

    def test_core_three_kinds_need_passed_cases_with_distinct_ids(self):
        for kind in ("happy", "negative", "edge"):
            with self.subTest(removed=kind):
                cases = [c for c in three_cases() if c["kind"] != kind]
                reasons = self.reasons(ledger([feature()]), matrix(cases))
                self.assertReason(reasons, "missing-core-" + kind)
        failed = three_cases()
        failed[0]["result"] = "failed"
        self.assertReason(
            self.reasons(ledger([feature()]), matrix(failed)), "missing-core-happy"
        )
        reused = three_cases()
        reused[1]["caseId"] = reused[0]["caseId"]
        reasons = self.reasons(ledger([feature()]), matrix(reused))
        self.assertIn("duplicate-case-id", reasons)
        non_critical = feature(critical=False)
        self.assertEqual(
            self.reasons(ledger([non_critical]), matrix([])), []
        )

    def test_malformed_inventory_and_matrix_are_rejected_even_without_critical(self):
        validated_non_critical = feature(critical=False)
        for bad_matrix in ("cases", {"cases": {}}, None, 3):
            with self.subTest(matrix=bad_matrix):
                reasons = self.reasons(ledger([validated_non_critical]), bad_matrix)
                self.assertReason(reasons, "invalid-case-matrix")
        self.assertReason(
            self.reasons("features", matrix([])), "invalid-feature-inventory"
        )
        self.assertReason(
            self.reasons(["features"], matrix([])), "invalid-feature-inventory"
        )


if __name__ == "__main__":
    unittest.main()
