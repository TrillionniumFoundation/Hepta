# 把受限 HIA 表达式编入自举后端

[上一版](../byte_evolve/README.md)允许在两个固定指令选择方案之间切换。本实验增加可变长度的 HIA 源码片段。HIA 自己检查语法、类型和引用，把表达式放进汇编器的 f17，并重新计算后端与前端的身份。每个通过原生执行审批的版本都能重发四个组件，再打包成与自身逐字节相同的 Linux x86-64 编译器。

## 允许怎样改源码

[policy.hepta](policy.hepta) 识别 2 至 10 行、至多 512 字节的 HIA 语句。下面是 [window.hepta.inc](policies/window.hepta.inc) 的完整内容。

```text
  p0:u64 = const() {"value":1}
  p1:u64 = const() {"value":65535}
  p2:bool = compare.ge(literal,p0)
  p3:bool = compare.le(literal,p1)
  p4:bool = bool.and(p2,p3)
```

每行用两个空格缩进，以 LF 结束。局部变量从 p0 开始连续编号。常量采用 0 至 4294967295 的规范十进制。比较支持 eq、ne、lt、le、gt、ge，左值为待加载的 literal 或目标寄存器编号 v88，右值引用先前定义的 u64。bool.and 与 bool.or 的两个操作数都要求先前定义的布尔量。末行必须输出布尔量。调用、跳转、内存操作和任意机器码字节均不在语法内。

新结果只能收紧原有低八寄存器和无符号 32 位范围检查。允许时用 5 字节 MOV，拒绝时回到原来的宽加载分支。符号扩展分支保留。这个实验验证了改变后端行为和重建自身的能力。三个示例刻意限制了短指令的使用，生成的代码都比同源 S2 结果大。

| 规则 | 额外放行条件 | 稳定后端字节 | 四组件编译器字节 | 四组件中短加载改成长加载的次数 |
| --- | --- | ---: | ---: | ---: |
| [window](policies/window.hepta.inc) | 值在 1 至 65535 内 | 616,647 | 1,754,386 | 3,704 |
| [filter](policies/filter.hepta.inc) | 寄存器编号为 2，或值小于 15 | 620,377 | 1,759,471 | 4,721 |
| [ten](policies/ten.hepta.inc) | 值在 256 至 65535 内，或寄存器编号为 1，同时排除值 255 | 620,874 | 1,763,443 | 5,493 |

## 执行边界

[apply.hepta](apply.hepta) 使用经过检查的片段替换原有分支条件。[stamp.hepta](stamp.hepta) 计算新后端的长度和 SHA-256。[bind.hepta](bind.hepta) 将这两个量以十进制写入已有前端，在摘要字段长度变化后计算前端总长度并更新两处引用，再归一化它自己的八个摘要字段。[anchor.hepta](anchor.hepta) 填入新前端的自校验值。这个过程不需要为每个策略手写新的入口模板。

前端继续只接收绑定的四份工具源码和原来的受限用户程序。HIA [archive.hepta](archive.hepta) 首先验证四份已批机器映像组成的整包摘要，再读取各自的 ELF 长度，按本实验中四种组件互不相交的尺寸范围定位和提取机器码段，构造打包请求。允许的完整包只有三种产品各两种物理顺序。尺寸分类不单独承担授权。

[作业计划](jobs.hepta) 在 HIA 内生成。宿主先用种子编译它，稍后切换到 S2 重建的计划。宿主复用 byte_evolve 的 C 传输程序，在临时副本中只调整作业总数和预期拒绝数，编译前固定核对原文件与副本摘要。[evolve.inc](evolve.inc) 绑定全部输入、程序和返回结果的完整身份与长度。所有准入、字节比较、文件和进程管理仍依赖宿主。只有已批准的三种策略能走完整原生重放。改变源码不会自动获得执行或发布权限。

## 重放

从仓库根目录运行。SEED 是先前核验的 628,650 字节 standalone.elf 的规范绝对路径。需要 Linux x86-64、标准 shell 工具、C11 编译器、系统链接器、OpenSSL libcrypto 开发文件、允许启动 C 宿主的临时目录，以及 openat2、memfd、文件密封、close_range 和 fexecve。系统链接器只用于 C 宿主。HIA 程序由 HIA 直接发射或封装，运行路径不调用 Python。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_policy
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$D/trace.txt" "$OUT/trace.txt"
```

[replay.sh](replay.sh) 在起动前执行五个宿主拒绝测试。正序与倒序各执行 321 次原生调用，含 50 次预期拒绝。每次拒绝都要求退出码 2 且无输出。两轮中 28 份请求的物理排列改变，所有调用的结果相同。每个版本测试 19 个整数边界值和 28 个 HIA 用户程序，各程序遍历所有 256 种字节输入。每轮共 84 个用户程序、21,504 个输入输出对。[trace.txt](trace.txt) 依次记录调用号、工具、目标槽、退出码、返回字节数、返回摘要和请求摘要。脚本核对正反两份记录并输出正序记录。

## 独立复核

PYTHON 和 Z3 分别指向具备仓库依赖的解释器和 Z3 可执行文件。复核使用已有的受限观察器、HIA 解析器、GNU objdump 及独立示例模型，须显式选择执行。

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC TMPDIR="$OUT" \
  "$PYTHON" -I -B "$D/audit_policy.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
test "$("$Z3" "$D/guard.smt2")" = unsat
```

[audit_policy.py](audit_policy.py) 让 S2 和修改后的后端分别编译完全相同的源码，逐条检查原立即数、目标寄存器、策略决策、所有分支目标和其余指令字节。每项用户程序都用原有数学模型核对。它还向同一个 HIA 解析器提供 256 份清单之外的合法表达式及其错序变体，加上 [17 个拒绝例](invalid/)。其中九份新合法输入继续生成后端和前端完整源码，独立核对两份源码及其身份，再由宿主解析器检查。清单外输入只作源码处理，不编译或执行这些新后端。

[guard.smt2](guard.smt2) 针对任意布尔值检查立即数扩展后的数值等价。它没有证明整个汇编器、解析器、机器码、宿主和操作系统安全。静态清单、作业表和初始组件制备仍使用开发脚本。系统不接受任意 HIA 修改，不包含跨平台或发布授权。数据见 [audit.json](audit.json) 和 [qualification.json](qualification.json)。
