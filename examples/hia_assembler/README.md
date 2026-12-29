# HIA 原生汇编器

这里提供两个独立的 Linux x86-64 开发入口。单文件程序可以带走运行，另一条路径把解析器、Core 和机器码生产器分开，便于比对。两条路径都读取 HIA 汇编，输出平坦镜像、ELF 可重定位对象或受限的标准输入输出程序。输出形式依赖程序的声明。只有受审核的种子、宿主目录和源码适用于下面的复现步骤。构建和测试都不安装任何服务。

## 单文件入口

从仓库根目录执行。SEED 指向已审核的经典独立 HIA 编译器，SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。可以取自[原生套件](../hia_author_kit/README.md)的 compiler。A、B、CHECK 和 TEST 是工作树以外尚不存在的绝对路径。

```bash
set -euo pipefail
S=examples/hia_assembler
bash "$S/standalone.sh" "$SEED" examples/hia_bootstrap "$A"
bash "$S/standalone.sh" "$A/hia-as-native" examples/hia_bootstrap "$B"
cmp "$A/first/products.sha256" "$B/third/products.sha256"
bash "$S/test-standalone.sh" "$B" "$CHECK"
"$B/hia-as-native" < "$S/adjust.hepta" > "$CHECK/new.o"
cmp "$CHECK/new.o" "$B/third/adjust.o"
```

`hia-as-native` 是 764,759 字节的静态 ELF，SHA-256 为 `6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4`。它从标准输入读入一个模块，将二进制写到标准输出。它不接受额外参数。重定向会先创建或截断文件，实际使用时应先写临时文件，确认退出成功再发布。程序自身不会加载生成物。

每次构建都用上一代编译器处理固定的 HIA 源码和入口片段。HIA 函数组装器生成打包器入口，HIA 原生 v2 前端把简写转换成 v1，v1 经语义与资源检查后由 HIA 编译器直出机器码。新写的 [HIA 帧生成器](cli_frame.hepta) 给出现有双阶段打包器需要的长度和模式。这里复用该打包器的调用约定，把第一阶段换成 v2 展开器，模式固定为 0。展开器支持 v1 透传。该程序没有 Core JSON 中间文件，也没有外部汇编器、链接器或运行时脚本依赖。源程序仍受原生前端和编译器的容量、类型和 ABI 限制。

| 源码 | 输出 | 本次检查 |
|---|---|---|
| [selfhost.hepta](../hia_bootstrap/selfhost.hepta) | 原始平坦镜像 | 与冷启动 B3 的 628,108 字节相同 |
| [adjust.hepta](adjust.hepta) | exports(adjust) 显式导出 | 832 字节 ELF 对象，链接后验证低 8 位函数行为 |
| [cli_frame.hepta](cli_frame.hepta) | selfhost_exec 三缓冲区入口 | 2,323 字节独立可执行文件，重新汇编相同 |

由经典种子和新单文件程序分别启动三代构建，六次均得到相同的[十一项产物清单](standalone-products.sha256)。原始种子、CPU 与 Linux 系统仍在信任边界内。重建脚本需要 Bash 和标准命令，测试还用到 readelf、GCC。本次验证的是现有 HIA 源的闭环，仍有生成这些源的 Python 工具。默认自举和发布规则没有改变。

[另一台 Linux 主机的进程跟踪](trace.json) 以空 PATH 直接运行同一可执行文件，分别输入表中的三个程序。三次均只有初次 execve、一次匿名 mmap、两次标准输入读取、一次标准输出写和退出。该主机另从经典种子独立重建三代，产物与被跟踪映像相同。初始主机不允许 ptrace。观察范围限于上述三次运行。

## 显式指定输出的入口

```bash
bash "$S/rebuild.sh" "$SEED" examples/hia_bootstrap "$TEST"
"$TEST/bin/hia-as" elf "$S/adjust.hepta" "$TEST/new.o"
"$TEST/bin/hia-as" exec "$S/cli_frame.hepta" "$TEST/new-program"
"$TEST/bin/hia-as" flat examples/hia_bootstrap/selfhost.hepta "$TEST/new-image"
bash "$S/test.sh" "$TEST" "$TEST/trial"
```

这个入口使用 Bash 复制并核验映像、限制时间、管理管道和发布文件。HIA 解析器的 8 MiB 输出通过内核管道送入固定配置的 HIA Core JSON 编译器。输入的输出声明和调用方的参数必须一致。两侧均成功才建立最终文件的硬链接，已有目标或符号链接都会拒绝。复制时须保留 bin 下全部五个文件，并核验[原始清单](pipeline-products.sha256)。测试分别核对 512 次标量 ABI 调用、12 项输入或发布拒绝及 4 项打包拒绝。所有测试都使用新建的私有目录。

## 独立验证

Python 3.12、项目依赖和 Z3 4.15.4.0 用于此处的独立验证。工具只接受上方固定的汇编器，显式只导出一个函数的 u8 叶函数子集。每次都将汇编器原字节放进内核封印的内存文件，读入原始汇编，用 GNU ld 链接实际返回的对象。验证器另行解析源码，对照实际文件和证明查询。共享库仅在临时目录中验证，不加载或发布。该过程也不能证明任意输入的程序安全。

```bash
python3 -IB "$S/prove.py" "$A/hia-as-native" "$S/adjust.hepta"
python3 -IB "$S/change.py" "$A/hia-as-native"
```

[单程序检查](proof.json) 覆盖调用者契约有解、内存范围、栈对齐和保留、到达建模终态，以及实际返回值、终止行为和调用者字节。另有[显式导出改写检查](change.json)。先为已有两个优化示例分别加上相同导出，从两个加法改成一次加 3，独立求解得到等价。把常数改成 4 的对照得到反例。两份真实机器码分别通过五个检查。导出适配只在工作副本中进行。

[原样双进程检查](pipeline-corpus.json) 固定 ea8a43a，排除 56 份 JSON 后，共 445 份汇编。417 份在直接编译器和显式入口之间逐字节一致。28 份两边都拒绝，其中包括前述两个缺失导出的例子。按源程序首行和显式导出指令选择输出，不会隐式改写失败样本。设 ROOT 为该干净版本，运行下列两条命令。第二条另将原源码及紧凑 v2 版本送给单文件汇编器，并与规范 v1 直接编译结果对照。脚本不执行这些生成物。

```bash
python3 -IB "$S/corpus.py" "$ROOT" "$TEST"
python3 -IB "$S/compare.py" "$ROOT" "$TEST/second/compiler" "$A/hia-as-native"
```

[单文件复跑](standalone-corpus.json) 在同一版本核对规范 v1、原始输入及紧凑 v2，三条路径共同接受的 417 份均为相同字节。与双进程入口共用的 28 份拒绝输入逐项相同。另以 [a4fa30d 的完整清单](../../experiments/hia_agent_audit/inventory-a4fa30d.json) 确认原源码、宿主解析器和 v2 渲染器未变，[增量检查](extension.json) 重跑新增 6 个文件，5 个一致。新增拒绝项 slot.hepta 依赖借用缓冲区接口，在[专用路径](../hia_profile_author/README.md)中单独检查。合计 422 份发射相同，29 份共同拒绝。

```bash
python3 -IB "$S/extend.py" "$ROOT_AT_A4FA30D" "$A/hia-as-native" "$TEST/second/compiler"
```

增量检查要求同一 Git 对象库里能读取 ea8a43a 和 a4fa30d。

## Agent 如何验证一项上下文改写

[本地 JSON 工具](tool.py) 的 describe 操作返回请求结构和可运行示例。Agent 提交两份完整源码、原始源码摘要和目标。进程启动者指定汇编器路径，JSON 不能选择可执行文件、输出路径或宿主命令。请求上限 65,536 字节，每份源码至多 16,384 字节。请在监督进程中为每个请求设置总时限。示例使用 Bash 管道，要求 Python 3.12、Z3 和 GNU ld。

```bash
set -eo pipefail
S=examples/hia_assembler
python3 -IB "$S/tool.py" describe |
    python3 -I -c 'import sys,json; print(json.dumps(json.load(sys.stdin)["example"]))' |
    python3 -IB "$S/tool.py" verify "$A/hia-as-native"
python3 -IB "$S/check_tool.py" "$A/hia-as-native"
```

语法和 SSA 错误附带原文位置。原始摘要由调用方提供，只能检查请求的一致性，宿主仍须把它与自己的工作区版本比较。改写证明通过后，工具调用指定的单文件汇编器并分别验证两个 ELF。结果只包含证明摘要和大小变化，临时生成物随即清理。[检查记录](tool-check.json) 包含一个完整正例和 13 个拒绝项。该命令与运行时已有的 MCP 服务分开，未注册新远程工具，不能授权部署。
