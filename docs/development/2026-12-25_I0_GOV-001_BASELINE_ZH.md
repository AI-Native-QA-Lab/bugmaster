# GOV-001 确定开发基线

**执行日期：** 2026-12-25（Asia/Shanghai）
**任务：** GOV-001（W0，I0，P0，R2；父任务 W0-03；Feature F-RELEASE）
**环境：** macOS 27.3（26C62，arm64）；Darwin 27.3.0；git 2.54.0（Apple Git-157）；Python 3.12.16
**方式：** 只读 Git 核对；不切换分支、不清理工作树、不应用或弹出 stash、不提交、不推送、不执行 worktree prune。
**原始输出：** [evidence/gov-001/commands-output.txt](evidence/gov-001/commands-output.txt)

## 验收判据

| 字段 | 内容 |
|---|---|
| Scope | 核对主目录、develop、远端提交差异 |
| Acceptance Criteria | 唯一开发树与提交可定位 |
| Verification | git worktree list、status、ls-remote 交叉核对 |

## 基线结论

| 项 | 结论 |
|---|---|
| 唯一活动开发树 | `/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster` |
| 活动分支 / HEAD | `develop` / `bccec3761b58a41b4e8ffcd72452f528a7646019` |
| 合并基线（PR #23） | `b3c99aa6ec42e878d9f89d9d5623d2255b6da8a0` |
| 远端 `refs/heads/main`、`refs/heads/develop` | 均为 `b3c99aa6ec42e878d9f89d9d5623d2255b6da8a0`（`git ls-remote` 实时查询） |
| 远端 `refs/pull/23/head` | `ddb6b73a97eedf1494170306d4d943acd8cf8898`，已并入 `b3c99aa` |
| 本地 `develop` 相对 `origin/develop` | ahead 1 / behind 0；唯一未推送提交为 `bccec37` |
| 本地 `main` 引用 | `5c640a21cb97b20229bce85ee33f4c4f4f0af836`，相对 `origin/main` 落后 74；该引用停在旧提交，不是本轮基线 |
| 旧主目录 | `/Users/inaodeng/Code/bugmaster`，detached HEAD `ac25f52029bfd2e05318efafdbcdd257f697b5bc`；是 `b3c99aa` 的祖先，只作存量证据 |
| 未提交差异（核对时） | 活动树：22 个已跟踪修改 + 7 个未跟踪，共 29 项；旧主目录：10 个已跟踪修改 + 3 个未跟踪，共 13 项 |

**本轮开发基线**为 `bccec37` 加活动树核对时的 29 项未提交差异；**历史合并基线**为 `b3c99aa`（PR #23）。活动树相对 `origin/develop` 的全部差异为 1 个本地提交加这些未提交文件改动。

## 提交关系（交叉核对）

```text
ac25f52（旧主目录，detached，2026-11-18）
  └─ … → b3c99aa（PR #23 合并，2026-12-07；origin/main 与 origin/develop）
            └─ bccec37（本地 develop，2026-12-07；尚未推送）
```

| 核对命令 | 实际输出 |
|---|---|
| `git merge-base --is-ancestor ac25f52 b3c99aa` | exit 0 |
| `git merge-base --is-ancestor b3c99aa bccec37` | exit 0 |
| `git merge-base --is-ancestor ac25f52 bccec37` | exit 0 |
| `git merge-base --is-ancestor ddb6b73 b3c99aa` | exit 0 |
| `git rev-parse 'bccec37^'` | `b3c99aa6ec42e878d9f89d9d5623d2255b6da8a0` |
| `git rev-list --left-right --count origin/develop...develop` | `0	1` |
| `git rev-list --left-right --count origin/main...develop` | `0	1` |
| `git rev-list --left-right --count main...origin/main` | `0	74` |

- `b3c99aa` 是 PR #23 的合并提交，第一父 `bdfdacf9b302a146053b5f8dfc0208d01ac93ac0`，第二父（PR head）`ddb6b73a97eedf1494170306d4d943acd8cf8898`。
- `bccec37` 的父提交就是 `b3c99aa`，提交内容为 W1 一等契约 Schema 闭包（15 个文件，见原始输出 `b3c99aa..bccec37`）。
- 本地 `main` 分支引用没有推进到 `origin/main`；活动工作树检出的是 `develop`，本轮未改动 `main` 引用。

## 工作树清单（`git worktree list --porcelain`，共 13 项）

| 路径 | HEAD | 引用 / 状态 | 角色 |
|---|---|---|---|
| `/Users/inaodeng/Code/bugmaster` | `ac25f52` | detached | 旧主目录；存量改动保留，不用于新开发 |
| `/private/tmp/bugmaster-final-clean` | `5c640a2` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr10-6af` | `6af9c7e` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr10-91d` | `91d7613` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr8` | `58a601a` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr8-21ed` | `21ed1b9` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr8-907` | `907f03e` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr9-69b` | `69b7200` | detached，prunable | 历史临时树，目录已不存在 |
| `/private/tmp/bugmaster-pr9-be7` | `be78845` | detached，prunable | 历史临时树，目录已不存在 |
| `/Users/inaodeng/.codex/worktrees/session-contract/bugmaster` | `7d5a73e` | detached | 历史工作树，未触碰 |
| `/Users/inaodeng/.codex/worktrees/session-revision-store/bugmaster` | `5c640a2` | detached | 历史工作树，未触碰 |
| `/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster` | `bccec37` | `branch refs/heads/develop` | **唯一活动开发树** |
| `/Users/inaodeng/.codex/worktrees/w7-evidence-oracle/bugmaster` | `1cbda37` | detached | 历史工作树，未触碰 |

## 脏工作树状态（核对时，写入本记录前）

| 工作树 | 已跟踪修改 | 未跟踪 | 已暂存 | `git diff --shortstat` | `status --porcelain` SHA-256 |
|---|---:|---:|---:|---|---|
| develop 活动树 | 22 | 7 | 0 | 22 files changed, 464 insertions(+), 145 deletions(-) | `1e16fea88ce0cb8f59f2325292d699750c1f14b77efd9e2f62f6eea713c7a294` |
| 旧主目录 | 10 | 3 | 0 | 10 files changed, 129 insertions(+), 20 deletions(-) | `b1f9e537f0b143c04bb5de6b4db220d5a22f1ade9fa72d5544f2e9f8ea8f897f` |

- 已跟踪改动全部位于工作区且均未暂存（porcelain 第一列为空格、第二列为 `M`；`git diff --cached --name-only` 输出为空）。
- 两树 `git diff --check` 均为 exit 0。
- 活动树未跟踪文件：`bugmaster_core/risk_routing.py`、`bugmaster_core/scope_discovery.py`、`bugmaster_core/target_urls.py`、`bugmaster_core/web_snapshot_cli.py`、`scripts/discover_web_snapshot.py`、`tests/unit/test_scope_discovery_and_routing.py`、`tests/unit/test_web_snapshot_cli.py`。
- 旧主目录未跟踪文件：`docs/development/2026-11-22_BROWSER_TOOLING_AND_HUMAN_REVIEW_ASSESSMENT_ZH.md`、`docs/en/13-browser-exploration-tool.md`、`docs/zh-CN/13-browser-exploration-tool.md`。
- 既有 stash 2 条：`stash@{0}` `ae54aab0eec3e45a17c83f0e44c40f0df5fa9310`（On develop: bugmaster-develop-pre-main-sync）、`stash@{1}` `1dba8eea0c2459fe95a69211814e96bc8953d9d4`（On (no branch): preserve separate Q15 policy edits during rebase）。未应用、未弹出、未删除。
- 上表是核对时快照，不含本记录与证据文件（写入时新增）；SHA-256 之后会变化，仅用于标识采集时刻。逐文件归属与保留/覆盖决定由 GOV-002 负责。

## 判定

1. `git worktree list --porcelain` 的 13 项中，只有 `/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster` 绑定分支（`branch refs/heads/develop`，HEAD `bccec37`）；其余为 detached 或 prunable。它是本轮唯一活动开发树，HEAD 与基线提交可定位，GOV-001 验收判据成立。
2. 规划所述基线已复核：PR #23 合并 `b3c99aa` = `origin/main` = `origin/develop`；本地 develop 多 1 个提交 `bccec37` 及 29 项未提交差异；旧主目录 `ac25f52` 是其祖先，另有 13 项差异。
3. 旧主目录、其余 11 个工作树及 2 条 stash 均为历史或存量对象，不是本轮开发树；本轮只做只读核对，未清理、未切换、未覆盖既有未提交改动。
4. 证据边界：只确认 Git 引用、工作树与脏状态可定位；不判定逐文件保留或覆盖（GOV-002）、提交/PR 关系（GOV-003）、现行审查规则（GOV-006）。本轮是文档与 Backlog 证据变更，未运行生产代码测试。
5. Backlog 更新：Q15 的 GOV-001 行 `State` 由 `planned` 改为 `done`，`Evidence` 为 `docs/development/2026-12-25_I0_GOV-001_BASELINE_ZH.md`；`Review Status` 保持 `待审`，等待独立复核。

## 复核命令

```bash
WT=/Users/inaodeng/.codex/worktrees/w5-scope-action-gateway/bugmaster
git -C "$WT" worktree list --porcelain
git -C "$WT" status --porcelain=v1
git -C "$WT" rev-parse HEAD origin/main origin/develop
git -C "$WT" ls-remote origin refs/heads/main refs/heads/develop refs/pull/23/head
git -C "$WT" rev-list --left-right --count origin/develop...develop
```

完整命令、退出码与实际输出见 [evidence/gov-001/commands-output.txt](evidence/gov-001/commands-output.txt)。
