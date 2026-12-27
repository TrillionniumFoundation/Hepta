# 将超过单文件行数限制的实际控制器打成唯一规范包

复用 [218 函数控制器](../native-module-unified)，其 247139 个 Core 节点在既有限额内，单份 v1 源却有 21305 行。原单文件汇编器仍然拒绝这份输入。[分片工具](https://github.com/TrillionniumFoundation/Hepta/tree/2dde1e20ae683666a7e2e02f2674a4f36eb0c7b7/experiments/hia_assembly_bundle) 不依赖控制器中的函数名或手工切分点。输入顺序固定，每段保留完整函数，贪心选取符合行数限制的最大前缀。重读时重新解析、整体验证并检验规范分区、接口和字节。

| 片序 | 函数 | 源码行 | 从另一片引用的函数 | 调用点 |
|---|---:|---:|---:|---:|
| 0 | 178 | 16341 | 6 | 195 |
| 1 | 40 | 4965 | 12 | 203 |

重复了一行模块头。总包 975520 字节，回读的 2292659 字节规范 Core 与原始输入逐字节相同。再次以两片源码为输入，导出同一份包。改变期望 Core 或篡改接口提供方都被拒绝。范围止于静态准入。未增加默认语法和程序预算，也未授权独立执行其中任何一片。

将 BASE 设为上述控制器实验用的 Hepta 9628db1 干净检出，BUNDLE 设为工具所在的 2dde1e2 干净检出。两者使用不同提交，原始 Core 摘要在回放程序中单独固定。FILE 为目录外新的临时文件。

```sh
set -eo pipefail
python3 -I -B ../native-module-unified/portable.py --checkout "$BASE" --export core > "$FILE"
python3 -I -S -B replay.py "$BUNDLE" "$FILE" | cmp - observed.json
python3 -I -S -B "$BUNDLE/experiments/hia_assembly_bundle/test_bundle.py"
```

早期测试预期相互递归不合法，实际 Core 接受类型正确的相互递归。最终测试按原单文件语义比较，不推断终止性。
