# Runtime typed-v3：两种配置的 19 项 Rust 契约组件

## 当前实物与范围

本协议使用已经实际完成的纯来源准备：Desktop 作业 `1a25a5e4b26-e37d-2262a`，96.12673407187685 秒，小于原准备上限 1200 秒。完整 RESULT 为 49,504 字节，SHA256 `e3be6caa1393ad5fb1ee371f0ca2a31737c4a150406b7d1da0f19a64a3536bf5`。13 条命令及两次末端 owner 均成功，旧、新完整来源复读相同，新文件 inode 与旧源分离。

新源码目录是 `/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign/runtime-mcp-typed-v3-contract-preparation-v2/source`。它仍保留真实 HEAD `767f97a6d224611545b3e0f41c379ad326c5916a`、base tree `4e4ba027318c86545daaaacf4bb9aad1c8da5b0c` 和唯一父 `73d66a1dfc2d38d0a865e1f40544bdaa9ab9f5c1`。Git index 只有四项固定变更，其完整 overlay tree 为 `c85b2c03aa7399d742e5a60f82d8ab376f0ff32c`。这是带明确修改的组件输入，不是新建的干净提交。

完整来源为 30,976 个文件、1,222,403,170 字节；实际 SOURCE-INPUTS 前后均为 12,832,023 字节，SHA256 `d7116a66b51401b64ce2fdf39306a5a97fca73a70bc18759d63666c7abfc247d`。本 owner 将亲自全量读取这些 bytes、Git blob、mode、物理身份，并重构完整 overlay tree。

四项修改是完整 catalog、新 catalog 对应的部署合同、两个 Rust tool description 和契约测试文件。工具仍为 11 个、输入输出 schema 仍为 22 个。原 16 项方法保留；其中两项预期 catalog/digest 更新到真实的新目录字节，另新增三项 typed-v3 接受/拒绝及发现读取边界控制。原控制断言没有被删除。

两个 Hepta tuple 保持原 F5 引用。现有 native 来源关系和旧 reader 尚未为这些 catalog 改动建立完整匹配后继。因此本组件即使通过，也只取得明确的 Rust 契约结果，不取得原600、原release、whole-source/native、Worker或外部 MCP 资格，不得把它称为已验证新 source/cold pair。

## 实际计划命令

工具复用此前实际安装的 Cargo/Rustc 1.95.0 与 cargo-nextest 0.9.137；不执行安装。Rustup 不自动安装、Cargo locked/offline；使用原 8 个编译任务、CPU200 与 4GiB 上限。每个配置有独立的新 target 子目录，两个配置不会借用旧 release target。短 TMPDIR 是新的私有 `/tmp/hia-mcp19-96e358-v1`。

每种配置先执行完整 nextest JSON collection，再执行实际运行：

```text
cargo +1.95.0 nextest list --locked --offline --all-targets <feature-mode>
  -E test(::hia_contract::tests::) --message-format json
cargo +1.95.0 nextest run --locked --offline --all-targets <feature-mode>
  -E test(::hia_contract::tests::) --test-threads 1 --retries 0
  --no-fail-fast --no-tests fail --status-level pass --final-status-level fail
```

`<feature-mode>` 先为 `--all-features`，随后为 `--no-default-features`。固定请求只运行一次。任何失败停止后续产品阶段，保留已经执行和未启动的真实状态；不会通过重试寻找成功结果。

这是 19 个 distinct 方法、计划 38 次实际执行。collection 的所有 matched IDs 必须恰为固定 19 项，不能缺项、多项、重复、ignored，不能从另一源码或 target 引入 binary。complete list 的其余方法按实际 filter/ignored 数量记录；不宣称整个仓库零 skip。运行日志必须给出 19 个唯一 PASS，实际 binary ID、完整方法 ID、1..19 位置和共同分母都要与 collection 相符。实际执行顺序可以与源码声明顺序不同，完整实际顺序会保留。

## 时限与来源收尾

新组件上限为 1800 秒，覆盖首次完整来源检查、版本观察、两次 collection/build、两次运行以及成功所需末端来源/工具复读。它不是原600或release5400的扩容。失败之后只允许同一次、最多300秒的收尾取证；这段时间不能把失败升格。h supervisor 为2130秒。

使用原 7896 字节 WorkflowProcessOwner（SHA256 `62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f`）。每条子命令完整收回，最后先回收、再作 Git 语义检查、再回收 Git 子进程、再全量读取 source 和已绑定输入，末端仍必须 ECHILD、无 live kill、无遗留、无超期。它是普通 Linux 子进程归属机制，不声称绝对安全隔离。

Git index 的原始物理记录仅供观察：合法的 index 刷新不会被冒充源码变更。真正绑定的是完整 staged path/mode/blob 域、实际 raw commit/HEAD/tree、四项固定差异，以及文件 bytes/mode/物理身份。HEAD、config、alternates 等实际输入仍全字节/物理封口；不写旧源，不创建提交或移动 ref。

来源、配置和证据读取保留原 `read_regular` 的 nofollow/nonblock、普通文件、单链接、FD/path 前后身份、完整hash与deadline。专用 `tool_file` 仅观察实际安装的 ELF 和本次生成测试 ELF，允许正常工具安装硬链接并记录 nlink；它不用于源码、配置、authority或receipt，不把这种有限工具观察称为完整 OS、stdlib、Cargo registry或动态库环境证明。

## 本地观察器控制与尚未执行的工作

本地新观察器的 20 项纯数据控制已经通过，完整日志另存。它们检查 collection/log 欺骗、错误分母、缺失/重复/失败方法、未知过滤状态、错binary、源reader硬链接/FIFO拒绝及过期deadline，不运行 Cargo、Rust测试、HIA或MCP。它们不计入计划中的38次 Rust 实际执行。

外部 MCP stdio/HTTP 协议、真实 Worker、matching1918 freshcold、完整新 native/source关系都仍是独立前置/门禁。后续只有实际完成的 Worker 才能用于真实传输验证。typed-v4/v5 和资源/返回借用不会通过本v3枚举自动得到接受；既有 discovery 73,728 字节上限不改。

## 完整请求输入

固定请求直接绑定本 owner 全 SHA256；owner 内固定实际准备 RESULT、12.8MB SOURCE-INPUTS-AFTER、原过程 owner、四完整修改正文 pins、两个未改 tuple pins、原 Python ELF SHA256、完整source目录以及旧工具安装绝对路径。完整运行报告会记录实际 Cargo/Rustc/nextest版本和有限实际 ELF/config/seal。任何无法核验的前置都直接失败，不通过 ambient Worker/native选择补齐。
