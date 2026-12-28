# 从 8476a26 的 M3 Worker 追到实际执行

[受测提交](https://github.com/TrillionniumFoundation/Hepta/tree/8476a26e6890ff57d5525af0154adc89d94c57b6) 在 Linux x86-64 上完成重新冷构建、M0 到 M3 的三次转换、安装、原生 Core 和私有 JSON 组合以及真实对象 Worker 资格测试。这里区分三个结论。

| 产物 | 实测范围 | 不能据此主张的能力 |
| --- | --- | --- |
| Worker 的 `complete-compiler.o`，629,272 字节 | 126 个函数、1,520 个块、8,057 项操作对应的完整 Core，8 个公开的 u64 标量函数。另从同一份 Core 经 3 条公开路径逐字节复现该文件 | 这个 ET_REL 没有 f0 导出。Worker 本身没有链接或调用它，也没有获得执行、采用、回滚或发布权限 |
| 经过独立来源校验的标量重建件 | 用 GNU ld 链接由 M3 生成的同字节对象，密封后按导出名装载。每个公开符号在真实处理器执行 678 次，合计 5,424 次，与 Core VM 结果逐项一致。调用前后均核验内核映射和入口偏移 | 有限输入测试无法证明其余函数、所有输入或所有执行环境的安全性 |
| 明确选择编译器入口的独立构建件 | `selfhost_elf` 生成 628,688 字节的单 f0 对象，链接后实际调用 f0 重建平坦编译器、编译器对象、可执行编译器和标量对象。`selfhost_exec` 生成 628,650 字节的 Linux 可执行文件，连续三代相同，并编译运行独立回显程序 | 这是独立的公开 ABI。此路径没有向 Worker 对象添加符号、调用其内部偏移或授予它执行权 |

## 证据

[同轮报告](replay.json)由同一批输入独立生成两次，结果逐字节一致。门禁复用受测树内的两个历史读取器，固定其文件摘要，在本进程内把预期提交及树从历史版本切换到 8476a26 及其实际树。原始制品、原始记录和历史读取器文件均保持不变。

- M0 调用 38 次，19 个阶段的代际试验调用 175 次，其中包含对照。安装调用 16 次。三次受控中断均完成回收且未发布，三次完整恢复均成功。四份清单共 225 个文件项。Core、JSON 组合分别通过 3 和 5 个原生用例，各通过 2 个包正例和 12 个包拒绝用例。
- Worker 运行 73 个进程、71 次工具请求，19 项检查全部通过。导入、验证和发射各自留有三次 JSON 解码、一次 JSON 规范化和一次 Core 准入的原始观察。回读记录不增加执行计数。此次没有覆盖 Rust MCP、SSH、部署或默认启用。
- 公开构建以安装中保存的 `generation.m3-slot.compiler.image.bin` 为起点。其字节与当轮冷 B3 完全相同。另一个实际用于安装组件的模块编译器 `generation.m3-modules.compiled.elf` 有独立摘要。两者分开核验。
- 用前者现场生成 HIA 原生 JSON Core 前端和 HIA 汇编文本渲染器，二者都把 Worker 保留的 1,170,914 字节原始规范 Core 还原成 468,872 字节的原始源。只改模块标签请求两种编译器格式，六个错误标签与格式搭配均被拒绝。另按 Worker 已确认的八个标量导出显式生成标量对象。M3、第三代独立可执行编译器、链接后的 f0 各重建一次，三份结果都与 Worker 原件全文件相同。
- 原件的 628,030 字节内部代码与平坦编译器去除 78 字节入口后的全部内容相同。八个布局负例和两个动态 ABI 混用负例都被拒绝。两个动态库均固定其载入前的整文件摘要。独立的 Linux ET_EXEC 路径没有动态加载器或 libc 依赖，运行时清空 PATH。实验仍使用 Python 做类型复核、输入检查、编排、VM 比对与记录，动态库路径使用 GNU ld。
- [输入用例](pairs.json)与[冷前端](b3-front.json)、[冷静态程序](b3-static.json)重新核对了6 种关系与 2 种操作数顺序的全部 12 个组合，包括 `0000`，共 36 份汇编。每轮 192 个 x86-64 程序真实执行，96 个匹配、96 个故意不匹配。192 个 AArch64 程序在 Unicorn 运行到退出请求，未在 ARM 硬件或内核上执行。

## 复跑

离线对照只需标准库。它检查报告、三份配套矩阵以及 16 个变异负例，不执行生成的机器码。

```sh
python3 -I -S -B test_replay.py -v
```

完整流程在可信 Linux x86-64 主机执行。使用普通、干净、独立的受测 Git 检出 `ROOT`，驱动所在目录 `D` 和 [generation_replay](../../hia_pair_select8/generation_replay) 驱动目录 `G` 均位于受测检出外。按[冷构建说明](../../hia_pair_select8/COLD_NATIVE.md)取得该检出的全新冷报告 `COLD` 和独立记录的 `COLD_SHA256`。保留相邻的 .cold 目录。以下路径均为绝对真实路径，`WORK`、`OUT`、`PAIRS` 必须是新的兄弟目录。输出位置应允许本地执行。系统使用 /usr/bin/python3 3.13.5、GNU ld 2.44，`PY` 指向装有 jsonschema 4.26、Z3 4.15.4 和 Unicorn 2.1.4 的 Python 3.12.16。动态库摘要绑定该链接结果，换工具链可能触发正常拒绝。

```sh
set -eu
head=8476a26e6890ff57d5525af0154adc89d94c57b6
bash "$G/prepare.sh" "$ROOT" "$head" "$COLD" "$COLD_SHA256" "$WORK"
for stage in build controls worker; do
    bash "$D/compose.sh" "$ROOT" "$WORK" "$PY" "$stage"
done
# 使用上一条命令独立输出的本轮 Worker 摘要作为 WORKER_SHA256
env -i PATH=/usr/bin:/bin LC_ALL=C TZ=UTC /usr/bin/python3 -I -S -B "$D/replay.py" \
    --checkout "$ROOT" --work "$WORK" --cold "$COLD" --cold-sha256 "$COLD_SHA256" \
    --worker-sha256 "$WORKER_SHA256" --output "$OUT"
manifest="$WORK/m3-install/installation-files/module-generation-manifest.json"
"$PY" -I -B "$G/m3_replay.py" --checkout "$ROOT" --expected-head "$head" \
    --manifest "$manifest" --manifest-sha256 "$(sha256sum "$manifest" | cut -c1-64)" \
    --cold "$COLD" --cold-sha256 "$COLD_SHA256" --output "$PAIRS"
cd "$ROOT"
for script in cold_static.py native_front.py; do
    "$PY" -I -B "experiments/hia_pair_select8/$script" --cold "$COLD" --cold-sha256 "$COLD_SHA256"
done
```

冷验收、安装和 Worker 原始报告包含本轮计时、请求和工作目录等信息。重新构建时需记录自己的实际摘要，不能复用本次归档报告作为新一轮资格。
