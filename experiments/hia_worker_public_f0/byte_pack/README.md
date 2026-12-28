# 让组合编译器重新发射能接手工作的 HIA 打包器

在[五组件实验](../byte_syntax/README.md)上增加一个 HIA 末段。[打包器源码](pack6.hepta)和上版的 [pack5](../byte_syntax/pack5.hepta)、[archive5](../byte_syntax/archive.hepta) 经同一条原生编译路径发射。新生成的程序实际消费两种布局的全部部件，分别重建旧版和新版编译器。每次产物都与相应版本的初次构建逐字节一致。

| 产物 | ELF 字节 | 原生记录中的构建步骤 | SHA-256 |
| --- | ---: | --- | --- |
| 上版五组件编译器 | 1772101 | 67、95、123 | b24a1868fd62f14c09bdbd957f05408395f0fd6c53892967e39e22817695b491 |
| 本版六组件编译器 | 1807291 | 71、99、127 | 2af0d1f571ad60224204214520c5aaa20c5db698496f5c463ef107a0fb7370fa |

## 为什么需要第六段

普通 selfhost_exec 入口的输入上限是 1 MiB。两份真实打包请求分别为 1771208 和 1806268 字节，既有大缓冲区过滤器支持这样的输入。直接编译原始 selfhost_exec 源码得到的机器码主体可以用于该过滤器，但入口必须匹配。

[editor.hepta](editor.hepta) 固定核对输入，给三份工具源码选择 selfhost_exec 配置，保留函数体的原始字节。[extra.hepta.inc](extra.hepta.inc) 中的 f75 增加这三份完整文本和第六个组件的精确身份。普通汇编和 @store8 仍经过前端、Core 准入、Core JSON 前端和双优化直接后端。最后，[finish.hepta](finish.hepta) 检查后端交来的 ELF 标识、目标和长度。在保留给三种工具的尺寸上，它还要求整个原始 ELF 命中对应的 SHA-256。不匹配立即拒绝。其它尺寸的有效普通输出原样传递。未知程序即使恰巧有保留尺寸，也得不到替换入口。

| HIA 工具 | 后端原始 ELF 字节 | 可用的大缓冲区 ELF 字节 | 保持相同的主体字节 |
| --- | ---: | ---: | ---: |
| pack5 | 21220 | 21167 | 20678 |
| pack6 | 23418 | 23365 | 22876 |
| archive5 | 37728 | 37675 | 37186 |

原始 ELF 为 542 字节入口加机器码主体。三个固定工具改用仓库已有的 489 字节 [Core 准入过滤器入口](../../../examples/hia_bootstrap/core_admission_cli_packer.hepta)。末段在独立输出缓冲区里写入口和复制主体。原始工具镜像只作为数据，不从它启动进程。其它五个组件保留原始 ABI。整个编译器的入口由 949 字节增至 1087 字节，新增的 138 字节只负责清理工作区、调用末段、选择结果、重复检查 ELF 长度及目标。新增部分无系统调用。

这避免在末段引用它自身的散列。它记录三份已知工具经普通后端发射的完整字节身份。pack6 的源码只依赖固定的六段调用协议，具体组件的长度和地址在组包时由 HIA 计算。

## 从受信种子到两次交接

1. [jobs.hepta](jobs.hepta) 驱动源码合成、f17 和 f20 策略检查、后端自编译与前端身份绑定。仅以预核验的 standalone.elf 为初始机器码。第一次引导由独立后端生成六个组件和三个工具的普通 ELF，单独调用同一个 HIA 末段产生初始工具。使用这些产物组装第一版六组件编译器。
2. 新编译器对六份完整组件源码逐一重发，再直接对三份准备好的工具 HIA 文本各调用一次。返回的已核准大缓冲区工具立即替换旧槽位。打包前只使用已核验的密封描述符。工具、所有组件和两份完整编译器均要与上次产物逐字节相同才能接替。重复一次，检查第二次交接。
3. 新版 [archive6](archive.hepta) 负责拼接部件和整包认证。每代用刚发射的独立后端重编译它的 HIA 源码、editor 和适配器，再由这两件生成该代 archive6。它按每批最多四个附件处理六个部件，先提取展开器、前端与末段，再结合 Core、JSON 与后端，输出 64 字节头和六个主体。五组件的旧包由新发射的 archive5 提取。archive6 另一次核对完整打包请求的身份，成功时原样输出。**两种打包器都只能消费刚刚核准的整包。**

一次早期试跑的第 183 步将中间一位翻转的整包直接交给 pack6，未得到预期的拒绝。裸打包器检查格式与长度，不独立认证主体。正式链在两个版本的每次打包前都执行上述 archive6 整包核验。正反两种布局都要拒绝中间位翻转以及截断的请求。另有跨版本、混合组件、被改动的打包器机器码主体和缺失批准等测试。不得将单独调用裸打包器等同于该链的准入结果。

## 复跑

从 Hepta 根目录运行。SEED 指向 628650 字节已验证 standalone.elf 的规范绝对路径，SHA-256 为 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60。目标为 Linux x86-64。需要 C11 编译器、系统链接器、libc、常用 shell 工具、/usr/bin/sha256sum 和允许执行临时文件的目录，内核提供 openat2、memfd、文件密封、close_range 和 fexecve。

```sh
set -eu
D=experiments/hia_worker_public_f0/byte_pack
OUT=$(mktemp -d)
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" sh "$D/replay.sh" \
  --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/trace.txt"
cmp "$D/trace.txt" "$OUT/trace.txt"
```

[replay.sh](replay.sh) 在临时目录复用 [byte_guardian](../byte_guardian/README.md) 的受限传输和 HIA 调度器。只适配计划与清单长度、步骤数、拒绝数及引导身份。先检查原件及临时副本身份。12 个启动前拒绝之后，正序和倒序各跑 347 项，其中 82 项必须状态码 2、标准输出和标准错误都为空。两份记录的 39 个请求摘要不同，所有工具、目标、状态和输出相同。每种布局验证 28 个字节程序的 7168 个输入输出对，以及 3 个编码器的 36 份真实结果。编码器生成的短序列只当作结果字节。

PYTHON 为具备仓内依赖的解释器绝对路径。独立观察器复用上版种子构建程序，再按本版静态清单核验新的交接。

```sh
env -i PATH=/usr/bin:/bin TMPDIR="$OUT" LC_ALL=C.UTF-8 TZ=UTC \
  "$PYTHON" -I -B "$D/audit_pack.py" --approve-compiler-selftest "$PWD" "$SEED" > "$OUT/audit.json"
cmp "$D/audit.json" "$OUT/audit.json"
```

[audit_pack.py](audit_pack.py) 比较普通 ELF、独立后端的纯机器码输出和适配后的主体，并用已有过滤器模板独立核对三份完整入口。核对六个调用的精确目标、载入尺寸、段序及所有代码。移除新增的末段调用并还原 24 个跨段退出分支后，要求完整入口回到上版模板。独立检查包含 87 个拒绝例，其中 12 个针对两种整包的不同位置改动与截断。

离线检查 [trace.txt](trace.txt)、[audit.json](audit.json) 和 [qualification.json](qualification.json) 无需启动任何 HIA 程序。

```sh
"$PYTHON" -I -B "$D/check.py" | cmp "$D/qualification.json" -
"$PYTHON" -I -B "$D/test_pack.py" -v
```

## 尚未纳入组合编译器直接重发的部分

新版 archive6、适配器和 editor 使用每代独立后端重建。它们还不在组合编译器可直接批准的输入集合中。清单和 HIA 工具的初次制备使用过宿主脚本。正常重放不调用 Python，HIA 镜像不需要系统链接器。但受限 C 传输程序仍需系统编译器、链接器和 libc。操作系统、受信种子、固定批准记录和传输程序继续构成信任前提。此处未开放外部程序启动、通用源码执行或自动发布权限，未证明全语言安全或完全脱离宿主。
