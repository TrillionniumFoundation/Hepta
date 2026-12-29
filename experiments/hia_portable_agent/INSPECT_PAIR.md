# 用 HIA 直接核对一对 Linux ELF

[inspect_loop_pair.hepta](inspect_loop_pair.hepta) 是独立的只读检查器。它读取[两个静态程序](DUAL_LOOP.md)的完整文件和关联请求，检查每个字节后才返回策略答复。它不调用两个发射器，不把候选映像作为代码加载，不需要符号表、路径、网络、动态链接器或部署权限。冻结规则来自同一组 [20 个上下文](LOOP_POLICY.md)。

## 输入和退出

一次调用输入恰好 131,106 字节，随后 EOF。整数和机器指令均为小端。

| 零起始字节偏移 | 长度 | 内容 |
|---|---|---|
| 0 | 18 | [请求](LOOP_POLICY.md)，第 2 号字节为 0xff |
| 18 | 65,544 | 完整 Linux x86-64 ET_EXEC |
| 65,562 | 65,544 | 完整 Linux AArch64 ET_EXEC |

通过时仅把第 2 号字节改为确定的策略值，向标准输出写回 18 字节并退出 0。仅 chain 的二元计划选 serial。普通格式、字节或策略不符时，HIA 返回 0xffffffff，固定原生包装器退出 2 且无标准输出。只接收状态 0、长度 18 且与已准入业务 Core 和上下文相符的答复。

## HIA 检查路径

- 先确认整帧长度、输出容量和请求字段，检查实际位宽、元数、运算、符号及未选择标记。
- 分别从两个已知文件的偏移 512 检查受限指令。x86-64 路径核对 REX、操作码、ModR/M、位移与相对分支。AArch64 路径核对访存宽度、地址、寄存器、运算、步长与分支。两端均要求正确的计数保护、初始化、累计顺序、尾部归约和返回。
- `take` 按所需长度比较低位字节。第一次不匹配后游标归零，后续步骤不能恢复成功。页内偏移与长度来自 HIA 自己的有限状态。候选文件的长度字段只参加相等比较，不控制下次读取的位置。
- 根据终点核对两个程序头和完整启动指令，逐个检查偏移 0 到 511 的 64 个 u64 字。再检查函数末尾至文件末字节的零填充，包括初始读写段。末次 8 字节比较允许与前一次重叠。

## 主机接入

[inspect_loop_pair.py](inspect_loop_pair.py) 的 `rebuild(compiler,cwd)` 从原文及规范表示重建同一工具。传入编译器和工具均为经过摘要核对的不可变 bytes，工作目录为私有临时目录。

`inspect(inspector,core,width,plan,mode,x86,a64,cwd)` 从已验证的业务 Core 派生请求，仅运行受检工具，独立复核答复和有序清单中的文件身份。需要完整的二次核对时使用 `bind(inspector,core,width,plan,mode,frame,arm_object,x86,a64,cwd)`。其中 frame 是 [x86 配套工具的 HIALOOP1 帧](FUSED_LOOP.md)，arm_object 是 AArch64 的独立 ET_REL。此路径同时要求 [dual_loop.bind](dual_loop.py) 的业务语义、指令核验、布局和 Z3 检查通过。18 字节请求和 HIA 回复不能单独证明业务来源。

## 复核

与[双端试验](DUAL_LOOP.md)使用同一 Linux x86-64 编译器 X、Python、Z3 和 Node.js 环境。在本目录执行下列命令。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_inspect_pair.cjs > "$D/reference.json"
cmp "$D/reference.json" inspect-pair-v8.json
python3 -IB prove_inspect_pair.py > "$D/proof.json"
python3 -IB inspect_loop_pair.py "$X" --bind > "$D/native.json"
```

- [V8 重放](replay_inspect_pair.cjs) 用受限解释器调用两个 HIA 发射器和检查器，先核对 248 个程序对的完整身份。6,660 个拒绝对照包括请求、长度、输出容量、架构互换、程序头、入口、计数保护、合法编码的运算翻转、返回和填充。解释器不执行机器码。
- 原生路径比对相同的 248 组输入及回复，另做 6,412 个拒绝对照。包装器的输出容量固定，余下 248 个容量不足用例只在 V8 中模拟。省略 `--bind` 时保留 HIA 核对和清单检查，跳过附加的伴随对象及符号核对。候选文件和所有变体只作为数据传入。
- [Core 证明](prove_inspect_pair.py) 用无量词位向量检查帧、请求域、1 到 8 字节比较、头部读取、填充区间及循环进度。对每个可达请求，按验证后的 Core 追踪条件游标，把通过所需的相等式还原为输入切片。要求全部切片在两个文件上组成无间隙、无重叠的划分，合计每组 131,088 字节。由约束还原的唯一解须与外部两套产物清单及答复一致。检查不接受未知运算或超时。有限请求枚举与结构化约束求值在受信任的 Python 检查器中执行。
- 结论依赖建模的 HIA 原语语义、合法且互不重叠的缓冲区、输入稳定、64 位 usize 和清单身份。它不证明任意 ELF 的安全性，也不证明原生编译器、执行环境、操作系统或硬件实现。候选程序的实际运行和双目标语义由[双端试验](DUAL_LOOP.md)分别覆盖。

## 本次结果与对照

[原生检查](inspect-native.json)与 [Core 约束](inspect-proof.json)都绑定了 248 个完整帧，合计 32,509,824 个候选字节。13 个基础查询均为不可满足。对照组单独修改九份测试用 Core，四处产生可满足结果，两处缺少字节覆盖，另外三处分别改变一个 x86 字节、一个 AArch64 字节和一个回复字节。没有编译或运行改动后的 Core。

```sh
python3 -IB inspect_pair_controls.py > "$D/controls.json"
cmp "$D/controls.json" inspect-controls.json
cmp "$D/proof.json" inspect-proof.json
cmp "$D/native.json" inspect-native.json
```
