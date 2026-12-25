# GOV-005 审计质量门禁

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-005（W11，I0，P0，R3；父任务 W11-01；依赖 GOV-004）
**环境：** macOS 27.3（26C62，arm64）；Darwin 27.3.0；git 2.54.0（Apple Git-157）；Python 3.12.16
**方式：** 只读复现。直接调用 `scripts/quality_gate.py` 的 `validate_functional()`，不 mock 校验逻辑；本轮未修改任何门禁代码。
**证据：** [audit-before.txt](evidence/gov-005/audit-before.txt)、[reproduce_gate_audit.py](evidence/gov-005/reproduce_gate_audit.py)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 对照质量政策与脚本 |
| Acceptance Criteria | 每个误判有输入和预期拒绝原因 |
| Verification | 复现五类非法台账及 60% 边界 |

## 审计范围

- 政策：[QUALITY_GATE_POLICY_ZH.md](QUALITY_GATE_POLICY_ZH.md) 的 GATE-F60（业务功能覆盖严格 >60%）与 GATE-C3（每个核心功能 Happy/Negative/Edge 三类真实执行用例）。
- 脚本：`scripts/quality_gate.py` 的 `validate_functional(ledger, matrix)`。
- 复现脚本构造一份合法基线（1 个 applicable+validated+critical 功能，3 个 passed 且带引用与同一 Oracle 的用例），逐个只改一项，打印输入、期望拒绝原因、实际返回的 reasons 并判定。合法基线返回 `[]`，可排除“脚本总是拒绝”的假阳性。
- 运行：`BUGMASTER_ROOT=<develop 工作树> python3.12 reproduce_gate_audit.py`；修改前 exit 1（发现被错误接受），原始输出见 [audit-before.txt](evidence/gov-005/audit-before.txt)。

## 误判清单（修改前）

| ID | 输入（只改一项的非法台账） | 修改前实际结果 | 预期拒绝原因 | 对应任务 |
|---|---|---|---|---|
| M1 | `frozen` 为字符串 `"false"`，或 `"true"`，或整数 `1` | `[]`（被接受） | `unfrozen-or-empty-feature-inventory` | GATE-001 |
| M2 | 删除 `critical` 字段且 `cases` 为 `[]` | `[]`（被接受；`if not f.get("critical")` 直接跳过核心检查） | 至少 `invalid-feature-critical:F-CORE` | GATE-002 |
| M2b | 两个 validated 义务中，`F-SECOND.applicable` 为 `null` | `[]`（被接受；分母被缩到 1 个 applicable） | `invalid-feature-applicable:F-SECOND` | GATE-002 |
| M3 | 三个核心用例中 happy 的 `caseId` 缺失（`None`） | `[]`（被接受） | `invalid-case-id` | GATE-003 |
| M4 | `validated` 功能的 `evidenceRefs` 为 `[" "]` | `[]`（被接受） | `invalid-feature-evidence-refs:F-CORE` | GATE-004 |
| M5 | `validated` 功能的 `oracleRef` 为 `" "` | `[]`（被接受） | `invalid-feature-oracle-ref:F-CORE` | GATE-004 |

要点：`frozen` 只做了真值判断（任意非空字符串/非零整数都被当成已冻结）；`critical` 缺省或非法类型会被 `if not f.get("critical")` 当作“非核心”跳过；`caseId`、引用字符串没有非空白校验。以上均违反 `QUALITY_GATE_POLICY_ZH.md` 的 fail-closed 口径。

## 60% 边界与对照

| 探针 | 修改前实际结果 | 判定 |
|---|---|---|
| 合法基线（1 个 validated critical + 3 类用例） | `[]` | 正确通过 |
| 5 个 applicable、3 个 validated（恰好 60%） | `["functional-coverage-not-above-60-percent"]` | 正确拒绝（严格 >60%） |
| 5 个 applicable、4 个 validated（80%） | `[]` | 正确通过 |
| `frozen` 为 `null` | `["unfrozen-or-empty-feature-inventory"]` | 正确拒绝（对照） |
| `critical` 正常且无场景 | `missing-core-happy/negative/edge:F-CORE` | 正确拒绝（对照） |

复现汇总：12 个探针中 **8 个非法输入被接受**（M1 三个取值、M2、M2b、M3、M4、M5）。60% 边界与三个对照项行为正确，问题集中在类型/空白/缺字段校验。

## 判定

1. 五类非法台账（字符串冻结标志、缺 critical、缺 caseId、空白 evidenceRefs、空白 oracleRef）均有可复现输入、修改前的实际返回与预期拒绝原因；另记录一项同源的 applicable 缺字段导致分母被缩小的问题。
2. 已确认 GATE-001～GATE-004 的修复对象；交叉引用与分母规则归 GATE-005/006/007。修复与回归记录见 [GATE-001–007 修复记录](2026-12-25_I0_GATE-001_007_GATE_HARDENING_ZH.md)。
3. 证据边界：本轮仅为审计与复现，未修改 `quality_gate.py`、测试或政策文件；未声称修复。复现脚本与原始输出已随仓库保存；修复后脚本会将上述探针判为拒绝。
4. Backlog：Q15 的 GOV-005 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-005_GATE_AUDIT_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
BUGMASTER_ROOT="$WT" python3.12 docs/development/evidence/gov-005/reproduce_gate_audit.py
```

修改前输出应为 exit 1、`accepted_illegal=8`；GATE-001–007 修复后应变为 exit 0、`accepted_illegal=0`。
