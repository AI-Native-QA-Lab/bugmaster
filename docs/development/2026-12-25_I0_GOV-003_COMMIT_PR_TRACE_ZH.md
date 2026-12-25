# GOV-003 回查提交和 PR

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-003（W0，I0，P0，R2；父任务 W0-03；依赖 GOV-002）
**环境：** macOS 27.3（26C62，arm64）；Darwin 27.3.0；git 2.54.0（Apple Git-157）；gh 2.108.0；Python 3.12.16
**方式：** 只读 Git 与 GitHub 元数据核对；未 fetch、未 checkout、未提交、未推送。
**证据：** [evidence/gov-003/prs-summary.tsv](evidence/gov-003/prs-summary.tsv)、[prs-trimmed.json](evidence/gov-003/prs-trimmed.json)、[commands-output.txt](evidence/gov-003/commands-output.txt)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 追踪 W0–W11 提交与合入关系 |
| Acceptance Criteria | 区分合并、推送、仅本地 |
| Verification | 核对提交祖先、PR head 和 CI 记录 |

## 数据来源与口径

- GitHub：`gh pr list --repo naodeng/bugmaster --state all --limit 100` 于 2026-12-25 取回 23 条 PR（状态、mergeCommit、headRefOid、baseRefName、statusCheckRollup 等）；取证 JSON 见 `prs-trimmed.json`。
- 本地：对每个 PR 的 mergeCommit / headRefOid 用 `git merge-base --is-ancestor ... origin/main` 逐一核对；`git ls-remote` 实时确认远端分支。结果在 `prs-summary.tsv` 的 `merge_in_main`、`head_in_merge`、`head_in_main` 列。
- CI：读取 PR 元数据中最新的 `statusCheckRollup`（每个 PR 只有一个 `unit-and-contract` CheckRun）。这是对“PR 页面显示的最新检查结果”的核对，不是重跑 CI，也不核验历史提交的每次检查。
- 归类定义：**合并** = PR 已 MERGED 且 mergeCommit 或 head 已进入 `origin/main`；**推送** = 只在 `origin` 的引用（分支或 `refs/pull/*`）中、未进入 `origin/main`；**仅本地** = 只存在于本地引用、工作树或 stash。

## PR 回查总览（23 条）

- 状态：**22 MERGED、1 CLOSED**（#12）。
- 祖先：22 个 MERGED PR 的 head 都是各自 mergeCommit 的祖先（22/22）；其中 **21 个** mergeCommit 是 `origin/main` 的祖先。
- 唯一异常：**PR #10** 的 mergeCommit `1f974bc` 不是 `origin/main` 祖先，但其 head `6af9c7e` 是（PR #10 的 base 为中间分支 `codex/replay-gate-fail-closed`，随后 PR #11 将内容合入 main）。
- **PR #12** 为 CLOSED 未合并：head `513c107` 不在 `origin/main`（`merge-base --is-ancestor` exit 1），远端仅 `refs/pull/12/head`。它的 CI 结论为 SUCCESS 也不等于已合并。
- CI：23/23 个 PR 的最新 CheckRun（`unit-and-contract`）结论为 SUCCESS（含 #10、#12）。该列不构成授权或全量验证证明。

| PR | 状态 | 标题 | mergeCommit | merge→main | head→main | CI | W 引用 |
|---:|---|---|---|---|---|---|---|
| 1 | MERGED | fix: use exact coverage totals in CI | `2544e042de` | yes | yes | SUCCESS | W11 |
| 2 | MERGED | feat: add versioned session schema | `49547b6c0f` | yes | yes | SUCCESS | W1,W6 |
| 3 | MERGED | feat: persist immutable Session revisions | `1368b1adc0` | yes | yes | SUCCESS | W6 |
| 4 | MERGED | feat: 持久化不可变 Checkpoint | `6c5d519678` | yes | yes | SUCCESS | W6 |
| 5 | MERGED | feat: 验证 Checkpoint Journal 前缀锚点 | `59945424f5` | yes | yes | SUCCESS | W6 |
| 6 | MERGED | feat: 校验 Checkpoint 跨存储引用 | `c67af41c6a` | yes | yes | SUCCESS | W6 |
| 7 | MERGED | W6-02：绑定 ActionJournal 的稳定身份 | `c7fcfca248` | yes | yes | SUCCESS | W6 |
| 8 | MERGED | W6-03：按稳定身份解析 ActionJournal 路径 | `fee142d300` | yes | yes | SUCCESS | W6 |
| 9 | MERGED | W6-04：阻断未经可信核验的 Action 重放 | `1498b04ed1` | yes | yes | SUCCESS | W6 |
| 10 | MERGED | W6-05：枚举待对账 Action 并验证本地存储崩溃恢复 | `1f974bcf41` | no | yes | SUCCESS | W6 |
| 11 | MERGED | W6-05：枚举待对账 Action 并验证本地崩溃恢复 | `f97ca8fb00` | yes | yes | SUCCESS | W6 |
| 12 | CLOSED | superseded: fail closed on unverified candidate rejection | `—` | — | no | SUCCESS | — |
| 13 | MERGED | feat: add candidate assessment and Q15 governance | `5c640a21cb` | yes | yes | SUCCESS | W3,W7,W9,W11 |
| 14 | MERGED | feat: W7 Oracle（预期行为判定依据）与 Evidence（证据）本地绑定校验 | `e594946ca4` | yes | yes | SUCCESS | W7 |
| 15 | MERGED | feat: persist Candidate/Finding metadata under W7 | `d578c61e9e` | yes | yes | SUCCESS | W1,W7 |
| 16 | MERGED | feat: 校验 Scope、Action 与 Approval 契约绑定 | `718bc673db` | yes | yes | SUCCESS | W1 |
| 17 | MERGED | docs: 完善浏览器探索工具与真人审核边界调研 | `78d774654a` | yes | yes | SUCCESS | W10 |
| 18 | MERGED | docs: 更新 W5 宿主审批边界与进度 | `9d83f5a7d6` | yes | yes | SUCCESS | W5 |
| 19 | MERGED | docs: 同步 W5 边界与当前实施状态 | `132fbcf10b` | yes | yes | SUCCESS | W5,W6 |
| 20 | MERGED | docs: 修正 PR #19 合并后的状态基线 | `42f9b5db5a` | yes | yes | SUCCESS | — |
| 21 | MERGED | W1-03：增加封闭 Schema 注册表与引用完整性校验 | `b8f77bce62` | yes | yes | SUCCESS | W1 |
| 22 | MERGED | W1-03：修复 Schema 引用基址与覆盖率门禁校验 | `bdfdacf9b3` | yes | yes | SUCCESS | W1 |
| 23 | MERGED | W0-02：对齐跨契约校验与 Session 生命周期 | `b3c99aa6ec` | yes | yes | SUCCESS | W0 |

> 表中 mergeCommit 为前 10 位；完整 SHA、mergedAt、headRefOid、baseRefName、CI Run URL 见 `prs-summary.tsv` 与 `prs-trimmed.json`。

## W0–W11 索引（PR 标题/正文提及，仅作定位）

| 工作流 | PR 索引 | 备注 |
|---|---|---|
| W0 | #23 | Q15 的 W0-01 Evidence 另指向 PR #13（合并提交 `5c640a2`） |
| W1 | #2、#15、#16、#21、#22 | W1-02=#16；W1-03=#21、#22；W1-01 仍为 `bccec37` + 本地差异 |
| W2 | 无 PR 引用 | 状态 partial；打包为本地重复构建 |
| W3 | #13 | 候选评估与 Q15 治理 |
| W4 | 无 PR 引用 | 风险路由/快照发现为本地未提交实现（见 GOV-002） |
| W5 | #18、#19 | 为文档/调研改动，不代表 W5 放行 |
| W6 | #2、#3–#11、#19 | #10 的 mergeCommit 不在 main，head 已在 main（见上） |
| W7 | #13、#14、#15 | Oracle/Evidence 本地绑定与 Candidate/Finding 元数据 |
| W8 | 无 PR 引用 | planned |
| W9 | #13 | candidate assessment 与 Q15 治理 |
| W10 | #17 | 浏览器探索工具与真人审核边界调研文档 |
| W11 | #1、#13 | CI 覆盖率统计修复、候选评估与 Q15 治理 |

说明：该索引按 PR 标题/正文中的 W 引用汇总，**不代表 PR 已满足对应 W 的验收**；W2、W4、W8 没有任何 PR 引用，与 Q15 的 partial/planned 相符。Q15 的 27 条 W 需求状态不在本轮重写。

## 三类归属：合并 / 推送 / 仅本地

| 归类 | 对象 | 判定依据 |
|---|---|---|
| 合并 · mergeCommit 入 main | PR #1–#9、#11、#13–#23（21 个 PR 的 mergeCommit） | `merge-base --is-ancestor <merge> origin/main` = 0，且 head 是 merge 的祖先 |
| 合并 · 仅 head 入 main | PR #10：merge `1f974bc`，head `6af9c7e` | merge 非 main 祖先（exit 1）；head 是（exit 0）；head 经 main 历史可达 |
| 推送 · 未合并 | PR #12：head `513c107`，CLOSED | `origin` 有 `refs/pull/12/head`；head 非 main 祖先（exit 1） |
| 仅本地 · 提交 | `bccec37`（本地 `develop` 的 HEAD） | `git ls-remote origin develop` = `b3c99aa`；`origin/develop...develop` = `0 1`；`origin/main` 不含它 |
| 仅本地 · detached 提交 | `1cbda37`（w7-evidence-oracle 历史工作树 HEAD） | 非 main 祖先（exit 1）；`git branch -r --contains` 为空；tree `b6b4dbd…` 与 PR #14 合并 `e594946`、head `6556c016` 相同 → 只是本地提交对象，内容已随 PR #14 合入 |
| 仅本地 · stash | `stash@{0}` `ae54aab…`、`stash@{1}` `1dba8ee…` | `git stash list`；不在 origin |
| 仅本地 · 未提交 | develop 29 项 + 旧主目录 13 项存量 + GOV-001/GOV-002 产物 | 见 GOV-002 与 `git status`；不是提交 |
| 远端分支 | `origin/main`、`origin/develop` 均为 `b3c99aa` | `git ls-remote`；除这两个分支外无其它 origin 分支，因此没有其它“已推送未合并”的分支 |

补充：

- 本地 `main` 分支引用仍为 `5c640a2`（相对 `origin/main` 落后 74），`5c640a2` 本身在 `origin/main` 历史中；这是滞后的本地引用，不是新提交。
- `git rev-list --all --not origin/main --oneline` 除 `bccec37`、`1cbda37`、`1f974bc` 外，其余来自 stash 引用链（`ae54aab`、`31ce120`、`afcb8f2`、`2fa031f`、`6f122d1`）；未改动任何 stash。

## 判定与边界

1. 23 个 PR 的状态、mergeCommit、head 与 CI 结论均已回查；22 个 MERGED 中 21 个 mergeCommit 在 `origin/main`，#10 仅 mergeCommit 不在 main（head 已在 main），#12 为 CLOSED 未合并。
2. "合并 / 推送 / 仅本地" 已按上表区分：合并 22 个 PR（其中 #10 的 merge commit 不在 main）；推送未合并仅 #12；仅本地为 `bccec37`、`1cbda37`（内容已合入）、2 条 stash 及未提交差异。
3. 证据边界：只读核对 GitHub PR 元数据与本地 Git 祖先关系；未重跑 CI、未读取 Actions 日志明细，也不认证 Q15 代码/安全扫描或其他验收结论。CI SUCCESS 不能替代合并证据。
4. Backlog：Q15 的 GOV-003 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-003_COMMIT_PR_TRACE_ZH.md`；`Review Status` 保持 `待审`。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
gh pr list --repo naodeng/bugmaster --state all --limit 100 \
  --json number,title,state,mergedAt,mergeCommit,headRefOid,headRefName,baseRefName,url,statusCheckRollup
git -C "$WT" ls-remote origin refs/heads/main refs/heads/develop
git -C "$WT" rev-list --left-right --count origin/develop...develop
git -C "$WT" rev-list --all --not origin/main --oneline
```

逐 PR 的合并/祖先/CI 结果见 [prs-summary.tsv](evidence/gov-003/prs-summary.tsv)；原始审查输出见 [commands-output.txt](evidence/gov-003/commands-output.txt)。
