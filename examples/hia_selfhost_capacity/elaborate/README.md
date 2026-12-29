# 在同一原生入口核验复合类型和展开后的 Core

这个 Linux x86-64 实验以[统一命令](../unified/README.md)为种子。显式请求 `elaborate` 返回已检查的完整 primitive Core JSON，`composite` 继续输出机器对象。两种请求都读原始复合 JSON，都经过具名类型构造、所有用户函数和任务助手的展开及 primitive Core 准入。分支发生在检查成功之后。未选新模式的普通汇编、角色、primitive JSON 和历史版本转换沿用原选择。

```bash
set -euo pipefail
{ printf 'elaborate\n'; cat examples/hia_program/partial_record.hepta; } |
    env -i PATH= "$E/second/compiler" > replace.core.json
{ printf 'composite\n'; cat examples/hia_program/partial_record.hepta; } |
    env -i PATH= "$E/second/compiler" > replace.o
```

[HIA 修改配方](policy.hia.inc)只变更 11 个函数。具名类型入口原先沿用了通用 JSON 编解码器的 128 层限制，现在使用公开程序的 64 层。原始复合 JSON、生成的 primitive Core 及对象路径的渲染均绑定 262,144 个节点和 64 层深度。生成工具本身所需的大程序入口保留 1,048,576 节点配置。两种复合模式在内部以整数参数 1 和 2 区分，普通路径使用 0。用户提供的 JSON 不负责选择节点上限。

[构建](rebuild.sh)从已有两份完整源码和固定的 HIA 作者命令重新生成两份映像。两代后继均从汇编和 JSON 分别重建种子。五个原始复合程序的展开结果与[原逐阶段记录](../multi/plans.list)一致，公开 primitive 检查器接受生成的五份完整 JSON，继续发射的 ELF 对象逐字节相同。

[复核脚本](check.py)还会按函数单独解析完整汇编，用旧的容量准入器和大程序候选分别检查整份 Core，核对 48 处有序编辑、原始函数集合和两个输出分支，重建上一代命令及 B3。公开文本和 Core 入口仍拒绝两个超过 1 MiB 的编译器。用冻结的 `12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992` 仓库根作为当前目录，`S` 指本目录，`U` 指 unified 的构建目录，`E` 是不存在的输出目录。可选的最后两个参数绑定已有冷启动报告。

```bash
bash "$S/rebuild.sh" "$U" . "$E"
python3 -IB "$S/check.py" "$E" "$S/.." "$S/../fold/check.py" "$COLD" "$SHA" > elaborate.json
```

[类型和边界对照](controls.py)把公开检查器独立应用于原始复合输入和新命令返回的 Core。逐份核对五个源程序、排序后的五个版本、重命名并重排任务助手后的程序。另对 30 份错误输入要求两个模式都返回 2 且无输出。两组深度对照分别在未使用的类型声明和实际的记录构造操作内增加嵌套。深度 63 时保留展开和对象结果，65 时旧命令仍产出对象，公开检查器返回 `E_HIA_LIMIT`，新命令两个模式均拒绝。

此版本仍保留三个公开规则接受但原生命令拒绝的样本，包括深度 64 的部分初始化类型、v4 部分初始化记录和 v4 返回借用。该结果不能推出所有输入的类型规则一致，也不涵盖最终机器指令的形式化精化证明。实验不改变默认发布路径。

[自举及类型复验](evidence.json)包含两个程序各自的身份、输入边界和 30 组错误对照。[同一命令的整库测试](../../../experiments/hia_agent_audit/elaborate-47b4604.json)继续使用固定的 47b4604 语料和产品清单。从该干净语料根目录执行下列命令，AUDIT 指向本次检出中的 experiments/hia_agent_audit。

```bash
set -euo pipefail
python3 -IB "$AUDIT/single.py" "$E/second/compiler" > "$TMP/report.json"
cmp "$AUDIT/elaborate-47b4604.json" "$TMP/report.json"
```
