# HIA 原生向量发码及独立留出复验

在 Linux x86-64、AVX-512F、AVX-512BW 和 POPCNT 的约束下，把一个明确选择的 HIA v2 计数函数发射为 SysV ELF 对象。原始任务需要同时计算指定字节和高两位不为二进制 10 的字节数。低 16 位是前者，高 16 位是后者，单次输入最多 65,535 字节。原版扫描器提供两个独立调用，这个接口需要调用者共同采用。

[mask.hepta](mask.hepta) 是实际发码程序。它从请求中读取原始 HIA 源码，检查全部固定部分、两个十进制字面量的关系及范围，生成循环、跳转位移、尾部掩码、ABI 检查和 ELF 节。运行发码器时无需外部汇编器或 Python。请求由八个 ASCII 字节 HIAVEC01、一个展开系数字节、一个目标字节和完整 v2 源码组成。展开系数只能为 1、2 或 4。源码必须是 [propose.py](../hia_agent_scan/propose.py) 的单字模板，常量如 [request](check.py) 所示替换。其他形式拒绝输出。普通 HIA 命令不自动走这条路径。

## 证据范围

- [check.py](check.py) 以静态文本汇编器生成发码程序。对全部 768 个请求直接生成 ELF 对象。GNU as 只独立汇编 [oracle.S](oracle.S) 作比对。每个代码段均完全一致，另有 14 条拒绝控制。
- [differential.py](differential.py) 改用 [hia-all](../hia_all_pipeline) 生成同一个发码程序，重新生成并核对 768 个对象账本和 256 个普通对象。受控实机执行 72,704 次，每次都与独立字节规格一致。
- [机器模型与 Lean](../hia_mask_model) 独立检查指令形状、计数关系、尾掩码和循环归纳。使用者必须提供有效、稳定的缓冲区、正确的入口和支持上述指令的 CPU 与操作系统。证明不覆盖完整 ISA、加载器、任意程序或物理硬件。
- [首轮](initial.json) 用独立于普通 HIA 扫描实验的 Python、Markdown 和 JSON 文件，根据 Git 对象编号分组。每个上下文和每种语言从各自校准样本中选最快的中位数，随后固定选择。14 个候选各经 96,549 个文档对照。首轮校准每个实现 14 次，独立评估 28 次。两个留出集和校准集按文件内容分离。
- [复验](confirmation.json) 跳过首轮使用的全部文件，沿用首次校准结果。14 个实现另经 32,768 个对齐与尾部组合和 3 个状态检查。每个上下文中对各语言选定的实现及两个普通优化控制完成 40 轮轮换。选择在批次进入时按调用者提供的上下文查表。计时包含三种语言的选择、调用、分块、状态检查和两个计数的合并。排除读盘、模型服务、汇编、链接、校准和正确性检验。未在线调用语言模型。

## 结果

同一台 AMD EPYC 9V74、逻辑 CPU 2。对照包括 G++ 14 和 Rust 1.95 的普通优化循环及[同指令集优化](../hia_scan_intrinsics)。HIA 的展开选择依次为 4、2、1。表中数值是 HIA 的中位耗时除以该列实现的中位耗时，越小越快。

| 输入 | 首轮选定 C++ | 首轮选定 Rust | 复验选定 C++ | 复验选定 Rust | 复验普通 G++ | 复验普通 Rust |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 文件 | 1.003 | 1.048 | 0.992 | 1.029 | 0.214 | 0.393 |
| 连续流 | 1.006 | 1.059 | 1.002 | 1.043 | 0.213 | 0.403 |
| 短片段 | 0.809 | 1.192 | 1.093 | 1.084 | 0.265 | 0.581 |

短片段对调优 C++ 的首轮优势未能复现。复验里，HIA 对调优 Rust 的逐轮胜数分别是 9、5、10。单台共享主机上的重复测量不是独立设备抽样，不支持普遍优于 Rust 或 C++ 的结论。[普通 HIA 实验](../hia_agent_scan) 的数据与这里不同，不能直接相除当作加速比。

## 重放

使用 Linux x86-64、可信私有执行目录、GNU binutils、G++ 14、rustc 1.95、CPython 3.12。BASE 是 13127fd 的完整 Git 检出。TREE 是包含本目录的候选检出。TEXT 和 FULL 分别指向已核对的 hia-assemble 和 hia-all，ORDINARY 是普通 HIA 实验生成并核过的库目录。下列脚本仅执行已审阅的工具和测试对象。请先确认 CPU 和操作系统支持所需指令。

~~~sh
set -euo pipefail
umask 077
D="$TREE/experiments/hia_mask_scan"
P="$TREE/experiments/hia_agent_scan"
B="$TREE/experiments/hia_scan_intrinsics"
work=$(mktemp -d)
python3 -IB "$D/generate.py" "$BASE" "$P" "$TREE/experiments/hia_native_pipeline" | cmp - "$D/mask.hepta"
python3 -IB "$D/check.py" --seed "$TEXT" --scan "$P" --out "$work/vec" | cmp - "$D/products.json"
python3 -IB "$D/differential.py" "$FULL" "$P" | cmp - "$D/differential.json"
bash "$B/build.sh" "$P" "$work/tuned"
for i in 1 2 4; do
  gcc -nostdlib -shared -Wl,-z,defs,-z,noexecstack,-z,now -o "$work/vec/v$i.so" "$work/vec/v$i.o"
done
python3 -IB "$D/report.py"
taskset -c "$CPU" python3 -IB "$D/measure.py" "$P" "$ORDINARY" "$work/tuned" "$work/vec" "$BASE" >"$work/new.json"
taskset -c "$CPU" python3 -IB "$D/confirm.py" "$P" "$ORDINARY" "$work/tuned" "$work/vec" "$BASE" "$B" >"$work/confirm.json"
~~~

`confirm.py` 固定读取已归档的首次选择和所有已链接库的摘要。更换工具链或构建产物后该程序会拒绝复用原有结论。单独运行 `measure.py` 可获得新配置的数据。原始计时不要求跨机器逐字节相等。
