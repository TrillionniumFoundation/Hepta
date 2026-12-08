# S2 已有局部门禁独立复核

本记录只整理已经结束的两个作业，没有修改源码、重新运行测试或执行产品二进制。范围是 S 的独立 S2 工作树；不是已发布 S2/F 的整体资格。

父提交为 `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`，父树为 `245c8d19029b2c7631643b84d19455e15cf80803`。本次通过组记录的 helper SHA256 为 `09a71caa92a54782f83f159984e20eeca561e8062f2c89c827e53dcd72b09122`，merge 测试 SHA256 为 `456ec9b54ddd215f1816d571e550b6ccc3c21905070f8b248eed42760cd05adc`。

## 结果与实际分母

| 原作业 | 实际方法 | 结果 | 原耗时 | 终态 |
|---|---:|---|---:|---|
| explicit-projection-selection-v2 | 31 个唯一方法 | 31 ok；0 skip、xfail、unexpected success | unittest 68.410 s；外层 68.64671652717516 s | succeeded / exit 0 |
| store-proof-original-controls-v1 | 原域 19，实际启动 16 | 13 方法 ok；2 方法 ERROR；另 1 方法含 10 个失败子项；1 个类初始化 ERROR，3 方法未启动 | unittest 123.675 s；外层 124.27147700311616 s | failed / exit 1 |

两者均由原作业 status 证实 durable、complete、terminal publication confirmed、无 timeout。31 项由原 27 方法与新增 4 方法组成。完整 stderr 逐行统计与 RESULT 一致，原进程 stdout 中的 JSON 对象也与各自 RESULT 完全相等。

旧组原文为 `Ran 16 tests`、`FAILED (failures=10, errors=3)`。不能写成“19 项均已执行”或“19 项通过”。完整方法 ID 和未启动的 3 方法在配套 JSON 中。

## 旧组的具体失败

1. Store 的默认视图控制，在其旧临时源域缺少 `tests/fixtures/hia_retained393_store_sources_v1.json` 时进入当前源 wrapper，产生 FileNotFoundError。
2. proof 的“完整前身域不需要新 reader”控制，在其旧临时源域缺少 `tools/hia_agent_proof_source_history.py` 时进入当前源 wrapper，产生 FileNotFoundError。
3. Delivery 类准备阶段由固定 Source9 reader 拒绝 `examples/hia_bootstrap/agent_journal.hepta` 的当前端点，导致该类 3 个原方法未开始。
4. 10 个失败子项位于同一 Store 终态控制方法，原断言读取内层 `retained_store_source_history.terminal_reread_identical`。当前物理源的外层拒绝与历史 stage 的内层报告属于不同范围。后续适配应通过完整认证的历史数据 fixture 保留原方法及断言，并单独保持当前物理源封口控制。

19 项作业的原 RESULT 报告 9323 文件、600104947 字节且前后未变。本复核读取了原观察者声明，没有再次独立哈希整个输入树。

## 原始证据身份

| 文件相对路径 | 字节 | SHA256 |
|---|---:|---|
| `explicit-projection-selection-v2/RESULT.json` | 576 | `c3bc5a8edc37c705e606be0f6b1b98ec76de912285365587657031403b3b52d9` |
| `explicit-projection-selection-v2/stderr.log` | 6890 | `6bf07d3d52131cbcc4186004d24f5ef34708410e98cb7023446a873319c9f064` |
| `explicit-projection-selection-v2/stdout.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `store-proof-original-controls-v1/RESULT.json` | 524 | `4dabd17f716b04a2cca1658c5daec40487b51b6d49c3b726226c42f4253bc8af` |
| `store-proof-original-controls-v1/stderr.log` | 20783 | `751f0eedf62cf459596f2480fb8036b69f02bb51fb7e30399c9b2492246d541a` |

原作业 ID 分别为 `1a2558d1ff4-e37d-1c288` 与 `1a2558efc1e-e37d-1c2a1`。本说明不覆盖、替换或晋级原失败记录。原 S native 15 块失败仍按先前公开摘要保留；最终 F 的 fresh cold、完整产品及 formal 验收仍待精确身份后的实际执行。
