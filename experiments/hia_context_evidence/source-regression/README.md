# 六目标开发版的源码回归

[Hepta 7e09c66](https://github.com/TrillionniumFoundation/Hepta/tree/7e09c66e6487a3f5052c2eaf01d6f25d282584a2) 在 Linux x86-64 开发机 B、Python 3.14 下，52 个进程均成功退出，1,905 次测试记录无跳过。统计包括多个套件的重叠用例。其中第 46 项是单独的 890 项套件。序号从 0 开始。这里按工作流中的源码命令重放，没有代替远端 Actions、发布包、各架构加载和硬件认证。

## 初次失败与改进

- [旧 Hepta 9628db1](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a) 的本地回放有 51 条命令通过。第 37 项需要 Clang，内部跳过触发了严格拒绝。该项后来在两台配置好 Clang 的机器上都完成了 26 个测试。
- 开发机 B 第 2 轮有三条命令失败。私有检出中工作流文件的实际权限与合同预期不符，影响第 38 和 51 项。恢复常规文件权限后这两项在第 3、4 轮均成功。
- 第 46 项在第 2、3、4 轮都失败。内部测试重设 PATH 后找不到无版本号的 python。仅在上层建立别名没有解决。第 6 轮换用新提交，生成器子进程使用当前 Python，保持测试数量和拒绝条件不变。
- 第 1 和 5 轮在测试启动之前中止，未计入已完成的 52 项回归。首次启动未找到预期启动路径，另一次本地独立克隆失败。保留原始序号。

[pair.json](pair.json) 来自 [Runtime 04aae3c](https://github.com/TrillionniumFoundation/hepta-runtime/tree/04aae3c3c79bcf401ad5a22300fe865955fb88a7) 的源码、默认 Worker 与 12 项工具目录核对。该报告独立于原生和传输验收，不授予部署资格。

## 重放

在本目录运行第一条命令检查摘要、行数、退出码及各次记录。第二条需要干净的指定 Hepta 检出和可执行 Clang 的绝对路径。输出目录必须位于树外且事先不存在。

```sh
python3 -I -B check.py
python3.14 -I -B run.py --checkout "$HEPTA" --clang "$CLANG" --output "$FRESH"
```

精确命令见 [local.json](local.json)。strict 数据逐行记录序号、工作流步骤、状态、测试数、详细输出中的跳过数、用时秒数和日志摘要。旧试验输出保留在各自的隔离目录中。时间、临时路径和日志摘要不承诺跨运行相同。
