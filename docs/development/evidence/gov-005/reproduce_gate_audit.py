#!/usr/bin/env python3
"""GOV-005：复现 quality_gate.py 对非法台账的误判（只读调用现有校验函数）。"""
import json
import os
import sys
import tempfile
from pathlib import Path


def find_root():
    for candidate in [Path(__file__).resolve(), *Path(__file__).resolve().parents]:
        if (candidate / "scripts" / "quality_gate.py").is_file():
            return candidate
    raise SystemExit("BUGMASTER_ROOT/scripts/quality_gate.py not found")


ROOT = Path(os.environ.get("BUGMASTER_ROOT") or find_root())
sys.path.insert(0, str(ROOT / "scripts"))
from quality_gate import validate_functional  # noqa: E402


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


def run(ledger_doc, matrix_doc):
    with tempfile.TemporaryDirectory() as tmp:
        ledger_path = Path(tmp) / "feature_coverage.json"
        matrix_path = Path(tmp) / "core_case_matrix.json"
        ledger_path.write_text(json.dumps(ledger_doc, ensure_ascii=False), encoding="utf-8")
        matrix_path.write_text(json.dumps(matrix_doc, ensure_ascii=False), encoding="utf-8")
        return validate_functional(ledger_path, matrix_path)


def five_cases():
    features = []
    for index in range(5):
        features.append(
            feature(
                id="F-%d" % index,
                critical=False,
                evidenceRefs=["run"] if index < 3 else [],
                oracleRef="oracle-1" if index < 3 else None,
                status="validated" if index < 3 else "planned",
            )
        )
    return features


missing_critical = feature()
missing_critical.pop('critical')

probes = [
    ("控制-合法基线", ledger([feature()]), matrix(three_cases()), "通过（无原因）"),
    ("P1 字符串冻结标志 false", ledger([feature()], frozen="false"), matrix(three_cases()), "拒绝：unfrozen-or-empty-feature-inventory"),
    ("P1 字符串冻结标志 true", ledger([feature()], frozen="true"), matrix(three_cases()), "拒绝：unfrozen-or-empty-feature-inventory"),
    ("P1 冻结标志 1", ledger([feature()], frozen=1), matrix(three_cases()), "拒绝：unfrozen-or-empty-feature-inventory"),
    ("P1 冻结标志 null", ledger([feature()], frozen=None), matrix(three_cases()), "拒绝：unfrozen-or-empty-feature-inventory"),
    ("P2 缺 critical 且无场景", ledger([missing_critical]), matrix([]), "至少拒绝：invalid-feature-critical:F-CORE"),
    ("P3 三个核心用例中 happy 缺 caseId", ledger([feature()]), matrix([case("happy", caseId=None), case("negative"), case("edge")]), "拒绝：invalid-case-id"),
    ("P4 evidenceRefs 为单空格数组", ledger([feature(evidenceRefs=[" "])]), matrix(three_cases()), "拒绝：invalid-feature-evidence-refs:F-CORE"),
    ("P5 feature.oracleRef 为单空格", ledger([feature(oracleRef=" ")]), matrix(three_cases()), "拒绝：invalid-feature-oracle-ref:F-CORE"),
    ("边界 3/5=60% 未超过", ledger(five_cases()), matrix([]), "拒绝：functional-coverage-not-above-60-percent"),
    ("边界 4/5=80% 超过", ledger([dict(f, status="validated", evidenceRefs=["run"], oracleRef="oracle-1") if f["id"] == "F-3" else f for f in five_cases()]), matrix([]), "通过（无原因）"),
    ("相关-缺 applicable 的 validated 义务", ledger([feature(), feature(id="F-SECOND", applicable=None)]), matrix(three_cases()), "拒绝：invalid-feature-applicable:F-SECOND"),
]


def main():
    print("GOV-005 quality_gate 误判复现")
    print("ROOT=" + str(ROOT))
    print("validate_functional from scripts/quality_gate.py（当前实现，未修改）")
    print()
    accepted_bad = 0
    for name, ledger_doc, matrix_doc, expected in probes:
        reasons = run(ledger_doc, matrix_doc)
        # 判定：预期拒绝的探针若返回空列表，视为被错误接受。
        expect_reject = expected.startswith("拒绝") or expected.startswith("至少拒绝")
        wrong = expect_reject and not reasons
        if wrong:
            accepted_bad += 1
        verdict = "MISJUDGED(ACCEPTED)" if wrong else "OK"
        print("--- " + name)
        print("  input: ledger.frozen=%r features=%d; matrix.cases=%d" % (
            ledger_doc.get("frozen"), len(ledger_doc.get("features", [])), len(matrix_doc.get("cases", []))))
        print("  expected: " + expected)
        print("  actual reasons: " + json.dumps(reasons, ensure_ascii=False))
        print("  verdict: " + verdict)
    print()
    print("SUMMARY: probes=%d accepted_illegal=%d" % (len(probes), accepted_bad))
    return 1 if accepted_bad else 0


if __name__ == "__main__":
    sys.exit(main())
