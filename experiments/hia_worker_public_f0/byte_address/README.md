# 用 HIA 重建带可选短位移编码的 x86-64 后端

[byte_policy](../byte_policy/README.md) 允许用一小段 HIA 修改 f17 的立即数装载策略。本实验保留 [byte_evolve](../byte_evolve/README.md) 的 S2 立即数实现，给第二个函数 f20 加入可变源码。三个受信版本各自重建完整后端，重新编译前端、Core 准入、JSON 前端和后端，再由组合编译器重复生成这四件，重新打包得到相同的编译器字节。三个版本的源码、机器码和可观测的输出尺寸各不相同。一次实验只改变 f20 的选择条件。

## 规则和编码

[address.hepta.inc](address.hepta.inc) 负责发射内存 MOV 写、MOV 读及 LEA 指令。它在固定的 REX.W、操作码为 137、139 或 141、reg 和 base 都小于 8、base 不等于 4、位移在 −128 到 127 内时才允许缩短。base 为 4 的寻址需要 SIB，未纳入本实验。未选中时沿用原先带 disp32 的 7 字节发射路径。选中时改用 4 字节的有符号 disp8。位移为零且 base 不等于 5 时，可以省略位移得到 3 字节。保留 RBP 显式零位移可避免意外改为 RIP 相对寻址。

[policy.hepta](policy.hepta) 解析 2 至 10 行且最多 512 字节的 HIA 片段。行首是两个空格，行末是 LF，左值从 p0 顺序编号至多到 p9，最后一个值必须为 bool。u64 常量使用规范十进制，范围从 0 到 4294967295。compare.eq、ne、lt、le、gt、ge 可以比较 opcode、reg、base 或 magnitude 与已声明的 u64。magnitude 在短位移范围内表示位移的绝对值。bool.and、bool.or 只能合并已经定义的布尔值。核验器生成固定条件与末行布尔值的逻辑与，片段只能进一步缩小适用范围。下面是 [frame](policies/frame.hepta.inc) 的完整内容。

```hepta
  p0:u64 = const() {"value":5}
  p1:bool = compare.eq(base,p0)
  p2:u64 = const() {"value":64}
  p3:bool = compare.le(magnitude,p2)
  p4:bool = bool.and(p1,p3)
```

[apply.hepta](apply.hepta) 识别按摘要排列的 S2 源码、f20 和已核验片段，替换完整函数。[stamp.hepta](stamp.hepta)、[bind.hepta](bind.hepta) 及 [anchor.hepta](../byte_policy/anchor.hepta) 更新后端和准入前端的长度、摘要与自身标识。修改后的后端还重新编译策略核验器，要求其再次生成相同的片段。每个版本保留 19 个立即数边界样本。打包只接受清单规定的三套完整部件及各自的两种附件排列。所有能执行的产物都有固定的长度与 SHA-256 核验。新增片段需要另行审查与登记才可交付执行。

## 原生重放

在 Hepta 根目录下设置 SEED 为已核验的 standalone.elf 的规范绝对路径。种子长 628650 字节，SHA-256 为 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60。目标为 Linux x86-64，要求可执行临时文件的目录、C11 编译器、系统链接器、libc、标准 shell 工具和 /usr/bin/sha256sum。内核需支持 openat2、memfd、文件密封、close_range 与 fexecve。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_address
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$D/trace.txt" "$OUT/trace.txt"
```

[replay.sh](replay.sh) 复用 [byte_guardian](../byte_guardian/README.md)。在私有临时目录里，调度器源码只适配新清单的两处长度，传输程序只替换两个初始核验器摘要。脚本核对改动前后的文件摘要。[bootstrap.hepta](bootstrap.hepta) 绑定新调度器和 [evolve.inc](evolve.inc)。C 传输程序对密封的种子、初始核验器源码和首次生成的核验器调用固定系统摘要工具。后续编排、组包、核验和机器码生成由 HIA 完成。重放无需 Python 或 libcrypto。只有 C 传输程序使用系统编译器和链接器，它仍承担文件描述符管理、子进程启动、资源约束及结果传输。

启动阶段要求七个负例全部拒绝，包含修改 f20 固定源码。正序和倒序各执行 321 项作业，含 50 个必须返回 2 且无输出的拒绝项。28 份实际请求的摘要随排列变化，各项的程序、退出码、输出长度和摘要完全一致。三套编译器各自构建并运行 28 个用户程序，穷举每个程序的 256 种字节输入，每种排列完成 21504 个输入输出对。脚本核对两份完整记录的摘要，正序还与 [trace.txt](trace.txt) 逐字节核对。

## 同源码比较

基线用 S2 编译每个版本相同的四份源码。基线组合尺寸用四个独立镜像的长度总和减去四份 542 字节外壳，再加 855 字节公共头计算。新版本的组合尺寸直接取自实际生成的镜像，并以同一公式交叉核对。用户程序一栏是 28 份可执行文件的字节总数。

| 策略 | 允许范围 | 稳定后端 | S2 组合基线 | 新组合镜像 | 节省字节 | 用户程序基线 → 新版 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [dense](policies/dense.hepta.inc) | 全部符合固定条件的寻址 | 597062 | 1737442 | 1697282 | 40160 | 51876 → 47409 |
| [frame](policies/frame.hepta.inc) | 基址为 RBP，位移绝对值至多 64 | 602724 | 1737498 | 1714113 | 23385 | 51876 → 49197 |
| [select](policies/select.hepta.inc) | 读取、LEA 或 reg 为 0 | 597555 | 1737554 | 1698384 | 39170 | 51876 → 47952 |

## 独立复核与证明范围

设置 PYTHON 为具备仓库依赖的解释器绝对路径，Z3 为求解器绝对路径，系统需有 GNU objdump。保留上面的 OUT、D 和 SEED。

```sh
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/audit_address.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
test "$("$Z3" "$D/address.smt2")" = "$(printf 'unsat\nsat\nsat')"
```

[audit_address.py](audit_address.py) 检查每条指令，允许指定的位移缩短以及跳转、调用按原目标指令序号重新定位。其余指令字节必须一致。dense 的四个独立组件共 269639 条指令，13069 个跳转和调用目标中有 6234 个编码发生变化。11080 处缩短为 disp8，1730 处省略位移，恰好节省 40160 字节。另用独立数学模型核对用户程序的全部结果。

独立探针仅改名以复用三个已批准版本的 f20，探针源码和程序本身均有固定摘要。每版逐字节核对 3 种操作码、8 个 reg、7 个 base 和 264 个位移的全部组合，合计 133056 例。位移含整个有符号字节域以及 −2147483648、−65536、−256、−129、128、255、65535、2147483647。探针输出仅作为数据比较。另有 3 个截断请求和 273 个解析负例。清单外的 256 个有效片段只做文本核验，其中 9 组完整前后端源码还经过独立汇编解析，均未执行新程序。

[address.smt2](address.smt2) 手工建立位向量模型，检查限定寻址类别内任意基址值、位移和布尔选择的寄存器字段及有效地址等价性。第一项预期 unsat。另两项故意把 −128 错作零扩展、把 RBP 零位移误作 RIP 相对，均应得到 sat。该模型未证明 HIA 实现、整套编译器或程序的全部语义。详见 [audit.json](audit.json) 和 [qualification.json](qualification.json)。

此项测量覆盖代码尺寸，没有测量速度或比较 Rust、C++ 的性能。仍须信任种子、登记的固定材料、宿主工具链与内核。文件密封及资源限制不构成完整沙箱。实验只提供显式选择的固定自测，没有开放通用进程控制、任意源码执行或自动发布权限。
