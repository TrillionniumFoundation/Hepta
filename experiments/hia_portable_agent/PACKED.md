# HIA SSE2 双行累加实验

[原实验](LOOP.md) 的 `stream` 契约保持不变。新增实现独立放在 `packed_loop.hepta`，输入仍是 18 字节，只接受模式 0 和策略 2。既有两个标量策略、`chain`、默认后端与原选择器都不变。

每次循环读取相邻的两行。每次 MOVDQU 读取一对 u64，PADDQ 在两个独立的 64 位槽内回绕累加。元数为奇数时，最后一对的高位槽读到本行一个无效参数，归约时忽略该槽。这要求整个 48 字节行都可读。u32 取相应低 32 位，因模 2^64 的结果再模 2^32 与逐步模 2^32 相同。计数每次减二，初值必须为 32768。地址每次前进 96 字节。检查器覆盖从当前行偏移 0 到 80 的 16 字节读取，检验终点、跳转、寄存器、投影关系与两行递推式。

离线参考可用 Node.js 22 运行。解释器只读取固定的 HIA 源文件，在隔离的字节数组内解释发射器与链接器，并用独立的指令模型核对对象及链接映像。不加载机器码。去掉 `--packed` 则只复查首版两个标量策略。

```sh
node loop_replay.cjs --packed
```

复现实测使用原实验相同的 X 和 R。先用 `--identify` 单独核对源码、标准化 Core 和两种表示生成的同一原生映像。E 取 [identity](packed-identity.json) 中独立核实的发射器 ELF SHA-256，检查器每轮都重建并核对这个摘要。

```sh
set -eu
umask 077
D="$(mktemp -d)"
E=4ef5739c2b723fab4073694939509bd489d4a143d5af2d53f175ecac4577774b
python3 -IB packed_loop.py --compiler "$X" --identify
python3 -IB packed_loop.py --compiler "$X" --emitter-sha256 "$E" --static-only > "$D/checked.json"
python3 -IB packed_loop.py --compiler "$X" --emitter-sha256 "$E" --rustc "$R" --seed 97183831 > "$D/first.json"
python3 -IB packed_loop.py --compiler "$X" --emitter-sha256 "$E" --rustc "$R" --seed 97183832 > "$D/second.json"
```

`--identify` 只运行固定编译器。`--static-only` 还运行经过身份比对的 HIA 发射器和链接器，并检查 124 对 ET_REL 与 ET_DYN、124 项递推、3 种成对读取范围、124 个算术反例和 124 个越界位移。它不会加载最终循环。其余两条命令才运行通过校验的原始循环。

计时的六项按顺序为 serial、split、packed 与三种带相同行数判断的 G++、Clang++、Rust 整循环。每种配置 24 轮，每个位置和每个轮内有向相邻对各出现 4 次。计时前分别检查地址模 64 余 8 的合法输入和 64 字节对齐输入，后者用于计时。统计保留所有样本。比值是同一轮内左项时间除以右项时间，再按每个配置、每个宽度或全组取中位数。只比较本轮的执行时间。不可用两个实验中各自最快的单项拼接结果。

## 同一 Linux x86-64 主机的两次实测

两个种子使用同一套输入、代码和比较器。每轮有 17,856 次计时。下表给出按配置配对后取中位数的比值，以及 HIA packed 用时高出对照 2% 以上的配置数。全组共 124 项。两次实测分别观察到 1 和 5 个计时首尾 CPU 编号不同的样本，均保留。

| 对照 | 第一次比值 | 较慢项数 | 第二次比值 | 较慢项数 |
|---|---:|---:|---:|---:|
| G++ | 0.9900 | 31 | 0.9883 | 20 |
| Clang++ | 0.6228 | 12 | 0.6234 | 13 |
| Rust | 0.6231 | 12 | 0.6232 | 14 |
| HIA serial | 0.4215 | 0 | 0.4223 | 0 |
| HIA split | 0.9818 | 43 | 0.9810 | 37 |

这些结果只描述固定行数的整数归约。相对于 split，很多配置仍更慢。默认策略没有改变。选择策略的训练、验证和切换成本未计入循环时间。

[静态检查](packed-static.json) · [独立重放](packed-v8.json) · [第一次完整记录](packed-first.json) · [第二次完整记录](packed-second.json)
