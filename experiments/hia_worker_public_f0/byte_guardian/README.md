# 让 HIA 驱动并核验自举过程

本实验复用 [byte_policy](../byte_policy/README.md) 的三套已批准后端、原始清单及 321 条调用记录。去掉了 C 对 OpenSSL 头文件和 libcrypto 的依赖。C 传输程序不再编译进工具清单，不解析七字节作业行，也不做附件排序、填充、负例扰动或 SHA-256 计算。两套 HIA 程序直接从原有种子生成。

## 重放

在 Hepta 根目录设置 SEED 为已核验的 628,650 字节 standalone.elf 的规范绝对路径。目标是 Linux x86-64，需 C11 编译器与系统链接器、libc、标准 shell 工具、/usr/bin/sha256sum 和允许启动 C 传输程序的临时目录。内核需支持 openat2、memfd、文件密封、close_range 与 fexecve。两个物理布局并行运行，单轮包括大量 HIA 摘要计算，需要数分钟。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_guardian
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$OUT/trace.txt" experiments/hia_worker_public_f0/byte_policy/trace.txt
```

[replay.sh](replay.sh) 只用系统编译器构建 [transport.c](transport.c)，不生成 C 源码或引用旧 C 文件。可执行的 HIA 代码全部由 HIA 发射或封装。运行时 PATH 为 /nonexistent，子进程只收到 LC_ALL 和 TZ。脚本完成后只输出原格式的正序文本记录并清理临时目录。重放不使用 Python、OpenSSL、旧实验的 JSON 报告或其他预编译 HIA 工具。

## 信任从哪里开始

1. 传输程序把种子和 [bootstrap.hepta](bootstrap.hepta) 分别读入不可变的密封描述符。对这两个输入和种子发射的唯一初始核验程序，分别以密封描述符为标准输入调用固定的 /usr/bin/sha256sum。这三次外部检查是每种布局的信任起点。外层 shell 另核对 C 源码与记录文件摘要。
2. 初始 HIA 核验程序只接受原始适配器源码、已审核的 [guardian.hepta](guardian.hepta) 源码、特定生成物、原始清单和解码后的目录。它自己完成适配器配置变换与打包请求构造。任何阶段的输入字节不符都不能进入下一阶段。
3. 主 HIA 程序解析 [evolve.inc](../byte_policy/evolve.inc) 文本。初始核验程序独立核对产生的 44,880 字节目录。目录规定 255 个槽位的名称、路径、角色、长度与摘要，含一个空槽。C 根据已核准的路径打开文件。所有加载与再生的材料都要通过 HIA 的长度和 SHA-256 核验。
4. 内容在核验前密封。工具运行时使用同一份已核验的文件描述符，不重新按路径打开，也不从可写副本执行。再次生成时还要与旧内容逐字节比较，随后切换到新的密封输出。工具没有用户自定义的可执行路径、参数、发布或联网权限入口。

## 进程调度和数据处理

| HIA 函数 | 操作 | 单种布局调用次数 |
| --- | --- | ---: |
| f8–f12 | 把受信清单文本解析为定长目录 | 1 |
| f13–f15 | 发出前两条种子指令，读取新生成的作业表，检查工具与结果角色、槽位就绪、负例类型、终止条件和最终覆盖 | 322 |
| f16–f18 | 对最多四个原始附件按摘要排列，插入间隔，生成请求或规定的拒绝样本 | 321 |
| f1–f7 | 核验源文件、种子和成功返回值的 SHA-256，输出小写十六进制摘要 | 337 |
| f1–f7 | 计算实际请求与空拒绝响应的记录摘要 | 371 |

每个布局由主 HIA 程序额外处理 1,352 次控制请求，核算 122,324,846 字节的数据摘要。原有 321 个编译与测试进程中，50 次预期拒绝必须以状态码 2 结束，标准输出和标准错误均为空。正序、倒序有 28 份实际输入摘要不同，结果完全一致。两份完整记录的 SHA-256 与上一版分别相同，正序还与仓库保留的记录逐字节比较。原有三套编译器、84 个用户程序和 21,504 个输入输出对都经过重放。

外层脚本另有七个启动前拒绝测试，覆盖缺少授权、非法顺序、错误种子、改动初始核验器、改动主程序、改动清单和改动作业源码。主程序是一次请求一次响应的独立进程。每次均从密封输入读取状态，经标准输出提交下一步指令、最终数据或核验结果。C 负责保管描述符与完成状态、运行子进程、资源约束、检查退出、传输消息、比较复现字节、记录结果和基本的角色边界检查。

## 独立复核

PYTHON 指向具备仓库依赖的解释器。复核须单独选择，它用既有受限观察器执行已核准程序，并用独立解析与标准库核对输出。

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 TZ=UTC TMPDIR="$OUT" \
  "$PYTHON" -I -B "$D/audit.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
cc -std=c11 -O2 -Wall -Wextra -Werror -fstack-protector-strong -fPIE -pie \
  -Wl,-z,noexecstack,-z,relro,-z,now "$D/transport.c" -o "$OUT/io"
readelf -d "$OUT/io" | grep NEEDED
```

[audit.py](audit.py) 逐条复核 321 条决策和最终停止信号，比较 24 种组包情形、15 种长度的摘要与 48 个拒绝例。无效指令只交给控制器作数据校验，不能启动新程序。本机 readelf 只报告 libc.so.6。详见 [audit.json](audit.json) 与 [qualification.json](qualification.json)。

这里仍信任初始种子、固定身份、系统摘要工具、C 传输程序、系统工具链及内核。文件密封与资源限制没有提供完整操作系统沙箱。清单解析器的输入前提是已由初始核验器批准的固定文本。这一实验未开放任意清单、通用进程控制或发布权限，也未证明 HIA 整门语言已脱离宿主。
