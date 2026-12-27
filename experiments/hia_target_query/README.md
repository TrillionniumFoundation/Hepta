# 带证据的 HIA 目标查询与单行候选

本目录对接 [Hepta 07f3075](https://github.com/TrillionniumFoundation/Hepta/tree/07f30756022f7d0294c5f7a60255d4495e7be1e9) 的开发接口。它把七种对象目标、可用计划和实际审阅分开，并补上原审阅器无法进入的情况。例如侧车里写了 `place product rax`，旧解析器会在选择域检查处停止。这里可以仅针对原始错误行返回通过完整对象构建、正文及帧预算的替代行。它不自动选择、写回、链接或执行。

## 离线使用

在可信检出的根目录运行。建议 Linux 上 CPython 3.12 或更高版本，无第三方依赖。清除 HIA_、HEPTA_ 开头的环境变量，保持源码原始换行。每次进程只接收一个 UTF-8 JSON 对象，并输出一个 JSON 对象。

```sh
P=experiments/hia_target_query
printf '%s\n' '{"action":"catalog"}' | python3 -I -B -S "$P/query.py"
python3 -I -B -S "$P/example.py" | python3 -I -B -S "$P/query.py"
python3 -I -B -S "$P/test_query.py" -v
```

第二条流水线使用仓库中的 weighted 源码。第一个进程查询目标、生成示例侧车并故意写入一个非法寄存器名，随后从结构化诊断中取出行号。第二个进程独立复核身份和每项候选。两个进程都只在内存处理变更。可直接将 `query.handle(raw_json_bytes)` 嵌入受信的只读开发客户端。

## 消息与结果

- `catalog` 只需 `action`。返回 `result.catalog.targets`、证据和协议上限。读取目标行的 `v5_review.selector` 并原样交给下一步。ISA 是指令集架构，`opcodes` 是 Core 操作码。额外 CPU 特征没有探测依据，`cpu_features` 为 null。选择器的空 `features` 表示不要求额外特性。
- `screen` 需要 `source` 原文，可传 `sidecar` 原文。正式 API 将 v2 或 v1 汇编、规范化并回验同一 Core。每个目标返回不兼容的 schema 与操作码，最多 16 项，另给总数。操作码带原文行、UTF-8 字节区间及 Core 路径。有限标量生产器还使用本版本的真实域检查。两个 Linux 主后端的 `scalar_domain_check` 为 null。屏查不构建对象，不保证通过发射、验证、打包或运行。附带侧车时仅读取 v5 语法及身份诊断，`parsed=true` 不代表完整计划已通过。
- `review` 必须携带同一 `source`、`sidecar`、上述 `selector`、`screen` 返回的完整 `result.expect` 和 1 起算的侧车 `line`。依次检查契约、Core、原始源、侧车四项 SHA-256。身份快照只用于检测过期或错配，不能独立证明输入可信。每次修改后重新发起 screen。禁止附加路径、机器字节、外部命令或执行选项。
- 请求上限 256 KiB，源 32 KiB，计划 64 KiB。输入错误退出 2，`ok=false`，可读取 `diagnostic.code` 及 `phase`，无候选。成功退出 0 仅表明审阅完成，应另读 `baseline`、`candidates`、`rejected`。无可改项时返回 `no_feasible_change`，原行仍可能合法。原生执行、部署授权和自动选优始终关闭。

| 目标路径 | 对象与边界 | 此接口的计划审阅 |
|---|---|---|
| Linux x86-64 native | SysV AMD64 ELF64 ET_REL | hia-machine.v1 侧车与 v5 计划 |
| Linux AArch64 direct | AAPCS64 ELF64 | 只有独立 API 的布局计划，拒绝 v5 寄存器审阅 |
| macOS arm64、Android arm64 | 分别生成 Mach-O、ELF，固定单函数标量域 | 拒绝 v5 |
| iOS arm64、iOS 模拟器 arm64 | 继承 macOS 有限标量域，各自写入平台 2、7，模拟器需显式开关 | 拒绝 v5 |
| Windows x64 | 可选 COFF 叶函数，另有 Z3 验收要求 | 拒绝 v5 |

`registered_backend` 仅表示该便携构建器实际用到的公开映射。iOS 和 Windows 路线没有独立注册到 build_profiles。此表不包含自举清单、完整流水线或其他独立实验计划。选择器不提供平台回退、宿主探测或设备认证。借用字节入口的 Core 返回 u32，公开 RAX 低 32 位为成功值，高 32 位为 ABI 状态。调用方仍负责指针和分配生命周期。帧预算只约束计划中的各函数局部帧，不限制累计调用栈。

## 拒绝与候选的边界

行必须是 `move_immediate`、`alu_immediate`、`scalar_select` 或 `place SSA` 加一个标识符。仅当官方解析错误为该行的 `choice` 时，才可在内存暂用域内第一项进入原 [审阅器](../hia_plan_review)。该试项也要通过同一套检查。已有错位、错误目标声明、其他行故障、身份、ABI 或效果变化都不能借此修补。恢复时所有可行项与原始坏行比对，不显示基于临时行的大小差。正常审阅保留实际原行对照和差值。

完整域枚举每次最多八项。每个可行项都要经 validate_plan、正式双路径发射和行摘要复核。结构正确但预算超限的项仍属于拒绝项。位置诊断另附官方源码定义、单个值的闭区间生存期及阻止整函数使用叶寄存器的操作码。生存期来自独立的单值见证，完整分配能否通过还取决于相邻值和 ABI。全局指令策略没有唯一源码位置，指定紧凑立即数也不保证缩短对象。

`catalog.evidence` 为 16 个上游源文件给出固定 Git blob ID 和当前 SHA-256，`origins` 提供具体声明所在文件及 1 起算的行号。另绑定实际 x86 发射器实现摘要、查询器与描述器的文件摘要。依赖当前私有域检查函数，升级基线时须重新审核。它没有核实整棵工作树或解释器，也没有隔离不可信宿主。测试覆盖错误选择器、版本漂移、跨目标反例、单行错误恢复、边界与超限、调用干扰、拒绝多处修补，并逐一重建正例候选。
