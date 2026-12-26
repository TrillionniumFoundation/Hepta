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
| rebuild | 15 份按序连接的 HIA 源文件 | 下一代静态工具 ET_EXEC |

约束见[记录和枚举](HIA_NOMINAL_IMPORT.md)、[协作任务](HIA_TASK_IMPORT.md)、[多返回值](HIA_FIVE_RESULT.md)与[大模块](HIA_LARGE_BUFFER.md)。同一输入可能满足多个分支的条件，选择直接影响调用约定。当前没有动态代码优化、远程执行或自动选型。

## 初次构建与验证

使用固定源码和项目 Python 的绝对路径 PY。冷构建提供清单和 B3。构建器核对 B3 复编、W2 至 W4、G2 至 G4 和大模块 CLI 的固定点。单独生成的 HIA 链接器接收严格有序的 17 个已知组件，写出 Linux ELF 和内部相对目标。宿主逐字节核对固定适配器、每个组件和所有 35 个外部调用或分支位置，再核对独立工具目录。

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
        selfhost_five.hepta selfhost_large.hepta
) > "$work/sources.hia"
env -i PATH= LANG=C "$tool" rebuild < "$work/sources.hia" > "$work/successor"
cmp "$tool" "$work/successor"
```

15 个独立源文件共生成 17 个组件。primitive_import 由普通后端和五返回值后端分别汇编。大模块后端产生独立程序，其固定入口与 G4 主体作为两个相邻区段链接。rebuild 不接受文件路径、预制机器码、目标列表或动态加载选项。每个模块最多 1 MiB，整份输入最多 8 MiB。使用检查过的项目原文，保留文件末尾换行。更换协议布局或入口长度需要版本迁移。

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

首次生成 T1、T2、T3 时逐字节比较完整产物。接着在 B3 的 HIA 代码生成规则中将包装函数的栈保留量由 64 字节换成 80 字节。这保留了 16 字节对齐。M1 应只改变 B3。M2 应只再改变 10 个由 B3 生成的组件入口，M3 等于 M2。恢复原文后 R1 保留旧包装，R2 还原全部初始文件字节。每一步都要求完整文件与预期一致才使用它生成下一代。检查器还核对 8 个拒绝样例。

Lean 文件证明给定约束下的帧区间、分段位置和源到组件的计数。代际规律依赖确定性编译和包装规则的简化模型。实际对照采用完整产物和独立固定的修改版编译器摘要。不会由此得到任意源的语义等价、无条件的内存安全或生产部署许可。
