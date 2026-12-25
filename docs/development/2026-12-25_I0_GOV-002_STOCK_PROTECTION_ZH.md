# GOV-002 保护存量修改

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-002（W0，I0，P0，R2；父任务 W0-03；依赖 GOV-001）
**环境：** macOS 27.3（26C62，arm64）；Darwin 27.3.0；git 2.54.0（Apple Git-157）；Python 3.12.16
**方式：** 只读比对两树 diff、文件摘要与暂存区；不清理、不切换、不暂存、不提交；除更新 Q15 本行外不改写任何存量文件。
**证据：** [inventory.tsv](evidence/gov-002/inventory.tsv)、[commands-output.txt](evidence/gov-002/commands-output.txt)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 逐项比对两树已跟踪及未跟踪改动 |
| Acceptance Criteria | 每项标明保留、已覆盖或待确认 |
| Verification | 对照 diff、文件摘要和暂存区，不清理原件 |

## 分类口径

- **保留**：确认有效、尚未被 develop 包含的存量，或属于 develop 当前正在实施的改动；原样保留在所在工作树，本轮不清理、不迁移。
- **已覆盖**：旧主目录的改动意图已被 develop 中同文档的更新版本取代，以 develop 版本为准；旧树原件仍保留。
- **待确认**：两树对同一路径的改动互不包含，无法仅凭仓库证据决定如何合并，需项目所有者确认；确认前原件不动。

## 计数

- 存量基数 = GOV-001 记录的核对时快照：develop 22 个已跟踪修改 + 7 个未跟踪 = 29 项；旧主目录 10 个已跟踪修改 + 3 个未跟踪 = 13 项。按工作树计共 **42 项**（36 个不同路径，其中 6 个路径两树各有一份不同改动）。
- 分类：**保留 34**（develop 29 + 旧主目录 5）、**已覆盖 3**、**待确认 5**。
- 取证时两树暂存区均为空（`git diff --cached --name-only` 无输出），无冲突状态、无删除项，`git diff --check` 两树均 exit 0。
- GOV-001 新增的记录与证据，以及本记录和本证据，不属于 GOV-001 快照的存量，不参与分类。
- `inventory.tsv` 的 SHA-256 为取证时（更新 Q15 的 GOV-002 行及写本记录之前）的工作区摘要；写完本记录后只有 Q15 因本行状态更新而变化。

| 工作树 | 保留 | 已覆盖 | 待确认 | 合计 |
|---|---:|---:|---:|---:|
| develop 活动树 | 29 | 0 | 0 | 29 |
| 旧主目录 | 5 | 3 | 5 | 13 |
| **合计** | **34** | **3** | **5** | **42** |

## A. develop 活动树存量：29 项，全部 保留

`/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster` 中 22 个已跟踪修改与 7 个未跟踪文件；全部属于当前实施中的 W1/W4 与 I0 规划工作，原样保留。

| # | 路径 | 变更 | 摘要 | 归类 |
|---:|---|---|---|---|
| 1 | `README.md` | M +1/-1 | 更新当前能力段：本地 HTML 快照发现、风险排序与有界提案；授权派发/端到端未验证 | 保留 |
| 2 | `README.zh-CN.md` | M +1/-1 | 中文 README 同步同一能力说明 | 保留 |
| 3 | `docs/development/2026-11-22_BROWSER_TOOLING_AND_HUMAN_REVIEW_ASSESSMENT_ZH.md` | M +12/-2 | 加入 Meta JiTTesting 差异化映射与来源；复核日期改 2026-12-01 | 保留 |
| 4 | `docs/development/2026-11-25_W1_APPROVAL_EXECUTION_BINDING_TDD_ZH.md` | M +6/-2 | 补记 PR #16 合并后状态（718bc673、Actions #122） | 保留 |
| 5 | `docs/development/2026-12-07_V01_COMPLETION_TDD_ZH.md` | M +22/-0 | 补写 W4 静态发现/风险路由 Task 2 的 RED→GREEN→VERIFY 与边界 | 保留 |
| 6 | `docs/development/BUGMASTER_FINAL_MASTER_SPEC_ZH.md` | M +3/-2 | 同步一等 Schema 集合与 Web 快照/风险规划的能力表述 | 保留 |
| 7 | `docs/development/BUGMASTER_IMPLEMENTATION_PLAN_ZH.md` | M +65/-1 | 重写为 I0–I7 改进计划、迭代验收、第一批执行队列与 I1 验收 | 保留 |
| 8 | `docs/development/Q15_GITHUB_TASK_BACKLOG.csv` | M +160/-28 | 扩展为 159 行开发 Backlog（27 需求 + 132 子任务）；含 GOV-001 完成记录 | 保留 |
| 9 | `docs/development/Q16_RELEASE_TASK_BACKLOG.csv` | M +6/-6 | 补全 5 项发布任务的依赖、验收与授权要求 | 保留 |
| 10 | `docs/development/Q17_GITHUB_IMPORT_BACKLOG.csv` | M +32/-32 | 同步 12 Epic / 32 父级任务的六列导入投影 | 保留 |
| 11 | `docs/en/03-contracts.md` | M +4/-4 | 更新 Feature Inventory / Scope Proposal / Session Summary / Release Approval 契约说明 | 保留 |
| 12 | `docs/en/12-scope-surfaces-and-reporting.md` | M +3/-3 | 更新本地发现、冻结权重、R1 阻断与“计划不计执行证据”说明 | 保留 |
| 13 | `docs/zh-CN/03-contracts.md` | M +4/-4 | 中文契约说明同步（同 docs/en/03-contracts.md） | 保留 |
| 14 | `docs/zh-CN/12-scope-surfaces-and-reporting.md` | M +3/-3 | 中文范围与报告说明同步（同 docs/en/12） | 保留 |
| 15 | `schemas/README.md` | M +3/-3 | 同步一等 Schema 集、契约测试与签名算法策略说明 | 保留 |
| 16 | `schemas/README.zh-CN.md` | M +3/-3 | 中文 Schema 说明同步 | 保留 |
| 17 | `schemas/feature-inventory.schema.json` | M +65/-47 | 新增 blockedTargets 与 riskFactors 等约束并调整 feature 要求 | 保留 |
| 18 | `schemas/release-approval.schema.json` | M +1/-1 | signature.algorithm 不再固定 ed25519，由可信验证策略决定 | 保留 |
| 19 | `schemas/scope-proposal.schema.json` | M +12/-1 | 新增 identityRef、environmentRef、requestedBudget 及其必填约束 | 保留 |
| 20 | `schemas/session-summary.schema.json` | M +7/-1 | explored / partially_explored 至少需要一个 actionRef | 保留 |
| 21 | `tests/contracts/test_complete_contract_bundle.py` | M +35/-0 | 新增 Scope Proposal、Session Summary、Release Approval 的 3 项契约测试 | 保留 |
| 22 | `tests/unit/test_script_tools.py` | M +16/-0 | 将 discover_web_snapshot CLI 纳入构建/脚本回归 | 保留 |
| 23 | `bugmaster_core/risk_routing.py` | ?? 新文件 345 行 | 新增确定性风险排序与有界、不派发的实验规划 | 保留 |
| 24 | `bugmaster_core/scope_discovery.py` | ?? 新文件 85 行 | 新增调用方 HTML 快照的同源入口发现 | 保留 |
| 25 | `bugmaster_core/target_urls.py` | ?? 新文件 41 行 | 新增 HTTP URL 规范化（不解析、不抓取、不授权） | 保留 |
| 26 | `bugmaster_core/web_snapshot_cli.py` | ?? 新文件 37 行 | 新增离线 HTML 快照发现 CLI 逻辑 | 保留 |
| 27 | `scripts/discover_web_snapshot.py` | ?? 新文件 14 行 | 新增 discover_web_snapshot CLI 入口 | 保留 |
| 28 | `tests/unit/test_scope_discovery_and_routing.py` | ?? 新文件 501 行 | 新增发现 / 风险路由 / 规划单元测试 | 保留 |
| 29 | `tests/unit/test_web_snapshot_cli.py` | ?? 新文件 62 行 | 新增快照 CLI 单元测试 | 保留 |

## B. 旧主目录存量：13 项，逐项分类

`/Users/inaodeng/Code/bugmaster`（detached `ac25f52`）的 10 个已跟踪修改与 3 个未跟踪文件。

| # | 路径 | 变更 | 摘要 | 归类 | 依据 |
|---:|---|---|---|---|---|
| 1 | `README.md` | M +1/-1 | Guides 段新增 docs/en/13-browser-exploration-tool.md 链接 | 待确认 | develop 同文件改能力描述段，旧树只加 docs/en/13 链接；两处互不包含，13 文档也不在 develop，是否移植待所有者确认。 |
| 2 | `README.zh-CN.md` | M +1/-1 | 项目资料段新增 docs/zh-CN/13-browser-exploration-tool.md 链接 | 待确认 | develop 同文件改中文能力描述段，旧树只加 docs/zh-CN/13 链接；两处互不包含，待所有者确认。 |
| 3 | `docs/development/BUGMASTER_IMPLEMENTATION_PLAN_ZH.md` | M +34/-1 | 增加“最近沟通的差异化增量”整节（Candidate 边界/确定性误检/Human-on-the-Loop/评测成本等）并改 No-Go 措辞 | 待确认 | develop 已重写为 I0–I7 新计划，旧树“最近沟通的差异化增量”整节不在其中；部分主题被新计划/Backlog 承接但不能确认已覆盖，待所有者决定并入或弃用。 |
| 4 | `docs/development/CODEX_FULL_IMPLEMENTATION_PROMPT_ZH.md` | M +6/-0 | 增加“Candidate 与人工复核增量约束”及 Eval 增量说明 | 保留 | develop 同文件无改动且不含该段；旧树独有增量，原样保留待后续评估/移植。 |
| 5 | `docs/development/IMPLEMENTATION_PROGRESS_ZH.md` | M +19/-2 | 增加“最近沟通与当前实现对照（2026-11-22）”等状态更新 | 已覆盖 | develop 为 2026-12-02 更新版（含 PR #22/#23 等更新状态），晚于旧树 2026-11-22 改动；以 develop 版本为准，旧原件仍保留。 |
| 6 | `docs/development/IMPLEMENTATION_STATUS_ZH.md` | M +6/-2 | 11-22 状态核对增量：Candidate/浏览器工具行、数字与口径说明 | 已覆盖 | develop 版本已含 PR #8–#10、Candidate Assessment 等更新；旧树 11-18 数字与“待实现”描述已过时，以 develop 版本为准，旧原件仍保留。 |
| 7 | `docs/en/12-scope-surfaces-and-reporting.md` | M +2/-0 | 开头增加 Browser Exploration Tool Contract（13 文档）链接 | 待确认 | develop 同文件改能力/风险说明，旧树只在开头加 13 文档链接；两处互不包含，待所有者确认。 |
| 8 | `docs/zh-CN/12-scope-surfaces-and-reporting.md` | M +2/-0 | 开头增加“浏览器探索工具契约”（13 文档）链接 | 待确认 | 同英文版：develop 改能力/风险说明，旧树加 13 文档链接；待所有者确认。 |
| 9 | `skills/discover-web-interaction-defects/SKILL.md` | M +12/-9 | 重写 discover-web-interaction-defects 的 Purpose 与 Procedure（10 步浏览器探索） | 保留 | develop 同文件无改动，也不含该改写；旧树独有增量，原样保留待后续评估/移植。 |
| 10 | `skills/discover-web-interaction-defects/references/methodology.zh-CN.md` | M +46/-4 | 新增 46 行“浏览器探索说明”：范围、流程、Candidate/证据、停止恢复、验收场景 | 保留 | develop 同文件无改动，也不含该浏览器探索说明；旧树独有增量，原样保留待后续评估/移植。 |
| 11 | `docs/development/2026-11-22_BROWSER_TOOLING_AND_HUMAN_REVIEW_ASSESSMENT_ZH.md` | ?? 新文件 273 行 | 273 行初稿（2026-11-22）：四类真人决定、工具比较、12 个浏览器场景等 | 已覆盖 | 旧树为 273 行初稿（2026-11-22）；develop 已有同文档的后续修订版（HEAD 复核日期 2026-11-25，本地再改为 2026-12-01 并加入 Meta 映射，136 行），以 develop 版本为准，旧稿仍保留。 |
| 12 | `docs/en/13-browser-exploration-tool.md` | ?? 新文件 83 行 | 新增 83 行 Browser Exploration Tool Contract（v0.1 设计目标） | 保留 | develop 不存在该文件或同名内容；旧树独有新增文档，原样保留待后续评估/移植。 |
| 13 | `docs/zh-CN/13-browser-exploration-tool.md` | ?? 新文件 84 行 | 新增 84 行中文《浏览器探索工具契约》 | 保留 | develop 不存在该文件或同名内容；旧树独有新增文档，原样保留待后续评估/移植。 |

## 同路径交叉比对（6 个路径）

| 路径 | develop 的改动 | 旧主目录的改动 | 判定 |
|---|---|---|---|
| `README.md` | 能力描述段（+1/−1） | Guides 段加 13 文档链接（+1/−1） | 待确认：互不包含 |
| `README.zh-CN.md` | 中文能力描述段（+1/−1） | 项目资料段加 13 文档链接（+1/−1） | 待确认：互不包含 |
| `docs/development/BUGMASTER_IMPLEMENTATION_PLAN_ZH.md` | I0–I7 新计划（+65/−1） | “最近沟通的差异化增量”整节（+34/−1） | 待确认：新计划未包含该整节 |
| `docs/en/12-scope-surfaces-and-reporting.md` | 能力/风险说明（+3/−3） | 开头加 13 文档链接（+2/0） | 待确认：互不包含 |
| `docs/zh-CN/12-scope-surfaces-and-reporting.md` | 能力/风险说明（+3/−3） | 开头加 13 文档链接（+2/0） | 待确认：互不包含 |
| `docs/development/2026-11-22_BROWSER_TOOLING_AND_HUMAN_REVIEW_ASSESSMENT_ZH.md` | 后续修订（复核 2026-12-01，+12/−2，136 行） | 273 行初稿（2026-11-22） | 已覆盖：以 develop 的更新修订为准 |

补充证据：旧主目录独有内容（13 文档英文/中文全文、Skill 方法说明、Prompt 增量、旧实施计划增量）在 develop 中用代表性标题检索均无命中；develop 不存在 `docs/en/13-browser-exploration-tool.md` 与 `docs/zh-CN/13-browser-exploration-tool.md`。见 `commands-output.txt` 第八、九节。

## 判定与边界

1. 42 项存量逐项给出路径、工作树、Git 状态、行数变化、工作区文件 SHA-256、摘要、归类与依据，完整机器可读清单在 [inventory.tsv](evidence/gov-002/inventory.tsv)。
2. develop 的 29 项（W1 契约/Schema、W4 快照发现与风险规划、Q15–Q17 Backlog、I0–I7 计划等）原样保留在当前工作树；未清理、未暂存、未删除。
3. 旧主目录 5 项独有增量（Browser 工具契约中英文、Skill 与 methodology、Codex 补充约束）、3 项已覆盖、5 项同路径差异待确认；未修改、未移动、未覆盖任何旧树文件，确认前原件保持原样。
4. 证据边界：只做文件级 diff、摘要、暂存区比对与文本检索，不判断内容业务真伪或实现正确性，不据此推定任何任务或发布通过。本轮未运行生产代码测试。
5. Backlog：Q15 的 GOV-002 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-002_STOCK_PROTECTION_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
MAIN=/Users/inaodeng/Code/bugmaster
git -C "$WT" status --porcelain=v1
git -C "$MAIN" status --porcelain=v1
git -C "$WT" diff --numstat
git -C "$MAIN" diff --numstat
git -C "$WT" diff --cached --name-only | wc -l
git -C "$MAIN" diff --cached --name-only | wc -l
```

逐文件 SHA-256 与两树同路径差异行数见 [commands-output.txt](evidence/gov-002/commands-output.txt) 第六、七节。
