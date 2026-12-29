# 统一的自举命令和显式复合类型入口

这个 Linux x86-64 开发程序保留[旧版本转换](../versions/README.md)、[普通汇编、primitive JSON 和角色选择](../inputs/README.md)。在同一命令中，使用单独一行 `composite` 选择[复合 JSON 处理](../composite_cli/README.md)。五份固定复合程序经完整展开、primitive Core 检查和机器码发射，与原来的专用命令输出逐字节相同。原始复合类型和 schema 仍须独立验证。

```bash
set -euo pipefail
{ printf 'composite\n'; cat examples/hia_program/cooperative_task.hepta; } |
    env -i PATH= "$U/second/compiler" > task.o
```

## 变换和容量

[入口](entry.hia.inc)给复合路径单独分配 1 MiB 的输出和暂存空间，沿用其输入限制。调用控制器与解包器后，以普通小程序模式重新进入 Core 检查。[构建脚本](rebuild.sh)分别为编译器和宽封装工具重建 38 处数值变更，用旧共享计划消除 37 个定义并改写 530 个调用。原命令的 452 个函数保留 415 个，再接入 510 个复合程序函数和 3 个入口及适配函数。

| 程序 | 函数 | 基本块 | 操作 | 汇编字节 | JSON 字节 | ELF 字节 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| compiler | 928 | 11,238 | 52,589 | 3,261,899 | 8,005,682 | 4,166,826 |
| wide | 928 | 11,238 | 52,591 | 3,261,985 | 8,005,866 | 4,166,837 |

两份映像从源码与 JSON 连续重建两代，均与种子相同。compiler 摘要为 `2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625`，wide 摘要为 `d2e9ed34fd1474c82c1043619f39aaf3cf9e9f0b1462a579ea6b3e39697e69a8`。

大程序配置设置 1,024 个函数、12,288 个块、61,440 个操作和 90,000 个重定位槽。输入与结果各 8 MiB，后端工作区 16 MiB。源码行数包含末尾空行。原来的 65,536 行预算在解析首个定义前就拒绝了两份大程序。新预算为 90,000 行，单行仍最多 16,384 字节。各项上限不能保证同时装入。原发布门槛与默认配置均不变。

[检查程序](check.py)保留原有行数拒绝和新预算的相邻对照，逐函数复原完整新 Core，检查签名、所有权、调用修改、工作区布局和完整后继映像。还重建旧自举命令、B3 平坦机器码、完整控制器、复合程序、9 个旧版本对象、5 个复合对象及 62 个角色的双格式输出。创建角色产物不会启动服务。这里未证明任意程序的机器码精化。

## 复现

在干净的 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 源码根目录执行。S 指本目录，V 和 D 是 versions 和 composite_cli 的构建目录，U 是工作树外尚不存在的新目录。P 是 [63dedc1](https://github.com/TrillionniumFoundation/Hepta/commit/63dedc1fc604fa67689e3f9a2f886557629d824b) 的 examples/hia_selfhost_capacity。COLD 和 SHA 是冻结源的冷启动报告与外部摘要。

```bash
set -euo pipefail
bash "$S/rebuild.sh" "$V" "$D" "$P" . "$U"
python3 -IB "$S/check.py" "$U" "$P" "$S/../fold/check.py" "$S/../composite_cli/check.py" "$COLD" "$SHA"
```

## 从一个种子连续重建

[bootstrap.sh](bootstrap.sh) 已在 [52aed26](https://github.com/TrillionniumFoundation/Hepta/commit/52aed260f1fe46642b34b087fba85dd5c2e1969a) 的原始文件上复验。该脚本按固定顺序运行 25 个原始阶段，再重建 requests、inputs、versions、fold、composite_cli 和 unified。对普通与宽版工具分别重做文本和 JSON 输入的下一代。四次都与上一代逐字节相同。[标准输出](bootstrap.log)可直接比较。

从含本脚本的可信检出根目录运行。SEED 为[首个种子](../assembler/README.md)的独立文件。构建需要独立的临时空间。使用 Linux x86-64、GNU 系统工具和已配置项目依赖的 Python 3.12。不要把输出放在工作树里。

```bash
set -euo pipefail
umask 077
U="$PWD/examples/hia_selfhost_capacity/unified"
AUDIT="$PWD/experiments/hia_agent_audit"
TMP="$(mktemp -d)"
bash "$U/bootstrap.sh" "$SEED" "$TMP/out" > "$TMP/log"
cmp "$U/bootstrap.log" "$TMP/log"
```

另可取一份干净的 [47b4604](https://github.com/TrillionniumFoundation/Hepta/commit/47b4604ace857f726c42e679b1e7b8ff871d4439) 作 SOURCE47，核对相同的机器码命令在该固定语料上的产物。

```bash
cd "$SOURCE47"
python3 -IB "$AUDIT/single.py" "$TMP/out/unified/second/compiler" > "$TMP/report.json"
cmp "$AUDIT/single-47b4604.json" "$TMP/report.json"
```
