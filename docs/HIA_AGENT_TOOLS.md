# HIA 单文件工具入口

`hia-tools` 是显式构建的 Linux x86-64 命令行工具。它接受源程序并输出机器码、可重定位对象、语法数据或验证结果。运行过程中不会执行用户的输出、启动其他编译器或根据失败自动更换后端。工具可以在空 PATH 下使用。构建时仍有宿主编排。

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

约束见[记录和枚举](HIA_NOMINAL_IMPORT.md)、[协作任务](HIA_TASK_IMPORT.md)、[多返回值](HIA_FIVE_RESULT.md)与[大模块](HIA_LARGE_BUFFER.md)。同一输入可能满足多个分支的条件，选择直接影响调用约定。当前没有动态代码优化、远程执行或自动选型。

## 重建与验证

使用固定源码和项目 Python 的绝对路径 PY。冷构建提供清单和 B3。构建器核对 B3 复编、W2 至 W4、G2 至 G4 和大模块 CLI 的固定点。单独生成的 HIA 链接器接收严格有序的 14 个已知组件，写出 Linux ELF 和内部相对目标。宿主逐字节核对固定适配器、每个组件和所有 30 个外部调用或分支位置，再核对独立工具目录。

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
