# 显式寄存器计划和区间选择的字节复核

固定 [原版 29 操作及 27 操作候选](../hia_interval_source)。两张计划绑定原版规范 Core 10401d7b…52c74。候选具有不同的 Core 标识，另行核对同一输入输出规则。两份源文件从 v2 装配并通过规范 v1 回放。半点区间保留原动作，正负零归一后才可比较大小。禁止复用点选择器将负零替成整数 4 的特例。

## 实测范围

Linux x86-64、CPython 3.14.4、Hepta 0785eef。普通后端对 29 与 27 操作的两个 Core 发射了正文分别为 1,139 与 1,091 字节的对象。显式实验计划限定无分支、无栈帧、无访存的叶函数，末尾用目标 ABI 的返回指令。使用 Hepta 寄存器编码器，并在实验中明确指定立即数宽度、条件选择、寄存器和对象封装。两次生成对象相同。

| 计划 | ABI 与绑定 | 指令数 | 正文字节 | 逐位改变后拒绝数 |
|---|---|---:|---:|---:|
| [x86.plan](x86.plan) | SysV AMD64 | 28 | 129 | 1,032 |
| 同一 x86 计划 | Windows x64，显式寄存器重绑 | 28 | 131 | 1,048 |
| [arm.plan](arm.plan) | ARM64，参数 X0 至 X2 | 25 | 100 | 800 |

[对象记录](objects.json) 覆盖 Linux x86-64、Windows x64、Linux ARM64、Android ARM64、macOS ARM64、iOS ARM64、iOS 模拟器 ARM64、Windows ARM64。Linux 和 Android 的 ELF 共享字节。三种 Apple 对象分别通过平台绑定。Windows COFF 检查了正文权限、符号和布局。对象数量不能当作真机数量。

## 验证结论

[解码记录](decoded.json) 保存每个指令的起止偏移、操作数、源码锚点和计划行号。整数必须精确读取。按原始操作名在相邻源回执的 programs.29.lines 定位具体源码行。解码先回读寄存器和指令形式，再核对条件与数据结果。三种绑定分别遍历 504 个互斥类别。总权重为 2^192。未决的区间比较直接拒绝。CSINC 只允许精确常数 4 和 6 的加一，不允许一般加法。每个具名锚点均对照原 Core，返回值同时对照两个 Core 和区间规则。额外单比特变更在解码或指令匹配阶段拒绝，未计入语义反例数量。

证明依赖手写的指令子集及整数比较模型、分类完备性、规范 Core 和真实调用者遵循 ABI。假设 x86 调用方提供有效返回槽，ARM64 提供有效 X30。只检查叶函数可见的寄存器与返回值，没有对 CPU、链接器、加载器、硬件故障或任意内存并发做形式化保证。这里没有使用上游私有 TRAIN 数据或将实验方案替换为默认后端。未装载对象。

## 复验

保留相邻 hia_interval_source。H 指向 Hepta 0785eef 的干净检出。第一条仅用 Python 标准库检验登记的三段字节，第二条才重新装配及发射，核对真实正文与上述字节相同，并将对象保存在一个新目录中。

~~~bash
python3 -I -S -B model.py > decoded.fresh.json
python3 -I -S -B build.py --hepta "$H" --out new-objects > objects.fresh.json
python3 -I -S -B - <<'PY'
import json
for k in ("objects","decoded"):
    assert json.load(open(k+".json")) == json.load(open(k+".fresh.json"))
PY
~~~
