# ARM64 单导出验证的本地 MCP 入口

本地 stdio 入口复用[现有工具](../../examples/hia_assembler/agent_bridge/README.md)的源码诊断、调用字段和权限声明。使用专门的进程和目标 `aarch64-unknown-linux-gnu`。只接受 [ARM64 同源对照](../hia_a64_leaf/README.md)中 62 个明确批准的纯函数，每个函数允许规范 v1 与紧凑 v2 两种完整拼写。默认入口、x86 目标和 Runtime 服务不变。

## 使用

操作者在可信 Linux x86-64 开发机指定[状态修正汇编器](../hia_a64_status/README.md) stage3 和原试验的 QEMU 用户态程序。Python 3.12 需要原仓依赖、MCP SDK 1.29.0 与 Z3 4.15.4。使用绝对路径。单个请求不能选择工具、命令、路径、原始对象、执行或部署。

```sh
D="$PWD/experiments/hia_a64_leaf_agent"
python3 -IB "$D/stdio_agent.py" --assembler "$S" --qemu "$QEMU"
```

服务启动时核对汇编器与模拟器摘要，用固定的汇编器从 HIA 源码重建对象发射器和链接器，再核对两份 ARM64 可执行映像。请求期间只执行上述工具，不装载或调用提交的函数。调用方按以下顺序使用。

1. 先调用 `hia_asm_guide`，参数为空对象。结果包括五个参数数量的完整 v2 模板，以及可复用的 `example_build` 和 `example_fold`。按需将模板内的 `int.add.wrap` 与 `int.sub.wrap` 互换，保留名称、空白、运算顺序与最后一个换行。重新计算 UTF-8 源字节的 SHA-256。
2. 调用 `hia_asm_build`，提交目标、完整源码与摘要。服务用 HIA 普通后端和链接器构建对象及带测试入口的最终映像。独立解码并重新求解后，要求对象、映像、函数、Core 和所有证明摘要与已实际调用的记录吻合，返回 Base64 对象。
3. 调用 `hia_asm_fold`，在上述字段中添加 `plan` 和 `max_text_bytes`。例如 `a+b-c` 表示先加再减，所有参数只使用一次。预算只计算已链接的 `combine` 函数字节。服务独立核对普通和候选两条路径。仅在候选严格更短且满足预算时返回候选对象。两者超限时返回 `neither_fits`，不返回对象。错误的运算方向会给出参数和两种结果的反例。

计数 `prior_qemu_calls` 引用早前封存映像的运行结果。它不计入本次服务调用。重新链接后的文件需要单独验证。尺寸减少不能推导出耗时减少。本服务只供可信本地开发使用，没有网络监听、部署、安装、真机或任意程序的授权。Python、Z3、主机与 QEMU 仍属依赖。

## 实测

[驱动](trial_agent.py)用真实 SDK 客户端在空 PATH 的私有工作目录中启动两个独立服务进程。每轮 274 个请求，结果与报告摘要相同。另用工具身份不匹配的两种启动配置核对拒绝。

| 每轮 | 请求数 |
|---|---:|
| 读取模板 | 1 |
| 62 份 v1 和 v2 源码的普通构建 | 124 |
| 同一组输入的折叠候选 | 124 |
| 五个低于候选尺寸一字节的预算 | 5 |
| 五个运算符错误的反例 | 5 |
| 摘要、位置、协议、源码和诊断拒绝 | 15 |

[记录](observation.json)保留每个请求和响应的摘要及结果类别。复验过程不会调用返回的对象。REPORT 使用工作树外的新路径。

```sh
python3 -IB "$D/trial_agent.py" "$S" "$QEMU" "$REPORT"
cmp "$D/observation.json" "$REPORT"
```
