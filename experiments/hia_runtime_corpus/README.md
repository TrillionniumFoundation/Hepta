# 交叉核对 hepta-runtime 的 HIA 原文

固定 [Runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 的 791 个 .hepta 路径。按完整 Git 树取出源文件，逐份核对 Git blob。原文共 121,163,662 字节，按内容去重后 636 份。重放时将路径集与[源文件摘要和指定入口](sources.jsonl)比较，拒绝缺失、多余或内容变动的文件。

| 原文类别 | 路径 | 固定版 hia-self 行为 |
| --- | ---: | --- |
| 直接输入文本 | 759 | 发码 |
| 有界递归 HBR1 | 10 | 指明调用约定后发码 |
| 指定导出 HBE1 | 15 | 指明符号与 65,535 字节借用上限后发码 |
| 常规前端通过、该后端不能直接输出 | 4 | 记录拒绝 |
| 研究版浮点协议 | 1 | 通用前端不识别该版本 |
| 需同文件其他定义的前缀片段 | 2 | 单独缺少被调函数，两份完整程序均包含对应原始前缀且已分别通过 |

[复验结果](result.json)中，宿主 Core 接受 788 份，固定版原生发码接受 784 份，其中独立内容 629 份。实际输出 138,475,651 字节，25 个带 ELF 标识，其他为平坦输出。未执行任何输出，也未改动 Runtime 模型、部署或采用决定。

- 对每份通过的原文，比较两个版本的输出。唯一例外处理是 ndu_eprocess.hepta 末尾多一个空行。旧版先确认拒绝，再移除最后一个 LF，经宿主确认 Core 完全一致后用于旧版比较。新版始终接收原文。781 份 v1 另生成 v2 写法，分别核对宿主 Core 与新版输出。
- 对全部 7 份其余路径逐一检查预期拒绝。两个超过该版宽度的普通标量入口文件是 admission_gate.hepta 与 hia_live_scalar_a 下的 selector.hepta，另有两个带宽块参数的缓冲区用例。独立扩展即使通过，也不回填旧工具的统计。
- 指定导出含无显式导出的 ndu_gate 函数。额外请求头和有界递归标记只是本实验选择的具体接口，不能代替真实调用者的 ABI、资源或容量约定。两个工具版本共享发码逻辑。匹配不能证明其正确性。

## 复跑

H 指包含本实验的可信 Hepta 检出，R 指上述版本的干净 Runtime 检出。测试可只使用按原相对路径存放的完整 HIA 子树。C 是[从冷启动构建](../hia_self_release)产生的工作目录，含 nominal/g3/hia-complete 和 hia-linux-x86_64/hia-self。使用 Linux x86-64、4 KiB 页、libseccomp.so.2、CPython 3.12 和仓库依赖。工作目录在两棵源码树之外。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
D="$H/experiments/hia_runtime_corpus"
python3.12 -IB "$D/replay.py" "$H" "$R" "$C" --jobs 3 --ledger "$W/rows.jsonl" |
    cmp - "$D/result.json"
~~~

重放只把紧凑摘要和输入清单纳入版本管理。命令会在私有目录生成完整逐路径账本，包含指定入口、源码和 Core 摘要、发码摘要或拒绝信息。账本 SHA-256 按确定的路径顺序计算。
