# MCP 工具合同发现修复（独立第二阶段）

## 结论与边界

此候选修复基于 `7731beccacec3d9b0b5c8bb8b6fc5196bef3e49e`。它让客户端通过现有 `hia_describe`／`hia_read` 取得完整工具 JSON schema，以及三类可绑定真实返回引用的 verify 请求模板。

本地最终快照 **103/103 通过，0 failure、0 error、0 skip**，耗时 217.238 秒，六个绑定源文件在运行前后哈希一致。包括原 91 项 ordinary-domain 回归、4 项新增发现测试、8 项源身份合同测试（其中含仓库原有的 bounded cold-rebuild regression）。这不是 live MCP 升级，也不替代 release 的 selected-owner／matching-source qualification。

先前 `mcp-cold-onboarding` 已封存。本文及本阶段后来读到的源码、schema、测试结果都不回填到那个实验。native 候选 `b87fb64a1997fab0926e020b2c122f5ad0aabdfb` 未被修改。

## 原因与最小修改

服务端的精确合同早已存在于 `docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json`，由 `tools/generate_hia_agent_native_contract.py` 生成，并由 `hepta/hia_agent_contract.py` 及 `HIAAgentService.call` 检查。本会话连接器注册表却把 verify 参数呈现为 `unknown & unknown & unknown`。这说明客户端可见投影不够完整，不能据此声称服务端没有 schema。

修复保持 catalog 原字节及其校验规则不变：

- manifest 新增 `resources.tool_catalog`；其 retained artifact 的 SHA-256 等于 `catalog_sha256`。构造服务时如再次读取的字节发生变化，会拒绝发布。
- manifest 的冷启动说明优先指向完整 `inputSchema`／`outputSchema`；原始 `oneOf`、`allOf`、条件、界限和闭合对象规则全部保留。
- 新增 `resources.verification_examples`，也由 examples section 返回。三个模板为 `canonical_lowering`、`core_equivalence`、`emitted_native`。
- 模板用明显的 `unissued-example-*` 占位引用，逐项列出 JSON-pointer 绑定来源；profile 与 catalog 引用来自当次实际发现。每个模板在发布前按原始 server inputSchema 校验。
- 文档说明如何分页读完整 catalog、核对摘要、替换真实引用，以及为何合法请求形状不等于证明或执行授权。

canonical 模板明确展示当前 whole-Core canonical refinement 会返回 unsupported；Core 等价需要非空 baseline；native 模板绑定同一次实际构建的 native artifact 与 build receipt。没有改工具验证允许集、放宽条件、增加自动修复或编造证明响应。

## 实际测试证据

[local-domain-report.json](local-domain-report.json) 记录 103 项最终结果、模块计数、UTC 边界和源码哈希；[local-domain-tests.txt](local-domain-tests.txt) 是完整 unittest 日志。

[local-discovery-trace.json](local-discovery-trace.json) 保留新 fixture 的实际 service.call 请求与响应。客户端 bootstrap 只知道 describe/read 的入口形状，然后：

1. 分页取回完整 catalog，核对实际 bytes 与 catalog SHA-256，检查所有工具的 input/output schemas。
2. 取回三个 verify 模板；对缺 baseline、缺 build receipt、错误 subject 和未知字段分别确认原 schema 与服务端都拒绝。
3. 绑定本地真实 context 和三个候选，检查 canonical admission proved／canonical refinement unsupported、不同 Core 的有限域等价 proved、错误 Core 的等价 refuted。
4. 生成实际 shared ELF，并取得 encoding_check proved 与 independent_safe_core_machine_validation proved，检查它们保留范围和未证明义务。

新增 fixture 使用发现资源中的中性 u8 identity 程序、语义相同的不同模块，以及返回 0 的错误程序；它没有重跑原冷入门的 affine 实验，也未调用 evaluate／adopt／rollback。原 91 项已有的 lifecycle 测试会在自己的本地隔离 store 中测试 adoption／rollback；本阶段不访问任何 live worker 或生产 slot。

## 保留失败与合同更新

第一次原 91 项运行有一个真实 error：source-bound discovery 正确拒绝旧的 `HIA_SELFHOST_CORE_SUPPORT.json`。完整结果保留在 [domain-91-before-contract-update.txt](domain-91-before-contract-update.txt)，不是隐去后改成通过。

随后将新测试登记到现有 `SOURCE_FILES`，用原生成器刷新支持声明，源文件数 918→919。声明的 profile／支持范围未扩张，只更新本次实际源身份；最终 103 项在该快照上通过。catalog SHA-256 仍为：

```text
6ec74dddbffeef5270c5eebb0638c87a8f7a540f8f38b8703ef8e471af582393
```

本地执行器曾离线，旧 /tmp checkout 丢失；该时点没有测试成功结论。修改从会话保留的文本恢复到新建的独立 checkout 后才产生上述测试。首次 GitHub blob 封存收到明确 API 403 配额错误，未成功，并按协调要求停止重试。

## 复现

使用 Linux x86-64、GNU ld、jsonschema 和已有固定验证依赖 `z3-solver==4.15.4.0`。保留已提交的报告，把复现脚本复制到同级的新证据目录后执行：

```sh
mkdir docs/evidence/hia-audit-20261206/mcp-discovery-fix-rerun
cp docs/evidence/hia-audit-20261206/mcp-discovery-fix/reproduce.py docs/evidence/hia-audit-20261206/mcp-discovery-fix-rerun/reproduce.py
python -B docs/evidence/hia-audit-20261206/mcp-discovery-fix-rerun/reproduce.py
```

脚本拒绝覆盖既存报告。它保留普通 domain 和发现 fixture 的结果，不启用 selected native wire owner，也不部署 live 服务。证据中的时间仅为测试耗时；没有性能收益、模型生产率、NDU 或未知外部成本为零的主张。
