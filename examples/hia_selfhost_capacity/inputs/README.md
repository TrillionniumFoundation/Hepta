# 用同一个 HIA 命令读取汇编、Core JSON 和 MCP 构建请求

这一 Linux x86-64 开发命令接收一份完整输入。普通汇编沿用[请求层](../requests/README.md)。跳过 JSON 空白后以 `{` 开始的正文直接进入 Core 检查、渲染和发射。标量导出或借用选择行可以放在两种正文之前。这条路径适用于原生渲染器支持的 primitive v6 至 v9。历史版本转换和复合类型展开仍是独立步骤。

```bash
set -euo pipefail
{ printf 'exports(add_with_cancelled_bias)\n'; cat formal/selected_u32_bias.core.hepta; } |
    env -i PATH= "$I/second/compiler" > selected.o
{ printf O; cat examples/hia_bootstrap/mcp_input_diagnostic.hepta; } |
    env -i PATH= "$I/second/compiler" > diagnostic.o
```

第二例的 O 与源码之间没有换行。原生[选择器](../../../experiments/hia_wide_direct/selector.hepta)接收一个标签字节和原始模块，不接受任意片段拼接。下表只描述该协议。

| 标签 | 输入约定 | 产物 |
| --- | --- | --- |
| f | 普通 | 平坦机器码 |
| o | 普通 | ELF 可重定位对象 |
| F | HBR1 栈预算 | 平坦机器码 |
| O | HBR1 栈预算 | ELF 可重定位对象 |

[入口](entry.hia.inc)拒绝直接注入 HBR1 前缀。仅显式选中 F 或 O 时，内部选择器才生成该标记。检查器读取去除标记后的真实正文，发射时恢复原选择，保留[栈预算、调用和效果规则](../../../experiments/hia_wide_direct/README.md)。目标运行环境仍须提供足够栈空间。普通调用失败不会触发自动升级。输入不合法或超出容量时拒绝并保持标准输出为空。

## 构建结果

[组合作者](join.hepta)修改上一代三个调用点，新增三个入口函数和三个重命名选择器函数。两份程序各有 444 个可达函数和 6,152 个块。两种输入均经过相同的 Core 检查。对大程序，`compiler` 保留普通命令行封装，`wide` 为自举工具生成扩大输入、输出和工作区的封装。小程序路径的限制继续沿用上代。JSON 路径不会调用外部 Python 解析器。

| 命令 | 汇编字节 | JSON 字节 | 映像 SHA-256 |
| --- | ---: | ---: | --- |
| compiler | 1,825,069 | 4,494,338 | `d04c5c85ca8b1b59562b926c718cdc263867fd23e9cda82b30b97e43b7a29995` |
| wide | 1,825,155 | 4,494,522 | `53cc82a61bb42b625d9b1ee961533db945488b3719faf03b87a52abaa061e8b0` |

两代后继均以完整汇编和完整 JSON 分别重建两个工具，映像逐字节等于种子。两代也分别用两种表示重建了同一个 745 函数应用。对[固定角色清单](../../../experiments/hia_wide_direct/native.list)中的 59 个普通角色和 3 个 HBR1 角色，两个输出形式合计 124 个产物全部匹配。按文件名排序的 products.sha256 摘要为 `cb746e7d8bd96abd3b4906097eb97c83f2bd21f4c086a0968db50732029a9248`。复编这些角色没有启动 MCP 服务、执行角色代码或部署工具。

## 复核

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 源码根执行。S 指向本目录，R 是 requests 的构建目录，A 是 assembler 的构建目录，I 是工作树外尚不存在的新目录。P 为 [63dedc1](https://github.com/TrillionniumFoundation/Hepta/commit/63dedc1fc604fa67689e3f9a2f886557629d824b) 的 examples/hia_selfhost_capacity，D 为同一版本的 experiments/hia_a64_assembler。COLD 与 SHA 分别是冻结源码的冷启动报告和独立保存的报告摘要。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$R" "$A" . "$I"
python3 -IB "$S/check.py" "$I" "$P" "$COLD" "$SHA"
python3 -IB "$S/corpus.py" "$I" "$P" "$D"
```

[构建脚本](rebuild.sh)使用 HIA 命令、shell 及基础系统工具。[独立检查](check.py)另用 Python 核对 AST、调用关系、资源规则、ABI 封装及原始产物清单。[仓库语料对照](corpus.py)将原始 JSON 直接交给新命令，仅在比较旧工具输出时使用宿主渲染。冷报告只绑定原始 B3 和来源，公开检查器仍按原容量拒绝两份大程序。自举字节一致无法证明任意程序安全、跨平台正确性或所有机器码都优于其他语言。

[两代独立核验记录](evidence.json) · [512 份语料与 74 个拒绝对照](corpus.json)
