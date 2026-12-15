# Slot status 的正常验证入口（尚未触发）

固定 Runtime 候选 `3e4122895bb35f4453707aabde9576728232521a`，固定 Hepta 候选 `a0bc057e1af3625e94988879a1fa98299c7e3b83`。下面是从 Runtime 原 `f9dfe4f...` 工作流完整原件读出的现有门，不是新测试结果。

## Rust 格式与四模式

`rustfmt.toml` 原件 `218e203215e949dd53a7fef74c0bc306914d9e39` 只有 `hard_tabs = true`。候选六个 `.rs` 文件尚未格式化。本地没有可用 rustfmt/cargo；先用原 Rust 1.95.0 标准 formatter 处理固定六文件，保存输入/输出与原 stdout/stderr，然后冻结格式化后继。不可将已知格式差量直接当作格式 PASS。

原 `.github/workflows/hia-native-helper-contract.yml` 为 `a1da71654f78ee9ea75b4975529f3bb3b393e6ec`。它支持 workflow_dispatch；push 仅匹配 `codex/hia-native-helper-runtime-*` 或 `codex/hia-three-loop-*`。PR 改动 `src/mcp/hia_*`、server、config、build/Cargo 或其 workflow 会触发。

原矩阵为 `(default, c703-native-v1) × (all, no-default)`，Ubuntu24.04，每 job 45 分钟。工具链 Rust1.95.0、nextest0.9.137；CARGO_BUILD_JOBS=1、incremental=0。原命令：

```sh
cargo fmt --all -- --check
cargo nextest run --locked --all-targets <原 --all-features 或 --no-default-features> \
  --test-threads 1 --retries 0 --no-fail-fast \
  -E 'test(hia_) | test(native_jobs) | test(native_job_)'
```

该 selector 会接纳本次七个 `slot_*` 方法，因为它们完整测试名位于 hia_contract / hia_provider 模块。测试仅使用原 Rust 数据配置、报告与 owner helper 控制，不创建新安装 fixture。保留原模式 skip 数，不能为得到数字而另挑一组测试或重派同任务。

格式化和必要正常 REA/source-map 投影后，可在不匹配 push 产品门的独立审阅 ref 上用原 workflow_dispatch 运行一次矩阵。当前未建 ref / 未 dispatch。先由 Root 完成完整源码审阅与具体源绑定。

## 正常 PR 的现有门

原 `.github/workflows/ci.yml` `362d59d08f453d487b443438eb4e57e05307228f` 对 main PR 执行 exact-head 与 prospective-merge 两 job，各150分钟。保留 fmt、两种 feature 的 all-targets check/clippy/nextest、threads1/retries0、完整 REA 检查、release 实二进制门。push 的 main/codex/fix/feature 等分支也会触发，故不能用此命名先推草稿再另 dispatch 造成重复。

原 audited workflow `dc93be029411a2880f6aab979e16bd85e9b3961c` 对涉及 src/deploy/相应 tests 的 PR 自动触发，仍固定 Hepta `58062c5f39e73b652f1979e979e4a7908203dcc6`。它包括原 cold/语言/Typed/MCP/lease 路径，外层60分钟，内部原预算不变。旧 pin 的目录是十一工具，不能与本次十二工具 Runtime 直接标成已配对。应先形成真实正常生成的 Hepta 后继，再冻结明确配对；无需新增安装入口 fixture。

## Hepta 正常作者与容量接点

固定候选仍保留原生成 HIA，尚无新工具的 native 映像。原入口是：

```sh
python -B -m tools.generate_hia_agent_native_contract --contract-profile native-c703-v1
python -B -m tools.generate_hia_agent_schema
python -B -m tools.generate_hia_agent_journal
```

Extended 用同一正常 contract wrapper 的 `agent-extended-v1` 显式 profile，在独立绑定源状态执行，不能混用 C703 生成物。schema 正常作者写五个既有文件：`agent_schema.hepta`、`agent_response_schema.hepta`、`agent_verify_response_schema.hepta`、`agent_payload_schema.hepta`、`agent_plan_schema.hepta`；journal 写原 `agent_journal.hepta`。

完整保留每调用的原件、所读取的源身份、实际正常输出和函数/blocks/ops/SSA 数量。渲染成功不等于 native 容量准入；要明确核原128函数/1536 blocks/8192 ops及对应单函数界，不提高它们。shared Extended 分支只新增精确新目录摘要，原 ecba 分支保持，C703 原路径保持。原旧目录传给同作者的输出/原工具角色比较须独立保留，不能借旧 catalog 或既有 HIA 充作新生成结果。

所有原控制和预算以实际原入口为准，待绑定正常源 observer 后执行。本计划不激活任何 workflow，不安装 Worker，不改变 live 部署。
