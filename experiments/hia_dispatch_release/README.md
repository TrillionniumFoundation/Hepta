# 单进程汇编与双架构寄存器工具

本目录将 [16 模块汇编器](../hia_dispatch_791) 与四个 HIA 寄存器工具放入同一个离线目录。宿主是 Linux x86-64，实测 4 KiB 页。hia 负责 x86-64 源码汇编和自身重建。两个寄存器汇编器接收同一份显式 HIAREG01 计划，分别输出 Linux x86-64 和 Linux AArch64 的可重定位 ELF。两个对象检查器分别核对这两种寄存器对象。

## 构建和使用

只使用受信任的源码检出、私有可执行工作目录和固定依赖。第一条路线需要[冷启动依赖](../hia_self_release)、GNU tar 与 xz。已有 e4ff3f3 发布目录时，可将它作为第三个参数传给 build.sh，跳过冷启动。

~~~bash
set -euo pipefail
umask 077
H=$(pwd -P)
D="$H/experiments/hia_dispatch_release"
W=$(mktemp -d)
bash "$D/build.sh" "$H" "$W/work"
tar xf "$W/work/hia-linux-x86_64.tar.xz" -C "$W"
cd "$W/hia-linux-x86_64"
sha256sum --strict --quiet -c SHA256SUMS
./hia <rebuild.bundle | cmp - hia
./frame.sh src | ./hia | cmp - hia
./hia <example.hepta >"$W/example.o"
for t in x64 arm64; do
  ./hia <"hia-reg-$t.hepta" | cmp - "hia-reg-$t"
  ./hia <"hia-check-$t.hepta" | cmp - "hia-check-$t"
  { printf 'HIAREG01 2 flow_saturate\n'; "./hia-reg-$t" <saturate.reg; } |
      "./hia-check-$t" | cmp - "saturate-$t.receipt"
done
~~~

[协议说明](../hia_dispatch_791/USAGE.md)列出请求类别。宽标量和研究浮点分别在未改原文前加四字节 HBW1 和 HBF1，不插入换行。两类入口各有特定语法和 ABI 要求，调用方需主动选择。[显式寄存器检查器](../hia_checked_register)需要由可信调用方提供预期接口。回执前 64 字节是检查记录，其后为核对过的原对象副本。必须同时核对退出状态、记录、对象和目标。结构检查不能取代源函数和最终字节之间的结果等价检查。

## 复核身份

| 产品 | SHA-256 |
| --- | --- |
| hia-linux-x86_64.tar.xz，660,524 字节 | f5936a377fbc35fcf02edc8e75aba07548eda01a275af359c39cee699ed27101 |
| SHA256SUMS | 29b887e3acf9be4af327d50177e7465ebdb1bd8004c161be856333540c821ae0 |
| hia，5,328,896 字节 | 157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e |
| rebuild.bundle，3,944,049 字节 | 7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca |

在 GNU tar 1.35、xz 5.8.3 和 4 KiB 页环境下执行。冷启动和旧工具升级两条路线的发布包逐字节相同。压缩工具版本改变时应另核对文件级清单。离线包不含 Python、MCP、Z3 或手机签名工具。运行发布工具本身不需要这些组件。受信任初始种子、CPU、OS 和调用方依然属于信任边界。

## 跨仓复验

H 指含本提交的 Hepta 检出。R 指 [Runtime 27536d0](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27536d056f1e61517b6e3a02358461c034c149f6) 干净检出。使用上文冷启动的 W/work，另需 Python 3.12、仓库依赖及 libseccomp.so.2。重放不执行应用产物。

~~~bash
bash "$D/check.sh" "$H" "$W/work" "$W/check"
python3.12 -IB "$H/experiments/hia_runtime_corpus/replay.py" "$H" "$R" "$W/work/cold" \
    --ledger "$W/runtime.jsonl" | cmp - "$H/experiments/hia_runtime_corpus/result.json"
python3.12 -IB "$D/replay.py" "$H" "$R" "$W/hia-linux-x86_64/hia" "$W/runtime.jsonl" |
    cmp - "$D/runtime.json"
~~~

- [Hepta 固定基础样本](batch.json)的 502 份原文及 441 份短写法共 943 次请求。[其余清单](additional.json)的 60 份原文及 32 份短写法在三个汇编器上做 276 次发码。共计 562 份原文。23 份使用显式缓冲区导出请求。
- [Runtime 复核](runtime.json)在单一新工具上覆盖 789 份完整程序及 785 份短写法，共 1,574 次成功发码。784 份逐一对照旧版。另 2 份用新块布局，2 份用宽标量，1 份走研究版浮点。后五份与各自独立入口的完整对象 SHA-256 匹配。两份文件前缀单独拒绝，同时验证各自完整程序确实包含原始片段。
- 结果适用于固定样本及所选 ABI。新增 .hepta 时需要复核清单差异。发码相同不能推断所有输入正确、所有程序可直接运行或应用已完全自托管。
