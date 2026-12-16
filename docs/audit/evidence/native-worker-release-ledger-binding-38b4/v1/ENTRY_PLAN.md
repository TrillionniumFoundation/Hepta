# 原生 Worker release 与私有 ledger 配对修复

## 固定来源与实际结果

本候选为 Hepta `6285ee91b93b9a3db8541ba2e6caa5d8c1fc0c19`，父源 `a8c6883f7411e1854890e3dea0d6655c03b67a22`。完整树 `2c0f9a16fb8e6a3aa1c4fd4ffbc0afa7c47fdd1b`，11,430 个文件、725,849,973 字节，仅 binder、其原测试模块和说明文档三路径变化。SOURCE.diff 与 STATIC.json 保存完整前后身份和原函数/方法保留证据。

一次原 180+3+3 控制实际运行了完整 21 个方法，13 个原方法及 8 个新增方法全部通过，零 skip；外层 366,726,703 ns。执行前后四个实际 Python 输入的字节及物理 map 相同。测试禁止 subprocess.Popen，新配对正例使用原 subject.prepare 的 mock；它检验配置生成、完整 pin、拒绝和发布失败边界，没有执行安装、native policy 或真实 Worker。文档后续补入，不能把四文件控制称为完整 Hepta 树资格。

## 缺口与修复

原 release-only binder 只写 subject/path SHA 对。固定 Runtime 候选 0668fe23408fe7aa1d9260e00337893fa2511906 的选择路径还要求 ledger/path SHA 对，并逐项核 subject、collection、inventory、六字段 authority 和读取/写入策略。本报告引用该候选及其原 618f73 父源的 Rust，不能据此声称当前 main f9dfe4 或旧在线 controller 已运行新配对。

新模式只在三个 ledger 参数同时给出时启用。它复用原 helper 的 Capture、canonical 编码、路径/pin 检查及七模块闭集；读取真实 policy image/source/helper 与全部七个模块，保持完整输入 fd 及物理身份到发布前。原 native subject.prepare 仍负责真实安装 receipt、全部安装成员、只读身份及验证调用；这次数据控制没有替它产生真实资格。

Authority 精确来自 RuntimeConfig 与选定 host/Worker 的 host、ssh_target、remote_state_dir、execution_mode、controller_state_dir、worker_state_root。它以 canonical UTF-8 JSON、无行末 LF 求摘要；helper 配置按原协议保留 LF。没有采用时间戳、文件存在或不同来源的旧摘要替代身份。

输出依次为 0400 subject、0400 ledger config、0600 Runtime config，均不覆盖已有路径并 fsync；最后一步失败可以留下未使用的不可变前件，不能留下指向未发布件的就绪配置。原默认 bind、read_runtime、artifact_roots 及完整 13 方法保持，旧 release-only 分支仍是原中间结果；没有自动初始化或切换 Runtime。

## 既有入口与待取得的真实原件

1. 固定同一 Hepta source、其完整原 cold 结果与实际 B3，依旧由原 cold/release/depot/install 入口取得完整 Worker 安装和原 native 安装 receipt。原 180+3 cold 期限及其 v1/v2 明确域不变。
2. 准备现有 operator Runtime 配置，明确六字段 authority、原 read/write/protected prefix、Worker state 和 artifact roots。准备 canonical ledger-inputs 文档，列真实 policy image/source/helper、七模块的绝对路径和完整 SHA，以及与安装/Worker state 不重叠的 journal_root。
3. 在已有 binder 命令上显式追加以下三项；原 installation/package/原 receipt 与其 SHA/subject/config 输出仍全部必需。

```text
--worker-release-ledger-inputs LEDGER_INPUTS
--worker-release-ledger-inputs-sha256 ACTUAL_INPUTS_SHA256
--worker-release-ledger-output NEW_LEDGER_CONFIG
```

4. 实际完整 helper config 产生后，离线初始化仍由既有 `hia_installed_release_ledger_helper.py --config ... --config-sha256 ... --initialize-offline` 明确执行；本候选没有执行该操作。初始化状态、在途 lease、pending/UNKNOWN 和恢复仍由既有协议判断。
5. 真正集成场景须使用对应 C703 12-tool Runtime build profile 与完全相同 catalogue、subject/ledger 配对。当前普通 hosted Python Worker 集成脚本不能仅靠数量更新冒充该场景。本项后续沿现有完整准入路径接线，不增加被拒的 installed fixture，不绕过 cold。

## 三个 Core 资产的边界

当前 Core frontend/object/linker raw-flat 在新的 toolchain profile 中以 flags=1、0400 发布到 components/current-budgeted-core/。这只证明 toolchain manifest 的安装集合；没有自动进入 HIASET01 Worker release 成员或 Worker 构建消费者。普通 Core compiler 另消费真实 HIANAM/B3 的 COMPONENT_PRODUCTION.json。后续须先落实实际消费者接口和 release 来源，再决定成员接线，不能塞入三个文件就宣布 Worker 支持。

完整源码 pins 见 RUNTIME_SOURCE_PINS.json；所有原 stdout/stderr、结果与 maps 均在 controls-001/。本证据没有新 native、Rust、安装或整链性能结论。
