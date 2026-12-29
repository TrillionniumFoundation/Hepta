# ARM64 development shell and package checks

A second [physical USB run](selection-usb.json) used the verified ARM64
assembler obtained from the earlier [three generations](usb.json). The
device compiled a candidate with the uppercase scanner correction, then
used the candidate to compile its source three more times. The four
images are 327,680 bytes each, SHA-256
`95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d`.
The earlier image remains available as the stable version.
The [QEMU trial](selection-qemu.json) produced the same 17 events.
The recovered outputs were compared with the QEMU outputs byte for byte.

[The shell script](slots.sh) receives all source and data before starting.
The host sends no new file or choice during the trial. Each selection starts
a fresh tool process. The local choice file is replaced by rename and the
image digest must match the selected version before execution. The script
covers 16 launches and an additional update refusal.

| Check | Observation |
| --- | --- |
| Stable A | Compiles the original toggle application. Both original uppercase module inputs exit 2. |
| Wrong update | Offering A in place of B exits 67. No new version is published. |
| Candidate B | Both modules produce ELF files identical to the independent reference. Toggle remains identical. |
| Damaged selector | Status 65, no program bytes. |
| Correct B selector with A image | Status 66, no program bytes. |
| Prepared A rollback | The next process still uses B. |
| Committed A rollback | The next process recovers the stable application result and earlier two refusals. |

The device directory and all known files were removed after rechecking the
USB binding. This covers a private directory managed by the development
shell, across fresh process launches. No app installation, signing, phone
reboot, network disconnection, power failure or persistent deployment was
tested. Digest checks assume trusted inputs and a trusted operator. They do
not authenticate a publisher.

## Repeat locally

Run from the repository root. STABLE points to stage3 from the original
qualification. MIXED points to the output of the mixed-case source replay.
Provide a fresh external directory and a trusted qemu-aarch64 executable.

~~~sh
A=experiments/hia_a64_assembler
python3 -IB "$A/usb_slots.py" --root . --stable "$STABLE" \
    --mixed "$MIXED/mixed.hepta" --out "$NEW_DIRECTORY" --qemu "$QEMU"
~~~

Only the previously bound operator can repeat the device branch by replacing
the QEMU argument with the original private `--manifest` and `--prior`
arguments used for [the earlier USB test](usb_replay.py). The controlled
device branch checks the previous device, build, boot, transport, tool
digests and original summary. It requires an existing adb server.

## Archive and Apple boundaries

[Archive replay](archive-observation.json) separately checked the two
exact unsigned Linux and Android-to-x86-64 development archives. It
verified both manifests, ran the Linux demo and matched all 832 bytes of
the sum object from the two assemblers. GCC linked a probe on Linux that
passed all 65,536 byte pairs. Run the following with the original archives
in the supplied directory.

~~~sh
python3 -IB "$A/replay_archives.py" "$ARCHIVE_DIRECTORY" "$QEMU"
~~~

[The Apple readiness check](apple-readiness.json) found both iOS SDKs,
zero registered iOS simulator runtimes, and no confirmed device or usable
signing identity. During the metadata query an Apple tool automatically
attempted package setup, which failed for lack of authorization. No
authorization or retry was attempted. Existing SDK link evidence remains
the Apple boundary.

## 同一份手机产物的两层检验

[toggle 函数](toggle-proof.json)只处理 USB 记录所绑定的 ARM64 ELF、源码和入口约定。Z3 4.15.4 验证调用点、循环归纳和返回条件等六项，前提均可满足，违例均不可满足。覆盖 0 到 1 MiB 及任意输入字节，函数使用 32,784 字节栈。十个反对照包括真实源码把异或 32 换成 33。重新汇编后文件只有偏移 8696 的一个字节变化，求解器给出单字节 00，QEMU 实测从 20 变为 21，数值均为十六进制。

[启动和 I/O](toggle-io.json)再检查同一 ELF 入口的 106 条可达指令。参数、读、函数返回、写分别有 2、6、3、6 条路径。模型检查了短读写、每阶段最多八次受中断后的重试、超量输入和退出状态。每阶段都检查前提可满足、违例不可满足、没有遗漏的路径。依赖 Linux ARM64 系统调用契约、初始映射、指定的缓冲区及外部调用最终返回。内核实现、外部进度、信号语义和部分写入的回滚没有获得证明，不能据此外推任意 HIA 程序。

在仓库根目录指定可信任的 Python 环境 PY、已核对的手机产物 ELF、原 ARM64 汇编器 AS 和 QEMU 的绝对路径。也可以用经核对的原汇编器重新生成同一份 ELF，校验器要求产物与 USB 记录完全相同。运行目录 OUT 应是工作树外新建的私有目录。

```sh
set -eu
A=experiments/hia_a64_assembler
"$PY" -IB "$A/replay_toggle.py" "$ELF" "$A/toggle.hepta" "$A/usb.json" "$AS" "$QEMU" >"$OUT/proof.json"
"$PY" -IB "$A/toggle_io.py" "$ELF" "$A/toggle.hepta" "$A/usb.json" >"$OUT/io.json"
cmp "$OUT/proof.json" "$A/toggle-proof.json"
cmp "$OUT/io.json" "$A/toggle-io.json"
```

第一份记录包含模拟器摘要。不同模拟器或求解器版本需要重核差异。

## 显式编号与直接支持的区别

原先排除的 86 份汇编中，按 [numbered.py](numbered.py) 先在宿主上完成 Core 检查、局部标识符可逆编号、逆变换及完整 Core 比较。[初版](numbered-stable.json)在 22 份生成相同 ELF，另 1 份因大写模块名拒绝。[大小写候选](numbered-mixed.json)在 23 份生成相同 ELF。含 3 份显式执行入口。其余 63 份仍超出范围。此处只运行了 QEMU 中的汇编器，没有运行这 23 份产物。原文直接可用的统计保持独立。
