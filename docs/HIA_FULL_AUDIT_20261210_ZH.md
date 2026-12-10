# HIA 整仓架构、原生闭环与 Agent 接入审计

审计日期：2026-12-10。结论绑定下列具体源码与实测，不能把一个分支、设备或有限 profile 的通过结果移用给另一版本。本文同时说明已执行的修复和仍未完成的产品门禁；不是整个语言或硬件的安全证明。

## 1. 核心结论

| 问题 | 审计结论 |
| --- | --- |
| HIA 是否为独立语言 | 是。它有独立的汇编语法、Core schema、操作语义、类型与资源规则，能够不经 C、Rust 或 LLVM 输出机器码。但它属于带类型的抽象汇编，不是每条源指令对应一条 CPU 指令的传统汇编。 |
| 是否有直接机器码后端 | 有。主干直接生成 x86-64 指令和 ELF object；默认实现仍由 Python 承载。单独的自举路径由 HIA 编译器执行。共享库链接与字节生成要分别计入依赖。 |
| 能否用 HIA 写自己的后端 | 已有真实、可修改并重新自举的有界编译器；当前主干冷链和另一个分支的手机自举都已实际重跑。整个语言、所有后端、安装、持久服务和 runtime 尚未统一闭环。 |
| Agent 是否必须预训练 HIA | 不必把 HIA 专项预训练设为接入前提。现有 MCP 提供 11 个工具及语法/profile 发现，本轮新上下文 Agent 已写出并接纳一个小型标量基线；完整优化闭环未完成，也未审计模型训练史。 |
| 优化能否由 Agent 决策 | 可以。源级变换、机器计划和实验调度可以由 Agent 提出；确定性 lowering、ABI、编码、链接和独立检查仍需明确实现。 |
| NDU 能否优化宏观行为 | 有合理用途，也有现成的有界建议器。但目前没有证明它在完整真实任务成本上优于强普通控制器。 |
| 能否绝对安全且全面超过 Rust | 不能作此结论。可以在明确假设和受支持性质上给出比一般 Rust 类型检查更强的证明；不能把有限模型、哈希或测试视为无条件安全。 |
| 能否全局快于 Rust/C++ | 没有这样的证据，也不是可普遍保证的目标。已有强对照实验包含明显失败结果，不能只报告胜出的内核。 |
| 一套代码是否覆盖所有设备 | 同一份 HIA 标量源码已生成三类目标对象，并在五台 Linux x86-64 与一台 ARM64 Mac 实际通过全 u8 值域及错误 oracle 控制；同源 ARM64 对象也已在 razr 真机通过全部 256 输入与错误 oracle；手机经 USB 执行。完整语言、安装、服务、Windows 和 GPU/NPU 仍须分别验收。 |

## 2. 本次审计的版本与证据

| 对象 | 固定版本 / 观察 |
| --- | --- |
| Hepta 主干基线 | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`；tree `e87aa4d35be4c1f717f0d456f72157618256535d` |
| 原生重写候选 | `hia-native-finalization-20261209` 的 `4bc562c3cea636eb44160bc6ba2e401bd86b7954`；tree `0d475f2463b7b3746b7a57cea7c00ef2a600adf0` |
| hepta-runtime 主干基线 | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` |
| 本轮 Hepta 修复 | [PR #1238](https://github.com/TrillionniumFoundation/Hepta/pull/1238)，审计分支 `audit/hia-full-20261210-6e0` |
| 本轮 runtime 修复 | [PR #440](https://github.com/TrillionniumFoundation/hepta-runtime/pull/440)，审计分支 `audit/hia-capture-proof-20261210-6e0` |
| 本轮原生 Worker 入口修复 | [PR #1239](https://github.com/TrillionniumFoundation/Hepta/pull/1239)，基于独立的 `4bc562c` 候选线；未冒充主干或完整 Worker 资格 |
| 已完成原生 CP 的源码 | 远端 `07b3957057d7ab18915a70753cebe1375f0129ac`，tree `aa6e8fe43ba35338d35d6e45ba5ea99124981bfa`；与本地冻结的 `65ffe1a` 完全同树，六个原始 CP 阶段及 Worker 安装通过；第六个请求 `hia_context` exit 4，后续未到达 |
| 历史打包资产修复 | 远端 `7beb21ff46a9c670ba23c0669bedad43c3e6f3fe`，tree `0dab41e8e2e9e32daca2587e6233374285c28ebe`；与本地 `994607d` 同树；其 `d0f30eb` portable 冷链通过，但 reference wheel 资源捕获失败，未执行安装 API |
| 后继资源声明修复 | 远端 `3b420e3fe0a08fc9892a98ec48ff5f7b7557dea3` 与本地 `f2f6a8fbc4113519bcf8dd1c41f316d8eed37184` 同树 `bf4b9eb8602806612dcc226132f41d5be0966788`；新便携源码 `7d67a96c218c361b3ea3fbac1233a94288a5c4a1` 的同源冷链、reference wheel 和原安装 API 均通过 |
| runtime 原二十门禁 | 固定 `27af7d5656953aa672089c760b996a2bc52555fc`；原 20 步全部通过，不能转移为后继原生路由的完整资格 |
| runtime 原生路由组件门禁 | 产品固定 `0ffdb8ea889b5701faa66430e23a8d661869781d`，tree `209d7d9982708eb950a3edea5233bd288a039cfb`；原 11 步组件门禁全部通过，包括 release；完整安装 MCP 链已终态 HOLD 于 Context |
| 后继 runtime 外部验收配置 | 远端 `7466bb7f53f3d04c25178bb13f94cc6cf7dbe5a7` 与本地 `9b5b631b8c8dc71a59e38e26b1b7136bc7de7d11` 同树 `04fabb5e0e59046329dd0a4a12cb03e7ea433d3f`；仅外部 qualifier 变化，5,364 个产品文件不变，不构成新的 MCP 全链资格 |
| runtime 派生清单修复 | 远端 `3e73307d` 与本地 `07289136` 同树 `d6ad63828d66636123c1937b02a7fef6971da18f`；仅五项当前源码摘要/大小和总摘要修复；原 mapping 与 362 项回归通过，历史 raw 未重新认证 |
| runtime 独立 Describe 入口验收 | 远端 `1bc18d8e` 与本地 `00a9882c` 同树 `1eeb2136183165a0684f279dc80f473e0ff2d9e7`；新增独立入口 qualifier，五项检查通过，完整 Context 流程仍为 HOLD |
| 在线 MCP | 通过实际 `hia_describe`、源码提交、编译、最终 ELF 检查和原生评测观察；它的安装身份与最新源码独立，不能默认已经部署上述修复 |

主干基线有 2,888 个受跟踪文件。源码门禁实际返回 181 个 `.hepta` 文件、188 个 package Python 模块、1,166 个 Python 源文件，并明确保留 `whole_native_delivery_qualified=false`。这些是所有权和范围清点，不是逐行形式化验证的数量。旧 `CURRENT.md` 的 v75-v77、历史文件数和单一草稿 PR 不能继续充当当前进度依据，已替换为按版本区分的[当前状态](CURRENT.md)。

审计覆盖语言/类型/资源模型、直接编码、Core API、自举、语义证明、最终机器码验证、Agent 服务、runtime transport、NDU、发布/安装和目标平台；关键链路执行了真实正向与反向验证。未将文档中的目标、存在的 CI 工作流或旧记录自动算成当前通过。

## 3. 独立汇编语言与自举究竟成立到哪一层

### 3.1 语言独立性已经成立

主干的 [hia_agent_assembly.py](../hepta/hia_agent_assembly.py) 解析 `hia-asm.v1`；[HIA_AGENT_ASSEMBLY.md](HIA_AGENT_ASSEMBLY.md) 给出实际语法。例如：

```text
hia-asm.v1 hepta.hia.program.v8 sum_core
fn sum(a:u32,b:u32) -> (u32) effects() entry(entry)
block entry(a:u32,b:u32)
  answer:u32 = int.add.wrap(a,b)
  ret(answer)
end
```

这里的类型、block 参数、显式 effects、资源所有权和返回 loan 契约属于 HIA 本身。它不是必须翻译成 Rust/C 的包装语言。主干 [hia_program_native.py](../hepta/hia_program_native.py)、[hia_machine_x64.py](../hepta/hia_machine_x64.py) 和 [hia_machine_elf.py](../hepta/hia_machine_elf.py) 能直接构造指令与对象文件。

同时，`buffer` 操作、SSA/block 参数和内部调用并非裸 CPU opcode。把这些操作变成寄存器、栈、地址检查、调用约定和机器字节仍然是 lowering。叫它汇编器或后端不会消除这部分实现，也不会自动消除实现错误。语言独立、后端直接生成机器码、实现是否完全由 HIA 编写，是三个不同判断。

### 3.2 真实自举已存在，但不是整套产品闭环

本轮对主干原始源码独立重跑冷自举，在原有 180 秒工作预算与 3 秒清理预算内完成，耗时 158.260247616 秒：11 个外层检查全部通过，原始 38 个阶段合计 5,049 个嵌套检查通过。

原编译器满足 `B1 = B2 = B3`，镜像均为 673,413 字节，SHA-256 为 `bfd603dd2b40974d2083b567b4295fb3975938da8435dd636514fc197c485de0`。修改源码后的后继镜像满足 `M1 != M2 = M3 != B3`。这证明修改 HIA 编译器源码能够改变实际后继机器码，并形成稳定后继；不能把结果解释为只有固定 blob 的演示。

完成本轮代码及 journal 修复后，又对精确远端 `0ca52f59a568e778648b719f9c53d925b3bc1b3b`（与本地 `3ce4602` 同树 `bc045f0ea0d843e986b89eec6e8edf0563a4e08b`）独立重新冷构建，148.885543865 秒通过原 180+3 秒门禁，11 项外层、38 个阶段、5,049 项内部检查全通过，进程在截止前结束并完成 ECHILD 清理。另逐项复核 2,891 个导出 Git blob、925 项冷源码清单、38 个原始阶段归档和六个 B/M 镜像摘要。外层报告 SHA 为 `5f5e65e634ed6e50ea6f3d1148c19b0bce792c0aa74453ea2250c07aba506dc1`；[最终冻结源码摘要](evidence/hia-full-audit-20261210/cold-final-0ca52.json) 保留全部身份与范围。后续仅增补本审计文档和证据，不把文档提交冒充又一次运行。

起始 B0 仍包含受信任的宿主编译/编码与链接环节；测试控制器、参考解释器、证明工具和部分服务仍由其他语言承载。字节一致本身不能证明编译器语义正确，也不能排除共同错误或恶意种子。当前合同仍明确不声称 whole-language self-hosting 或 complete compiler correctness。

主干编译器的有界空间也接近容量：125/128 个函数、1,470/1,536 个 block、8,136/8,192 条指令。只剩 3 个函数和 56 条指令，继续把整个 core 塞入单一程序不是合理的长期设计。需要固定模块接口、跨模块调用与资源约定、目标链接和分模块自举；每次扩展都要重新验证原源码与修改源码的后继行为，不能只增大常量或刷新摘要。

### 3.3 本轮已闭合的公共 API 断点

原 `build_core` 拒绝 `backend="selfhost"`，造成“有原生编译器，但公共 core 入口不能选”的断点。已加入显式 manifest 与 SHA-256 选择：

```python
build_core(
    primitive_core_v8,
    "/absolute/output/program.o",
    backend="selfhost",
    manifest="/absolute/compiler-manifest.json",
    manifest_sha256=reviewed_manifest_sha256,
    timeout_seconds=30,
)
```

它保留原生适配器的输入、目标、object-only、容量、截止时间和拒绝边界；两项 pin 缺失、外部 linker 参数、编译失败等不会触发宿主后端 fallback。真实安装 wheel 测试禁止导入宿主编码器和作者工具、使用空 PATH，仍生成与已有原生 CLI 一致的 ELF。该修复没有自动切换 AgentService 的默认编译器。

加入有界调用证明和原生 journal 目录绑定修复后，Core API、标量证明、Safe Core、自举入口与 journal 的最终整合测试为 178 项、60.044 秒，零跳过/失败/错误。它显式选择已经冷重建的 B3 与开发 journal manifest，不冒充修改后整个源码的重新冷资格。第一次未指定编译器的运行被 setup 正确拒绝，随后补齐显式输入；没有放宽测试或预算。

上述整合回归与前述最终源码 148.89 秒冷自举是两项分别完成的检查；不会把重叠测试相加，也不会把开发组件选择当作完整安装路径的验收。

### 3.4 原生交付的已完成阶段与真实安装缺口

另一条原生候选线已合入公共 Core API 的显式 selfhost 入口，并保留原有目标、版本与拒绝边界。11 项组件测试实际通过，包括原生 v6-v9 对象的独立 C 调用方。该线较早的一次安装测试出现了 12 项中 11 项通过、1 项 ERROR：失败发生在参考 wheel 冷构建，当时尚未执行新增 API。改变 umask 后原失败仍出现。持久化的原生 trace 进一步显示，已打包 `hia-cold-build` 绑定的 authority SHA 是 `6e8364bb8ab1e7ddc97ce18d5e8ee96dc6b2f2a109ce03b67e3120ea1a2be6be`，实际 portable source 的 authority 是 `598afe7331d2b424f3018066ebfea429b5ab17d3df2f09b4c47e8ea87b7e45eb`；精确身份校验正确退出 65。该故障已经通过原生生产链实际重新派生入口、frontend 与 manifest 修复，发布于 `7beb21f`。独立复核 13 个投影后资产、1,924 项源清单与 14 项 frontend 源输入；其中仅四个派生产物变化，两份 ELF 只有生产者定义的 pin 表变化。五项相同回归在旧版本出现四项断言失败、修后全部通过，拒绝保护未放宽。

此前冻结的 `d32190a` 原完整流程中，六个 CP 阶段均通过，包括 release、安装、验证及 940.628 秒的安装源码重建；677 成员的原生 Worker 安装与 installation-manifest 也通过，但首个 `hia_describe` 退出 4，完整流程失败。后续组件修复不能回填为该次流程通过。

本轮随后修复了五个 schema、rollback、两个 MCP bootstrap、两个 diagnostic 的旧 catalog 绑定，并修复 catalog 生成器本身无法复现当前目录的问题；104 个 generator fixtures 与 11 项组件回归通过。对另 53 个派生产物做独立复现时，发现默认 v1 process bridge 在观察失败时没有置 unknown 标志。原始进程、结果组件与实际 formatter 串联后可复现错误的 accepted；修后 mode 0 返回 `HIA_OPERATION_UNKNOWN`，56 个原生边界案例与 20 项针对性回归通过。mode 1/2 只按各自阶段语义验证，没有借用 mode 0 的响应结论。

这些修复和公共 Core API 已合并到上表的 `07b3957` 树。新的 support 由原生 preparation 实际生成，SHA 为 `8ffcbb0cf52ddffdcb67f4b1cf3a6460618a164609702075c8a5f15ccd66b213`；只改变 11 个实际 HIA 源码身份，资格条件与预算保持原值。该冻结源码的原完整 CP 链现已全部终态通过：完整冷链 101.797 秒、post-bootstrap 29.777 秒、ordinary release 952.649 秒、depot install 55.913 秒、depot verify，以及 installed-source rebuild 1,013.079 秒。六阶段均确认进程组终结与仅有原生后继；原 Worker 安装随后在 1,370.092 秒实际通过，677 成员的身份验证、首个 describe、read 和三次 artifact 请求均 exit 0。但原第六个请求 **`0006-hia_context` 已终态失败，exit 4、stdout 为空，launcher 报拒绝**；进程组已终结，后续请求未到达。因此完整 Worker 流程在这个精确源码上失败，不能继续记为“进行中”。

已有原生边界记录与静态源核对定位到一处 metadata 布局不一致：当前头长为 240 字节，生成 HIA 中两处对应常量仍为 224。现有生成器在内存中再生的唯一差异就是这两处 `224→240`，第三处 224 保持原样。已准备离线源候选，SHA 为 `45ccd776872b0b6bed0bc01de40b2374a69b584d53c6356ad241834f27df73bf`。后续原生诊断受到工具安全检查中止；候选只保留为离线补丁，未应用到产品、未执行、未部署、未取得原生资格，不能声称故障已修复或这是唯一剩余故障。原始失败与静态候选分别保留于[Context 状态记录](evidence/hia-full-audit-20261210/native-context-status.json)。

历史打包修复 `994607d` 通过原入口生成 portable source `d0f30ebaa8ffc2ab89eff505e9ff1387b4fd453a`（tree `5f22555268a71866bec8ee1369c681c4d6cf5262`），在原 180+3 秒预算内完成 109.900388 秒的冷验收：14 项检查、60 阶段、19 个 family 通过，B1=B2=B3。继续从该同一源码与 B3 构建 reference wheel 时，70.499 秒后在 `AgentResourceBuild` 拒绝缺失资源；该次安装 API 没有执行。缺件为 `docs/HIA_NATIVE_SOURCE_AUTHORITY.json`、`examples/hia_bootstrap/native_controller_filter_packer.hepta` 与 `examples/hia_bootstrap/source_native_filter_pack.hepta`，三者均已在原生权威源码集合中，但未由 `MANIFEST.in` 捕获。该版本的[冷链通过及 wheel 失败](evidence/hia-full-audit-20261210/packaged-portable.json) 保留为历史，不用后继结果改写。

资源声明修复 `f2f6a8fbc4113519bcf8dd1c41f316d8eed37184` 已以同树远端 `3b420e3fe0a08fc9892a98ec48ff5f7b7557dea3` 发布；它只增加三个显式 include 及真实资源复制回归。正常便携化流程产生新源码 `7d67a96c218c361b3ea3fbac1233a94288a5c4a1`（tree `8617ad96bbc51283e7adf00d3798f3e7afd2f4d6`）。在这个**相同 7d 提交**上，原冷门禁以 **121.805058501 秒**通过，原 180+3 秒预算不变，14 项检查、60 阶段、19 个 family 全通过；原 reference wheel 构建以 **426.577428672 秒**通过；随后通过 fixture 原有 wheel+SHA 入口执行未修改的安装 CLI/Core API 测试，**1 项、6.938 秒、零跳过**通过。

安装测试禁用宿主发码器和作者工具导入，实际核对 CLI、Core API 与 source CLI 对象逐字相同，回执 `python_emitter_used=false`、`fallback_used=false`；篡改已安装 packer 后，两入口均拒绝且不发布输出。此结果限于 Linux x86-64 的 `hosted-api-with-matching-native-components` reference 配置，其中包含 Python reference Worker，不能当作完整 Native Worker 资格。此前尝试组合 f2 host 源码与 d0f 冷证据时，原同头 guard 正确拒绝；本轮保留该拒绝并改用同一 7d 源码完成全部阶段，没有放宽身份检查。详见[后继 reference 与安装 API 验收](evidence/hia-full-audit-20261210/packaged-reference-f2.json)。`65` 的六 CP、`994/d0f` 的历史结果和 `f2/7d` 的新资格不互相转移；源码发布也不等于在线服务已升级。

### 3.5 原始 CI 的失败与后继源码修复

本轮继续检查了原生分支 `3b420e3` 的完整 CI。部分工作流实际检出 PR merge `57eeeb77`，另一些显式检出 `3b420e3`；两个提交的 tree 都是 `bf4b9eb8602806612dcc226132f41d5be0966788`。这不能把已通过的 reference wheel、某个冷构建或单项源级控制推广成整套原生发布通过。

| 原始门禁 | 真实结果 | 已定位的缺口与处理 |
| --- | --- | --- |
| native package source custody | 77 项中 75 通过、1 失败、1 错误 | 当前有 4 个 borrowed 开发源未进入旧 EXPECTED；历史反向关系拒绝新的 cold source 清单。差异在原 `4bc` 基线已存在。后继 b47129c 已补齐保留旧完整 fixture 的可逆关系，原 77、原 optional 9、新增 8 项实际通过；组合结果见第 3.6 节。 |
| complete current caller sources | 测试前失败 | 报 `complete audit manifest endpoint differs`。该错误消息供多个关系使用；后续原始静态跟踪已确认 MANIFEST 的 178 字节打包差异为首个拒绝点，完整后继关系仍在整合。 |
| retained native default controls | 测试发现阶段失败 | CI 缺少 `setuptools.build_meta`。已推送明确的固定依赖修复 `5153139`；相同六个 selector 在另一 Python 3.14.4 环境能进入执行，随后 14 项通过、5 个 setUpClass 错误，仍有历史源码绑定未闭合。原 CI 的 Python 3.12.14 资格不能由此代替。 |
| formal and final machine bytes | 95 项中 94 项通过、1 错误 | 相对导入闭包检查误取 `hepta/_module.py`；进一步静态审计发现更深的 producer 依赖问题，见第 6 节。此前同一工作流的 60 阶段冷链通过不消除此缺口。 |
| verified kernels | 120 项 custody 控制通过，之后原生冷 owner 失败 | 外层耗时 315.996 秒、返回 74，756 秒外层预算没有超时；留存 receipt 指向内层原 180 秒期限及 3 秒清理，内层 exit 124。不能将其写成外层 timeout 或推断为 Python fallback。 |
| Core-only 的 source / native / cold transport | 原始三项 job 均失败 | source 的两个生成器删除既有登记 footer，已推送 `4c67da5` 修复；原两条生成命令通过，9 个产物逐字不变。其他源绑定与原生冷门禁仍未通过。 |

两个小修复都保留了原测试选择、拒绝条件和时间预算。后继工作流处于排队或执行中时，不记为通过。新隔离源码副本最初把文件创建为 `0600`；物理权限修正仅作用于该副本，并记录修正前状态，不改原固定源码和历史证据。原始 job、完整日志摘要、修复提交与测试范围见[本轮 CI 观察](evidence/hia-full-audit-20261210/native-ci-observation.json)。

### 3.6 已推送的 107 项组合源码修复

后继修复已发布为 **`1021fec22af909a20d45a5305176b4bbbbb671ee`**，GitHub tree `131e693ff0577846fe4a59d3216c54c869089928` 与实际组合测试固定的 tree 相同。原 custody 77 项、原 optional 9 项、新 custody 8 项、原 proof-source 4 项、新 custody-leaf 9 项合计 **107 项，在 Python 3.12.14 下 9.876 秒全部通过、零跳过**。所选 23 个源码文件及另行记录的四个未登记打包草稿在测试前后保持不变。

修复保留旧完整 fixture、原测试身份、双向历史关系及拒绝条件。当前物理源码先被捕获并校验，历史视图只用于历史比较；四个开发源仍未进入原生输入权限。一次复制控制器因远端 umask 使模式成为 `0600` 而提前拒绝，当时尚未运行测试；原失败保留，在显式恢复 `0644`、核对原始与后继字节后才执行组合测试。

后续静态跟踪已确认 current-caller 的首个拒绝点是 MANIFEST 的 178 字节差异；六个完整关系中另有 support 的 13 个源码摘要变化。原 `9a` 输入到 `65` 产物的真实生产资料已恢复并独立核验，完整打包关系仍在整合。

这些结果闭合源码门禁。新冷构建、原 95 项形式化工作流、完整 native package 和原生 Worker 生命周期仍未取得该候选的资格。四个打包草稿不包含在 `1021fec` 中，也不借用此处测试结果。详见[源码修复与实际组合测试](evidence/hia-full-audit-20261210/source-custody-repairs.json)。

## 4. Agent、MCP 与 contextual AI 优化

### 4.1 MCP 接入已经存在

现有 11 个工具覆盖 describe、artifact、read、context、inspect、candidate、verify、emit、evaluate、adopt、rollback。Agent 可以先读取实际语法、操作语义、profile、预算和不支持范围，再提交文本或 Core JSON。即使模型此前未学过 HIA，也可以尝试通过这些资源按需发现和受限试错；本实验没有审计模型的训练史。

本轮实际在线链路完成了源码/工作负载/目标提交、上下文冻结、候选接纳、直接共享 ELF 生成、编码检查、独立最终机器码 refinement，以及边界输入的原生执行评测。实际程序仅为 unsigned 8-bit identity，输入为 0、1、23、127、255；baseline 和 candidate 字节完全相同，结果为 `unchanged`。这不是 fresh-model 学习、提速、跨平台或完整 adopt/rollback campaign 实验。成本账本只取得第一页，第二页原只读 operation 保持 UNKNOWN，不把缺失成本填零或称为完整闭环成本。

较早在线观测的 worker 显示 Python 承载、Linux x86-64 / SysV、`self_hosted=false`。实际观察到的 raw catalog SHA 为 `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`，早于本轮 f212；其 checker 结果没有新源码要求的 `native_selection_sha256`。主干 runtime 的最新身份字段和新提交不能直接套用给这个已安装服务。另一条 native-helper MCP harness 也明确是 Python Worker 加原生 helper，`whole_worker_native=false`、`fresh_model_learning_test=false`；完整原生 Worker 路由仍需独立验收。

因此下一步不是再建立一套平行工具命名，而是把已存在的工具链统一到固定原生实现和安装身份，并保留拒绝、未知结果、幂等、恢复和回滚的实际语义。让模型输出一个机器码 blob、或让工具打印成功 JSON，都不足以完成此接入。

本轮另做了真正的独立上下文发现实验：新 Agent 没有收到其他审计 Agent 的 HIA 源码或语法示例，只给定“u8 加 17 再减 17”的目标，通过现有 MCP 文档自行写出基线，首次 import 即获得 `core_admitted=true`。它还提出直接返回输入的候选并保留源码。然而候选 import 只取得 dispatch acknowledgement，原 job 后续无法取得终态；两次同 key、同参数观察均为 `HIA_OPERATION_UNKNOWN`，没有换 key 重放。证明、emit 与评测未完成，不能报告提速或完整学习闭环。

该实验还观察到客户端声明把 `hia_verify` 参数显示成 `unknown & unknown & unknown`；读到的文档没有给出完整 inputSchema。这是该旧在线安装可发现接口的实际缺口，不等于当前主干或服务器内部没有 schema。73 次调用中另有 5 次只读响应因客户端记录代码异常没有捕获，已明确保留记录缺口。详见[独立上下文实验](evidence/hia-full-audit-20261210/fresh-agent.md)。

当前主干的实现早于本次审计基线，已经在 manifest 提供 `resources.tool_catalog` 的精确原始目录和 `verification_examples` 三类完整请求模板，不能把旧在线安装的缺口归因于当前源码。本轮实际重跑其原有四项 discovery 集成测试，4.473 秒全部通过、零跳过：客户端只经 describe/read 分页取得目录并验摘要，再使用发现的条件 schema、反向请求以及真实 Core/emit/native 结果。它是本地 service 集成测试，仍不代替新 Agent 的在线完整实验或原生安装验收，见[本轮发现路径记录](evidence/hia-full-audit-20261210/current-discovery.json)。

最新原生 `65ffe1a` 安装的原 describe/read 还返回同一份 7,955 字节 manifest，实际声明 b15 `tool_catalog`、`verification_examples` 和完整 cold-start 顺序。这是该安装的真实发现声明，仍不构成新 Agent 已完成学习或优化，见[原生安装发现记录](evidence/hia-full-audit-20261210/native-discovery.json)。

### 4.2 可把搜索和优化决策放在可信核心之外

建议的职责划分是：Agent 负责算法、内联、布局、专门化、向量化和机器计划的候选搜索；确定性后端负责按明确规则 lowering 与编码；独立检查器比较变换前后语义，并尽可能检查最终机器码；评测器记录真实执行成本；部署入口只采纳身份和范围都匹配的结果。

当前已有 function/block order、受限寄存器分配、立即数、条件移动、对齐等显式 machine plan。其存在说明 Agent 可以参与低层决策，不说明已有成熟的全程序优化器。默认栈槽布局仍有优化空间。把优化器从编译器内部移到 Agent，也只是移动搜索责任；别名分析、ABI、溢出/trap 顺序、并发内存模型和正确性证明不会自行消失。

### 4.3 本轮发现并修复的 Agent 证明与捕获问题

Core v8 是 Agent 默认 schema，但原来的通用标量证明只接纳 v1-v7。除了相同程序或很小的穷举域外，合法的宽整数优化容易返回 `unknown`。已加入显式 `hia.scalar-acyclic-bitvector-traps.v2`：限定纯标量、无调用、无环、无资源/loan，检查全部模块函数并绑定精确 Z3 与检查器身份。旧 v1 默认边界未扩大，实际 Agent verification/emission 消费这份限定结果。

另一个实际断点是合法 v8 调用与内联：原件和候选都能验证并生成对象，但 Agent 的行为证明无法承接独立 call checker。已加入显式 `hia.scalar-acyclic-direct-calls-bitvector-first-traps.v2`，对每个公开标量入口的真实调用闭包进行独立比较，允许正确内联后删除不可公开访问的 helper。每个闭包仍最多 16 个函数、32 个 block、512 个操作、每侧 32 次符号调用展开，禁止递归、资源、loan 和 foreign effects；不承诺不可达私有函数行为、VM ticks 或 native refinement。生成和 required-claim 消费时重新计算证明，合法缓存观察不会被包装成新证明。另有显式 v2 totality API；等价保留一个 trap 与所有输入正常返回是两种性质。

该次单项联合门禁为 157 项、46.871 秒，通过了真实 u64 内联共享 ELF 生成与执行，以及错误 callee/内联、trap 顺序、遗漏导出/闭包、伪造范围/solver、旧资源检查路径和 foreign-buffer context 隔离的回归。最终 178 项整合门禁见上一节，重叠集合不相加计算覆盖量。这些均是当前源码范围的回归资格，未宣称完整 native runtime 部署。

继续核对派生 HIA 源时还发现，扩展 catalog 后，主干 journal 的四个内嵌 SHA-256 常量没有同步：真实 native stage 9 拒绝当前目录，普通安装入口同样报 catalog identity mismatch。已用主干自己的生成器更新这四个常量并再生 support；没有修改目录、profile 或拒绝保护。当前原始字节被接受，新增换行、前导空格、等价 JSON 重排及单字节变化均拒绝。真实安装 wheel 中禁用作者工具和旧参考 owner 后的普通请求、SQL 前漂移拒绝、重启/replay 也通过。候选分支的相同问题针对其自己的目录另行修复，不能混用两个目录的摘要。

runtime 原版还会接纳成功 capture 中与请求文本不一致的 SHA 或字节长度，或与 path 请求的 digest/上界不一致的结果。新反向测试先在原版失败，修复后验证 UTF-8 原始字节、准确长度、可选 digest 和上界，保留 rejected 与 unknown 的原操作语义。两个初始失败有原始日志；修复后的 41 项 HIA Rust 子集、额外端点/replay 测试和 9 项 Python catalog 检查已通过。完整 runtime 门禁另按冻结的最终源码记录，不能拿局部通过替代。

继续使用真正的 `preserve_launch_outcome` 生产器构造回归，发现另一处状态错误：持久层写入 `launch_unknown`，HIA provider 却只比较 `unknown`，实际返回 accepted。原谓词下该回归失败，confirmed ACK 控制通过；最小修复与显式原生 Worker 路由的后继组件门禁现已完成，实际安装全链已终态 HOLD 于 Context。这个新缺陷尚不能被认定为前述旧在线安装丢失 job 的原因。原冻结 runtime `27af7d5` 的 20 项原门禁现已全部 exit 0，总耗时 7,432.778 秒，源码前后保持干净，原 owner 确认日志完整且终态已发布。all-feature nextest 通过 2,730 项、保留原有 46 项 skips；no-default 通过 2,685 项、保留原有 34 项 skips；release 与四项出货二进制行为门禁也已通过。两个测试集合不相加计算独立覆盖，skips 不算通过，独立主机的构建环境差异继续记录。

另外，实际 GitHub Actions 的共同原生 helper 集成与 helper 合同均已成功，checkout 分别固定 runtime `63b5d42` 和 Hepta `0ca52f5`；共同集成实际完成 cold、1,242 项语言资格与十项 MCP/SSH/helper/replay 控制。该配置仍是 Python Worker 加原生 helper，明确 `whole_worker_native=false`。新原生路由在 `c944b46` 发布，产品验收固定 `0ffdb8e` 的 tree `209d7d9982708eb950a3edea5233bd288a039cfb`，**原 11 步组件门禁现已全部 exit 0**：包括 fmt、两套 feature 的 check/clippy 与 HIA/owner 子集、真实 unknown/ACK 回归、11 项 catalog、external CLI 和 release。源码树前后相同；验收 clone 的 HEAD 保留在基线，报告以精确 staged tree 绑定产品，不把基线 HEAD 冒充候选提交。

后继外部验收配置仅修改 qualifier，产品 5,364 个文件不变；本地 `9b5b631b8c8dc71a59e38e26b1b7136bc7de7d11` 已发布为同树远端 `7466bb7f53f3d04c25178bb13f94cc6cf7dbe5a7`，tree 为 `04fabb5e0e59046329dd0a4a12cb03e7ea433d3f`。这次发布不构成新的产品门禁或 MCP 全链通过。实际选定安装的完整原生请求与恢复链已终态 HOLD 于 Context，且前述 Worker Context 阻断未关闭；不能继承 `27af7d5` 的二十门禁资格，也不能称在线 provider 已激活。详见[原二十门禁与真实 GitHub 记录](evidence/hia-full-audit-20261210/runtime-validation.md)及[新原生路由组件记录](evidence/hia-full-audit-20261210/runtime-native-components.json)。

后继 GitHub 状态又按实际提交单独读取：`c944` 的共同原生 helper 与 helper 合同成功，主 CI 在后继提交发布后取消；Repository Hygiene 则因 REA 已存清单与当前源码投影不一致失败，后续步骤未执行。该次失败已保留；后继清单修复及原门禁结果见下文，未放宽原校验。新 `7466` 工作流在 14:10 UTC 观察时仍排队，不能记为全绿，详见[最新 CI 观察](evidence/hia-full-audit-20261210/runtime-ci-latest.json)。

后续原正常 MCP campaign 已收取完整终态：实际构建0ff、客户端9b/tree04f（同树公开7466）、安装65。1次describe、6次read、3次artifact完成，4页目录拼成精确b15的234,463字节，11个工具schema匹配。第11个Context返回unknown/HIA_WORKER_TERMINATED，原同一operation的子进程最终退出4；未换key重发、未fallback。全部12原进程均确认终态与持久输出，包括退出124的原超时控制；listener关闭，cleanup_errors为空。完整链保持 HOLD；在原 run03 中，candidate/proof/emit/evaluate 及其后续负控未到达，后继独立 Describe 入口检查另行记录；artifact捕获未授予program admission或execution authority。53个原始成员与444条协议记录已独立核验，见[原生MCP终态](evidence/hia-full-audit-20261210/runtime-native-e2e.json)。

REA清单后继已发布3e73307d70b6504b3c07e3e9df06c3a6b385f86f，与local07289136同树d6ad63828d66636123c1937b02a7fef6971da18f。只改五个当前源码的大小/摘要与总摘要；229 OPEN、0 qualified、历史身份和checker均不变。独立desktop原mapping门禁与完整362测试、零跳过通过。本地容器proc观察失败、旧hosted失败均保留；历史raw cache未重新认证。见[清单修复证据](evidence/hia-full-audit-20261210/runtime-ledger-repair.json)。

随后完成独立的 Describe 入口验收，已发布为 `1bc18d8e`（本地 `00a9882c`，tree `1eeb2136…`）。实际仍使用 `0ff` release binary 与 `65` 安装：五项检查通过，覆盖精确目录、原生 owner argv/report/request/profile 绑定、同参跨 runtime 重启无新 job、launcher/image/helpers 三类错误 SHA 的原操作拒绝，以及源码和安装不变。八次逻辑 HIA 调用全部为 describe，底层含原操作轮询的 45 次 Describe 协议观察；四个原 owner 均有完整持久化终态；三类错误均是产品 SHA 校验明确拒绝，临时 listener 已关闭。原 run03 的 HOLD 报告逐字节保持，Context、candidate、proof、emit、evaluate 和 catalog-domain 错配控制未在这项独立实验中执行。见[独立入口验收](evidence/hia-full-audit-20261210/runtime-native-entry-controls.json)。

### 4.4 当前 runtime 的真实 GitHub 成功记录

精确 runtime `1bc18d8e7d5ba2029e5a1043f8b4e01f634ee00f` 已有三条工作流成功：Repository Hygiene（含原 362 项 REA 回归，8.098 秒）、native helper contract（all-features 与 no-default-features 各 56 项匹配测试），以及固定候选 cold/language/MCP 集成。

固定候选集成实际检出 Hepta `0ca52f59…`，冷门禁 11/11、语言检查 1,242/1,242、集成检查 10/10 通过。harness 实际运行 `python -B -E -s -m hepta.hia_agent_worker` 并选择原生 helpers，保留 `whole_worker_native=false`。它不替代原生 `65` 安装的 Context 失败。完整 Rust CI 两个 job 在本次观察时仍进行中，未计为整体通过。原始 job、日志摘要和检出身份见[GitHub 成功记录](evidence/hia-full-audit-20261210/runtime-genuine-successes.json)。

## 5. NDU 的作用与未证实的收益

[HIA_AGENT_MACRO_POLICY.md](HIA_AGENT_MACRO_POLICY.md) 与实际 discovery 一致：当前 NDU 是调用方的有界建议器。它可以建议 propose、verify、emit、evaluate、adopt、rollback、keep_existing、stop 等宏观步骤；不直接获得执行/采纳权限，不是已注册的自主 MCP 优化工具，也不生成整个源程序。

它使用调用方提供的完整计划成本与不确定性，现成的普通基线已经会对同一有限候选集做精确选择，并在并列时保留 incumbent。因此 NDU 算出了一个最小值，不能单独证明它比普通 planner 更好。动态学习模型、递归效用和真实经济收益仍未建立。

仓库还保留了[三轮 provider study](../tools/qualify_hia_macro_multistep.py)，每个 cell 最多三次 provider turn/候选。它比较已经质量合格的同一 proposal pool，并明确将 learned search dynamics 排除在结论外，P1 与经济收益仍为 HOLD。根据此目标函数作架构推论：若候选集和已给成本完全相同，普通穷举 argmin 已达到该集合的最小值；NDU 的增益需要来自更好的候选生成、预测或反馈，不能来自给同一排序换一个名称。

宏观优化可以节省无效模型调用、过早构建、重复证明、收益很低的搜索及昂贵的部署回滚。其收益必须包含所有阶段：模型/token、发现、失败搜索、构建、证明、测量、采纳、未来实际使用和控制器自身成本。未知成本不能填零，未发生的预计调用不能算已实现收益。

在同一任务、模型和预算下，比较固定计划、贪心、强普通控制器、NDU 四组，保留所有失败和取消任务。若“已经有一个好结果，继续搜索不划算”，停止本身可以是正确策略；但停止优化并不证明原始任务已经交付。

## 6. 形式化验证能保证什么

### 6.1 仓库有实质性机制

[Safe Core](HIA_SAFE_CORE_MACHINE_VALIDATION.md) 的 supplied-ELF consumer 能在不调用生产编码器的情况下，独立解析最终 ELF、解码受支持的 x86-64 指令并做符号执行。检查包括实际映射、重定位/PLT/GOT、调用与返回状态、脏高位参数、内存效果，以及 Core 到最终机器码的关系。它不是仅比较同一编码器重跑后的字节哈希。

默认 profile 限制单函数、最多 16 个 block/64 个操作、无环、无内部调用，支持有限无符号标量和最多一个借用范围；另有显式扩展 profile，不能默认把其范围混入旧 profile。Agent 暴露的 scalar projection 更窄。成功需要 caller contract 非空，以及内存、ABI、终结和 refinement 查询满足规定结果；`unknown`、超时、未支持字节或不完整路径不能当作通过。

机器级 Safe Core 将 trap 观察为不返回的 abort，并保留此前的调用方内存效果，不承诺保留不同 HIA trap code。前面的 scalar/call v2 的 first-trap code 等价属于 Core 级性质，不能自动传递为更强的机器级异常承诺。

仓库的七个 Lean 文件还证明了若干有限或抽象的资源、初始化、寄存器等性质。但当前没有从全部 HIA 语言、每个实际后端到真实 CPU/OS/runtime 的统一机器检查证明。

#### 原生候选的依赖缺口与已完成的源码拆分

在 `3b420e3/bf4b9eb` 的原生候选上，证明源码清单声明 40 个模块，但按真实相对导入展开后达到 234 个模块，包含生成端代码。静态遍历最先遇到的 `_module` 是 bytecode 模板占位符，`__version__` 是包属性；正确识别这两类情况仍留下 194 个超出声明集合的真实模块。因此，仅修复文件不存在异常、忽略这些导入或扩大白名单，都不能证明消费端与 producer 已经独立。

一个具体依赖来自类型化产品对 `hia_program_selfhost._read` 的复用。后继 `1021fec` 已把其完整文件读取约束提取到 `hia_selected_input`，并用 `hia_nominal_selection` 和 `hia_release_image_custody` 分离纯选择与捕获定义。九个原读取器定义保持 AST 相同；旧接口重新导出同一对象，异常、Snapshot、pickle 和构造函数模块身份保持兼容。

实际导入闭包现在为 **48 个文件**：原 40 个全部保留，加上三个独立模块及五个已有 typed 模块。原 `IMPORT_BOUNDARIES` 没有扩大，也没有把 producer 加入白名单。原四项源码测试与新增九项保护回归通过，随后共同进入 107 项组合检查。新测试在全新进程中拒绝 producer 导入并调用真实 loaded-source 绑定，同时核对内容、inode、模式、链接和新增模块变化后的拒绝。

该源码独立性断点已经修复，**原 95 项形式化工作流仍为 HOLD**。它要求同一后继源码的新冷构建和匹配的 native decoder/CNF 选择，不能借用旧安装或旧冷构建。loaded-source 合同仍以新鲜、可信宿主进程为前提，不声称抵抗任意解释器篡改。

上述原始问题是源码范围和独立性门禁缺口，不等于证明了某个已验证定理为假，也不等于运行时必定执行全部 234 个模块。已有主干有限模型的结论仍须按它们各自的源码、语义与机器码范围阅读；完整原生产品安全声明目前不能由这些局部通过推出。

### 6.2 不能宣称绝对安全

证明的含义是：在明确语义、环境和假设下，目标性质成立。当前还需要相信独立模型和解码器的正确性、所固定的 solver、ABI/loader 假设、合法调用方分配和借用、OS 与硬件。并发、信号、硬件故障、侧信道、驱动和任意 FFI 都不能凭一个局部 proof receipt 自动覆盖。

这与成熟形式化系统的做法一致：[seL4 明确列出证明假设](https://www.sel4.systems/Verification/assumptions.html)；[CompCert 明确说明证明与工具链的边界](https://compcert.org/man/manual001.html)。移除 LLVM 不会自动消除可信计算基础，自己的汇编器、链接器、检查器同样需要验证。

“超过 Rust”应具体化成性质，例如某函数对所有允许输入满足业务规格、给定内存范围不越界、一定终止或某资源上界。Rust 类型/借用系统并不普遍保证业务逻辑、无死锁或无泄漏，见 [Rust Reference](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)。在这些明确目标上，HIA 可以争取更强的静态保证；当前证据不支持全语言、所有 FFI 和所有运行环境全面更安全的排名。

静态证明本身可以不增加生成程序的执行成本，但若某项性质仍需动态边界检查、隔离、运行时调度或防侧信道措施，就必须计入成本。极致性能与无限安全承诺不能同时作为未经限定的口号。

## 7. 性能与跨平台

### 7.1 没有普遍超越 C++/Rust 的证据

直接写机器码可以避免某些中间层，也允许专门化；这不自动优于成熟编译器。LLVM 的 [向量化文档](https://llvm.org/docs/Vectorizers.html) 展示了成本模型、别名/运行时条件、向量化与展开等实际决策。Agent 仍需解决这些问题并用测量验证结果。

#### 原生候选 65：Rust/C++ 同轮对照

补齐当前Rust对照后，结果仍为明确负结果：使用本次原生65/B3cb47生成的856字节对象，在desktop Xeon E5-2673 v3上，以同一独立dlopen/dlsym函数指针边界运行HIA、Rust1.95.0/LLVM22.1.2和GCC13.3。Rust使用opt3/fatLTO，C++使用-O3/-flto，驱动不参与LTO，三者均是通用x86-64目标。

预先固定31轮，每变体每轮2,000,000次依赖调用、200,000次warmup，顺序按固定种子打乱。全部93行、186,000,000次计时调用保留；三组256输入均通过，各自错误oracle均退出23，没有拼接旧CPP时间。

| 变体 | 中位ns/call | HIA与其同轮配对耗时比 | 比值bootstrap95%区间 |
| --- | ---: | ---: | --- |
| 原生HIA | 13.644381 | 1 | — |
| Rust | 1.893376 | 7.209858 | 7.140569–7.247716 |
| C++ | 1.901879 | 7.188136 | 7.154172–7.233138 |

HIA全部31轮均更慢。Rust/C++配对比0.999335，区间0.989471–1.008499，未建立两者差异。主机未独占或锁频，区间只描述本组采样；单函数结果不能外推整个语言和其他硬件。

实际反汇编中，HIA公开入口有80B栈帧，再调用含736B栈帧、预算检查和多次栈读写的内部函数；C++计算主体为lea，Rust为lea与inc。静态差异指出了适配和lowering开销，但未单独隔离微架构原因，不能把全部差距归于某个检查。必要检查不能为提速而直接删除，应先证明限定叶函数可消除哪些成本，再验证最终机器码。

此结果绑定原生65；旧主线0ca/Python-emitter实验在不同机器上运行，不能用两个比值推断版本进退。84项manifest已核验，主审从CSV重算中位数和配对比值。详见[三语言报告](evidence/hia-full-audit-20261210/affine-three-language.md)、[精确结果与范围](evidence/hia-full-audit-20261210/affine-three-language.json)及[93行原始计时](evidence/hia-full-audit-20261210/affine-three-language-measurements.csv)。模型、搜索、证明、部署等全成本未计入，也没有新增NDU效益或机器形式化证明。

#### 主线 0ca：独立的 C++ 对照与机器码证明

本轮另外在最终 `0ca52f5` 源码上实际重放有限 affine ABI 基准，只替换原运行器的源码位置和固定提交，不改变样本数、驱动、优化参数或测量方式。对 `(3*x+1) mod 256`，五个实际加载产物均先通过全部 256 个输入；随后同一 CPU 上每轮打乱顺序、31 轮、每种产物每轮 200 万次相同间接调用。结果如下：

| 产物 | 中位耗时 ns/call | 相对 C++ 的逐轮比值中位数 | 配对 bootstrap 95% 区间 |
| --- | ---: | ---: | --- |
| HIA 连续加法，canonical | 4.503 | 2.192 | 2.155–2.221 |
| HIA 乘加，canonical | 4.694 | 2.312 | 2.212–2.386 |
| HIA 乘加，显式 v3 寄存器计划 | 5.381 | 2.602 | 2.576–2.685 |
| HIA 乘加，显式 v4 leaf 计划 | 5.525 | 2.684 | 2.660–2.735 |
| C++，GCC 14.2 `-O3 -flto` | 2.043 | 1.000 | 1.000–1.000 |

因此，在主线 `0ca52f5` 的这个具体内核上，所测 HIA 产物仍慢于强 C++ 对照，显式寄存器计划也未带来收益。反汇编可见 C++ 是 LEA 加 RET；当前 HIA 公开入口仍有参数规范化、栈和内部调用适配。该次实验环境没有 Rust 编译器，其结果没有 Rust 数值；上文 native `65` 的新实验另行补齐了同轮 Rust 对照。CPU 绑核但主机不独占，区间只描述这组样本，不是跨硬件排名。完整方法、155 行原始计时和边界见[本轮性能证据](evidence/hia-full-audit-20261210/affine-current.md)。

这四对已测量 HIA object/final ELF 随后通过独立 Safe Core 验证，禁止导入生产编码器且未重新发码。对精确 Core/object/final 身份、检查器源码和 20 份 SMT 文件又做了严格读回校验；四份报告均完整通过，caller contract 查询 SAT、四项违反性质查询 UNSAT。这说明本次性能对照没有靠放弃既定验证范围换速度；仍不等于完整语言/ISA 安全证明。

随后又实际检验一个更小的显式计划：只移除 `product→rbx` 映射，其余字段不变，原五个二进制与驱动逐字复用，再执行 31 轮六组配对测量，共 3.72 亿次计时调用。新机器 text 从 205 字节缩到 199 字节，但相对原 v4 的配对耗时比为 **1.015907，95% 区间 0.987599–1.030177**，没有建立提速；相对 canonical 为 1.169038，相对 C++ 为 2.703724。新产物也通过了同一有限 profile 的独立精确机器码证明。该候选保留为负结果，没有采用为更快默认值，详见[计划实验与原始计时](evidence/hia-full-audit-20261210/affine-plan-study.md)。两个实验的轮次没有混合计算配对统计。

反汇编显示，新候选少了两条 RBX 保存/恢复指令，但仍有 112 字节内部 frame、16 字节公共 wrapper frame、额外内部 call 与输入/输出搬运。值得继续检验的是显式、有界的 scalar-leaf 公共入口 lowering；它需要产品实现、独立 proof 支持和新的精确字节实测，不能仅凭静态指令数宣布已优化。

仓库保留的 [2026-12-06 affine ABI 强对照](evidence/hia-audit-20261206/affine-abi-benchmark/README.zh-CN.md)，使用相同间接调用方式和独立正确性输入；几种 HIA 产物约为 C++ 对照耗时的 1.95-2.06 倍。这是特定版本与微基准的失败结果，不代表所有 HIA 程序都慢，也不能假装当前修改已改变该结果。另一个[历史 98-observation/1,260-case campaign](../experiments/hia_optimizer_eval/next_20261028/benchmark-results.md) 的完整强基线门禁也失败，full-lifecycle 比值约为 HIA/Rust 1.204、HIA/C++ 1.069；该历史路径包含 LLVM，不能改称最新直接后端测量。

下一性能门禁应固定目标 CPU、相同算法/输入/ABI/正确性语义，采用合理的优化参数与多轮统计，报告生成/证明/部署成本和未来调用摊销，保留所有失败 workload。目标是在哪些真实程序上、用多少总成本获得可证明收益，不是承诺对全部程序和全部硬件严格更快。

### 7.2 Android 已有本轮真实设备证据

对精确 `4bc562c` 树，新建隔离源码与输出，在实际 Android ARM64 设备运行：

| 项目 | 结果 |
| --- | --- |
| 编译器/packer 原生后继 | 通过；31 次原生调用，报告 SHA `9cac661ed24dff401c87f0a98fae9f3a8091c05c644c38534405d7a22709c6b4` |
| 实际代码生成变更 | 通过；改变栈帧指令后后继产物改变并稳定，恢复源码后恢复；同机构建完整 Core JSON 前端并编译/执行样例 |
| Core JSON 反向控制 | 无效 JSON、错误 schema、错误输出 profile、未知 opcode 均退出 2，无伪成功输出 |
| 独立 ABI | 2,048 次调用通过；精确 SP、16-byte 对齐、x18、x19-x29、d8-d15、返回值、输出和 canary 均检查；两项破坏控制被拒绝 |

codegen 报告 SHA 为 `abb20c6abca940d5c170d6df2642921604e5ef30b4643fa5f79f5b523c997f0c`，ABI 报告 SHA 为 `8d69f25521d47a9b1493bf05cfcb799d9149bec869b499d1657a036fb92812a0`。独立 ABI 调用方使用 Clang 汇编，HIA 目标产物没有被该 oracle 改写。报告继续保留 `full_cold_qualified=false`、`MCP_qualified=false`。

因此“手机完全不能执行 HIA”不正确；“手机上的整套 runtime/所有 App/GPU/NPU 已完成”同样不正确。这里证实的是 CPU 上的有限原生编译和调用链。

### 7.3 macOS 已有本轮实际 Mach-O 执行

原生候选已经包含 HIA 编写的 AArch64 Mach-O 生成路径。本轮在精确候选源码 `d4cdf0ceb3aac6fb7103596f89802bc841540f63` 上执行原对象门禁，11 项测试、80 次真实原生调用通过，包括 27 个拒绝案例；随后把这些实际对象传到 ARM64 Mac，由独立 C 调用方链接并执行。Apple Clang 只编译调用方和链接既有 HIA 对象，未替换 HIA 发码。

实机 macOS 26.6.2、Apple Clang 21.0.0 下，11 种标量 identity、0–16 参数、混合窄/有符号/布尔及栈参数、私有 helper、owned allocator 和 128 个 exports 共通过 **31,362 项检查**，包括 1,024 轮确定性随机输入以及全部 u8/i8 输入。错误预期值控制实际退出 23，iOS 对象误用于 macOS 链接实际退出 1；执行后对象摘要不变。原始观察报告 SHA 为 `697c9c9b664f1058019c7edc0c7e1a29008dc7ba8719aad3dc73b35952a6779b`，见[实机结果](evidence/hia-full-audit-20261210/macos-native.md)。

这次没有逐项检查所有 callee-saved 寄存器，也没有完成 Mach-O 独立机器语义证明、iOS 实机运行、完整冷链或 Mac Worker 安装。对象构造、调用方执行和整个产品交付仍是三个验收范围。

### 7.4 同一份 HIA 程序已在六台电脑与 Android 手机实际执行

本轮另设同源实验，编译器固定为原生候选 `65ffe1a` 的 B3 `cb47c168…`，输入是同一份 **291 字节** HIA 程序，语义为 `(3*x+1) mod 256`，源码 SHA-256 为 `0b5d0ab949e3ccc95de1b7b6b247c17f1894711f5fb6050b068907a425fbf884`。HIA 编译器自身以原生机器码执行，直接产生 x86-64 ELF（856 字节）、AArch64 ELF（1,272 字节）和 ARM64 Mach-O（968 字节）三种目标对象。每个目标均在两种不同工作区初值下重复生成，产物逐字相同；对象生成成功与目标机执行分别记录。

| 实际主机 | 本次执行目标 | 正向结果 | 错误 oracle 控制 |
| --- | --- | --- | --- |
| `ai395` | Linux x86-64 ELF | 256/256，exit 0，checksum 32,640 | exit 23 |
| `desktop` | Linux x86-64 ELF | 256/256，exit 0，checksum 32,640 | exit 23 |
| `pocket4` | Linux x86-64 ELF | 256/256，exit 0，checksum 32,640 | exit 23 |
| `rog` | Linux x86-64 ELF | 256/256，exit 0，checksum 32,640 | exit 23 |
| `x230` | Linux x86-64 ELF | 256/256，exit 0，checksum 32,640 | exit 23 |
| `mac` | macOS ARM64 Mach-O | 256/256，exit 0，checksum 32,640 | exit 23 |
| razr XT2551-3 | Android AArch64 ELF，经 USB | 256/256，exit 0，完整 256 字节输出 | exit 23 |

六台机器分别编译独立 C 调用方并链接既有 HIA 对象；C 编译器没有代替 HIA 生成被测函数。每台机器都调用全部 256 个 u8 输入，并在负向控制中只把输入 137 的预期值改错，实际得到 `actual=156`、`expected=157` 并退出 23。运行后原 HIA 对象摘要不变。`pocket4` 第一次状态读取遇到 SSH 错误，随后对同一 job 的权威观察确认 exit 0、输出完整持久化及终态发布；没有凭启动 acknowledgement 计为通过。硬件清点中的 `main` 别名未额外算作第二台 Mac。精确源码、三种对象、调用方、逐机输出及终态见[局域网同源证据](evidence/hia-full-audit-20261210/lan-portability.json)。

Android 的这项同源测试已独立通过：原 291 字节源码、1,272 字节对象不变，两个独立 AArch64 汇编调用方在真机分别 exit 0 与 23，两次完整 256 字节实际输出均与主机 oracle 一致。最终 ELF 中 616 字节 HIA text 保持原样，Clang 只汇编调用方。临时目录和自身文件已删除并确认不存在，99 个原始成员的大小/摘要已核验。该测试通过 USB 执行，不授予手机 LAN/MCP/完整 ABI 资格；见[手机本次观察](evidence/hia-full-audit-20261210/android-same-source.json)。它与前述 `4bc562c` 资格分别记录。这里已经证实的是该小程序跨已测 CPU/OS 目标的源码可移植性；不表示一个二进制跨所有平台，也不表示编译器已在每台机器安装或本机构建成功。全部 u8 值域覆盖仍不覆盖全部 ABI 状态、指令或语言操作；本实验没有新增机器形式化证明、性能对照、完整 Worker/安装、手机 App 或 GPU/NPU 执行资格。

### 7.5 一份源码需要多个被验证的目标

| 平台 | 目前可以支持的判断 | 还缺什么 |
| --- | --- | --- |
| Linux x86-64 | 主干直接 ELF、有限自举、Safe Core 和已有 MCP；另有同源小程序在五台实机各通过 256 个输入与错误 oracle 控制 | 完整原生默认服务、持久状态、恢复和统一发布 |
| Linux AArch64 | 候选分支有 A64/ELF 路径；同源实验已由原生 HIA 编译器生成 A64 ELF 对象 | Linux AArch64 目标实际执行、普通支持路径、同版安装/服务和持续目标测试 |
| Android ARM64 | 精确 `4bc562c` 的实机自举、codegen、JSON、ABI 通过；本次同源程序 256 输入和错误 oracle 也通过 | 手机经 USB 执行；应用打包、权限、Android 服务生命周期、恢复和完整语言范围另验 |
| macOS ARM64 | 原生候选 HIA Mach-O 发码及独立 C 调用方 31,362 项检查通过；另一个同源小程序实验通过全 256 输入及错误 oracle | 完整 ISA/ABI 范围、机器语义证明、冷链、安装与持久 Worker |
| iOS ARM64 | 原生候选可生成带 iOS 平台标识的 Mach-O；错误目标链接拒绝通过 | iOS 真机、签名/执行政策、SDK/runtime、应用生命周期与完整产品门禁 |
| Windows | 不能由 Linux ELF 成功推导 | PE/COFF、Win64 ABI、运行时、安装与恢复 |
| GPU / NPU | CPU 编码不构成加速器后端 | 独立设备 ISA/SDK/runtime、调度、内存一致性和真实执行证据 |

Android 的 [ABI 文档](https://developer.android.com/ndk/guides/abis) 将指令集、调用约定和二进制格式共同作为 ABI；Apple 也明确说明自己的 ARM64 ABI 差异，见 [Apple ARM64 指南](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms)。跨局域网调用另一台 Linux 主机，证明的是远程能力，不是本机原生兼容。

## 8. 下一步按可执行门禁推进

| 顺序 | 工作 | 完成条件 |
| --- | --- | --- |
| P0 | 原生 Worker Context 布局与完整请求链 | `65` 第六请求已失败；两常量静态候选尚未原生验收。保留原 controller、预算和身份检查；完成实际请求、拒绝、幂等、unknown/restart/recovery 后才能关闭，不能只改退出码或摘要 |
| P0 | runtime 结果绑定与选定安装一致 | `27af` 原 20 步与 `0ff` 原 11 步分别通过；保持已验证的同一安装 worker/backend/helper/catalog/source pins，补齐 Context 之后的完整请求与恢复。发布配置修复不代表部署或全链通过 |
| 已修复，限 reference 配置 | 发布入口与资源捕获 | `f2/7d` 同源冷构建、reference wheel、原安装 API 已通过；保留 `994/d0f` 历史失败，不转移为完整原生 Worker 或其他平台资格 |
| P0 | 新 Agent 的工具发现与原操作恢复 | 原生 describe 与目录读取已通过；新 Agent 独立候选的证明、发码、评测和恢复仍待完成。保持原操作的可认证终态，不能把当前安装与旧在线安装混为一体 |
| 已修复，待统一安装 | v8 有界调用与内联证明 | 每个公开导出与其完整可达调用闭包均证明；已通过反例、trap、未知结果、漏导出和伪造 receipt 回归，部署仍绑定新安装身份 |
| P0 | 原生源码后继与证明边界 | 补齐完整可逆源码关系，分离 producer-free 读取与选择定义，保持旧原始体、拒绝条件和预算后再验收；原始 CI 失败单独保留 |
| P1 | 统一原生发布 | 在同一固定源码上重跑冷链、release、install、verify、installed-source rebuild 和 Worker/runtime 的真实调用方 |
| P1 | 模块化与容量 | 固定模块/ABI/所有权/链接契约，再验证扩展容量与修改源码后继；不靠删除测试或改预算取得通过 |
| P1 | 原生后端叶函数成本 | 当前同轮 HIA/Rust 与 HIA/C++ 耗时比约为 7.2。先针对栈布局、调用适配和搬运建立可消除条件，保留必要预算和陷阱语义；验证最终机器码后在预先固定的同轮对照中评测 |
| P1 | 扩大可信验证范围 | 扩展真实语义、调用、内存与 ISA/ABI 模型，并保留独立 consumer；先完成性质再扩大宣传范围 |
| P1 | 多设备 | 同源小程序已在五台 Linux、一台 Mac 及一台 Android 手机通过；每种 OS/ABI 继续分别过对象、执行、安装、恢复门禁，复用相同 portable Core 测试语料 |
| P2 | 优化和 NDU 收益 | 同模型同预算四组真实任务对照，强 C++/Rust 对照，含失败与全成本，达到预先固定的收益门槛 |

旧实现只能在替代路径通过其真实调用方、恢复和回滚门禁后退役。源码数量、进程 exit 0、生成了安装包或旧测试通过都不构成删除整套旧实现的条件。当前 `whole_native_delivery_qualified`、`old_stack_can_be_removed`、`production_activated` 不能被整体改成 true。
