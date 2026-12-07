# v0.1 全量剩余工作实施与验证记录

- 日期：2026-12-07
- 范围：对照最终主规范与 W0–W11 计划，汇总可由仓库实现和验证的剩余义务；一个完整 PR。
- 基线：PR #23 已合入 `main`，合并提交 `b3c99aa6ec42e878d9f89d9d5623d2255b6da8a0`；`develop` 已快进并推到同一提交。
- 用户确认：将剩余工作合并为一个总 PR，覆盖原逐切片 PR 节奏；保留强 TDD、Q15、人工手动合并及真实发布门禁。
- 发布边界：不把 Schema/单元测试/清单结构写成真实宿主、目标站点、Benchmark、可信身份或发布签署证据。外部条件缺失时继续 fail-closed 并标记 BLOCKED/NO-GO。

## 基线验证

环境为 macOS、Python 3.12.16。临时依赖固定为 `jsonschema[format-nongpl]==4.26.0` 与 `coverage.py==7.13.3`，位于 `/private/tmp/bugmaster-v01-deps`，未修改仓库依赖声明。

| 检查 | 结果 |
|---|---|
| `scripts/check_branding.py` | PASS |
| `scripts/validate_catalog.py` | PASS（11 Skills / 16 Patterns 结构） |
| `scripts/validate_benchmark.py` | PASS（50 项结构；NOT_RUN 正式 Eval） |
| Unit | PASS，755/755 |
| Contracts | PASS，137/137 |
| Security | PASS，1/1 |
| `bugmaster_core` + `scripts` 单元覆盖 | PASS，行 3608/3608；分支 1346/1346 |
| 发布质量门禁 | NO-GO（预期）：inventory 未冻结，无真实功能验证，核心 Happy/Negative/Edge 无执行证据 |

未设置 `PYTHONPATH` 时，首次单元/契约测试因 Python 3.12 环境缺少 `jsonschema` 失败；安装锁定依赖到临时目录后，同一基线测试通过。该环境问题不是代码 RED。

## Task 1 — W1 一等契约 Schema 闭包

**RED**：先增加 `tests/contracts/test_complete_contract_bundle.py`，检查规范要求的一等契约是否都存在，并验证未知字段/版本、授权边界和证明引用约束。命令：

```bash
PYTHONPATH=/private/tmp/bugmaster-v01-deps python3.12 -m unittest discover -s tests/contracts -p test_complete_contract_bundle.py -v
```

结果：FAIL，7 个测试共 40 个子项错误，均因 `schema-not-found`；缺少 Test Surface、Scope Proposal、Experiment、Evidence Manifest、Session Summary、Report、Regression Recommendation、Release Manifest 与独立 Release Approval Schema。

**GREEN**：新增上述 9 个 Draft 2020-12 封闭 Schema；范围提案状态限定为 `pending_authorization`，实验保持计划语义，标记为已验证的 Evidence 要求 attestation 引用，Release Approval 与 Manifest 分离并显式绑定 commit/manifest/artifact-set 摘要。补齐英文/中文统一契约与 Schema 说明。

定向契约：PASS，7/7；全量契约：PASS，144/144；Schema Registry 单元：PASS，63/63；`git diff --check`：PASS。实现仅闭合结构规则；Evidence 持久化与来源认证、报告生成、签名/身份验证、执行授权仍待后续任务实现或外部可信提供方验证。

## 总体验证待补

本记录随 W0–W11 逐项补入 RED/GREEN/VERIFY、命令、运行环境、覆盖和未完成边界。Codex Q15 扫描、远端 CI、真实宿主与 Q16 结论均待最终提交时重新核验。
