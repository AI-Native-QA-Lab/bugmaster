# GATE-001–007 / ENG-001–002 质量门禁加固记录

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GATE-001～007（W11，I0，P0，R3）+ ENG-001（修复冻结误判）+ ENG-002（补齐台账负例），父任务 W11-01
**依赖：** [GOV-005 审计](2026-12-25_I0_GOV-005_GATE_AUDIT_ZH.md)（复现五类误判，已完成）
**环境：** macOS 27.3（26C62，arm64）；git 2.54.0（Apple Git-157）；隔离 venv `/tmp/gov004-research/venv`（Python 3.12.16、coverage 7.13.3、jsonschema 4.26.0）
**证据：** [evidence/gate-001-007/](evidence/gate-001-007/commands-output.txt)、[red.log](evidence/gate-001-007/red.log)、[green-new-tests.log](evidence/gate-001-007/green-new-tests.log)、[coverage-report.txt](evidence/gate-001-007/coverage-report.txt)

## 验收映射

| 任务 | Q15 验收要点 | 实现与测试 |
|---|---|---|
| ENG-001 修复冻结误判 | 仅布尔 true 满足冻结条件 | `frozen is True`；`test_frozen_must_be_boolean_true` |
| GATE-001 严格验证冻结类型 | 仅 true 通过冻结检查；字符串 false/true、1、null、缺失及布尔对照 | 同上；全部对照输入见测试 |
| GATE-002 校验义务结构 | 缺字段不可跳过核心要求；强制 critical、applicable 和状态类型 | `test_feature_structure_requires_booleans_and_text_status` |
| GATE-003 校验 Case ID | 缺失、空白、重复全部拒绝 | `test_case_identity_requires_nonblank_types_and_unique_ids` |
| GATE-004 校验引用形态 | 空白和错误类型均不能计数 | `test_blank_or_wrong_type_refs_do_not_count` |
| GATE-005 核对跨台账引用 | 未知功能、错配引用拒绝 | `test_cross_ledger_links_version_feature_and_oracle` |
| GATE-006 核对功能覆盖分母 | 恰好 60% 拒绝，缩小分母不能通过 | `test_denominator_boundary_and_unreviewed_or_empty_inputs` |
| ENG-002 补齐台账负例 | 所有非法输入均拒绝且正例保留 | 上面 GATE-002～007 的回归集合 + 合法基线测试 |
| GATE-007 校验核心三类用例 | 缺一类或没有对应证据均拒绝 | `test_core_three_kinds_need_passed_cases_with_distinct_ids` |

## 严格 TDD 证据

- **RED**：先新增 `tests/unit/test_quality_gate_rules.py`（8 个测试方法、多个 subTest），在尚未修改 `scripts/quality_gate.py` 的 develop 工作树上运行：
  `PYTHONDONTWRITEBYTECODE=1 /tmp/gov004-research/venv/bin/python -m unittest discover -s tests/unit -p 'test_quality_gate_rules.py' -v`
  → exit 1，`FAILED (failures=28, errors=2)`。记录了 28 个断言失败，以及旧实现在 `caseId=['CASE']`（`TypeError: unhashable type: 'list'`）与 `features` 非列表（`TypeError: string indices must be integers`）上的崩溃。完整输出：[red.log](evidence/gate-001-007/red.log)
- **GREEN**：修改 `scripts/quality_gate.py` 后，同一命令 → exit 0，`Ran 8 tests ... OK`（[green-new-tests.log](evidence/gate-001-007/green-new-tests.log)）。
- **回归**：全量 `tests/unit` 792/792 OK、`tests/contracts` 147/147 OK、`tests/security` 1/1 OK（日志见证据目录）。
- **既有测试夹具调整（未弱化断言）**：新增契约要求 `version` 一致、case 与 feature 的 Oracle 引用一致。3 个既有测试（`tests/unit/test_script_tools.py` 2 处、`tests/contracts/test_quality_gate.py` 的 `test_core_requires_three_real_cases`）的夹具补 `"version": "0.1"` 并把 `oracleRef` 统一为 feature 的 Oracle；断言本身未改。
- **REFACTOR/VERIFY**：见下方覆盖率和门禁结果。

## 修复内容（`scripts/quality_gate.py::validate_functional`）

- **GATE-001 / ENG-001 — 冻结标志**：`data.get('frozen') is not True or not features` → `unfrozen-or-empty-feature-inventory`。`False`、`"false"`、`"true"`、`1`、`0`、`None`、`[]`、`{}`、缺失均拒绝；仅布尔 `True` 通过。
- **GATE-002 — 义务结构**：`applicable`、`critical` 必须是 `bool`（`type(...) is bool`），`status` 必须是非空白字符串，`id` 必须是非空白字符串，非 dict 条目拒绝。缺 `critical` 不再被 `if not f.get(...)` 跳过，而是报 `invalid-feature-critical:<id>`；`critical is True` 但 `applicable is not True` 报 `non-applicable-critical:<id>`（防止把核心义务藏在分母之外）。原因码：`invalid-feature-{applicable,critical,status,id,structure}:<id或序号>`。
- **GATE-003 — Case ID**：`caseId` 必须是非空白 `str`；缺失/空白/类型错误报 `invalid-case-id:<index>`，重复报 `duplicate-case-id`。无效 ID 的用例不计入核心三类匹配。
- **GATE-004 — 引用形态**：`evidenceRefs` 必须是「逐项非空白字符串的 list」，`validated` 义务还要求非空；`oracleRef` 必须为非空白字符串（非 validated 时允许 `None`，`validated` 时不允许）；`passed` 用例的 `evidenceRef`、`oracleRef` 必须非空白字符串。违规分别报 `invalid-feature-evidence-refs:<id>`、`invalid-feature-oracle-ref:<id>`、`invalid-case-evidence-ref:<caseId>`、`invalid-case-oracle-ref:<caseId>`；这些义务/用例不进入分子，相关核心类别同时报 `missing-core-*:<fid>`。单空格、空字符串、空数组、错误类型、`None` 均不能计数。
- **GATE-005 — 跨台账引用**：ledger 与 matrix 的 `version` 必须为非空白字符串且一致，否则 `version-mismatch`；用例的 `featureId` 必须是已存在的 feature（否则 `unknown-feature-reference:<caseId>`；缺失报 `invalid-case-feature-ref:<caseId>`）；用例带 `oracleRef` 时必须等于其 feature 的 `oracleRef`（否则 `mismatched-oracle-reference:<caseId>`）。
- **GATE-006 — 分母**：分母继续为 `applicable is True` 的义务（现在类型严格校验），分子为 `status == "validated"` 且引用合法的义务；`if not applicable or len(passed)*5 <= len(applicable)*3` 把恰好 60% 判为不通过（3/5 拒绝、4/5 通过），空 applicable 清单拒绝。缺失/非法 `applicable`、隐藏 critical 均以结构原因拒绝。
- **GATE-007 — 核心三类**：仅 `critical is True` 的义务需要核心用例；对 `happy`/`negative`/`edge` 每一类都要求 `result == "passed"` 且带非空白 `caseId`、`evidenceRef`、`oracleRef` 的匹配；缺任意一类报 `missing-core-<kind>:<fid>`。重复 Case ID 由 "duplicate-case-id" 拒绝（跨类复用同一 ID 不可通过）。

## 验证结果

| 检查 | 结果 |
|---|---|
| 新增加固测试 | PASS，8/8（含 subTest），exit 0 |
| `tests/unit` | PASS，792/792，exit 0 |
| `tests/contracts` | PASS，147/147，exit 0 |
| `tests/security` | PASS，1/1，exit 0 |
| 覆盖率（`--branch --source=bugmaster_core,scripts`） | PASS，语句 **3987/3987**、分支 **1548/1548**（均 100%，0 missing） |
| `scripts/validate_catalog.py` | PASS，`PASS catalog/registry` |
| `scripts/validate_benchmark.py` | PASS（结构；场景仍 NOT_RUN） |
| `scripts/check_branding.py` | PASS |
| 真实台账 `quality_gate.py --mode release --coverage ...` | **NO-GO，exit 1（预期）**：`unfrozen-or-empty-feature-inventory`、`functional-coverage-not-above-60-percent`、45 项 `missing-core-*`；无新增误报 |
| GOV-005 复现脚本（修复后） | exit 0，`accepted_illegal=0`（修复前 8） |
| `git diff --check` | exit 0 |

覆盖报告：[coverage-report.txt](evidence/gate-001-007/coverage-report.txt)、[coverage-summary.json](evidence/gate-001-007/coverage-summary.json)；原始日志：[commands-output.txt](evidence/gate-001-007/commands-output.txt)。

## 边界与未做事项

- 本轮只改 `scripts/quality_gate.py`（+新增/调整测试），未提交、未推送、未创建 PR；未进行 R3 改动要求的 Q15 代码/安全扫描（PR 阶段按准确 head 记录）。
- 60% 分母的“已批准版本”无法仅凭同一文件自证：本轮阻止缺/错类型 `applicable`、隐藏 critical、空清单与未冻结 ledger；如果有人在保持 `frozen=true`、`version` 相同的情况下同时改写台账内容，本地脚本没有外部批准摘要可比对。这一边界保留给版本化审批/审计，不声称已由本门禁解决。
- `quality_gate.py` 仍不认证证据来源、Oracle 或真实执行；`Local ledger gate passed` 不等于发布通过。没有重跑真实 API/Browser、Benchmark 或双宿主。
- 剩余 I0 任务（GATE-008/009、ENG-003 以后、DOC/AUD/其他 GOV 等）未在本轮处理。
- Backlog：`ENG-001`、`ENG-002`、`GATE-001`～`GATE-007` 共 9 行的 `State` 由 `planned` 改为 `done`，`Evidence` 均指向 `docs/development/2026-12-25_I0_GATE-001_007_GATE_HARDENING_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
PY=/tmp/gov004-research/venv/bin/python
cd "$WT"
$PY -m unittest discover -s tests/unit -p 'test_quality_gate_rules.py' -v
$PY -m unittest discover -s tests/unit
$PY -m unittest discover -s tests/contracts
$PY -m unittest discover -s tests/security
COVERAGE_FILE=/tmp/gate-hardening/.coverage $PY -m coverage run --branch --source=bugmaster_core,scripts -m unittest discover -s tests/unit
COVERAGE_FILE=/tmp/gate-hardening/.coverage $PY -m coverage report -m
$PY scripts/quality_gate.py --mode release --coverage /tmp/gate-hardening/coverage.json
BUGMASTER_ROOT="$WT" python3.12 docs/development/evidence/gov-005/reproduce_gate_audit.py
```
