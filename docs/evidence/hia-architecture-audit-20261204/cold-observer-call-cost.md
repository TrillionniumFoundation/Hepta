# Runtime 7ae：原 observer 调用与外围经过时间的配对

## 结论

这次只读补取为 **26 份原 journal、4,489 个已绑定真实 observer 字节的 op5** 增加最多 24 字节的原 stdout 头，没有运行任何 HIA 产品、作者、原任务或新 native 资格。原 192 字节结果前缀、原计时报告和原完整 journal 报告保持字节不变。

**3,955 个正常结果可以一一配对。**它们的内层 owner 经过时间合计 **75.470366089 秒**，其中 observer 原有 CLOCK_MONOTONIC 字段包围的 native call 合计 **61.919992106 秒**，同一 op 内两段计时之差合计 **13.550373983 秒**。native call 占这批配对 owner 样本累计时间的 **82.0454%**。这说明不能把这批 observer 时间主要归为 wrapper 自身复制/调度开销；它包含被测代码的实际调用。

另外 **534 个 SIGILL 负例**没有 stdout，保留为未配对结果，它们的 owner 时间合计 **0.559515263 秒**。没有把缺少调用计时当作零耗时或成功。全部 4,489 个 owner 时间守恒为此前的 **76.029881352 秒**。本批没有 journal failure、非 magic 头、短非空头、mode1 或调用区间超过 owner 区间的记录。

这些是同一次 op 的嵌套经过时间与样本累计量，不是 CPU，不是纯框架开销，也不是整个 cold 的 wall 分解。阶段之间可以并发；两次 common 的实际环境和旧工具身份仍未匹配。原 common cold 的 180 秒超时结果没有改变。

## 计时范围

| 区间 | 起点 | 终点 | 能说明什么 |
|---|---|---|---|
| HIASBR01 owner elapsed | 内层 owner 已创建 epoll/timerfd 后、child relocate/fork 前 | stdout/stderr fsync 后、receipt 编码前 | 包含 child、drain、reap、fsync 的经过时间 |
| HIAOBR02 call elapsed | observer 为六参数 byte ABI 设置调用寄存器前的 CLOCK_MONOTONIC | call r13 返回后的 CLOCK_MONOTONIC，输出头和缓冲区写出前 | 输入中被测 native 调用所在区间的经过时间，仍含调度/跟踪影响 |
| owner − call | 同一个 phase+node 两个原字段相减 | 同上 | 含其他 child/owner/wrapper 准备、输入读取/映射、输出、drain/reap/fsync和等待；不能再细分为这些步骤各自时间 |

HIAQRR01 的 stdout 起点使用 **result+64+经验证的 receipt_len**，没有对所有模式盲读固定偏移。额外读取限制为 `min(24, stdout_len)`。24 字节 HIAOBR02 中，+0 为 magic、+8 为被测函数返回值、+16 为 call elapsed。空输出、短输出、非 magic、非 SBR/mode1、非零子进程退出和异常嵌套时间均设有单独状态；不扫描后面的字节寻找另一个 magic。

模板源码 `tools/hia_native_observer_template.S` 的144–171行定义clock-call-clock，172–186行写出头和input/output/workspace。原 root9、base export及reference export三份1107字节observer全字节相同；实际ELF后931字节也与exact F31d作者中ADAPTER字面量相同。只读取了字面量，没有执行作者函数或汇编指令。

## 分布

| 配对量 | 次数 | 合计秒 | p50 毫秒 | p90 毫秒 | p99 毫秒 | 最大毫秒 |
|---|---:|---:|---:|---:|---:|---:|
| 配对 owner | 3,955 | 75.470366089 | 4.957578 | 43.902700 | 363.316161 | 1397.057091 |
| native call | 3,955 | 61.919992106 | 0.566421 | 39.203365 | 358.966221 | 1392.207678 |
| 同 op 外围差值 | 3,955 | 13.550373983 | 3.768166 | 5.327126 | 8.689554 | 27.672773 |
| 未配对负例 owner | 534 | 0.559515263 | 0.992528 | 1.103079 | 2.704867 | 5.655415 |

仅新增 **94,920 字节**原 stdout 头。3,955 个头均为 HIAOBR02；534 个空 stdout 的原 SBR 返回码均为 -4。此前所有 SBR 中共有550个SIGILL，本表只针对已绑定observer子集，不能混用两个分母。

## 每阶段配对结果

以下时间均只计该阶段正常配对样本。未配对负例数另外列出；两个部分 journal 的未记录节点仍然没有计时。

| phase | 配对 / 未配对 | owner 秒 | call 秒 | 外围差秒 | call/owner |
|---|---:|---:|---:|---:|---:|
| `base` | 80 / 0 | 3.811842265 | 3.563163190 | 0.248679075 | 93.48% |
| `modified-bulk` | 129 / 26 | 0.507888535 | 0.038991188 | 0.468897347 | 7.68% |
| `modified-capacity` | 13 / 0 | 4.422338774 | 4.371735344 | 0.050603430 | 98.86% |
| `modified-chain` | 137 / 0 | 0.772984570 | 0.104654516 | 0.668330054 | 13.54% |
| `modified-cli` | 6 / 0 | 2.217339380 | 2.183190778 | 0.034148602 | 98.46% |
| `modified-effects` | 161 / 0 | 0.566082560 | 0.050230665 | 0.515851895 | 8.87% |
| `modified-loan` | 50 / 0 | 0.185842429 | 0.024328788 | 0.161513641 | 13.09% |
| `modified-multi` | 321 / 0 | 1.858997979 | 0.910482622 | 0.948515357 | 48.98% |
| `modified-names` | 255 / 0 | 8.846612154 | 7.997184775 | 0.849427379 | 90.40% |
| `modified-owned` | 78 / 0 | 0.397425210 | 0.043375702 | 0.354049508 | 10.91% |
| `modified-scalar-casts` | 282 / 136 | 7.941237570 | 6.744496272 | 1.196741298 | 84.93% |
| `modified-select` | 97 / 0 | 0.295320357 | 0.115936737 | 0.179383620 | 39.26% |
| `modified-signed` | 306 / 100 | 6.903831607 | 5.894077270 | 1.009754337 | 85.37% |
| `modified-tail` | 96 / 5 | 0.982157493 | 0.633490364 | 0.348667129 | 64.50% |
| `original-bulk` | 129 / 26 | 0.480193870 | 0.039101081 | 0.441092789 | 8.14% |
| `original-capacity` | 13 / 0 | 4.158282586 | 4.108767718 | 0.049514868 | 98.81% |
| `original-chain` | 137 / 0 | 0.800165115 | 0.106792535 | 0.693372580 | 13.35% |
| `original-cli` | 6 / 0 | 2.337977936 | 2.309838445 | 0.028139491 | 98.80% |
| `original-effects` | 161 / 0 | 0.480108605 | 0.043849605 | 0.436259000 | 9.13% |
| `original-multi` | 321 / 0 | 1.967462037 | 1.015702015 | 0.951760022 | 51.62% |
| `original-names` | 255 / 0 | 9.640847365 | 8.856974710 | 0.783872655 | 91.87% |
| `original-owned` | 78 / 0 | 0.386018890 | 0.045013539 | 0.341005351 | 11.66% |
| `original-scalar-casts` | 282 / 136 | 7.252926793 | 6.137168272 | 1.115758521 | 84.62% |
| `original-select` | 160 / 0 | 0.467474491 | 0.124146378 | 0.343328113 | 26.56% |
| `original-signed` | 306 / 100 | 6.907451188 | 5.906589683 | 1.000861505 | 85.51% |
| `original-tail` | 96 / 5 | 0.881556330 | 0.550709914 | 0.330846416 | 62.47% |

capacity、names、CLI 以及 signed/scalar-casts 中有较多时间在call区间；bulk、chain、effects、owned等阶段的这部分比例明显不同。因此，按一个wrapper总耗时统一决定优化目标，会混淆传入的被测代码与外围工作。

## 与全部 SBR 的计数守恒

下面是样本累计量的恒等式，不能当成180秒wall的相加时间线：

| 样本部分 | 累计秒 |
|---|---:|
| 已配对 observer native call | 61.919992106 |
| 已配对 observer owner − call | 13.550373983 |
| observer 未配对负例 owner | 0.559515263 |
| 其他已记录 SBR owner | 87.390894152 |
| 所有23,154个SBR owner | 163.420775504 |

13.550373983秒不是承诺可省的时间，也不能全部称为纯框架开销。其余87.39秒SBR含assembly、check、VM、projector等真实工具工作；419,467个非op5节点以及journal、archive、master等还没有逐操作wall分解。不能用180秒减上表任何列，把差数命名为某个未测组件耗时。

## 已证据化的下一步

本次到此停止原件扩域，不进行第三轮猜测式提取，也不启动native或改变qualification。可直接利用已保留的phase+node、source plan SHA及observer输入定义节点，做最慢native call的静态来源追踪。`native-call-static-review-priorities.json`保存了50个具体源节点与已固定输入定义，帮助下一步确认慢调用究竟对应哪个传入flat程序；wrapper SHA本身不识别这个内层程序。

成本集中度（按call样本累计时间排序，非wall关键路径）：

| 达到call累计时间比例 | 所需配对记录数 | 累计秒 |
|---|---:|---:|
| 25% | 17 | 15.825356878 |
| 50% | 58 | 31.058934039 |
| 75% | 369 | 46.460846650 |
| 90% | 648 | 55.732231451 |

这些数据支持先核清被测代码来源及实际assembler热路径，再选择最小候选。它们没有证明ready重排、archive getter inline或更换证据传输会通过180秒标准；所有60阶段、479882节点、独立观察、哈希/封存检查与180+3秒预算继续保留。

## 验证与原件

额外收集器复用10个完全未变的原codec/plan parser/NodeReader函数或类，以及未变的QRR parser。仅对26个含已选实际observer样本的原journal解码，保留的逻辑字节、完整记录数、每个plan参数/payload、完整chunk统计和成员SHA都与原报告相同；未选的21个journal保留既有完整报告，不声称这一轮重新解了它们。原ZIP全SHA在前后相同。

独立gzip回读校验完整CRC与4489个唯一phase+node，并对照不变的原192B前缀验证owner、模式、stdout长度；全部新24B字段、同op差值、每阶段与全局分位数均重新计算。追加分析进程exit0。最初原v3reader仍只有report完整终态，未补称捕获过它的exit code。

准备阶段一次可选generator源文件读取发生KeyError：该作者不在原source投影中。诊断记录已单独保留；改用exact F31d Git对象读取ADAPTER字面量，不执行作者，不把这个分析准备错误当作原native失败。

| 文件 | 字节 | SHA256 |
|---|---:|---|
| `observer-call-header-readonly.py` | 28,540 | `aa56f6e53d89ad205c576019178879a3226a4ff3051c9f80ae288269ea82c4a7` |
| `observer-call-target-selection.json` | 17,832 | `7f31506d65d98bf780b5977d2beae5a5e3777635bd00e73f223d2890e3c210b9` |
| `observer-call-header-layout.json` | 2,421 | `63ffb73336ce5197368b65a582eb2999a1b846775c93eeafc3ef0e6f7b244c2c` |
| `observer-call-header-intent.json` | 35,206 | `1a2100d210c5689c5f6e30ded6308faaca6d93f740337f9d45ba13ab0767e110` |
| `observer-call-header-report.json` | 179,640 | `5c801e88d48e47bccc6f32272af12f2ef4301595cd1630078a3522fd9351a312` |
| `observer-call-header-rows.jsonl.gz` | 395,851 | `3ee467bb73d5d739719f69ce5a1e8058ec52d33fad16f40e873427ed64ef1560` |
| `observer-call-header-independent-readback.json` | 3,989 | `027a839ca0f176c2e1870dca28b3c05f057c80aef9a1e242a1dbfca2ab196b12` |
| `native-call-static-review-priorities.json` | 36,045 | `5ddd272f996f2aad0603f7ee67504d9bdc7965fc4f1ca90259441886c0766342` |

原件：run47426049987 / job145366722020 / artifact15892380507；ZIP366590955B，SHA256 `c35af2ea1018b84f5a85ed4b13e0ac14368cc6027dd60a85464f837db7083292`。原run ID来自已保留download.json，不根据artifact或PID猜测。

源码：[exact F31d observer template](https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/hia_native_observer_template.S)、[driver](https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_cold_qualification_driver.py)、[subprocess](https://github.com/TrillionniumFoundation/Hepta/blob/31d0243bb21602af401ed578d94c701997ed245c/tools/generate_hia_subprocess.py)。
