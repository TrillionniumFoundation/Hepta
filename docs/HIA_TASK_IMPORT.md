# HIA 协作任务的原生入口

`hia-import-task-elf` 在 Linux x86-64 上从标准输入读取复合程序原文。HIA 前端完成 JSON 解码、任务签名检查、所有权转移、状态机展开与直接调用绑定。同一可执行文件中的 W4 汇编器检查展开结果并写出标量 ELF 可重定位对象。调用者显式选择任务入口，运行期无需 Python，也没有宿主回退。链接、装载和执行是独立步骤。

## 可重建的示例

PY 是装有项目依赖的 Python 绝对路径。请使用固定源码版本和新的私有临时目录。

```bash
set -euo pipefail
umask 077
work=$(mktemp -d)
"$PY" -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
"$PY" -IB tools/build_hia_nominal_import.py --profile task \
    --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
    --cold-report "$work/cold.json" --output "$work/task"
exe="$work/task/hia-import-task-elf"
env -i PATH= LANG=C "$exe" < examples/hia_program/cooperative_task.hepta > "$work/work.o"
env -i PATH= LANG=C "$exe" < examples/hia_recursive_chain/composite_v2.hepta > "$work/chain.o"
"$PY" -B -m unittest tests.test_hia_task_import
lean formal/HiaTask.lean
```

只在进程成功且目标文件检查通过后使用输出。测试将每个原生结果与独立的宿主前端加相同 W4 后端逐字节比较。它检验展开是否一致。后端两边共用，仍需另做机器码语义和行为检查。

## 接受的语言范围

- composite v1 使用 buffer，v2 可使用 buffer 或 chain。程序含 3 至 5 个类型，3 至 16 个函数。每个函数入口块列在首位，最多有 32 个源块、16 个形参、5 个返回值和 512 个源绑定。解码树最多 32768 个节点，展开后仍须满足 W4 的全部上限。
- 必须声明一个双参数记录，字段依次为所有者和计数值，一个双参数枚举，分支依次为 pending 和 ready，以及一个协作任务。计数值和完成结果共用 usize、u32 或 u64 类型。名称由声明和调用关系决定。poll 接受状态，返回枚举。cancel 接受状态，无返回值。
- 可加一个由所有者、可变借用、只读借用组成的记录，以及一个双分支枚举，两个载荷各为同种所有者。后者的 match 使用独立块，第二个参数必须是传递至两个目标的 u8。每个函数支持一个这样的匹配点。普通函数签名使用基本类型。任意嵌套、异构匹配、多个任务类型与跨模块链接留待扩展。

## 线性任务和验证

| 操作 | 成功时的效果 |
| --- | --- |
| create | 构造标签 0、令牌、所有者、计数值和结果 |
| start | 由 0 转为 1 |
| poll | 仅对 1 调用用户函数。pending 保持 1，ready 转为 2，其他返回标签触发陷阱 |
| cancel | 对 0 或 1 调用一次取消函数并转为 3。2 或 3 保持原状 |
| state | 只读取标签，任务仍可使用 |
| join / close | 分别只接受 2 或 3，消耗令牌和剩余占位所有者。join 返回结果 |

类型或转移不合法的输入在生成对象前被拒绝。类型正确的程序仍可能动态触发用户陷阱，汇编器必须保留相应分支。私有辅助函数按首次使用顺序生成。Lean 4.19 在抽象状态机上对任意长度成功轨迹证明取消清理与最终释放各至多一次，以及终结后不再转移。它假设回调遵守所有权约束，不覆盖陷阱清理、终止性、解析器、链接器、加载字节、机器指令或操作系统。

## 构建边界

构建时宿主读取冷构建清单并编排 W2、W3、W4 固定点检查。前端和后端各自保持 1 MiB 限制。它们合并后超过原有打包格式的容量，因此新增仅接受 profile 1 的独立 HIATASK1 构建帧，连同头部最大 2 MiB。HIA 原生过滤器在构建时包装任务打包器。原 HIAJCLI1 帧、默认入口、原始程序和生成的汇编文本预算保持不变。

`tools/generate_hia_task_import.py` 用来编写和再生已检入的 HIA 源码。宿主依然负责初始构建、源身份和清单管理。这个范围的运行期独立性不能推出全工具链脱离宿主后的自举能力。
