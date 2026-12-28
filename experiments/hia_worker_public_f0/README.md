# M3 直接发射公开 f0 编译器对象

在 [83d2284](https://github.com/TrillionniumFoundation/Hepta/tree/83d22844fffdc0e9b6ce58c4301088f15716b1e1) 的干净检出上，新增的独立单请求工具 `hia_emit_public_f0` 直接调用安装好的 M3 `hia-core-json`。在 Linux x86-64 实测，编译器进程的标准输出就是 628,688 字节的 ELF64 ET_REL。唯一公开符号是 `f0`，没有未解析导入。输出的 628,108 字节 .text 与同轮安装保留的 M3 slot 编译器和冷 B3 相同。

| 项目 | 证据 |
| --- | --- |
| 请求接口 | [工具描述和固定请求](describe.json)。使用独立的开发配置和单请求 JSON 信封。管理员选择清单、工作目录和发布路径，调用者只能确认固定目标、模块标签、入口和源摘要 |
| Worker 产物 | [原始成功响应](worker-report.json)。对象 SHA-256 为 `223fbfbb92e1c1f3eabdef1fb3ba9bef935cd046fe269c6787c90ce60fee3daa`。Worker 仅发布对象，目标执行次数为零 |
| 独立资格试验 | [跨代记录](qualification.json)。对两次新请求分别核查进程、安装、准入及发布，响应及对象逐字节一致，实际调用的身份不同。另执行完整复跑脚本，再发两次请求，资格结果仍逐字节相同 |

## 工具如何约束输入和发布

- 使用固定的 126 函数编译器源，只允许显式 `selfhost_elf` 模块标签，函数体不变。前后核验源、规范 Core、安装清单、编译器和脚本身份。工具请求不接收路径、任意程序、指针、附加符号、机器码计划、共享库或运行参数。
- 沿用原有 M3 代际选择器、私有 JSON/Core 组合、HIAAgentService 的程序入口、AgentStore 和 Core 准入。每个原始请求观察到三次 JSON 解码、一次规范化、一次 Core 准入，并取得单独的发射前原生准入记录。没有把 f0 伪装为标量导出。
- 使用已密封的 M3 原生编译器和固定输入，编译预算 10 秒，独立子进程预算 45 秒，清理预算 3 秒。进程结束并观察到 ECHILD 后，父进程重查准入、源、清单、输入输出摘要、完整 ELF 结构、公开符号和全部 .text。发布用原有不可覆盖的硬链接操作，验证前后保持同一文件身份，失败只回收本次发布的链接。拒绝符号链接和已有目标。
- 单独的本地资格程序在管理员显式选择后对固定产物执行测试。直接链接第一次 Worker 发布的文件，随后链接两代后继对象。三次调用各产生与原件完全一致的下一代对象。第三代还生成平坦编译器、无动态加载器的 Linux 编译器和独立回显程序。六次 f0 调用全部成功，七个独立进程涵盖再编译、回显和错误输入拒绝。
- 初次开发试验在发布后检查阶段把预期的双链接窗口误判为单链接输入，已安全回收输出。修订后在链接前保留单链接读入检查，中间要求两个同一文件的链接并核验字节，成功后移除暂存链接。覆盖中断、竞争目标、符号链接、所有权不完整、请求重签及对象变异的测试均通过。

## 复跑

使用 Linux x86-64，支持可执行密封 memfd、procfs、进程回收和本地硬链接。实测使用系统 Python 3.13.5、安装 jsonschema 4.26 的隔离环境 Python 3.12.16 和 GNU ld 2.44。资格试验对链接结果固定摘要，不兼容的链接器会触发拒绝。驱动所在目录与受测源码分离。下面变量都使用绝对真实路径。ROOT 是干净的受测 Git 检出，COLD 和 COLD_SHA256 是[该轮独立冷构建](../hia_pair_select8/COLD_NATIVE.md)的报告和摘要，保留相邻的 .cold 目录。WORK 和 OUT 是未使用过的新目录，PY 指向上述隔离环境。保留原始生成和安装目录，不能通过搬运清单恢复原始文件身份。

```sh
set -eu
D="$PWD/experiments/hia_worker_public_f0"
G="$ROOT/experiments/hia_pair_select8/generation_replay"
head=83d22844fffdc0e9b6ce58c4301088f15716b1e1
bash "$G/prepare.sh" "$ROOT" "$head" "$COLD" "$COLD_SHA256" "$WORK"
bash "$D/compose.sh" "$ROOT" "$WORK" "$PY" build
bash "$D/compose.sh" "$ROOT" "$WORK" "$PY" controls
# PIN 使用上面 build 输出的本轮 JSON/Core 清单摘要
bash "$D/run.sh" "$ROOT" "$WORK" "$PIN" "$COLD" "$COLD_SHA256" "$PY" "$OUT"
env -i PATH=/usr/bin:/bin LC_ALL=C.UTF-8 "$PY" -I -B "$D/test_worker.py" \
  --checkout "$ROOT" --object "$OUT/first/accepted.o"
```

独立单次发射只需 `worker.py` 的两种模式。先用 `--describe` 获取当前安装的工具描述和请求样例，再将返回的 request 对象通过标准输入交给 `--request-json-stdin --allow-public-f0-object`。精确参数见 [run.sh](run.sh)。两种模式都固定 `--checkout` 和 `--manifest-sha256`。每次发射必须使用私有父目录下两个尚不存在的同级路径，分别存放原始证据和 .o。重放需要重新获取当前安装的描述，归档摘要不会自动授予新安装资格。

## 范围

这是独立、显式选择的研究 Worker。常规 `hia_emit` 的标量限制、旧 Worker 历史证据、Rust MCP 工具目录、默认配置和部署权限均未改变。这项工具只支持锁定的编译器源码。此实验没有开放任意借用缓冲区导出或任意对象装载。Python 仍负责准入编排、监督和复核。单机、固定输入的结果不证明一般代码生成正确性、内存安全性、跨平台兼容性或发布资格。

## 常规命令行的受限入口

[命令行和库接口](../../docs/HIA_PUBLIC_F0.md)以 93bea8c 独立安装的 JSON/Core 选择器为输入。Python API 默认只向内存返回对象。源树的 `hia --bootstrap emit-public-f0`、安装轮包中的同名入口和 `tools.hia_core_reference emit-public-f0` 在相同清单下分别写入不同的新文件，得到相同的[构建记录](cli/emit.json)和 628,688 字节对象。另一次从主检出发射后通过[独立复核](cli/recheck.json)，对象和上述 83d2284 Worker 的交付物完全相同。

常规 15 个 Agent 动作和 MCP 目录保持不变。这里显式选择了固定编译器的原生入口与版本，生成器仍依赖宿主监督。安装版另拒绝 11 种不支持的调用和输出条件。固定对象检查没有给任意编译器和任意源程序出具语义证明。
