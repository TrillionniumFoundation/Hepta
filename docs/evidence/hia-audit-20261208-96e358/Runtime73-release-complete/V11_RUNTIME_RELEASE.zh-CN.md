# Runtime73：原来源门禁与 Rust release 已通过，联合 native 长流程仍 HOLD

本节绑定实际公开的 [Runtime73 提交](https://github.com/TrillionniumFoundation/hepta-runtime/commit/73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1)。该提交已分别完成原来源兼容门禁与原 Rust release 门禁；两者均保留原命令、断言、分母和预算。主审已对 release 的全部 53 份原件完成独立复核。**这不授予尚未完成的 native/Rust/workspace 联合长流程资格，也不覆盖 F4 native18 第 05 阶段的真实失败。**

## 1. 精确来源与预算

| 项目 | 实际身份或结果 |
|---|---|
| Runtime commit | `73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1` |
| Runtime tree | `80735d70ccf6729b449a769de3fad19449752779` |
| 唯一父提交 | `45b28f2bdd87757f03ad1c78db82964402064398` |
| Git 完整受跟踪来源域 | 30,976 个文件，1,222,398,886 字节 |
| 该候选绑定的 Hepta source S4 | `17cd3de53a8da933cbe3425a3e5e11c2469c747e` |
| 该候选绑定的 Hepta distribution F4 | `017242f1b0464149237165772a1d83fb01fbe3ca`；唯一父提交为 S4 |
| 原来源兼容运行块 | 369.309640 秒，低于原 600 秒 |
| 原 Rust release 整体 | 2,911.343331 秒，低于原 5,400 秒 |

原来源兼容运行块完整通过 133 个方法及原六个尾段命令；另有 81 个明确列出的工作区、来源选择和 REA 控制通过，总计 **214 个不同的实际方法标识，0 skip**。这 214 项没有全部放进 600 秒分母：600 秒属于原 compatibility 运行块，外层环境检查、部分工作区控制及最终外层封存有各自保留的范围。主审已全读原 20 份完整日志，核对实际方法标识、真实 S4/F4 选择、完整来源封存及 20 条递归进程所有权记录。来源为 `ROOT-COMPLETE-REVIEW.json`（2,214 字节，SHA-256 `34cba0a6943eab14673192b1aa9acbd6b9c5aa569549c7e2eaea6a53123ce775`）。

## 2. 原 release 的完整终态

实际执行的是 [该提交的原 release workflow](https://github.com/TrillionniumFoundation/hepta-runtime/blob/73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1/.github/workflows/release.yml) 中三个完整产品脚本。原作业为 `1a2579545b2-e37d-1e4a2`，最终 `succeeded / exit 0`，输出完整、持久，终态确认，无超时；没有重启或用另一个作业替代它。

| 原步骤 | 实际结果 | 实际耗时 |
|---|---|---:|
| Step 03：隔离进程的完整 nextest 与文件权限测试 | PASS | 2,161.456752 秒 |
| Step 04：locked Linux runtime/root-helper release 构建 | PASS | 699.877250 秒 |
| Step 05：绑定源码的私有发行打包 | PASS | 5.253115 秒 |

`nextest` 的完整原日志含 **2,813 个唯一执行标识，全部 PASS，位置完整覆盖 1..2813，没有重复结果行**。旧 512 实际执行过的 2,732 个标识全部保留；旧四个失败项在本次完整运行中均通过；新增 81 个执行标识。原日志保留 **50 项 skipped**，这些项不计入通过资格，且原协议没有打印它们的单独标识。同一原脚本随后另行报告 `file_capabilities.py` 的 **9 tests / OK**；这 9 项未混入 2,813，原日志也没有其逐方法名称。

本轮记录的工具为 Rust/Cargo 1.95.0、cargo-nextest 0.9.137、实际 Python 3.12.14；Rust 报告的 host 为 `x86_64-unknown-linux-gnu`。本节结果属于该环境下的原 Linux release 协议，不将它改写为所有平台或所有 ABI 的验收。

完整 `RESULT.json` 为 **90,118 字节**，SHA-256：

`b034367d2288762dd18d87b2841ffa7ceb9bae6796274021d9b601ccc6ce8706`

## 3. 来源、成品与进程封存

完整 30,976 个受跟踪文件的前后记录逐字相同，覆盖路径、完整字节散列、Git blob、mode 与所声明的物理身份。两个来源 manifest 各为 14,726,540 字节，SHA-256 均为 `efb57530b425d28b6f477ffd5b86b6455fc43dce851091eff1ea65548052abdc`。主审从全部 staged 项重新构造 Git tree，并从完整 raw commit 复算精确 commit、tree 和唯一父提交；没有把浅层历史视图当成实际 parent 列表。observer、协议与外部来源输入的终态封存也相同。

22 个命令 owner 与 2 个末端 owner，共 **24 条记录**，全部确认 `ECHILD`，没有未收回的子进程、清理错误或由 owner 杀死的仍存活子进程。这是本轮普通 Linux 后代进程所有权检查的结果，不是对整台机器或任意对手的隔离证明。

原发行 reader 完整读取并核验归档及其 **117 个普通文件成员、127 个总条目**。两个 Cargo 成品各有两个稳定硬链接，所有 peer 均闭合在本次私有 `target/release` 与 `target/release/deps` 中。此前导致旧 C wrapper 失败的检查已改为仅用于这两个 Cargo 成品的专用 reader；普通源码、归档、配置文件的严格 reader 没有放宽。

| 实际成品 | 字节数 | SHA-256 |
|---|---:|---|
| `hepta-runtime` | 25,082,984 | `4b641dc051a4ecaa7f00f0880caedd1ded42fb63f033b3201076c24038004d0b` |
| `hepta-runtime-jobctl` | 882,264 | `55362d63d210f6eae08736fd7e382f503d542f82d41a32a228ba169e17bc1724` |
| 发行 tar.gz | 11,156,342 | `7a0118f81945b6423318b295135603c68176362ef7db09789c02a1f18265760c` |

主审独立复核完整原报告、两份发行 manifest 和两个有界 Cargo 链接组记录；**主审没有另行下载两个二进制与发行 tar 再做一次完整字节重哈希**。实际全归档、全成员读取由本次原发行 reader 执行，该审阅边界在 `ROOT-COMPLETE-RELEASE-REVIEW.json` 中明确记录。

## 4. 可复核原件

原件包 `original-release-evidence.tar.xz` 包含 **53 份完整原件和一份 manifest，共 54 成员**：完整终态、两个完整来源记录、全部 44 个命令输出流、三个原脚本、完整 nextest 执行域和两份发行 manifest。归档后已重新完整读取这些原件，字节与物理记录一致；主审又独立读取并逐项核对全部 54 成员。

| 证据 | 字节数 | SHA-256 |
|---|---:|---|
| 完整原件包 | 3,735,468 | `956c6f60a604490dbbd9ddf4568bcd044f446ae21eb1d0f2e474ce0e3ab74407` |
| 主审完整 release 复核 | 2,581 | `21799068bd2b357a4d5c34ac14c21ad5c162514a085f39883a0f0450b304a0a7` |
| 公开 release 摘要 | 3,349 | `c9ed5cbc8e9d11859557b9b838bc9e0befb6477f3ba42a588f807d11eeeaba52` |

相同原件包已作为单个内容 blob 上传到 Hepta，Git blob 为 **`e5b55cad8b092a97e4b3d6296a2128e439805b61`**。上传前逐块核验并重组完整原始字节，完整 SHA-256 和独立 Git blob 计算均相符，服务返回同一 blob SHA。这一步只存储内容，未创建 tree、commit 或修改任何 ref；V11 的组合发布由主审统一进行。

## 5. 本次通过不跨越的边界

完整 Runtime 来源域不等于完整 HIA 产品执行域。本轮没有授予新的 HIA 端到端 ABI、ARM64、手机、局域网多设备或全部 136 个 Worker 业务入口资格；也没有从 Rust release 推导 HIA 已实现整套自举闭环、绝对安全或全局性能优越性。报告继续保留 `native_campaign_qualified=false`、`whole_runtime_qualified=false`、`production_activated=false`。

旧 512 的四项失败、旧 C 在产品脚本通过后发生的 wrapper 失败、历史来源门禁超时，以及 desktop 来源准备 v1 对额外 `target/` 路径的严格拒绝，都保留原状态。后续 fresh reference 使用新的物理记录，未把旧工作目录重新标为纯源码，也未继承旧 head 的资格。

截至本节绑定的证据，F4 native18 第 05 阶段仍真实 FAILED；其 fixture successor 与新的 Hepta source/distribution 身份尚未完成冻结。**Runtime 联合长流程保持 HOLD。** 现有长协议保留原 native child 51,300 秒、内部 acceptance 43,200 秒/lifecycle 8,100 秒、Rust consumer 3,600 秒及全部六文件工作区输入；新增 57,600 秒外层监督上限单列，不能改称原协议已有的全局预算。

下一 Runtime successor 将以实际 Runtime73 为唯一父提交，仅更新已声明的两个当前 tuple JSON，保留全部历史引用。必须先取得真实新 Hepta source、其唯一直接子 distribution、完整 raw commit/tree/catalog 与物理来源，再创建实际新头并独立执行原门禁。**即使下一次只改两个 JSON、Rust 二进制最终相同，也不能把 Runtime73 的 600 秒门禁或 release PASS 转授给新 tuple。**
