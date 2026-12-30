# 修复 portable 后端单字母导出名

在 [普通 HIA 到 Win64 的交叉验证](../hia_win64_source/) 中，`F` 是合法的一字母导出名。原 portable flow、buffer 和 mutable 三个后端正常退出时，x86-64 Linux、ARM64 Linux 和 Android ELF 的第 1 节名称首字节变为 0。原代码先填好节名字符串表，再写入 8 字节的符号名前缀。单字母时符号字符串表只有 6 字节，第 8 个写入字节覆盖了紧邻的 `.text` 中的点。这样产生的机器码仍在对象中，但独立对象阅读器无法按名称找到代码。

三个补丁在已清零的输出区只写前缀 `.L` 或 `$x` 所需的两个非零字节。同时更新 HIA 原文片段、作者源码、构建、启动器和验证脚本内对应的 SHA-256。原历史报告、既有工具包和默认目标选择保留原状。

## 复验

在可信 Hepta 检出根目录操作。将 `SEED` 指向固定的 HIA 命令，支持摘要以 `21b29fee` 开头的 hia-all 或 `157b4221` 开头的 hia-dispatch。`PY` 是有 Z3 4.15.4 的 Python。脚本在当前目录的全新临时副本验证补丁，兼容原始和修复后的源码树，依据 `pins.json` 识别两边的文件。

```bash
set -euo pipefail
s=experiments/hia_flow_short_names
w=$(mktemp -d)
"$PY" -IB "$s/regression.py" "$PWD" "$SEED" > "$w/regression.json"
cmp "$w/regression.json" "$s/results.json"
"$PY" -IB "$s/calls.py" "$PWD" "$SEED" > "$w/calls.json"
cmp "$w/calls.json" "$s/calls.json"
```

| 对照 | 实测 |
| --- | --- |
| 原可编辑样本 | flow 15、buffer 12、mutable 11，各五目标。190 个对象全部逐字节不变 |
| 单字母 F、z | 三档各两个名称，三个 ELF 目标共 18 个对象各恢复一个字节。旧对象被独立 reader 拒绝，新对象读回成功。两个 Apple 目标合计 12 个对象不变 |
| 名称长度 2、3、63 | 45 个对象完全相同。所有改名样例的代码段都与原函数相同 |
| 实际调用 | 三档各两个固定导出，在原生 x86-64 Linux 和 qemu-aarch64 Linux 上共 12 次调用。分别核对分支、只读折叠、复制与写入边界。三份 Android 共享库独立核对两个导出，仅无 SDK 链接 |

`regression.py` 用原生 HIA 前端核对对象，不执行样本代码。`calls.py` 独立用宿主解析同一批固定源码产生 Core，只运行与前一阶段全对象及代码段摘要一致的正式样例。调用测试使用 Clang/LLD 21.1.8 与 qemu-aarch64。没有移动设备或原生 Windows 执行证据。

## 补丁与冻结依赖

向一份尚未应用补丁的独立检出写入时，在该检出根目录运行以下命令。请使用干净且与固定摘要匹配的版本。`rollback.patch` 是零上下文差异，使用 GNU patch，或对这一份使用 `git apply --unidiff-zero`。

```bash
set -euo pipefail
s=experiments/hia_flow_short_names
for name in flow buffer mutable rollback kit; do
  patch -p1 --batch --forward --fuzz=0 < "$s/$name.patch"
done
```

- `flow.patch`、`buffer.patch`、`mutable.patch` 可分别应用，完整前后摘要见 `pins.json`。这三份补丁不添加 `.hepta` 文件。生成器产生的完整后端能由现有 hia-all 与 hia-dispatch 重建成相同字节。
- `rollback.patch` 需要 mutable 修复。它更新原作者依赖和事务式发码器。沿用原 `replay.py` 实测原生 x86-64 与 ARM64 QEMU，每个目标、每种模式各 624 次调用。普通模式出现 16 次陷阱前部分写入，事务模式均为零。
- `kit.patch` 依赖三份主修复，同步旧七工具离线包的 native pin、构建脚本和 tar 摘要。重建后 `check.py` 通过。它与新增 Windows 工具的组合包分开。历史 SDK、应用记录仍绑定原包，新包未重新进行手机 SDK 或设备验收。具体摘要、测试范围和既有冻结项见 `downstream.json`。
- 本次未降低原检查器的固定调用程序摘要要求。原 mutable 验收在 LLVM 21.1.8 通过。原 flow 和 buffer 检查器在可用的 Ubuntu LLVM 20.1.8、21.1.8 下都拒绝了重新链接的 Linux 调用程序，原记录采用 Debian 工具链。上述独立回归与调用测试已通过，未将这两份历史检查计为成功。
