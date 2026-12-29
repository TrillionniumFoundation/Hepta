# 复合类型 JSON 的原生映像与程序验证

本实验在 Linux x86-64 上单独选择五份源程序的复合类型展开路径。原先的 [primitive](../primitive/README.md) 和 [historical](../historical/README.md) 两个入口继续拒绝这些输入。原始程序按 composite v1、v2 或 v3 分别验证，生成的 primitive Core 按 v6 或 v7 再次验证。未改公开默认路径或资格要求。

## 复现条件

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 根目录运行。S 为本目录，N 为 [primitive 构建目录](../primitive/README.md)，D 和 O 应分别为工作树外的两个新目录。COLD 为同一快照已完成的自举冷启动报告，SHA 为独立固定的该报告摘要。嵌套报告和第三代映像必须仍可读取。复核使用 Python 3.12 和 GNU ld。

```bash
set -eu
ulimit -c 0
bash "$S/rebuild.sh" "$N" examples/hia_bootstrap "$D"
python3 -IB "$S/build.py" "$COLD" "$SHA" "$O"
python3 -IB "$S/audit.py" "$COLD" "$SHA" "$O" "$D"
```

* [直接重建](rebuild.sh)依靠已有 HIA 编译器、shell 与系统工具。按[清单](images.list)重编 12 个源码映像，并把两个前代的编译结果用于交叉核验新的独立 JSON 入口。可单独运行 `"$D/packet" < examples/hia_program/cooperative_task.hepta > "$D/task.bin"`，输出为二进制构造器消息。请将 task.bin 保存到工作树外。
* [独立构建](build.py)调用仓库现有的冷启动资格检查和正式组件构建器。先检查冷启动报告、嵌套报告、B3 身份与全量源码，再建立 JSON、类型、任务助手、构造器、函数、外层六组清单。公开程序验证器加载此处的清单。直接重编的全部 12 个映像均须与该路径的对应结果同字节。
* [审计](audit.py)分别运行原始公开程序校验、显式选择原生组件的公开程序校验和一次带调用记录的原生展开。后两者使用同一组组件清单。前两次不修改调用入口。第三次观测每个原生入口并转发实参，遇到保留的 Python 参考展开函数则失败。它要求原始 JSON 经独立 HIA 入口生成的消息、原生 nominal 编码器的消息、Python 解码后重建的消息和构造器实际收到的第一条消息逐字节相同。观测仅用于实验室测试。

## 数据与语义边界

[函数抽取器](body.hepta)在固定 nominal_json.hepta 中去除原始头部，[入口](entry.hia.inc)设置 4,300 位整数上限、构造器包装、关闭 legacy，调用原有 f0 并检查响应长度和控制字段。该程序最多读 49,920 字节。仓库 packet_buffer_sizes 对此给出 1,048,401 字节的输出上界及 1,647,488 字节的工作区上界，分别落在原有 1 MiB 输出和新增独立 2 MiB 临时缓冲区内。通用 selfhost_exec 上限不变。两代编译器生成完全相同的 144,877 字节源码和 198,732 字节可执行体。

编码器只校验表示。它可接受 66 层数组，程序验证器仍以 E_HIA_LIMIT 拒绝。程序深度限制为 64，编码器深度限制为 128。重复键、截断文本、空输入、异常 UTF-8、超长整数、超过字节上限和 130 层数组均使独立入口返回 2，输出为空。另测 49,920 字节边界有效输入。

## 实测结果与未完成项

[实测](evidence.json)中，全部 5 份原文均按原始 schema 校验，原生组件生成的 primitive Core 和参考结果相同。12 个 HIA 映像在观测的正例中累计调用 2,817 次，包含 5 次 nominal 编码器比对。5 份错误样本分别变更 poll、variant、field、type、cancel，三条路径的拒绝代码一致。生成的汇编经再次装配，核对内容、导出与导入集合。5 份 ELF 对象的摘要与[固定计划](../normalize/plans.json)相符，6 个入口的 29 次机器调用与原始和目标程序的解释结果相符。

这使冻结样本中的 56 份 JSON 均具备一条已验证的处理路径。其中 51 份 primitive 可用独立原生程序渲染和汇编。此处的 5 份复合程序仍由 Python 装载映像、传递请求及返回值、镜像类型状态、处理延续和校验原始与目标程序。独立程序生成的消息经宿主解码后再传入原有构造器接口。复合路径尚未实现纯原生编排，未证明任意输入的编译正确性或所有平台的执行安全性。
