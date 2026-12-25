# GOV-004 重建测试基线

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-004（W11，I0，P0，R3；父任务 W11-01；依赖 GOV-002）
**环境：** macOS 27.3（26C62，arm64）；Darwin 27.3.0；git 2.54.0（Apple Git-157）；Python 3.12.16；pip 26.2.2；coverage 7.13.3；jsonschema 4.26.0
**隔离环境：** 新建 `python3.12 -m venv /tmp/gov004-research/venv`；未使用系统 Python，也未复用既有共享依赖目录。
**证据：** [commands-output.txt](evidence/gov-004/commands-output.txt)、[unit.log](evidence/gov-004/unit.log)、[contracts.log](evidence/gov-004/contracts.log)、[security.log](evidence/gov-004/security.log)、[coverage-report.txt](evidence/gov-004/coverage-report.txt)、[coverage-summary.json](evidence/gov-004/coverage-summary.json)、[pip-freeze.txt](evidence/gov-004/pip-freeze.txt)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 隔离安装 Python 3.12 固定依赖 |
| Acceptance Criteria | 记录环境、快照、三套测试和覆盖 |
| Verification | 按 contract.yml 重跑，记录跳过项 |

## 环境与快照

- 快照：`HEAD` = `bccec3761b58a41b4e8ffcd72452f528a7646019`（`develop`）；`origin/main` = `origin/develop` = `b3c99aa6ec42e878d9f89d9d5623d2255b6da8a0`。
- 工作树：`git status --porcelain=v1` 为 22 个已跟踪修改 + 13 个未跟踪（GOV-002 的存量 29 项 + GOV-001/002/003 记录与证据 6 项）；`git diff --shortstat` = `22 files changed, 464 insertions(+), 145 deletions(-)`；`status --porcelain` SHA-256 `b3355d471babecd3c4b8055f553639b2f83c35408a30e775074a18a30d48560c`。
- 直接固定的依赖与 CI 一致：`coverage==7.13.3`、`jsonschema[format-nongpl]==4.26.0`（安装后 `jsonschema==4.26.0`）。完整 `pip freeze`（含传递依赖）见 [pip-freeze.txt](evidence/gov-004/pip-freeze.txt)。
- 安装命令：`python3.12 -m venv /tmp/gov004-research/venv`；`/tmp/gov004-research/venv/bin/python -m pip install coverage==7.13.3 'jsonschema[format-nongpl]==4.26.0'` → exit 0。pip 提示用户缓存目录不可写并自动禁用缓存，安装仍成功。
- 运行时版本：`Python 3.12.16 (main, Oct 25 2026, 18:24:37) [Clang 21.0.0]`；coverage 7.13.3；jsonschema 4.26.0。

## 三套测试（按 `.github/workflows/contract.yml`）

| 套件 | 命令 | 结果 | 跳过 |
|---|---|---|---:|
| 单元 | `python -m unittest discover -s tests/unit -v` | PASS，**784/784**，exit 0，21.386s | 0 |
| 契约 | `python -m unittest discover -s tests/contracts -v` | PASS，**147/147**，exit 0，3.729s | 0 |
| 安全 | `python -m unittest discover -s tests/security -v` | PASS，**1/1**，exit 0，0.002s | 0 |

- 三份日志中均没有 `skipped` 记录。
- 与 2026-12-07 记录中的 782 单测、144 契约相比，本轮实测为 784/147；这是工作树内已存在但尚未提交的测试新增（见 GOV-002 的 `tests/contracts/test_complete_contract_bundle.py` 等），以本轮实际日志为准。
- 日志：[unit.log](evidence/gov-004/unit.log)、[contracts.log](evidence/gov-004/contracts.log)、[security.log](evidence/gov-004/security.log)。

## 覆盖率（与 CI 相同的 branch coverage）

```bash
COVERAGE_FILE=/tmp/gov004-research/.coverage \
  python -m coverage run --branch --source=bugmaster_core,scripts -m unittest discover -s tests/unit
COVERAGE_FILE=/tmp/gov004-research/.coverage python -m coverage json -o /tmp/gov004-research/coverage.json
COVERAGE_FILE=/tmp/gov004-research/.coverage python -m coverage report -m
```

- `coverage run`：PASS，784 tests，exit 0；`coverage json` / `report`：exit 0。
- `contract.yml` 的 JSON 断言（`covered_lines == num_statements` 且类型、范围合法）→ **PASS**。

| 指标 | 结果 |
|---|---:|
| 语句（covered_lines / num_statements） | 3929 / 3929 |
| 遗漏语句 | 0 |
| 分支（covered_branches / num_branches） | 1502 / 1502 |
| 部分分支 | 0 |
| 行覆盖率 / 分支覆盖率 | 100% / 100% |

- 完整逐文件表见 [coverage-report.txt](evidence/gov-004/coverage-report.txt)；totals 与缺失行摘要在 [coverage-summary.json](evidence/gov-004/coverage-summary.json)。
- Coverage 数据文件与报告只写在 `/tmp/gov004-research/`；未在仓库生成 `.coverage` 或 `coverage.json`。

## contract.yml 其余检查与补充自查

| 检查 | 结果 |
|---|---|
| `python scripts/validate_catalog.py` | PASS，`PASS catalog/registry` |
| `python scripts/validate_benchmark.py` | PASS，`PASS benchmark manifest structure (NOT executed)` |
| `python scripts/check_branding.py` | PASS，`Brand and Skill name scan: PASS` |
| 补充：`python scripts/quality_gate.py --mode release --coverage /tmp/gov004-research/coverage.json` | **NO-GO，exit 1（预期）**：`unfrozen-or-empty-feature-inventory`、`functional-coverage-not-above-60-percent`、45 项 `missing-core-*` |

说明：`validate_benchmark.py` 仅校验 50 项结构，场景仍为 NOT_RUN；release 门禁的 NO-GO 是真实证据不足时的 fail-closed 结果，不是测试失败。

## 判定与边界

1. 已记录环境（隔离 venv、Python 3.12.16、直接固定依赖）、快照（`bccec37` + 22 修改 + 13 未跟踪）、三套测试（784/147/1，均为 0 跳过）和覆盖率（语句 3929/3929、分支 1502/1502）。
2. 单元行/分支覆盖率 100% 只说明 `bugmaster_core` + `scripts` 的代码覆盖，不等于业务功能覆盖；release 门禁仍为 NO-GO，未据此声称真实 API/Browser 执行、Benchmark、双宿主或发布授权。
3. 本轮仅运行测试与静态检查，未修改生产代码，未向仓库安装依赖；venv 位于 `/tmp`，不随仓库交付。未运行 Q15 代码/安全扫描。
4. Backlog：Q15 的 GOV-004 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-004_TEST_BASELINE_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
python3.12 -m venv /tmp/gov004-verify-venv
/tmp/gov004-verify-venv/bin/python -m pip install coverage==7.13.3 'jsonschema[format-nongpl]==4.26.0'
cd "$WT"
PY=/tmp/gov004-verify-venv/bin/python
$PY -m unittest discover -s tests/unit -v
$PY -m unittest discover -s tests/contracts -v
$PY -m unittest discover -s tests/security -v
COVERAGE_FILE=/tmp/gov004-research/.coverage $PY -m coverage run --branch --source=bugmaster_core,scripts -m unittest discover -s tests/unit
COVERAGE_FILE=/tmp/gov004-research/.coverage $PY -m coverage report -m
```

原始输出、退出码与完整统计见 [commands-output.txt](evidence/gov-004/commands-output.txt)。
