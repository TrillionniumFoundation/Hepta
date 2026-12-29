# 单个 HIA 进程完成计划查询、对象发射和链接

[fused_loop.hepta](fused_loop.hepta) 在一个 `selfhost_exec` 入口中串联[冻结建议器](recommend_loop.hepta)、[对象发射器](fold_loop.hepta)和[共享库链接器](../hia_multi_leaf/native/link.hepta)。重建器逐字核对[入口片段](loop_entry.hia.inc)，仅给三个原模块的函数声明与调用添加名称前缀，防止同名冲突。原始语句、程序默认入口与已有选择规则不变。该组合只处理 Linux x86-64 上经过验证的 u32 或 u64 加减折叠批次。

## 输入和结果

输入仍是 18 字节[建议请求](LOOP_POLICY.md)，其中第 3 个字节为 0xff。业务 Core 和外层归约方式由调用者在入口外确认。成功时，标准输出包含一个二进制帧。

| 零起始字节偏移 | 内容 |
|---|---|
| 0 到 7 | ASCII 字符串 HIALOOP1 |
| 8 到 15 | ET_REL 长度 A，u64 小端 |
| 16 到 23 | ET_DYN 长度 B，u64 小端 |
| 24 到 41 | 建议器的 18 字节答复 |
| 42 起 | A 字节完整 ET_REL |
| 42 + A 起 | B 字节完整 ET_DYN |

要求 656 ≤ A ≤ 1024，4097 ≤ B ≤ 13536，帧长恰为 42 + A + B。包装函数要求至少 16384 字节的输出区和暂存区，先申请 18 字节所有者，再按实际对象长度申请第二个所有者。每个阶段拿到精确长度的输入。输出区和暂存区轮换使用。拒绝值为 0xffffffff，分配失败值为 0xfffffffe。失败时缓冲区可能包含中间数据，不能作为有效输出使用。

## 调用边界

[fused_loop.py](fused_loop.py) 的 `build_pipeline(compiler,cwd)` 重建并核对原文及其规范表示生成的同一工具。`build(program,core,width,plan,mode,cwd)` 从经验证的业务 Core 派生请求，只启动一次固定工具，返回决策、证明记录、对象字节和共享库字节。compiler 和 program 均为已核对的 ELF 字节，cwd 为本地专用临时目录。对已取得的不可变帧使用 `verify_frame(core,width,plan,mode,frame)`，它不启动程序。外层仍须核对业务 Core、冻结选择集合及全部产物字节。帧本身不含授权或签名，不用于执行。

## 复核

在当前目录使用与[原实验](LOOP.md)相同的 Python 3.12、Z3 和 Linux x86-64 编译器 X。独立解释执行使用 Node.js 22。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_fused_loop.cjs > "$D/fused-v8.json"
cmp "$D/fused-v8.json" fused-v8.json
python3 -IB prove_fused_loop.py > "$D/fused-proof.json"
python3 -IB trial_fused_loop.py "$X" > "$D/fused-native.json"
python3 -IB time_fused_loop.py "$X" --seed 97183831 > "$D/timing.json"
```

V8 解释器检查 248 个帧，逐一绑定原建议、对象、共享库和机器码摘要。对每个请求分别模拟两次分配中的一次失败，按借用创建、结束和所有者释放追踪返回状态。496 次失败是解释器注入的场景，不涉及主机内存压力测试。

符号复核在真实的三个包装函数上展开七条返回路径。三个内部工具按遵守缓冲区权限且正常返回任意 u32 建模。独立检查封装层资源回收、读写范围、参数传递、帧布局和返回码。该模型不证明内部工具、原生编译器或任意 ELF 的正确性。原生试验按冻结清单和业务 Core 复核完整帧与错误对照，不运行输出的业务循环。

可选计时按 248 个配置分别做四轮成对交错。每个配置中两种实现各有两次先测。三进程路径用 Python 打包与单进程等同的帧。原始时间含实际进程调用、输入输出和组帧，完整时间另含请求构造和相同的外层复核。比值为同轮单进程耗时除以三进程耗时，再按配置和全组取中位数。两项都不含源码解析、工具重建、网络、MCP 和业务循环运行耗时。

## 本机结果

[原生检查](fused-native.json)、[解释执行](fused-v8.json)和[包装函数符号检查](fused-proof.json)分别记录各自覆盖范围。[配对实测](fused-time.json)包含 248 个配置的 992 对，共 1,984 个计时样本。合为一个进程后，原始构建用时的中位比为 0.5006，计入外层核验为 0.8743。含核验时，238 个配置快于三进程路径 2% 以上，5 个配置慢于三进程路径 2% 以上。不能从这里推断业务循环的速度。
