# HIA 宽位 Agent 工具

独立的本机 stdio MCP 入口，支持两种宽度各 62 种运算顺序。输入为 2 至 6 个同宽的 u32 或 u64 参数，一个公开的 Core v8 combine 函数，一个无副作用的块。按实参顺序使用每个参数一次，只做回绕加减。支持规范 v1 和紧凑 v2。同一符号的不同签名不能混用。

## 启动和发现

在可信 Linux x86-64 环境使用 Python 3.12、MCP SDK 1.29.0、Z3 4.15.4 和项目依赖。先按[构建说明](TYPED_EXPERIMENT.md)运行 Node 生成 12 份文件，再运行 native_typed.py 构建产品目录。沿用 T、P 和 R。服务器从十份 HIA 源重建工具，核对源码、Core 和机器码。

```bash
set -eu
D="$PWD/experiments/hia_portable_agent"
args=(--assembler "$T/bounded.bin" --sources "$R/src" --index "$R/products/index.json")
"$P" -IB "$D/typed_stdio.py" "${args[@]}"
```

1. 给 hia_typed_targets 传空对象，获取目标、ABI、语法和例子。
2. 向 hia_typed_inspect 提交完整 source。复核 proposed_build 的源码、Core、位宽和运算顺序，按需要缩小 targets。
3. 将核对后的参数提交给 hia_typed_build。客户端对返回的目标文件、ZIP、签名声明和证明独立复核。
4. 给 hia_typed_check 提交同一份构建请求与复算的 bundle_sha256 和 manifest_sha256。重建结果一致后才保存新文件。

## 直接使用 SDK 客户端

客户端自动启动私有服务，args 沿用上面的 Bash 数组。

```bash
"$P" -IB "$D/typed_client.py" "${args[@]}"
for w in 32 64
do
    sed "s/u8/u$w/g" "$D/mix.hepta" > "$R/mix$w.hepta"
    "$P" -IB "$D/typed_client.py" "${args[@]}" --source "$R/mix$w.hepta"
    "$P" -IB "$D/typed_client.py" "${args[@]}" --source "$R/mix$w.hepta" \
        --plan 'a+b-c+d-e+f' --output "$R/mix$w.zip"
done
"$P" -IB "$D/typed_trial.py" "${args[@]}" > "$R/typed-mcp.json"
cmp "$D/typed-mcp.json" "$R/typed-mcp.json"
```

省略 --target 会选择[八个目标](README.md)，重复使用可指定子集。C 使用 uint32_t 或 uint64_t，Java 使用 int 或 long 传递相同位模式。开发包包含原文、Core、逐产物证据和对应的接口声明，未签名。

[两个独立会话](typed-mcp.json)共 1,364 次请求。每轮 140 次源码核验、141 次构建、140 次重新检查、260 次预期拒绝和 1 次发现，另有 4 次客户端本地拒绝。每轮核对 124 个全目标包和 16 个单目标包，拒绝后重建字节一致。两轮的调用摘要相同。MCP 期间只执行受控发射器。没有运行最终程序、联网或部署，不修改既有 u8 服务。
