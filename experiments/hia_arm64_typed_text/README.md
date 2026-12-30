# 113 份 HIA 原件的 Linux AArch64 类型化对象后端

[固定清单](../hia_arm64_deferred/matrix.jsonl)中尚未通过[普通入口](../hia_arm64_regions)的全部 113 份源码都已取得可重定位 ELF。每份均保持原来的参数类型、返回类型、缓冲区含义和符号可见性。固定快照的其余 457 份通过原入口复验。两部分无重叠，合计 570 条路径。不同入口产物的文件类型不同。

| 输入 | 路径 | 函数 | 全局符号 | 指令 | 对象总字节 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 之前两个入口均未接收的文本 | 28 | 91 | 15 | 33,567 | 149,976 |
| 之前由 hia-cross 接收的文本 | 29 | 29 | 6 | 3,667 | 28,624 |
| JSON 回归 | 56 | 182 | 58 | 29,691 | 150,848 |
| 合计 | 113 | 302 | 79 | 66,925 | 329,448 |

[逐份结果](results.json)包含各阶段原始字节的 SHA256。57 份汇编文本经 HIA 前端读入，51 份基础 JSON 直接交给发码器，3 份枚举和 2 份任务先用 HIA 展开。未对含 u8 的程序做接口转换。56 份 JSON 的输出逐字节等同[上一版](../hia_arm64_owned)。[Mac 独立复验](../hia_darwin_complete_objects)从 Apple Silicon 原生宿主重新生成同一批 113 份对象。

## 生成过程

[发码器](emit.hepta.inc)是完整 HIA 文本。后缀沿用实验约定，避免混入被测清单。HIA 直接执行类型、借用和效果准入并写出编码、分支修补、符号和 ELF 表。保留原[调用约定和限制](../hia_arm64_owned/README.md)。输出具有局部符号的程序不会因存在入口而自动取得全局符号。内部多返回值和分配游标使用内部调用约定，不能当成普通 C 函数调用。

- 新增 i32 和 i64 的检查加、减、取负、乘、除、余数，带符号的检查宽窄转换，负数字面量，与本批有关的逻辑、移位、填充、复制和小端字访问。有符号商向零截断。除法与取余都检查除零和最小负数除以负一。乘积高半应等于低半的符号扩展。移位检查位数，结果按位宽截断。
- 三份原文把入口块排在其他块之后。函数序言按实际入口接收参数，再跳到已解析的入口块。内部跳转不会重复执行序言。全区复制沿用区间复制的边界和重叠语义。写入不提供回滚保证。
- 工具各有 4 MiB 输出区、工作区。Core 限 262,144 字节和 18,000 节点。符号表选取至少为节点数三倍的最小二次幂，用节点身份和命名空间区分符号，实际查找比较完整文本。每个声明对应独立名称节点。原 17,000 节点限制和四倍预留都无法容纳 17,283 节点的 components.hepta。新版使用 65,536 个槽位，输出区中准入状态结束于偏移 3,810,792。
- [生成规则](generate.py)复用上一版，供可重复构建检查。使用已提交的 HIA 源码构建时，无需运行 Python 生成器。[指令对照](a64.py)根据独立解析结果生成 A64 助记符并交给 Clang 21，另行构造节、符号及 ELF 头。比较整个对象。前端和发码器自身另有独立布局模型对照。

## 复验

使用可信源码目录 H，按[双工具包](../hia_dual_rebuild)准备并列的 src 和 targets 目录，父目录记作 U。F 指向[区域版](../hia_arm64_regions)重建的 new.hepta 和 g3 所在目录。需 GNU/Linux、Bash、Python 3.12、QEMU AArch64 用户态、Clang 21、LLD、Lean 4.19.0。使用私有可执行临时目录。已有同摘要的 B 可复用。

~~~bash
set -euo pipefail
umask 077
W=$(mktemp -d)
export TMPDIR="$W"
E="$H/experiments"
J="$E/hia_arm64_core_json"
D="$E/hia_arm64_typed_text"
B="$W/bin"
T="$W/region"
mkdir "$T"
cp "$F"/{new.hepta,g3} "$E"/hia_arm64_regions/{oracle.py,extend.py,anchor.S,result.jsonl} "$T/"
bash "$J/rebuild.sh" "$F" "$F/g3" "$U/src" "$B"
python3.12 -IB "$D/replay.py" "$H" "$T" "$J" | cmp - "$D/old.json"
python3.12 -IB "$D/verify.py" "$H" "$E/hia_arm64_owned" "$J" "$E/hia_arm64_deferred/matrix.jsonl" \
  "$T" "$B" "$U/targets" | cmp - "$D/results.json"
python3.12 -IB "$D/arithmetic.py" "$H" "$B" "$J" "$U/targets" | cmp - "$D/arithmetic.json"
lean "$D/Checked.lean"
~~~

[原有入口](old.json)比较完整可执行镜像。语料目标文件都没有执行。[算术实测](arithmetic.py)另建 18 个可审阅的纯函数，逐一核对前端和指令，链接单独的断言程序。QEMU 中 1,660 次返回值与整数参考一致，421 组非法运算逐组在独立进程收到 SIGTRAP。信号检查未区分 BRK 原因。[Lean](Checked.lean)证明符号扩展、乘积高半、加减与取负溢出、8 字节访问和区域上界共七个命题。假设寄存器内容、条件码解释和布局参数满足所写前提。证明未覆盖整个翻译、符号表算法、操作系统、资源耗尽或所有调用方。
