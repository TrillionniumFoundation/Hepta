# 用本地 stdio MCP 验证 HIA 源码与修改

这个开发入口面向首次接触 HIA 的 Agent。先读取带完整源码的例子，再给出一个有明确约束的改写。可以把实际 ELF 对象带走，也可以只比较两份受检产物。它单独运行，现有 hepta-runtime 的 12 工具目录、Worker 权限与发布槽位均保持原状。

## 启动

使用可信的 Linux x86-64 开发机和已审核的源码目录。需要 GNU ld，Python 3.12，Python 包 mcp 1.29.0、z3-solver 4.15.4.0 及仓库的既有依赖。按[上级目录](../README.md)构建固定的 `hia-as-native`。启动命令只接受操作者提供的汇编器路径。工具调用无法更换汇编器、链接器、文件路径或命令。没有网络监听选项。

```sh
D="$PWD/examples/hia_assembler/agent_bridge"
python -IB "$D/trial.py" "$ASSEMBLER"
python -IB "$D/server.py" --assembler "$ASSEMBLER"
```

第一行 Python 命令运行真实 SDK 客户端和两个独立服务进程，用于复验。第二行是给 MCP 客户端配置的进程入口。使用绝对路径，标准输入输出留给协议。

| 工具 | Agent 提交 | 返回 |
|---|---|---|
| `hia_asm_guide` | 空对象 | 目标、版本、操作、能力边界与可直接调用的两份请求 |
| `hia_asm_build` | 完整源码、UTF-8 字节 SHA-256 和目标 | Base64 编码的已检查 ELF 对象、最终共享映像摘要、实际代码大小和证明查询摘要 |
| `hia_asm_compare` | 原始源码与其摘要、完整候选、目标和代码段预算 | Core 等价性和两份最终 ELF 的验证结果，按已链接代码段大小作出建议 |

`hia_asm_compare` 先证明修改满足结构及语义条件。两份产物各自还要通过独立的 ELF 检查和五个 SMT 义务。预算单位是字节。只有候选严格更小且满足预算时才建议选择候选。没有可行版本时返回 `neither_fits`。结构无法证明时保留 `unknown`，错行和错误指令带位置诊断。建议不授予执行或发布权限。

## 约束与结果

- 仅接收最大 16 KiB 的 v1/v2 汇编源码。要求显式导出一个 v8 纯函数，1 至 6 个 u8 参数，一个 u8 返回值，单基本块。改写时保留外部签名、块名与返回值名。工具发现列出所有允许的操作。
- 原生汇编器以密封映像运行，产生对象。GNU ld 在临时目录内链接。独立检查覆盖模型中的全部输入、访问边界、调用约定、到达终态及可观察结果。工具不会装载或调用生成的代码。改变链接方式或目标后应对新映像重新验证。
- [两轮记录](observation.json) 每轮 18 次实际请求。双参数候选的对象与 Android 真机产生的对象一致。去掉零加法，代码段从 199 字节降至 173 字节，预算 192 字节时只有候选符合。预算改成 1 字节时两个都超限。相同代码保留原始版本。输入过期、未知目标、错误修改和位置诊断均有对照。
- 仅限可信本地开发。Python 服务、解析器、模型、求解器、链接工具和主机环境属于依赖。服务串行处理请求，标准输入来自可信客户端。未测延迟收益，未接入生产发布，也不替代运行时的授权、隔离、租约和审计。

## 选择合并版或直接指定加减顺序

`--compiler fused` 显式选择[合并的前端和后端](../../hia_selfhost_capacity/README.md)，要求对应的可执行文件身份匹配。省略该选项使用原始单文件工具。只有操作者启用 `--folds`，工具发现才增加第四项 `hia_asm_fold`。

```sh
python -IB "$D/trial_fold.py" "$ASSEMBLER" "$FUSED"
python -IB "$D/server.py" --assembler "$FUSED" --compiler fused --folds
```

从 `hia_asm_guide` 取 `example_fold`。提交源码、源码摘要、目标、代码段上限和一条完整的运算计划。字母 a 至 f 表示参数位置。按签名顺序使用每个参数一次。例如前三项先相加再减去第三项写作 `a+b-c`。计划只能使用加减号。

服务器先核验常规版本，再从[固定 HIA 源码](../../../experiments/hia_multi_leaf/native/README.md)生成受检发射器。它直接编码机器指令并写出完整 ELF 对象，GNU ld 在私有目录中链接。验证器对同一个 Core 独立检查第二份最终 ELF。候选必须严格更小且满足预算才会返回对象。语义冲突返回反例判定，超出预算不返回对象。客户端不能提交机器码、工具路径或执行参数。服务会运行受信任且身份固定的编译工具，不运行生成的用户函数。

[真实 stdio 记录](fold-observation.json) 覆盖两个编译器各两次独立启动，每个进程 20 个请求。2 至 6 参数的五种计划返回的对象、映像及证明查询都与[实际计时版本](../../../experiments/hia_multi_leaf/README.md)相同。另测了改名导出、预算少一字节、错误运算、过期摘要和非法参数位置。此工具只依据代码大小作决策。

## 可选的 HIA 链接器

选择 `--linker hia` 后，汇编器直接编译[固定的 HIA 链接源码](../../../experiments/hia_multi_leaf/native/link.hepta)。服务检查源码和可执行文件摘要，再把普通或优化对象交给它生成共享映像。此时无需系统 ld。支持两种指定的单导出布局，代码段最多 4,096 字节，不支持导入或重定位。任何受检步骤失败都会拒绝本次请求。服务不会自动改用另一个链接器。Python、MCP SDK 和独立求解器仍在信任范围内。

```sh
python -IB "$D/server.py" --assembler "$FUSED" --compiler fused --linker hia --folds
python -IB "$D/trial_link.py" "$ASSEMBLER" "$FUSED"
```

[对照记录](link-observation.json)包含 6 个真实进程、116 次请求。每个服务的 PATH 为空，普通三工具试验和两个汇编器的四工具试验分别重启后重复。输出对象、最终映像和证明查询与之前计时的五份相同。未在服务中调用生成的用户函数。另见[直接链接、实机执行与验证](../../../experiments/hia_multi_leaf/native/README.md)。

## 根据上下文评估组合作用

`--costs` 增加 `hia_asm_costs`。调用 `hia_asm_guide` 获取 costs.example。Agent 提交五个确切函数的预期调用批次、切换费用、预算和提议掩码。服务用[HIA 评分器](../../../experiments/hia_agent_costs/README.md)枚举 32 种选择并独立复核，未知成本时保留原版。统计只适用于指定测量配置。提案、评估与采用权限保持分离。

```sh
python -IB "$D/server.py" --assembler "$FUSED" --compiler fused --linker hia --folds --costs
python -IB "$D/trial_cost.py" "$ASSEMBLER" "$FUSED"
```

## 用受检工具返回一组候选

[portfolio.py](portfolio.py) 是调用方示例。它启动本地 stdio 服务，核对工具身份与成本模型，检查三轮历史计时并对照两轮完整混合试验。任一必需步骤失败时不返回部分产物。只接受与本次记录完全相同的负载和预算。成本不全、没有可取改动、缺乏实测或任一配对净值非正时，程序保留原版。满足条件时按计划调用汇编工具取得候选对象，检查 Core、连结映像和返回的对象文件身份。所有候选仅供复核。这里使用同一批数据设定和验证筛选条件，暂无独立泛化结果。

```sh
C=experiments/hia_agent_costs
python -IB "$D/portfolio.py" --test "$ASSEMBLER" "$FUSED"
python -IB -c 'import json,sys
print(json.dumps(json.load(sys.stdin)["forecasts"]["mixed"]["request"]))' < "$C/forecast.json" | \
  python -IB "$D/portfolio.py" --assembler "$FUSED"
```

四个独立服务进程完成[96 个工具请求](../../../experiments/hia_agent_costs/portfolio.json)。每次启动重新发现工具，审核 13 个请求，返回三组共 10 个候选对象，输出身份和选择重启后相同。每个对象只对其独立函数有效，示例中的符号都叫 combine，不能直接合并进同一符号空间。

### 批量上下文与复用

可单独运行[批量决策服务](../../../experiments/hia_agent_costs/BATCH.md)。首次调用 hia_plan_guide，再使用 hia_plan_batch 查询最多 64 个上下文。每个服务进程在接收请求前构建并核对五组方案，退出即丢弃。该服务只提出可审阅的对象，远端目录和当前汇编服务保持原状。
