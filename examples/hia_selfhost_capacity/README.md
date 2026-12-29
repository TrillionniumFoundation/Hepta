# 单一 HIA 源码自举 v2 前端与直接后端

这是 Linux x86-64 的独立开发路径。经典 B3 含 126 个函数、1,520 个块和 8,057 条操作。把前端直接装入同一个模块会超过三项容量。这里先用旧命令编译一个较大的 HIA 编译器，再由它将完整的前端、后端和入口作为同一个源码模块编译。源码制作和机器码生成均在 HIA 内完成。默认命令、原冷启动门槛和发布选择保持不变。

| 模块或配置 | 函数 | 块 | 操作 |
| --- | ---: | ---: | ---: |
| 经典上限 | 128 | 1,536 | 8,192 |
| 中间源码 large.hepta | 128 | 1,524 | 8,066 |
| 合并源码 fused.hepta | 149 | 1,949 | 9,310 |
| 独立候选上限 | 192 | 2,048 | 9,728 |

[原生作者](author.hepta)只处理清单中固定的两个源版本。它为后端调整表位置和计数值，为前端重命名函数与所有调用。入口用 buffer.try_new 申请 1,703,936 字节私有工作区。前端将 v1 或 v2 规范化到独立暂存区，按有效长度借用精确副本给后端。命令行传入的 1 MiB 输入、1 MiB 输出、1 MiB 暂存区和现有 CLI 代码模板不变。每个函数最多 256 个块和 2,048 个 SSA 值，最多 128 个显式标量导出，原有 262,144 节点约束保持不变。总量上限不能保证所有同时达到上限的模块都能装入输入、输出或结构预算。

现有[大容量实验后端](../../experiments/hia_wide_direct/README.md)采用更大的私有工作区和不同的 CLI 模板，并提供可选 HBR1。这里的基础候选只使用普通调用规则，目标是保留旧程序的命令行产物字节和原有保守 Core 字节预算。

## 两次干净构建

SEED 指向[原生套件](../hia_author_kit/README.md)中的经典 compiler，SHA-256 为 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`。S 指向本示例的绝对目录。A、B、CHECK 是工作树以外尚不存在的目录。使用受信任、已审核的种子与源文件。构建只用 shell、文件与哈希工具、timeout 和生成的 HIA 命令。

```bash
set -eu
S="$PWD/examples/hia_selfhost_capacity"
sh "$S/rebuild.sh" "$SEED" examples/hia_bootstrap "$A"
sh "$S/rebuild.sh" "$A/hia-as" examples/hia_bootstrap "$B"
cmp "$A/fused.hepta" "$B/fused.hepta"
cmp "$A/hia-as" "$B/hia-as"
"$B/hia-as" < "$B/fused.hepta" | cmp - "$B/hia-as"
```

[输出清单](output.sha256)固定 HIA 作者程序、中间源码、完整源码、可执行体和 B3。每次构建都检查中间程序自编译，合并程序连续三代一致，再用后继代重建中间程序、作者和原始 B3。生成的 hia-as 为 767,010 字节的单文件 ELF，SHA-256 为 `9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59`。它从标准输入读取一个模块，向标准输出写入机器产物。退出 2 或 3 表示拒绝，不输出部分产物。

## 独立核验

在有 Python 3.12 和项目依赖的干净源码根目录运行。COLD 为该源码已完成的冷报告，COLD_PIN 为外部保存的报告 SHA-256。报告关联的嵌套报告与 B3 仍须可读。S 可以是另一个版本中的本示例目录，原始观察使用 [12e3f4f](https://github.com/TrillionniumFoundation/Hepta/commit/12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992) 的干净工作树与外部 S。DELTA 指向另行固定的两份新增 AArch64 汇编器源码所在目录。

```bash
python3 -IB "$S/verify.py" --cold "$COLD" --cold-pin "$COLD_PIN" \\
    --first "$A" --second "$B" --output "$CHECK"
python3 -IB "$S/corpus.py" "$SEED" "$B/hia-as"
python3 -IB "$S/delta.py" "$DELTA" "$SEED" "$B/hia-as"
```

[冷报告复核与边界结果](evidence.json)核对了原 B3 和 2,198 份受绑定输入。直接调用该 B3 编译作者与中间程序，两者均逐字节相同。完整合并源码被原 B3 正常拒绝，输出区未变。独立检查器按 Core 逐函数核对所有重排与重命名，检查工作区不重叠，重定位上界 14,210 不超过 14,400，保守 Core 上界 8,324,096 字节小于 8 MiB。

每一项容量都测试旧上限、旧上限加一、新上限、新上限加一。12 组合法程序中，合并编译器生成的 9 个可接受程序都在独立子进程返回预期结果。三份超限程序均拒绝。调用图、递归、结构预算与超长输入的 9 组对照也保留原拒绝行为。原 B3 的冷报告只验证原种子及其来源。新候选尚未通过独立发布资格审查，这些检查也未给出全输入形式化证明。

## 仓库语料对照

[基线记录](corpus.json)覆盖干净版本的 510 份 .hepta。454 份汇编分别比较经典命令接受的规范 v1、新候选读取的原文和缩写 v2。425 份输出一致，26 份均拒绝，另 3 份由新候选生成。后者为 agent_schema、agent_verify_response_schema 和实验性的 bounded。bounded 的入口仍要求 3 MiB 工作区，其机器字节生成成功不保证能在普通 CLI 工作区运行。这里不执行语料生成的程序。

[独立增量](delta.json)核对 experiments/hia_a64_assembler 里的 assembler.hepta 与 toggle.hepta，二者分别得到相同的 x86-64 输出。两个文件未计入原干净版本。合计 456 份汇编有 427 份输出相同、3 份新增、26 份双方拒绝。此项未执行 AArch64 设备测试。

[另外 56 份 JSON](json.json)均通过 Core 检查，14 份超出当前汇编渲染配置。余下 42 份从 Core 渲染为 v1 后通过原生解析器，重新检查的规范 Core 与输入一致。按声明选择机器输出形式，独立原生 JSON 命令、经典命令和合并命令的 v1 与 v2 结果中有 16 份输出逐字节一致，26 份共同拒绝。此项调用 Python 渲染受检输入。BIN 是[原生流水线](../hia_assembler/README.md)的 bin 目录，含 parse、flat、elf 与 exec 四个受绑定程序。

```bash
python3 -IB "$S/check_json.py" "$BIN" "$SEED" "$B/hia-as"
```
