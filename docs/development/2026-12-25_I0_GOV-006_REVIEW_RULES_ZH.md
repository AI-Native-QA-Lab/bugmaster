# GOV-006 核实现行审查规则

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-006（W0，I0，P0，R2；父任务 W0-03；依赖 GOV-003）
**环境：** macOS 27.3（26C62，arm64）；git 2.54.0（Apple Git-157）
**方式：** 只读对照两树 AGENTS、ADR-015/016、发布政策及相关治理文档；未修改规则文件，未暂存、未提交、未推送。
**证据：** [rule-sources.tsv](evidence/gov-006/rule-sources.tsv)、[commands-output.txt](evidence/gov-006/commands-output.txt)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 对照两树 AGENTS、ADR-015/016 和发布政策 |
| Acceptance Criteria | 记录规则版本、冲突与适用范围 |
| Verification | 核对 R2/R3 和 RI/IRR，冲突交所有者确认 |

## 规则源版本

`rule-sources.tsv` 给出 18 个规则源的 develop 工作区 SHA-256、旧主目录 SHA-256、最近提交与工作树状态。develop 为 `bccec37`（+本地差异），旧主目录为 detached `ac25f52`。两树所有规则源均不同：旧主目录停留在 Q15=B 及其前的政策文本，develop 已含 2026-11-22 所有者修订（`fa1a7d5`）与 2026-12-02 的工程规范同步（`e3f86cc`）。

| 规则源 | develop SHA-256（前16） | develop 最近提交 | 对旧主目录 | develop 工作树 |
|---|---|---|---|---|
| `AGENTS.md` | `9da9b5f36c1ec80f` | e3f86cc 2026-12-02 | 不同 | clean |
| `CONTRIBUTING.md` | `7ce32db1b87b40b4` | e3f86cc 2026-12-02 | 不同 | clean |
| `CONTRIBUTING.zh-CN.md` | `027a713f072e9ad1` | e3f86cc 2026-12-02 | 不同 | clean |
| `RELEASE_POLICY.md` | `1a80df8554589aa1` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/development/ADR-015-risk-based-dual-review.md` | `7bd8d3c3973f9e14` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/development/ADR-016-two-person-release-authorization.md` | `c03e35f8c2332900` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/development/DECISION_FREEZE_Q1_Q17_ZH.md` | `3f04683960a6f6d2` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/development/QUALITY_GATE_POLICY_ZH.md` | `f159391a2f17d396` | e3f86cc 2026-12-02 | 不同 | clean |
| `docs/development/DEVELOPMENT_PLAYBOOK_ZH.md` | `096442419228a683` | e3f86cc 2026-12-02 | 不同 | clean |
| `docs/development/CODEX_FULL_IMPLEMENTATION_PROMPT_ZH.md` | `fd4f2194e994be60` | e3f86cc 2026-12-02 | 不同 | clean |
| `docs/development/BUGMASTER_FINAL_MASTER_SPEC_ZH.md` | `d9f4016e5aa065c7` | e3f86cc 2026-12-02 | 不同 | 当前未提交 |
| `docs/development/BUGMASTER_IMPLEMENTATION_PLAN_ZH.md` | `613e6de449cf83b8` | 4a6ae72 2026-11-25 | 不同 | 当前未提交 |
| `docs/en/01-decisions.md` | `a7b23f7030c116a7` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/zh-CN/01-decisions.md` | `9bc3396de48abca9` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/zh-CN/08-implementation-governance.md` | `13169fff4ad4ba64` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/en/08-implementation-governance.md` | `a357b7b0bec6e49f` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/zh-CN/09-release-authorization.md` | `306b0e040d13abe0` | fa1a7d5 2026-11-22 | 不同 | clean |
| `docs/en/09-release-authorization.md` | `747f2a52803a5991` | fa1a7d5 2026-11-22 | 不同 | clean |

## 现行规则（以 `develop` 为准）

| 规则 | 版本/来源 | 适用范围 |
|---|---|---|
| **Q15 = D** | 项目所有者 2026-11-22 修订；`DECISION_FREEZE_Q1_Q17_ZH.md`、ADR-015、`docs/en/01-decisions.md`、`docs/zh-CN/01-decisions.md`、`RELEASE_POLICY.md`、`AGENTS.md`、`docs/*/08-implementation-governance.md` | 每个 PR 对准确 head 做 Codex 代码扫描；R2/R3 变更还对同一 head 做 Codex 安全扫描；项目所有者查看结果后手动合并；不要求独立真人 PR 审核/签署；不得自动合并。若后续证据显示实质问题，先列证据和影响与所有者讨论，不得单方面恢复旧 Q15=B。 |
| **Q16 = B** | 2026-11-18 起；ADR-016、`docs/*/09-release-authorization.md`、`RELEASE_POLICY.md` | 仅正式公开发布：RI 与 IRR 必须是**两名不同的真实自然人**，批准同一不可变 Commit、Manifest 与制品摘要；提交/制品/清单任一变化即失效；缺少第二名授权人时公开发布 No-Go（不影响本地开发与候选制品）。RI 可以是 Q15 的 IM/RA；IRR 不得与 RI 同一人。 |
| **Q15 与 Q16 的边界** | ADR-015、ADR-016、release 政策 | Q15 的 Codex 代码/安全扫描与所有者手动合并**不能替代** Q16 发布授权，也不能被描述为真人批准；Q16 的 IRR 发布批准不替代每个 PR 的 Q15 扫描。 |
| **R0–R3 动作授权** | AGENTS.md 信任与权限不变量 | 默认 R0 只读；R2 需要强制工具层动作级批准；R3 默认禁止；URL/输入只是候选目标；**与 Q15 PR 审查是不同门禁**，PR 扫描通过不授予目标动作权限。 |
| **分支与 PR 流程** | AGENTS.md（`e3f86cc`） | `develop` 为唯一持续开发分支；一个切片完成实现、验证、Q15 扫描与所有者确认后再开 `develop → main` 的 PR；一次一个 PR；合并后 `develop` 快进到 `main`；活动 PR 被 CI/扫描/所有者决定阻塞时暂停后续特性工作；旧 `codex/*` 分支为遗留。 |
| **覆盖率门禁** | `QUALITY_GATE_POLICY_ZH.md`（2026-12-02 起）、`.github/workflows/contract.yml`、`scripts/quality_gate.py` | 维护范围（`bugmaster_core` + `scripts`）单元行覆盖 100%，分支覆盖率单独报告；业务功能覆盖严格 >60%；每个核心功能 Happy/Negative/Edge 实际执行证据。当前 release 门禁为 No-Go。 |

## 冲突核对与裁决

| ID | 疑点/冲突 | 证据 | 裁决与适用范围 |
|---|---|---|---|
| C-01 | 两树 Q15 审核模型不一致：旧主目录 `AGENTS.md`、`RELEASE_POLICY.md`、`ADR-015`、ADR-016、`DECISION_FREEZE`、`01-decisions`、`08-implementation-governance` 仍是 Q15=B（R2 独立 Quality Reviewer、R3 独立 Security Reviewer）；develop 为 Q15=D | [commands-output.txt](evidence/gov-006/commands-output.txt) 第四～八节（AGENTS/ADR-015/ADR-016/RELEASE_POLICY/DECISION_FREEZE diff）；ADR-015“变更记录” | 以 develop 的 **Q15=D** 为准；依据项目所有者 2026-11-22 的修订（提交 `fa1a7d5`，已在 `origin/main`）。旧主目录是冻结的旧基线（GOV-001），其 Q15=B 文本不属于现行规则。**无需新增所有者确认**。 |
| C-02 | 同一质量策略文件同时存在 85% 与 100% 两条变更记录 | `QUALITY_GATE_POLICY_ZH.md` 第 34–35 行；`2026-12-02_W0_CROSS_CONTRACT_REVIEW_ZH.md`；[commands-output.txt](evidence/gov-006/commands-output.txt) 第十一节 | 2026-12-02 决定将单元行覆盖门槛**恢复为 100%**，明确取代 2026-12-01 的 85%。以 100% 为准；GOV-004（2026-12-25）实测 `covered_lines == num_statements` 为 3929/3929，并运行了 `contract.yml` 的 100% 断言（PASS）。 |
| C-03 | 历史 TDD/PR 文档仍保留“等待独立质量审查/独立安全审查”字样 | 例如 `2026-11-19_SESSION_SCHEMA_TDD_ZH.md`、`2026-11-18_CI_COVERAGE_ASSERTION_TDD_ZH.md`、`2026-11-19_ACTION_RECONCILIATION_ENUMERATION_TDD_ZH.md` | 这些是带日期的历史记录；ADR-015 变更记录明确“旧 TDD、PR 和审查记录保留当时状态，不代表现行规则”。不按它们恢复独立真人 Q15 签署。 |
| C-04 | 容易把 Q15 PR 扫描、Q16 发布授权、R2 目标动作审批混为同一“审核” | `AGENTS.md` 信任与权限不变量；ADR-016；`docs/*/09-release-authorization.md`；`2026-11-22_BROWSER...` 的四类真人决定 | 三类门禁独立：Q15 仅 PR 审查；Q16 仅发布授权；R2 动作审批仅目标系统执行。任一通过都不豁免其它两项。 |
| C-05 | 旧主目录独有文档仍有 Q15=B 描述（11-22 草稿） | GOV-002：该文件为“已覆盖”，develop 已有后续修订 | 以 develop 的已修订调研版为准；旧草稿保留但非现行规则。 |

**未决冲突：无。** 上述冲突均可由仓库内已记录的所有者修订/取代说明解决，不需要再向所有者提出新的裁决请求。若后续出现新的证据或未覆盖的情形，按 ADR-015 与 AGENTS 的要求单列对象、依据、影响，与项目所有者讨论。

## R2/R3 与 RI/IRR 核对

| 检查 | 现行要求 | 现状 |
|---|---|---|
| R2 PR 改动 | Q15：每个 PR 有 Codex 代码扫描；R2/R3 追加 Codex 安全扫描，绑定准确 head | 规则现行；本次 GOV-006 本身为 R2，尚未提交 PR，未产生 Q15 扫描记录；提交前需补。 |
| R3 PR 改动 | 同上（安全扫描为必需）；同时目标系统 R3 动作默认禁止 | 现行规则；不因 Codex 扫描或所有者合并而放宽动作授权。 |
| R2/R3 目标动作 | AGENTS：R2 需要强制工具层动作级批准；R3 默认禁止；仅提示词授权不生效 | 现行不变。与 Q15 的 PR 审查是不同门禁。 |
| RI / IRR | Q16：两名不同真实自然人；同一 Commit/Manifest/制品摘要；任一项变化需重验 | 现行；目前没有 Q16 授权证据，公开发布 No-Go。 |
| 自审 | Q16 不得自审（RI 不得同时为 IRR）；Q15 不要求独立真人 PR 签署 | 两者不冲突：Q15 的 Codex 扫描为 AI 审查，不冒充真人；Q16 仍要求两人。 |

## 判定与边界

1. 已记录 18 个规则源的 develop/旧主目录版本（SHA-256、最近提交、差异关系）；现行规则以 develop 为准。
2. 发现并记录了 5 项历史/树间疑点，均已有所有者修订或历史说明可裁决；**无新增未决冲突**。
3. R2/R3 的 PR 扫描与动作授权、Q16 的 RI/IRR 双人发布授权分别核对；Q15 不要求独立真人 PR 签署，Q16 仍要求两名不同真人。公开 Release 仍为 No-Go。
4. 证据边界：只做文档对照与检索，未运行测试（GOV-004 另有记录），未执行 Q15 扫描；本记录不构成任何 PR 的 Q15 完成证据或发布授权。
5. Backlog：Q15 的 GOV-006 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-006_REVIEW_RULES_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
MAIN=/Users/inaodeng/Code/bugmaster
diff -u "$MAIN/AGENTS.md" "$WT/AGENTS.md"
diff -u "$MAIN/RELEASE_POLICY.md" "$WT/RELEASE_POLICY.md"
diff -u "$MAIN/docs/development/ADR-015-risk-based-dual-review.md" "$WT/docs/development/ADR-015-risk-based-dual-review.md"
git -C "$WT" show -s --format='%H %ci %s' fa1a7d5
git -C "$WT" merge-base --is-ancestor fa1a7d5 origin/main; echo $?
```

完整原始输出见 [commands-output.txt](evidence/gov-006/commands-output.txt)，逐项摘要与哈希见 [rule-sources.tsv](evidence/gov-006/rule-sources.tsv)。
