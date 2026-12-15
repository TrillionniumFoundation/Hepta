# HIA R2 与 Runtime 联调说明

## 选择版本

本说明对应三个可独立检出的提交。主线自举与发行集成使用不同的源码清单。
复现时分别检出，避免在已固定的源码清单上叠加另一条线的补丁。

| 用途 | 源码 | 入口 |
| --- | --- | --- |
| R2 语言、自举、工具和验证器 | [Hepta 08ea279](https://github.com/TrillionniumFoundation/Hepta/tree/08ea279d79cdb5231cc3c2cc7798abe6fb8d590c) | [自举步骤](HIA_R2_V9_BRIDGE.md)、[本地发行和恢复](HIA_PAIRED_TRIAL.md) |
| 独立的 12 工具入口和 Worker | [hepta-runtime 1a5782c](https://github.com/TrillionniumFoundation/hepta-runtime/tree/1a5782c4cef7e74a24a10e4f252df3875a761c7c) | [安装与工具契约](https://github.com/TrillionniumFoundation/hepta-runtime/tree/1a5782c4cef7e74a24a10e4f252df3875a761c7c/hia/authoring/r2_agent) |
| 原生发行包与 Wheel | [Hepta 5a5f880](https://github.com/TrillionniumFoundation/Hepta/tree/5a5f8808151c616eaa4245567b6f6c9d20e7e955) | 分卷总数上限 4，总成员上限 400，单卷上限 384 个成员和 256 MiB |

## 语言和自举

HIA 有自己的汇编文本、类型化 Core、指令语义和直接机器码后端。Linux x86-64 上
的自举编译器能够重建自己的原生映像。首次生成 B0 仍需宿主工具和链接器。
B1、B2、B3 字节一致只说明这个输入和构建路径达到固定点。它无法排除种子和
后续代共同继承的错误。安装、MCP 传输、运行时与跨平台系统接口仍需分别验证。

标准 v9 允许 8,192 个操作。扩展开发版允许 8,576 个操作，映像摘要不同。
跨模块项目可以分块翻译和链接。操作预算、峰值工作区和重定位容量仍需逐模块检查。
语法保持 v1 为稳定交换格式。可以在 `hia-asm.v2-preview` 试用简写和整行注释，
再检查降到 v1 后的 Core、显式导出顺序和诊断行号。

## 接入 Agent

先用 `hia_describe` 获取本次安装的语言、后端与约束，再建立 `hia_context`。
Agent 可提出源码候选，使用 `hia_inspect`、`hia_verify`、`hia_emit` 和
`hia_evaluate` 逐项查验。能生成机器码不代表候选可以直接启用。采用和回滚
分别要求版本前置条件。只读的 `hia_slot_status` 提供版本、活动工件摘要
和在途租约。断线后用相同键和参数恢复原观察，用新键读取最新状态。

共享 Runtime 的默认和 C703 服务沿用 11 项工具。R2 使用独立的
`hepta-hia` 本地 stdio 入口。Typed 交付不提供活动槽。
不要把一次目录比对当作运行中服务升级的证据。先在 Hepta 根目录校对文件，
再用同一个本地端点的完整 `tools/list` 响应和实际调用复核。下方 RUNTIME
指向表中的 Runtime 检出目录，LISTING 是端点返回的完整 JSON 文件。

```sh
set -eu
cmp docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json "$RUNTIME/src/mcp/hia_tool_catalog_local_r2_v1.json"
python3 -IB "$RUNTIME/deploy/verify_hia_r2_catalog.py" "$LISTING"
```

[Worker 入口](https://github.com/TrillionniumFoundation/hepta-runtime/tree/1a5782c4cef7e74a24a10e4f252df3875a761c7c/hia/authoring/source_map_v1/indexed_entry)
把 64 MiB 的请求预算与 128 字节的 HSRQ 帧头分开计算。它在独立目录生成候选，
保留原先三阶段回放需要的输入。验证包含 70 组完整缓冲区、四个历史边界请求和
六个长度边界，历史 Rust 对照来自固定记录。

## 复核自举和最终机器码

在 Linux x86-64 上从 Hepta 根目录运行。最终 ELF 检查使用 libz3。
冷启动报告引用同一轮构建的嵌套文件，应保留整个输出目录。

```sh
set -eu
work=$(mktemp -d)
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_scalar_modules_native.ScalarModuleSourceTests
python3 -B tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
export HEPTA_HIA_SCALAR_MODULES_COLD_REPORT="$work/cold.json"
export HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE="$work/native"
python3 -B tools/run_hia_unittest_gate.py tests.test_hia_scalar_modules_native.ScalarModuleNativeTests
python3 -B -m unittest tests.test_hia_typed_elf_check tests.test_hia_r2_v9_bridge
```

[最终 ELF 验证器](../tools/hia_typed_elf_check.py)检查原始 Core 与静态
x86-64 ELF 的对应关系，当前覆盖无环、单基本块、无符号标量调用等受限程序。
循环不变量、多借用、系统调用、并发和完整加载环境还需独立的证明义务。
能通过一个子集的验证器无法推出整体绝对安全，也无法据此对 Rust 给出全局安全排序。

## 复核分卷和清单

以下命令在表中的**原生发行包**检出目录运行。新版清单 `HIAINV02` 按集合计算成员数。
389 个成员可以分卷打包，清单阶段也要接受这个数量。旧版 `HIAINV01` 限制为
384 个成员。两个版本分别从第 401 和第 385 个成员开始拒绝，返回 16 且不写出清单。

```sh
set -eu
python3 -B -m unittest tests.test_hia_native_continuation_source \
  tests.test_hia_source_build.SourceBuilderSourceTests.test_complete_generated_sources_and_disjoint_fixed_layout \
  tests.test_hia_source_build.SourceBuilderSourceTests.test_only_recognized_cold_envelopes_reach_source_contract_admission \
  tests.test_hia_source_build.SourceBuilderNativeTests.test_inventory_builders_rebuild_each_other_from_exact_policy_sources \
  tests.test_hia_source_build.SourceBuilderNativeTests.test_source_inventory_orders_independent_digests_and_rejects_ambiguous_rows \
  tests.test_hia_source_build.SourceBuilderNativeTests.test_inventory_distinguishes_collection_from_legacy_volume
python3 -B -m tools.hia_native_continuation_prepare --check-profile
```

清单测试按成员名排序后逐字节核对摘要、总长度和尾标。源码档案绑定到
[6a7dabd](https://github.com/TrillionniumFoundation/Hepta/commit/6a7dabdaa43cce0c8a8d851e388450fcbc6cc204)。
14 个发行阶段中有 12 个导入 `hia-source-build`，每个阶段只更新该构建器的摘要。
另外两个服务租约阶段保持原样。用新旧策略分别重建两个构建器，可以复核新版本
和历史版本各自的摘要。源码选择检查保留历史输入，不继承旧版的发行验收结果。
只有为该输入重新生成原生发行契约并完成冷启动，才能继续验收安装和再构建。

## 性能与下一步验收

[源码优化实验](https://github.com/TrillionniumFoundation/hepta-runtime/tree/1a5782c4cef7e74a24a10e4f252df3875a761c7c/hia/authoring/source_map_v1/agent_rewrites)
分别比较两份固定 HIA 程序和各自的候选。先检查完整输出、工作区、资源释放和
拒绝路径，再测 242 个用例的配对耗时。该实验的基线是原版 HIA。要比较 Rust
与 C++，还需同语义输入、相同目标特性和优化设置，并公开慢例及编译和切换成本。

NDU 可用来选择优化对象、预算、候选次序和复用策略。固定相同输入轨迹，
与直接执行、缓存策略和轻量动态规划比较总成本。记录每次编译、验证、
切换、失败和回退。保留独立的验证器裁决，避免以吞吐量替代正确性。

发行验收还需要从干净源码完成普通发行、安装、复验和已安装源码的再构建。
跨平台验收以同一份受限 Core 生成各自目标的映像，在 Linux、macOS 和 Android
原机上比较返回值、缓冲区、错误、资源和 ABI。局域网可达性无法替代这些测试。
