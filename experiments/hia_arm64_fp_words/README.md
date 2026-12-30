# ARM64 自举汇编器直接处理 FP64 研究文本

[九模块 Linux ARM64 命令](../hia_arm64_runtime_owned)现在还接收 `hepta.hia.program.fp64_words_research.v1`。给定旧汇编器和新九模块 HIA 原文后，镜像重建与正常发码都不调用 Python、Clang、LLVM 或系统汇编器。构建脚本负责补丁合成、运行和摘要比较。验证器另用独立布局、Clang 编码、Lean、QEMU 用户态和精确有理数对照。

## 在同一个新镜像上复核

- [回执](results.json)记录 2,396,603 字节的连续 HIA 输入、过渡镜像和四代一致的 3,014,656 字节 ELF。先独立重建九段指令，再按新旧入口分别计算完整镜像，逐字节核对。过渡代仍包含旧桥接代码，只用于自举。
- Hepta 固定清单的 570 份，及 Runtime 原有 793 份对象全部保持字节不变。Runtime 新增一份完整研究程序，合计 **794 份、28,170 个函数、134,705,688 字节**。796 条路径中的另两条是缺少被调定义的前缀，单独提交仍退出 75 且无输出。按[原项目组合](../hia_arm64_runtime_owned/joins.json)接入辅助函数和组件后对应的 238 和 242 已计过。
- 本次只执行固定摘要的算术对象。输入来自[合成夹具](../hia_fp64_words/cases.py)，无训练数据、真实权重或线上调用。该对象有 46 个基本块、3,756 条指令、15,520 字节，独立模型对照整个可重定位对象。另改写模块名、公开函数名及一个算术操作，核验对象随之改变。把相同函数换成普通 v9 整数回绕运算时，参考和产物均无浮点指令。十组非法或超出子集的输入全部被拒绝。

## 编码与证明的边界

新模式只认带空格分隔的完整研究版前缀。上限 65,536 字节，沿用 v9 解析和准入，保留两个私有操作编号。入口把两种浮点操作重标成等元数的整数操作，拒绝研究原文中的这两种整数回绕拼写。单独的 W0 第 30 位和发码器私有内存传递模式。普通 v9 和 JSON 的同名整数操作保持整数语义。支持 21 种原子操作和 `f64.bits.mul.rne`、`f64.bits.add.rne`，浮点操作数与结果是 u64 位串。只允许一个无显式导出的 `(readbuf,mutbuf) -> u32` 函数，以自身名字生成公开符号。此研究方案的私有重标仅供发码，不可将临时 Core 当成普通 v9 解释或优化。

ARM64 采用 AAPCS64，x0/x1 与 x2/x3 分别传递输入和输出的基址与长度，返回 w0。调用者提供足长、分离且在调用期间有效的存储和栈。普通整数溢出、越界等保留既有陷阱约定。没有把其他平台的额外错误字段当成此 ABI 的承诺。每个浮点操作先保存 FPCR 和 FPSR，清零两者，用 FMOV、FMUL 或 FADD 计算，再逐项恢复。每一步都独立舍入，未合并乘加。

[六条 Lean 命题](State.lean)涉及路由标记、前向重标的局部界限、复制和两种十指令序列。检查器读取 Lean 输出的机器字，在 ELF 正文中逐一匹配所有五处。假定这组指令的解释正确，标量操作不陷阱且按输入控制状态计算。没有证明处理器的 IEEE 754 实现、整个前端、整个程序、内存安全、硬件异常或异步恢复。

[调用测试](check.c)对 20 组输入各运行 16 种调用者状态，覆盖四种舍入方向、两种次正规数设置与两组状态标志。320 次检查返回码、两侧保护字节、输出全内容和调用后 FPCR、FPSR，共核对 12,323,840 字节输出。含 512 行最大合成报文、相消、半途舍入、带符号零、非融合以及 13 组错误或超限。夹具只覆盖当前样本，不能外推任意输入的 NaN 有效载荷处置。

## 复验

沿用[上一轮](../hia_arm64_runtime_owned)的 H、R、X、E、W 与 B。B 是上一轮已核验的构建目录，W 含 region 与 objects.jsonl。用 Linux x86-64、Python 3.14、QEMU AArch64 用户态、Clang 21 与 ld.lld，LEAN 指向 Lean 4.19.0。复验目录位于私有、允许执行的卷上。

~~~bash
set -euo pipefail
umask 077
export LEAN
D="$E/hia_arm64_fp_words"
F=$(mktemp -d)
bash "$D/build.sh" "$B" "$F/as"
TMPDIR="$F" python3 -IB "$D/check_fp.py" "$H" "$W/region" \
  "$E/hia_arm64_core_json" "$E/hia_arm64_inprocess_boot" \
  "$E/hia_arm64_runtime_owned" "$B" "$F/as" "$E/hia_arm64_typed_text" \
  "$E/hia_arm64_large_frames" "$E/hia_arm64_owned" "$R" "$X" "$W/objects.jsonl" \
  "$E/hia_arm64_source_single" "$F/final.jsonl" | cmp - "$D/results.json"
qemu-aarch64 "$F/as/g3" <"$R/experiments/weight/hia_newlp_f64_native_20261221_0b80/source/residual85.hepta" >"$F/out.o"
sha256sum "$F/final.jsonl" "$F/out.o"
~~~
