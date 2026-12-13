# PR1298 / e857745f 的 HIA ARM 原生链独立复核

## 结论与身份

本候选已经实现由 HIA 机器程序生成有限 AArch64 指令与 ELF/Mach-O 目标文件的实际链路。将现状写成“整仓不存在 HIA ARM 后端”不符合源码和原始 CI。准确范围是：**Linux x86-64 宿主上的若干 HIA 原生组件，负责有限无副作用标量 Core 的 ARM64 object 生产；这些组件及普通 Python Agent/worker 的显式组合已有本次精确候选的原始 CI 证据。** 这不等于 ARM 宿主整套自举、不等于任意 HIA 程序可在所有手机运行，也不等于最终已链接/已加载 ARM 代码获得完整形式证明。

本复核固定候选 `e857745f58af1d253158047b5130b1995ccaef57`，Git tree `d72f4d2316694fc432504bcf12b9d9d1e3bed6ee`，3231 个 blob 文件。读取时 PR1298 仍为 open draft，base 是 `bd2e6a9bdb44a1a40f9eecb2eb55f3af7329c3ab`。同次读取的 main 为 `4eb5d1242f49745f5bceb2134e2db5f189952478`；候选较该 main ahead 27 / behind 0。**候选分支不能当作 main 已有能力。**

PR 原 Core run `49067792183` 已完整 SUCCESS；native job `150934090232` 的 82 个步骤和 source job `150934090564` 的 27 个步骤均成功。原 PR checkout `df68ededed12d14eb1b1543f399d916bfd811211` 的 tree 与 e857 完全相同。push 原 Core run `49067694477` 随后也完整 SUCCESS；精确 head 的两条 Core、两条 formal 及 NDU 共 7 个原 check jobs 均已完成成功。完整原日志、各步骤和其余正式门状态见本目录的 `OFFICIAL_CI.json` 与 `logs/`；push 原 run 是另一次执行，单独保留，不借用 PR 结果替它报成功。

发现一项仍应修复的跨宿主差异：独立 supplied-object CLI 显式传 `env=dict(os.environ)`，而同树 capture dispatcher 在非 Linux 平台拒绝显式环境。这使该 CLI 在 macOS/Windows 进入 worker 前拒绝。附带候选补丁仅作为独立审查文本，没有改动 e857 的活跃分支，没有运行新资格。

## 1. 哪些工作确实由 HIA 执行

| 层次 | 实际 HIA 源码 | 由 HIA 承担的工作 | 仍由宿主承担的工作 |
|---|---|---|---|
| 单指令编码组件 | [examples/hia_bootstrap/arm64_encoding.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/examples/hia_bootstrap/arm64_encoding.hepta) | 十种闭集命令的 A64 编码和边界拒绝 | 64B 命令帧封装、私有缓冲分配、FFI 调用、结果检查 |
| Object 容器组件 | [examples/hia_bootstrap/arm64_object_container.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/examples/hia_bootstrap/arm64_object_container.hepta) | ELF/Mach-O 头、section、symbol、padding 和完整 object 输出 | 目标标签/符号/实际 text 字节封装、产物保存与身份复核 |
| 整函数 lowering 组件 | [examples/hia_bootstrap/arm64_scalar_lowering.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/examples/hia_bootstrap/arm64_scalar_lowering.hepta) | 原始 SSA 名字解析、stack slot/frame 分配、操作遍历、完整 A64 text 输出 | 早期 v1/v2 的原字段 packet 封装、buffer/custody/orchestration |
| Scalar packet 组件 | [examples/hia_bootstrap/arm64_scalar_packet.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/examples/hia_bootstrap/arm64_scalar_packet.hepta) | 解析已准入 canonical Core，保留原字段与名字，生成 HIALOW01 packet | 原始输入捕获、显式选项/manifest 固定、FFI buffer 搬运 |
| 既有 Core/JSON 组件 | `core_admission.hepta`、`json_decode.hepta`、`json_canonical.hepta` | 在 v3 的两个服务自有 raw-artifact 入口执行实际 JSON 解码、canonicalization 与 primitive Core 准入 | Python 值物化、Agent 请求 envelope、数据库、进程及文件生命周期 |

四个新增 HIA 文件的完整字节身份列在 `SOURCE_INDEX.json`。它们不是把 Python object writer 改名：桥接代码把参数和字节传给实际 `ctypes._CFuncPtr`，HIA 镜像写出输出；原 native tests 禁止相应 retained/hosted 编码或容器路径再参与生产，并比较独立参考产物。关键入口是 [hepta/hia_arm64_encoding_native.py:35-66](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_encoding_native.py#L35-L66)、[hepta/hia_arm64_object_container_native.py:49-80](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_object_container_native.py#L49-L80)、[hepta/hia_arm64_scalar_lowering_native.py:91-115](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar_lowering_native.py#L91-L115) 和 [hepta/hia_arm64_scalar_packet_native.py:33-65](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar_packet_native.py#L33-L65)。

这些不是一个全部组件都串行执行的“七 owner”链。较早单指令 encoder 是独立路线；**v3 六 owner 组合**使用 JSON decoder、canonicalizer、Core admission、scalar packet、whole-function lowerer、object container。整函数 lowerer 本身写出 A64 指令，v3 不再通过那个单指令 encoder bridge。其调用和身份组合在 [hepta/hia_arm64_scalar_core_json_native.py:91-159](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar_core_json_native.py#L91-L159)。

四个 builder 仍明确要求 compiler image 与 matching-source cold report。原 CI 的 fixture 从本次 cold 的 B3 构建实际镜像，并记录匹配资格；例如 [tests/test_hia_core_json_arm64_composition_native.py:65-128](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tests/test_hia_core_json_arm64_composition_native.py#L65-L128) 为六个 owner 使用同一 compiler 和新建 manifest。早期部分组件允许明确标识的 development-only fixture，但 CI 提供 current cold 环境，二者同时出现还会拒绝；此处没有把 development-only 当作正式资格。

## 2. 公开范围与剩余宿主依赖

当前有限目标是一个 `hepta.hia.program.v8` 函数、一个 block、零到六个参数、一个无符号结果、至多 64 个 `const/int.add.wrap/int.sub.wrap/int.mul.wrap` 操作，类型限 `u8/u32/u64`。有效组合仍必须通过原 Core 准入。公开 Core 名字规则不变；raw container 接口另有 192 字节符号上界。无调用、分支、用户内存效果、浮点、SIMD、machine plan 或 foreign-buffer exports。lowerer 会使用自己的有界栈帧，不能将这个 ARM 路线称为“无栈 leaf”优化。依据：[hepta/hia_arm64_scalar.py:28-65](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar.py#L28-L65)、[hepta/hia_arm64_scalar_native_lowering.py:49-80](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar_native_lowering.py#L49-L80)。

输出仅为两种明确目标：

- `arm64-apple-macos13`：ARM64 Mach-O `MH_OBJECT`。
- `aarch64-linux-android`：AArch64 ELF64 `ET_REL`。

选定 HIA 镜像运行宿主是 `linux-x86_64-lp64`；输出 ISA 与运行编译组件的宿主 ISA 是两件事。桥接、分配、FFI、文件保存、Python 控制器/值物化、SQLite、kernel/libc 仍在可信依赖中。生成 object 不调用外部汇编器或 linker；真正平台观察器随后通过平台编译器/linker 链接 object，这部分并未被 HIA 包办。

v3 将 raw Core JSON 的 native intake 限定在 `agent_program` 和 `agent_candidate_import` 两个服务 artifact 入口，阶段顺序为 edit decode、submitted Core decode、canonicalize、detached decode、primitive admission。公开 dict/VerifiedProgram API 不会因选择 v3 就获得一段不存在的原始 JSON native 历史。代码主动披露这些区别：[hepta/hia_core_json_intake_native.py:14-20](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_core_json_intake_native.py#L14-L20)、[hepta/hia_core_json_intake_native.py:120-290](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_core_json_intake_native.py#L120-L290)、[hepta/hia_arm64_scalar_core_json_native.py:39-56](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_scalar_core_json_native.py#L39-L56)。

六 owner 的十三个选择字段由固定 factories 消费，要求六份独立 manifest、source/image pins 与相同 compiler，并对线程/进程 scope 做拒绝控制；不存在任意请求传入一段可执行代码就取得 owner 权威的接口。[hepta/hia_native_helpers.py:337-445](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_native_helpers.py#L337-L445)。然而 manifest/hash custody 是对具体字节的绑定，不是 Python 控制器、HIA 编译器或全部 ISA 的语义正确性定理。

## 3. 普通 Agent 接入与形式化边界

原 native 组合 tests 实际经过普通 Python MCP facade、one-request worker、durable replay、已安装 sdist/wheel，并有 selected-helper/错 source/错 compiler/refusal 控制。新源有这样的接入实现和本候选原 CI 运行记录；不能只因函数名含“native”便推导这一点。主要证据是 [tests/test_hia_core_arm64_composition_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tests/test_hia_core_arm64_composition_native.py) 和 [tests/test_hia_core_json_arm64_composition_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tests/test_hia_core_json_arm64_composition_native.py)。

这个 ARM producer 仍是 object-only。[hepta/hia_agent_service.py:145-149](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_agent_service.py#L145-L149) 以 `E_HIA_HOSTED_SCALAR_PROFILE` 拒绝对应执行操作；evaluate/adopt 入口保留该 guard。选择 owner 不意味着获得执行、slot adoption、rollback 或 proof。可选的 ARM supplied-object refinement 是另外明确选择的检查，不能从 emitter receipt 推定已经发生。此审查也没有取得一份与 e857 六 owner 字段配对的 Rust hepta-runtime 联合资格，因此不将 Python facade 成功改写为完整 Runtime 配对成功。

独立 object validator 读取实际 supplied object，单独解码并消费完整 text、闭集 header/section/symbol/padding/零 relocation。它不要求重新调用 producer 生成相同字节。核心实现 [hepta/hia_arm64_object_format.py:156-169](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_object_format.py#L156-L169)、[hepta/hia_arm64_object_machine.py:23-65](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_object_machine.py#L23-L65) 与 [hepta/hia_arm64_object_validation.py:246-319](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/hia_arm64_object_validation.py#L246-L319) 保留五个具体 SMT 义务：

1. caller precondition 可满足；
2. stack accesses 仅落在拥有且已初始化的有界 frame；
3. 整数 callee state、SP 与 LR 契约保持；
4. 完整直线程序正常返回恢复的 LR；
5. 完整 x0 等于 Core 结果的零扩展值，允许入口参数高位任意。

它明确没有验证 linked final image、live loaded mapping 或目标设备实际执行。Python ISA 模型、decoder、Core 语义、Z3、解释器及宿主仍需信任。Formal CI 的 114 个 Lean kernel-checked abstract-model theorems 也不是 ARM emitter 或整个编译器实现的端到端机器证明。由此不能推出“绝对安全”“普遍超越 Rust 安全性”或“规避所有编译器风险”。

## 4. e857 新 retained-object 通道到底完成到哪里

PR1298 自身最后一提交新增严格 retained-subject reader，并让 macOS/Android 观察器可以消费**原生产者保存的 object 字节**，不在目标观察阶段重新发码。[tools/hia_arm64_scalar_subjects.py](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tools/hia_arm64_scalar_subjects.py) 校验两目标共 22 个 object、原始 Core/case 字节、完整 Git source map/tree、六 owner 身份、请求及完整 artifact ref、worker terminal、编译 receipt 与入站观察。源测试明确叫 `SyntheticSubjects`，8 个控制覆盖缺项、重复、错 target、错 pin、未知 cleanup、路径/custody 漂移等；**这 8 个 source tests 本身不是 Mac 或手机的真实执行。**

macOS 观察器在 [tools/qualify_hia_macos_arm64_scalar.py:409-487](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tools/qualify_hia_macos_arm64_scalar.py#L409-L487) 原样复制 retained object，链接后比较完整函数 text，再运行原 native observer。Android 对应 [tools/qualify_hia_android_arm64_scalar.py:336-489](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tools/qualify_hia_android_arm64_scalar.py#L336-L489) 保留预先绑定设备、工具链、whole function object→executable 字节对应、设备文件哈希前后、原生 observer 与自有目录清理。

这些入口是可以落地执行的资格设施；本审查尚未取得**e857 精确 22 个 retained subjects** 在真实 Mac/Android 的原资格结果，不能用较早 hosted producer 的真机结果或不同源树的观察器结果替代。reader 也明确将 `historical_continuous_raw_custody_proved` 设为 false，并要求操作者独立审阅原 producer terminal；事后格式/哈希核验不会倒推完整历史执行。[tools/hia_arm64_scalar_subjects.py:504-573](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tools/hia_arm64_scalar_subjects.py#L504-L573)。

## 5. 与本轮 main、7b39、b999 的关系

`BRANCH_RELATIONSHIPS.json` 保留精确祖先和逐文件 blob 比较。

- 相对 main 4eb，e857 多出 27 个提交；当前 main 的能力不能直接按候选 tree 描述。
- 相对本轮 `7b39b048ccbde494c7aefd260d71b8d6163c187d`，e857 是 diverged，ahead 28 / behind 2，merge base 为 7486880f。三份独立 ARM supplied-object checker 源 blob 相同，但 CLI、hosted producer、部分 tests 和观察器不同。7b39 的 Linux/macOS 实测不能作为 e857 的完整资格。
- 相对本轮 `b99917c0358956ce653837136d72f3f4c64d4242`，e857 是 diverged，ahead 29 / behind 3，merge base 为 0cb7c631。关键词 table/packer、bundle builder、主要 qualifier/案例源等许多 blob 相同，semantic core、keyword child 和旧 names helper 存在差异。不能因大量相同文件就复用 b999 整树冷启动与模块资格。e857 自己的原 CI 确实重新通过了 classic cold 与关键词模块步骤，按其 own-source 结果单独记账。

## 6. 实际发现及最小候选修复

### ARM-CLI-HOST-01：非 Linux supplied-object CLI 在 worker 前拒绝

[tools/check_hia_arm64_scalar_object.py:163-166](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/tools/check_hia_arm64_scalar_object.py#L163-L166) 把显式 `env=dict(os.environ)` 传给 capture。[hepta/clang_capture.py:220-222](https://github.com/TrillionniumFoundation/Hepta/blob/e857745f58af1d253158047b5130b1995ccaef57/hepta/clang_capture.py#L220-L222) 对非 Linux 的非空 env 参数抛出 `E_CAPTURE_ENV`。这是从两个精确源码分支得出的确定性行为判断；本轮未再在 macOS/Windows 运行一份复现，不把静态判断记为新的执行结果。Linux GitHub CI 全绿不覆盖这个平台分支。

7b39 的现成修复不提供显式 env，让平台 owner 按原规则继承环境，同时将实际 `darwin_capture.py` / `windows_capture.py` 纳入 owner 前后身份。附带 `cross-host-cli.candidate.patch` 只将这两项投影到 e857 的 CLI；保留 e857 新增的 installed `hepta/_data/tools` 根解析和 `import_locations` 记录，不整文件覆盖回旧分支。

候选文本 SHA256 为 `818f5f980ee444c43d7b5982156577ee7697bfba89a10075bff96c7c7f94ef90`，原 e857 CLI 为 `0ec4b6684f2f6166b47c102255748e7683b2e5c0aa0d3c9a53e257e2c70ab6db`。2-hunk patch 已以精确原文本逐行应用比对到候选全文，**尚未应用、语法检查、正常 source-contract 重生或新 native/双宿主资格**，不能作为已经闭合的阻断。下一候选需要保留原环境/native-helper 拒绝语义、绑定实际平台 helper，并在 source/wheel 两种安装形态跑原 owner deadline 内的 CLI 正反例。

### 仍未由本候选原证据闭合的目标

- ARM 宿主全编译器自举及更广语言/Core 后端覆盖；
- 针对新 retained subjects 的原始跨设备执行与完整来源/终态证据；
- 与明确 hepta-runtime 新 ARM 选择字段相配的真实 MCP 联合资格；
- ARM 最终 linked/live image 的每次载入绑定与执行安全证明；
- 与 Rust/C++ 同预算、同 ABI、同语义、同平台的性能比较；
- 任意局域网设备的发现、授权、分发、ABI/OS/沙箱适配与手机应用包装。

这些边界不否定已经实现的 HIA ARM byte owners；它们限制的是可以从目前源码和原始资格得出的结论。此报告只做读取、身份/日志核对和独立补丁文本制作，没有修改其他会话持有的 ARM 分支、取消 CI、降低原 gate 或转移旧资格。

## 7. 原始门控的可复核清单

六个 ARM native 步骤的逐项日志结果如下；这是各 gate 的分母，不把有重叠的 source/native 套件相加成“独立总用例数”。

| 原 PR step | 原门 | 原结果 |
|---|---|---|
| 40 | A64 encoding | 15 tests / 7.506s / 0 skipped |
| 41 | object container | 15 tests / 7.741s / 0 skipped |
| 42 | whole-function lowering | 18 tests / 26.445s / 0 skipped |
| 43 | scalar packet | 6 tests / 1.698s / 0 skipped |
| 44 | native Core + ARM composition | 9 tests / 30.088s / 0 skipped |
| 45 | raw JSON + six-owner composition | 7 tests / 55.235s / 0 skipped |

原 classic cold 的 11 外层检查成功，B1/B2/B3 相同 SHA256 为 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`。这与本轮 1a55 的 B3 身份不同，不能混用。原关键词模块步骤报告 5 个外层检查和 5163 个 nested checks 成功。此处取的是原 CI stdout 及步骤终态，不以其他源树的 cold report 填充。

原 native artifact `16662978541` 为 874,855,120B，GitHub 记录 archive digest `d839d9c920a41e3866f2c27cb86ff01521d1c4b06224cf0fe9aed03e13184ffd`；另有 keyword artifact `16661576323` / 66,998,613B / `919b6c9fdfcfda985b2ee4754ad7dd87db3e51d04a0b4231e337f5798acc35f0`。本次审查保存完整日志和 GitHub artifact 元数据，没有把近 0.9GB archive 全部下载或提交，也不称已经独立逐项重放 archive 内容。

原 formal job 除 abstract-model kernel 检查外，有 112、20、12 三个原测试套件及独立 loaded-control 观察；这些 gate 范围各异。原 NDU reference/native workflow SUCCESS 只按该实验的既有门记录，不能扩展为新 ARM 路线已经证明生产净收益或普遍性能优势。

本目录的原日志保持 GitHub 返回的完整字节；`PUBLIC_INDEX.json` 给出各文件 SHA256，`OFFICIAL_CI.json` 给出原 run/job、全部步骤、checkout tree 与 gate 状态。`SOURCE_INDEX.json` 区分检索到的原源码身份和此审查的重点范围；没有把一个源码清单叫作“全实现形式证明”。
