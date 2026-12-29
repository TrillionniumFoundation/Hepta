# 用 MCP 请求整循环机器码

本地 stdio 接口面向 Linux x86-64 System V。Agent 提交 [typed combine](typed_portable.py) 支持的完整 HIA 源码并明确选择外层归约。服务启动时从受检 HIA 文本重建建议器、发射器与链接器。

## 调用

在 Hepta 根目录设置 D 与下方一致，P 指向安装有项目依赖、mcp 1.29.0 和 z3-solver 4.15.4 的 Python 3.12。X 为 [整循环实验](LOOP.md) 的 x86-64 汇编器，SHA-256 为 `f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a`。

```sh
D=experiments/hia_portable_agent
"$P" -IB "$D/loop_stdio.py" --assembler "$X"
```

| MCP 调用 | 内容 |
|---|---|
| hia_loop_guide | 无参数。读取语法、示例、输入契约和范围 |
| hia_loop_inspect | 提交 source、mode。取得表达式、策略建议和完整构建请求 |
| hia_loop_build | 确认 serial 或 split。返回 ET_REL、ET_DYN 的 Base64 与证明记录 |
| hia_loop_check | 原请求加本地计算的 object_sha256、image_sha256、receipt_sha256。重建并重新核验 |

Agent 可依据负载或观测改选策略。两种策略通过相同检查。[离线策略](LOOP_POLICY.md)没有性能保证或部署权限。接口不接受二进制上传、系统命令、远程地址或激活请求。检查依赖可信工具和源码转换、模型、求解器、ABI 及调用方履行表的前提。

## 本地复核

客户端启动独立服务、解析 Core 并在自己进程中复用同一个检查器。输出目录须尚不存在。它只写入 fold_loop.o、fold_loop.so 和 receipt.json，不加载生成的库。

```sh
set -eu
umask 077
W=$(mktemp -d)
sed 's/u8/u32/g' "$D/mix.hepta" > "$W/combine.hepta"
"$P" -IB "$D/loop_client.py" --assembler "$X"
"$P" -IB "$D/loop_client.py" --assembler "$X" --mode stream --source "$W/combine.hepta"
for s in serial split
do
    "$P" -IB "$D/loop_client.py" --assembler "$X" --mode stream --source "$W/combine.hepta" \
        --plan 'a+b-c+d-e+f' --strategy "$s" --output "$W/$s"
done
"$P" -IB "$D/loop_trial.py" "$X" > "$W/result.json"
cmp "$W/result.json" "$D/loop-mcp.json"
```

导出为 `uint64_t fold_loop(const void *unused, const uint64_t *table, uint64_t count)`。仅 count 等于 32,768 时处理数据，否则在首次读取前返回零。表至少 1,572,864 字节，对齐 8 字节，全程只读且地址不回绕。每行 48 字节含六个小端 u64，按位宽取低位。stream 从零开始累加每行 combine，chain 从 0x12345678 开始把上一结果异或到下一行首个参数。均按输入位宽回绕。

[两个独立会话](loop-mcp.json)的答复和拒绝摘要一致。每会话 248 次建议、496 种显式构建与复核、一次拒绝后重建、799 次服务拒绝和 24 次本地拒绝。最终循环的原生执行和计时另见 [LOOP.md](LOOP.md)。
