# 用一个 HIA 编译器重建六个部件和六件工具

[上版](../byte_pack/README.md)的 archive6、适配器、editor 在每轮还需要独立后端。这次在 Linux x86-64 上，三件工具各用一次组合编译器调用即可获得与上版逐字节相同的 ELF。新编译器沿用六段 ABI。记录里的 program7 表示这一版，不表示有七段。

| 成果 | 字节 | 正序记录中的步骤 |
| --- | ---: | --- |
| 旧五段编译器 | 1,772,101 | 67、108、145 |
| 旧六段编译器 | 1,807,291 | 71、112、149 |
| 本版六段编译器 | 1,809,488 | 81、118、155 |
| 组合编译器直接发射 editor | 33,785 | 90、127 |
| 组合编译器直接发射 adapter | 14,300 | 91、128 |
| 组合编译器直接发射 archive6 | 30,978 | 92、104、129、141 |

本版三次构建的 SHA-256 都是 `68b9bb5916e9026031f795f6f85aa8e0dd9140af62115241aa19b93e98689a56`。两个交接区间内，每轮由它直接编译 14 类产物，包括本版六段、旧前端和旧末段，以及 pack5、pack6、archive5、archive6、editor 和 adapter。六件工具都实际使用。新 editor 和 adapter 还从首次引导保留的 archive6 主体组装参考副本，再用新编译器直接发射的 archive6 替换该槽，之后才重建两版前身。

## 摘要依赖怎样处理

1. archive6 固定校验此前两版的包。新编译器可以直接批准它的完整 selfhost_exec 文本。新 [finish.hepta](finish.hepta) 为其 31,031 字节的普通后端镜像保留一个尺寸，核对完整 SHA-256，再换成 489 字节的大缓冲区入口。原 30,489 字节主体不变。同尺寸未知产物被拒绝。前三种工具的保留尺寸和摘要检查仍在。
2. [entry.hepta.inc](entry.hepta.inc) 和 [suffix.hepta.inc](suffix.hepta.inc) 夹住上一代前端的原始中段。HIA 在两种附件顺序下都能恢复同一份 374,322 字节源码。入口分派上限调整至上版前端的 371,597 字节，Core JSON 前端也在这条分派路径中单独绑定。工具按完整摘要准入。普通 byte_map 仍有 4,096 字节上限。前端对自己保留原有八个定宽十进制字段，核对字段与正在运行的常量相等，并对规范化文本作全量比对。
3. 本版打包请求的摘要存在独立受信的 HIA [guardian](../byte_guardian/README.md) 内。编译器不需要在自身源码中包含其成品镜像的摘要。增加的 [命令 5](commands.hepta.inc) 只接受零填充保留区和 [f19](approve.hepta.inc) 核准的八种完整请求。两份前端组合、两份首批组件、两份全部组件、一次固定的 archive6 配置替换和一份整包身份。拼接顺序和偏移由 HIA 处理。打包器每次都紧接一次整包校验，旧两版用 archive6，本版用 guardian。裸打包器只检查格式。不得把它单独用作授权依据。
4. C 传输新增[密封副本](slot.c.inc)和[固定帧头](approve.c.inc)。第 254 槽只能是已通过引导检查、再由静态清单核验的 guardian 副本。没有新进程入口或外部路径参数。传输层逐字节比较同槽位的新旧结果。正式重放从受信种子开始，首次编译仍使用独立后端。两轮交接都没有再把它作为工具执行。

## 重放

从 Hepta 根目录运行。SEED 指向已核验的 628,650 字节 standalone.elf 的规范绝对路径，SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。需要带 openat2、memfd 密封、close_range 和 fexecve 的 Linux x86-64 系统、可执行临时目录、C11 编译器、系统链接器、libc、常见 shell 工具和 /usr/bin/sha256sum。正常重放不调用 Python，HIA 镜像本身不调用外部链接器。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_cycle
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$D/trace.txt" "$OUT/trace.txt"
```

[replay.sh](replay.sh) 核对上游和合成文件，做 10 个启动前拒绝检查，正序和逆序各运行 476 步。158 步必须返回 2 且标准输出和标准错误都为空。60 份请求的字节序列不同，全部步骤的工具、目标、状态、输出尺寸与摘要相同。固定 255 槽中有 12 槽改用于本版产物和审批，每个编码器在本版原生记录中执行 9 份请求。上版 12 份请求的完整检查保留在其原实验。28 个字节图程序在本版均实际执行全部 256 个输入。

独立观察器使用装好仓内依赖的解释器，PYTHON 取其绝对路径。

```sh
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/audit_cycle.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
"$PYTHON" -I -B "$D/check.py" | cmp "$D/qualification.json" -
"$PYTHON" -I -B "$D/test_cycle.py" -v
```

[audit_cycle.py](audit_cycle.py) 逐字节核对六个主体和入口、切换前后的四件大缓冲区工具、八处前端自引用、正反两种布局及两轮重建。独立拒绝共 200 次，包含 40 个非法图与 72 个批准请求扰动。观察器的密封请求必须超过 56 字节，三个编码器的 36 份两字节请求在这里用 Core 解释器核对。

另外生成 12 个未写入清单的多函数分支程序，改变比较边界、减法与异或。独立公式逐一核对 Core 的 3,072 个输入与结果，各版本发射同一份源码的 ELF 完全一致。12 份源码、Core、ELF 和输出表均两两不同。新镜像只作为数据比较，未获执行权限。

## 范围

本实验说明受限自举链能直接恢复全部六件工具。它仍依赖受信种子、引导期独立后端和手工批准记录，扩展后的 HIA guardian 由种子构建。工具表、源片段和记录的首次制备使用了宿主脚本。一般用户程序限于既有 byte_map 和受限 @store8，不能据此推断全语言自举、任意程序安全或发布资格。系统和 C 传输仍是信任前提。
