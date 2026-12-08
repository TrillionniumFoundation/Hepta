# Runtime workspace forwarding 独立审查

本次对固定补丁和既有控制证据进行了独立只读复核，未发现该范围内的新 blocker。基线为 `512bf0a9fde9e97ba3b1c1f97e42f3481b6dbab8`；SOURCE_REVIEW 记录的 tree 为 `4c33502f27703d04e6e766522bd5390acd753b43`。

旧 outer CLI 没有接收原 native campaign 已支持的 `--workspace-inputs`，所选 Rust/native workflow 也未传递该选项。补丁补齐了这条传参路径，并要求 native receipt 与冻结输入完全一致，在 Rust 前和最终终态重新调用原 workspace 校验器。

## 精确补丁与原方法

已从精确基线 Git 对象读取原文件，在内存逐 hunk 重建全部四个变更文件；重建结果与持久 fixed snapshot 全文相等。

两份旧测试整文件保持不变：outer **18 方法**文件 15,466 字节、SHA256 `9d94688c34e42bc509ffa4e014715ceb7c432369f71df83666dc73d60e66863f`；workspace **15 方法**文件 21,833 字节、SHA256 `98588b65609ec7e6bb885c9fa81252bdfe1e10a9914236daa429e070cf04e8fb`。它们同时与精确基线 Git 对象相等。新增 8 方法使用同一份测试文件分别检查旧实现和修复实现，前后测试字节一致。

## 已有测试结果的真实计数

| 组 | 基线 | 修复版 |
|---|---|---|
| 原 outer | 18/18 ok | 18/18 ok |
| 原 workspace | 15/15 ok | 15/15 ok |
| 新增组合控制 | 8 个方法：**1 ok、1 failed、6 个方法出错；共 13 条错误记录** | 8/8 ok |

修复版合计 **41 个唯一方法全部通过**，0 skip、xfail、unexpected success、failure、error。原 job `1a255a75981-e37d-1c43c` 已独立读取为 succeeded / exit 0，durable、complete、无 timeout；其完整 stdout 绑定 RESULT、diff 和 SOURCE_REVIEW 的实际哈希。

基线的 **13 条错误记录不是 13 个方法**，其中包含子测试错误。全部 13 条均为旧 CLI 不识别 `--workspace-inputs` 导致的 `SystemExit(2)`。唯一 failure 是 workflow 未传递该参数；不选择可选 workspace 的原路由已经通过。它们证明的是接线缺口，没有被称为 13 个产品安全漏洞。

## 六个输入的来源与实际传递链

六个输入原本已经提交在 Runtime 仓库中。所选 workflow 完整 checkout `RUNTIME_SOURCE_SHA` 到 `GITHUB_WORKSPACE`，没有将这些文件放到另一目录或依赖后续未生成产物。新参数指向该 checkout 中的固定 manifest。

已逐个完整读取精确基线 Git 中的六文件和持久 fixed snapshot，两者字节相等；manifest 内五个 payload 的路径、长度和 SHA256 全部匹配。manifest 本身仍由原 reader 的硬 pin 固定。

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `manifest.json` | 1622 | `8da24775019dad00721a9c875a373e73983cce35136e28ff08a3f1ce37db4ca0` |
| `baseline.json` | 15916 | `8d3b8a40bd0f37d241b3361a8c5430d28c3c457eb33ffc513a82929eef2b94ef` |
| `candidate.json` | 1544 | `063414371216aa9b72273decbe80b92a37ccc3b01f50b08f61bfb3cb5d688218` |
| `unresolved-import.json` | 1551 | `92d163d095379db30283bd3f702dfc995532b42012d15304f45ffede5b21fb94` |
| `invalid-admission.json` | 1544 | `6118c86e62dfbfdeb3ffca60bc8c7632003ee81ef9edc3f692fa38cf5ca30b4f` |
| `workload.json` | 23165 | `92200ada4e8c593bb512a9a29a2c3feddb21424b7809d7ed0d7bc0565575dfd3` |

传递顺序是：workflow 的同一个 manifest 路径进入 outer；outer 通过原 exact-commit loader 加载 workspace reader 并冻结六文件；同一路径传给原 native campaign，再传给原 acceptance。acceptance 在 `disabled_host_workspace` 范围内调用原 `compile_installed`，执行原四个案例，并将 native stdout 送入既有十一工具脚本。outer 在 Rust 前与终态再次调用原 `require_completed`。

这条静态来源链已闭合。本轮没有实际重跑 installed native/Rust/MCP campaign，因此不把它表述为本次新执行的产品验收。

## 原预算与来源约束

| 约束 | 保留值或条件 |
|---|---|
| native 编译案例 | baseline、candidate、unresolved-import、invalid-admission；退出码依次 0、0、2、2 |
| 每次编译墙钟 | 20 秒 |
| CPU soft/hard | 10/10 秒 |
| address space soft/hard | 268435456/268435456 字节 |
| core dump soft/hard | 0/0 |
| native/lifecycle observer | 43200 + 8100 秒，outer 合计 51300 秒 |
| Rust observer | 3600 秒 |
| workflow | 原 verify-release 90 分钟、installed job 360 分钟、执行 step 330 分钟均未改 |
| 工具与回滚 | 原 11 工具完整集合；rollback active artifact 必须等于 baseline native artifact |
| 请求恢复 | 完整原 request-key/response hash 序列相同，原非空 job 历史不变 |
| 进程 owner | 原 `waitpid_echild`、空后代树、完整输出、无 retry、无 cancel |
| 来源与终态 | exact-commit dependency、父报告和 release pin、完整 checkout custody，以及 descriptor/image/package/sources/六输入/streams 的实际物理重读均保留 |

原 workspace helper、native campaign、acceptance 和 release.yml 的完整字节均与精确基线相同。新控制保留了同字节新 inode 在 Rust 期间替换后被终态拒绝的实际文件负控。

## 资格范围

新增控制使用受控 child 结果及受控昂贵前置步骤；原 workspace 输入读取和 `require_completed`、outer receipt 校验及 archive 校验保持真实。它们不执行 ELF 或 MCP 工具。这 41 项不授予 actual native、actual Rust、installed MCP、unseen Agent、NDU 优势或最终 F/fresh-cold 资格。

本独立审查没有修改源码，没有新执行测试、产品或 Lean，没有读取正在编辑的 live 文件。下一步产品资格仍须绑定新发布的完整源码与实际产物运行原 campaign。

## 原始证据身份

| 相对路径 | 字节 | SHA256 |
|---|---:|---|
| `RESULT.json` | 6447 | `4801b7457d809aad11d91e3e9cd36828ea3e68d7897baf5953e9566f7c0a4580` |
| `SOURCE_REVIEW.json` | 2942 | `eba7a4249ce45207edf8b014472ab0adcce40f0c5ed946ec3a06b4ba0e995090` |
| `INPUTS.json` | 8724 | `4a749d7cbbe98434b7fef7274a5ad60a2b0cacb9ac0aff6eb7c7c01ad9e9c9e1` |
| `workspace-forwarding.diff` | 24412 | `0f06eaf2eddce2bb916df4ceb630e607806c670db1316b22d0d09b1f5bd7e52c` |
| `baseline-test_hia_current_rust_native_campaign.py.log` | 3004 | `1d8ad22466e7ad7c2bd98fb249d4a1be3d5e8162f23a0d8a9885b30d934e744a` |
| `baseline-test_hia_current_native_workspace.py.log` | 2733 | `d3fc72a3122f88101a6b73ca124da5e2dca35ef5a69d0a9022619a030b6d0708` |
| `baseline-test_hia_current_rust_native_workspace.py.log` | 51750 | `462d9a6fbf1399ec498ec78ac085f0e33d08a32dcb9624dca6c778d82cf7bfb9` |
| `fixed-test_hia_current_rust_native_campaign.py.log` | 3004 | `9ec9cc3cecd3f7fab0077f546fe8e86b0802beb1245d0ca9d25c4a78ef7578a8` |
| `fixed-test_hia_current_native_workspace.py.log` | 2733 | `2b2ed875f25f9199786c8d0e07d123991a93799b0797763e4163c9174d675f34` |
| `fixed-test_hia_current_rust_native_workspace.py.log` | 1596 | `1992cdec487a3b1b21b5eec5466a9444f537d038b101fed6082e61830b78f2eb` |
