# HIA 记录和枚举的原生入口

两个显式选择的 Linux x86-64 工具从原始复合 JSON 生成标量 ELF 可重定位对象。它们共用 W4 自举后端、JSON 解码器、SSA 绑定表、分支转移检查与独立的最终汇编检查。普通 CLI 的文件识别规则保持原样。输入不能选择输出 ABI 或触发宿主回退。

| 入口 | 可用范围 | 明确拒绝或留待扩展 |
| --- | --- | --- |
| `hia-import-record-elf` | composite v1/v3，一个具体扁平记录，1 至 8 个标量或字节资源字段，至少一个 buffer | 嵌套类型、泛型记录、跨块的部分初始化值、含借用的部分记录 |
| `hia-import-enum-elf` | composite v1，一个泛型枚举，2 至 4 个单字段分支。每个字段对应同位置的类型参数，各参数具体化为 buffer | 多字段或异构载荷、带额外传递参数的 match、非独立匹配块 |
| 两者共有 | 一个标量函数、一个返回值、至多 16 个签名参数、32 个源块、每块 512 条操作、全函数 512 个源绑定、32768 个 JSON 节点 | 多函数调用、导出列表、协作任务、递归链。展开后仍须满足 W4 的全部限制 |

## 运行

在固定源版本的干净检出中执行。PY 应为带有项目依赖的 Python 绝对路径，work 是新的私有构建目录。构建时宿主负责编排和记录输入。运行以下两个已打包入口时只需内核和工具本身，示例重定向由调用者处理。

```bash
set -euo pipefail
umask 077
work=$(mktemp -d)
"$PY" -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
for profile in record enum; do
    "$PY" -IB tools/build_hia_nominal_import.py --profile "$profile" \
        --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
        --cold-report "$work/cold.json" --output "$work/$profile"
done
for case in stored_loan_record partial_record; do
    env -i PATH= LANG=C "$work/record/hia-import-record-elf" \
        < "examples/hia_program/$case.hepta" > "$work/$case.o"
done
env -i PATH= LANG=C "$work/enum/hia-import-enum-elf" \
    < examples/hia_program/generic_owned_enum.hepta > "$work/choice.o"
"$PY" -B -m unittest tests.test_hia_nominal_import
```

仅在返回码为零且完成对象检查后使用输出。ET_REL 仍需要目标平台的装载或链接步骤。构建器要求冷构建清单覆盖源文件，并核对 W2、W3、W4 的字节固定点。入口和生成的对象需要分别核对。

## 展开和验证

- 每个绑定都保存源类型、局部作用域、消耗状态和展开后的别名。擦除前检查源名称唯一性、保留命名空间和每一条边的名义类型。分支的两条边分别检查，转交同一线性资源到两条互斥的边合法。
- 完整记录的构造与拆包只传递别名。借用依赖留给最终汇编器检查。部分初始化需要 v3。begin 创建空所有者，insert 检查空位，take 检查已占用位置并显式移动所有者。输出字段集合必须严格按声明顺序列出。finish 只接受满集，abandon 只接受空集，两者都释放状态令牌。
- 枚举构造生成 u32 标签和每个非活动分支的空所有者。match 需要独立的单参数空操作块，必须覆盖全部变体。按声明顺序比较标签，以名称寻找目标，将选中字段交给目标，释放其他字段，非法标签走 trap。保留参考语义中的分配、资源释放和 trap 顺序。
- `tests/test_hia_nominal_import.py` 在空 PATH 下直接输入原文件，另走宿主参考展开后，交给同一 W4 生成对象并逐字节比对。还测试改名、不同字段数、反序 case、各分支、错误状态和范围外输入。两路共用后端，等字节只说明这些输入的展开结果相符。
- `formal/HiaNominal.lean` 覆盖绑定存储范围、序号上界、64 位字段掩码的插入与取出、独立字段互不干扰、顺序标签选择、有效分支上的逐槽单次处置。计数上界使用每个源绑定及每个匹配块的分配上限作前提。文件没有建立从解析器到机器指令的精化定理。ABI、最终链接、系统调用、缺页、调度和硬件不在这些引理的模型中。

当前实现保留两层可重复检查。上下文优化器可以重排源码并提交候选，验收须针对同一后端、同一导出契约和同一工作负载独立比较。这里没有启用自动优化、代码执行或部署。
