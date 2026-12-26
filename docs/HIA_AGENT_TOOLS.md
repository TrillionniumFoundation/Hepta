# HIA 单文件工具入口

`hia-tools` 是显式构建的 Linux x86-64 命令行工具。它接受源程序并输出机器码、可重定位对象、语法数据或验证结果。运行过程中不会执行用户的输出、启动其他编译器或根据失败自动更换后端。工具可以在空 PATH 下使用。初始构建仍有宿主编排。上一代工具也能从纯 HIA 原文生成下一代。

## 使用

新 Agent 先调用 `hia-tools tools` 获取 UTF-8 JSON，然后按目标格式选择分支。flat、elf 需要额外的 action，两者的 capabilities 会给出更具体的语法限制。其余角色只需一个参数。输入走 stdin，二进制走 stdout。遇到非零退出码时丢弃输出。仅在明确目标平台、ABI 和装载策略后链接或运行对象。

| 角色 | 输入 | 输出 |
| --- | --- | --- |
| flat、elf | 普通 Core v8/v9 或 HIA 汇编，指定 compile、assemble、verify、check-assembly、render-assembly 或 capabilities | 按角色和动作生成平坦机器码、ELF、汇编文本或诊断 |
| syntax | 原生语法前端支持的汇编 | Core JSON，未完成语义检查 |
| scalar、borrow、wide | 各自接受的基本类型、借用或多返回值 JSON | 标量或缓冲区 ABI 的 ELF 对象 |
| asm-elf | 原本需 syntax 后接 scalar 的汇编 | 一次调用得到标量 ELF 对象 |
| record、enum、task | 各自支持的复合 JSON | 展开后经 W4 汇编得到标量 ELF 对象 |
| large | 大型缓冲区 ABI 模块 | 平坦机器码或指定自举 CLI 的 ELF |
| mcp | 本地 MCP 标准输入和输出 | 每行一份 JSON-RPC 报文 |
| rebuild | 23 份按序连接的 HIA 源文件 | 下一代静态工具 ET_EXEC |

约束见[记录和枚举](HIA_NOMINAL_IMPORT.md)、[协作任务](HIA_TASK_IMPORT.md)、[多返回值](HIA_FIVE_RESULT.md)与[大模块](HIA_LARGE_BUFFER.md)。同一输入可能满足多个分支的条件，选择直接影响调用约定。当前没有动态代码优化、远程执行或自动选型。

## 直接汇编 MCP

本地 MCP 客户端的程序路径指向构建并核对过的 `hia-tools`，参数数组为 `["mcp"]`。这个入口可以独立于 hepta-runtime 运行。工具名与 hepta-runtime 的 hia_verify 等有状态作业分开。只支持标准输入输出、单会话、有状态且逐条处理的 JSON-RPC。没有网络监听、主机选择、文件路径、作业提交、执行或自动发布接口。运行时不加载 Python。宿主生成初始构建所用的源码、旧版 MCP 服务和完整 hepta-runtime 仍各有独立的构建及验证范围。

1. 发送 initialize，包含 protocolVersion、capabilities 和 clientInfo。支持 2024-11-05、2025-03-26、2025-06-18 和 2025-11-25，未知版本返回 2025-11-25 供客户端判断。收到回复后发 notifications/initialized。
2. 用 tools/list 获取六个工具的输入定义。先用空参数调用 hia_guide，把返回的文本解析为 JSON，取 source 和 target 作为下一次调用的 arguments。
3. hia_check_assembly 通过真实汇编并检查目标格式来决定是否接受。hia_assemble 对相同输入返回小写十六进制机器码或对象字节。flat 对应缓冲区 ABI，elf 对应 Linux x86-64 可重定位标量对象。这两个目标的语法和限制与 CLI 的 flat assemble、elf assemble 相同。ARM 目标通过同一个 MCP 接口选择。
4. agent 可从上下文提出修改，给 hia_compare_u8 传入两个汇编字符串 baseline 和 candidate。成功后将文本作为 JSON 读取。工具独立汇编两份输入，给出两个 ELF 对象各自的字节数，再按源码比较全部字节输入。使用 hia_guide 返回的源码作为两项参数即可试用。
5. 采用前还需独立核对机器码、资源和成本。汇编通过不证明业务语义与内存安全。比较工具没有执行、采用或替换当前程序的权限。

### 用一份源码生成不同架构的对象

在握手后从 hia_guide 读取 source。原样保留字符串及末尾换行，依次改用下表中的 target。把同一组参数传给 hia_check_assembly、hia_assemble 即可检查和生成结果。成功响应是十六进制文本，产物不能混用。

| target | 输出 |
| --- | --- |
| elf | Linux x86-64 可重定位 ELF |
| aarch64-linux-android | Android ARM64 可重定位 ELF |
| arm64-apple-macos13 | macOS 13 ARM64 可重定位 Mach-O |

ARM 目标只接受原始 v8 程序中的一个公开标量函数。可省略唯一导出，也可显式写出。该函数无副作用、单基本块，最多 6 个参数，单返回，类型为 u8、u32 或 u64。支持常量和回绕加、减、乘，最多 64 个操作。Core JSON 上限 262,144 字节，ARM 打包器接受至多 4,096 个节点。保留导出名限 128 字节，目标代码上限 2,464 字节，对象上限 4,096 字节。

HIA 先展开语法、生成 Core 并调用整程序准入检查。打包器把导出名与 HIALOW01 操作数包分开保留。随后 HIA 解析 SSA、分配帧位置、发出 A64 字节并封装对象。ARM 生成不要求先产生 x86 应用代码。[区间证明](../formal/HiaArmObject.lean) 覆盖限定输入规模下的各段大小。MCP 工具本身运行在 Linux x86-64。链接、系统 ABI、签名、真机验证、网络接入和发布仍为独立步骤。macOS 对象不可当作 iOS 发布物。

### 字节函数等价检查

两份源码各限 65,536 字节，需通过 ELF 汇编和语法检查。仅接受 Core v8、单导出、同名纯函数、单基本块、无副作用、参数和返回均为 u8 的形式，最多 64 条操作。支持字节常量、加减乘回绕以及按位与、或、异或和取反。

| 返回 | 含义 |
| --- | --- |
| equivalent | 按源码求值，0 至 255 的全部输出一致 |
| refuted | counterexample 给出首个不一致的输入和两个结果。checked 包含该次比较 |
| isError | 汇编未通过、签名不匹配或超出支持范围，不作等价判断 |

工具只使用已链接的汇编器、语法前端和 HIA 求值器。接口返回 machine_proof 为 false。对象字节数不代表链接后文件大小、延迟或能耗。[有限域模型](../formal/HiaU8Table.lean) 证明从两个已正确求出的结果表判断等价和首个差异的性质，以及本仓仿射示例的代数关系。解析、每条操作的执行语义与机器码仍需单独验证。

### 由 agent 指定机器码

对上述纯字节函数，agent 可直接发出 hia_plan_u8 请求。hia_guide 的 source 和 plan 给出可运行的入门示例。将 source、plan.registers 和 plan.forms 作为三个同级字段发送。

| 参数 | 约定 |
| --- | --- |
| source | 一份汇编源码。受上述单个输入的限制 |
| registers | 先为输入选择寄存器，再按源码顺序为每条定义选择一个。可选 rdx、r8、r9。末次使用和定义在同一条指令上仍视为同时存活。嵌入常量也需要分配 |
| forms | 每条定义对应一项，顺序与源码一致。常量选 materialize64 或 embedded_only。运算选 register、rhs_simm8 或 rhs_simm32 |

只有加、减、与、或、异或能用常量右操作数。8 位带符号立即数只接受 0 到 127。128 到 255 可用 32 位立即数。embedded_only 要求所有使用位置都能显式内嵌常量。编码器校验每一项，拒绝不一致的方案。工具不会替 agent 改选寄存器或指令。

普通汇编和 Core 语法检查通过后，HIA 将操作数、返回值与显式方案合并为 HIALFV02 帧，交给内置的 HIA 标量编码器。成功响应包含小写十六进制的 Linux x86-64 可重定位 ELF，最多 4096 字节。接口不负责加载、执行、评测或部署。[方案模型](../formal/HiaBytePlan.lean) 证明帧区间、立即数范围和生存期不相交时的寄存器保存性质。操作数语义、末次使用分析和最终机器码要另行检查。

### 选择仿射形式

对相同的纯字节函数，agent 可以把自己判断的仿射关系提交给 hia_affine_u8。给出 source 和两个整数字面量 factor、bias。factor 取 2、3、5 或 9，bias 取 0 到 255。目标函数为 `(factor*x+bias) mod 256`。例如，把 hia_guide 示例中的最后一次加法改成 `int.add.wrap(x,x)`，选 factor 为 2、bias 为 0。

该入口从原汇编提取导出名和整张结果表，在 HIA 中逐项检验 256 个值。任一项不匹配均拒绝。符合方案时返回 ELF 对象十六进制文本。其 8 字节函数体只用 LEA、MOVZX、RET。该入口不会自行寻找乘数、修改文件或执行结果。

[算术证明](../formal/HiaAffine.lean) 覆盖带符号 disp8、32 位写回、低字节零扩展以及任意 64 位实参高位。可在外部用 validate_safe_core_artifact 和 LEAF_LAYOUT、LEAF_AFFINE_POLICY 对原 Core、对象和链接后的共享库独立求证。缺省的指令验证配置保持不变。程序载入后仍需核对实际映射。MCP 返回对象时不附带证明结论。

下面的请求在握手后发送。每行一个 JSON 对象，以 LF 结束，源代码换行在 JSON 字符串内转义。

```json
{"jsonrpc":"2.0","id":1,"method":"tools/list"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"hia_guide","arguments":{}}}
```

输入每行最多 2 MiB，不含结尾 LF，最多 8,192 个 JSON 节点、64 层容器。ID 限有符号 64 位整数或原始 JSON 表示不超过 1,024 字节的字符串。源码及二进制各最多 1 MiB。输入超长退出 3，未终止的末行退出 2。普通拒绝返回 JSON-RPC 错误或 isError，后续请求可继续。没有批处理、并行调度、取消正在执行的请求或通用 SDK 全协议保证。

[HiaToolsMcp.lean](../formal/HiaToolsMcp.lean) 对分类后的事件轨迹证明握手先后关系，给出缓冲区边界和十六进制回读性质。模型假设解码正确、ABI 满足约定、输入输出遵守长度限制。测试另行核对真实请求响应和产物字节。

## 初次构建与验证

使用固定源码和项目 Python 的绝对路径 PY。冷构建提供清单和 B3。构建器核对 B3 复编、W2 至 W4、G2 至 G4 和大模块 CLI 的固定点。单独生成的 HIA 链接器接收严格有序的 25 个已知组件，写出 Linux ELF 和内部相对目标。宿主逐字节核对固定适配器、每个组件和所有 46 个外部调用或分支位置，再核对独立工具目录。

```bash
set -euo pipefail
umask 077
work=$(mktemp -d)
"$PY" -IB tools/replay_hia_selfhost_cold.py --output "$work/seed.json"
"$PY" -IB tools/build_hia_agent_tools.py --compiler "$work/seed.cold/qualification.evidence/B3.image.bin" \
    --cold-report "$work/seed.json" --output "$work/native"
tool="$work/native/hia-tools"
env -i PATH= LANG=C "$tool" tools
env -i PATH= LANG=C "$tool" elf capabilities
env -i PATH= LANG=C "$tool" task < examples/hia_recursive_chain/composite_v2.hepta > "$work/chain.o"
env -i PATH= LANG=C "$tool" asm-elf < benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta > "$work/div.o"
"$PY" -B -m unittest tests.test_hia_agent_tools
lean formal/HiaAgentTools.lean
```

构建内部的链接数据帧、文件系统和源码清单属于可信构建环境。链接器仅用于这些内部组件，不对 Agent 开放。每个组件上限 1 MiB，组合输入和输出分别上限 8 MiB。普通命令保留原有预算。asm-elf 另配独立的 JSON 和语法工作区。Lean 证明覆盖偏移量单调性、分段不重叠、相对目标和缓冲区算术。它不证明指令语义、操作系统行为、完整工具链自举或无条件安全性。

## 仅靠现有工具与 HIA 原文重建

在完成初次构建后，下一代只需要上一代工具、Linux x86-64 内核和按序连接的 HIA 文本。下例用 shell 连接源文件并比较产物。shell 不解析源代码，也不计算偏移或编译。输入顺序还可从 `hia-tools tools` 中的 rebuild 条目读取。

```bash
set -euo pipefail
umask 077
(
    cd examples/hia_bootstrap
    cat agent_tools.hepta agent_tools_link.hepta agent_tools_rebuild.hepta \
        agent_stdio_dispatch.hepta core_json_frontend.hepta assembly_v2_frontend.hepta \
        selfhost.hepta assembly_core_frontend.hepta primitive_import.hepta \
        borrowed_import.hepta record_import.hepta enum_import.hepta task_import.hepta \
        selfhost_five.hepta agent_tools_mcp.hepta agent_u8_table.hepta
        scalar_leaf_immediates_native.hepta agent_affine_leaf.hepta core_admission.hepta
        agent_arm_packet.hepta arm64_scalar_lowering.hepta arm64_object_container.hepta selfhost_large.hepta
) > "$work/sources.hia"
env -i PATH= LANG=C "$tool" rebuild < "$work/sources.hia" > "$work/successor"
cmp "$tool" "$work/successor"
```

23 个独立源文件共生成 25 个组件。primitive_import 由普通后端和五返回值后端分别汇编。大模块后端产生独立程序，其固定入口与 G4 主体作为两个相邻区段链接。rebuild 不接受文件路径、预制机器码、目标列表或动态加载选项。每个模块最多 1 MiB，整份输入最多 8 MiB。使用检查过的项目原文，保留文件末尾换行。更换协议布局或入口长度需要版本迁移。

上一代中的 HIA 协调器识别模块边界、检查头部、选择 B3、W4 或 G4，并将每次的结果送入构建帧。ABI 适配器只调用上一代中固定的 HIA 组件。原生链接器同样来自上一代。整个过程不调用 Python、Rust、C 编译器、外部汇编器或链接器。它不会执行刚刚生成的内容。初始种子、用于编写检入源码的生成器、发行资格校验和独立参考解释器仍有宿主依赖。工具自举的结论限于这里的源集合和架构。

### 复核受控的后端修改

用自己已核对的构建清单摘要运行检查器。下列示例沿用上面刚完成初始构建的私有目录。

```bash
manifest="$work/native/manifest.json"
pin=$(sha256sum "$manifest" | cut -d' ' -f1)
"$PY" -IB tools/check_hia_agent_rebuild.py --manifest "$manifest" \
    --manifest-sha256 "$pin" --output "$work/rebuild.json"
lean formal/HiaRebuild.lean
```

首次生成 T1、T2、T3 时逐字节比较完整产物。接着在 B3 的 HIA 代码生成规则中将包装函数的栈保留量由 64 字节换成 80 字节。这保留了 16 字节对齐。M1 应只改变 B3。M2 应只再改变 18 个由 B3 生成的组件入口，M3 等于 M2。恢复原文后 R1 保留旧包装，R2 还原全部初始文件字节。每一步都要求完整文件与预期一致才使用它生成下一代。检查器还核对 8 个拒绝样例。

Lean 文件证明给定约束下的帧区间、分段位置和源到组件的计数。代际规律依赖确定性编译和包装规则的简化模型。实际对照采用完整产物和独立固定的修改版编译器摘要。不会由此得到任意源的语义等价、无条件的内存安全或生产部署许可。
