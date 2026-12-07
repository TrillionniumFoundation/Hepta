# MCP discovery 候选独立复核

结论：**在声明的本地 discovery 范围内 PASS，未发现本候选的新缺陷。**

审查提交 `b01c3587d94d6d5383b11e138d0761c114bfb9bc`，父提交 `7731beccacec3d9b0b5c8bb8b6fc5196bef3e49e`。本次只读代码和已有证据，没有重跑测试套件、调用 GitHub API 或访问 live MCP；没有修改候选仓库。

## 独立核对

- 从封存 trace 重新拼接每个 artifact，验证请求 cursor 连续、末页为 null、完整 SHA-256 一致。catalog 为 226963 B：分页用例 28 页，另外两条发现路径各 4 页；字节完全等于原 catalog。
- catalog 和服务端 validator 与父提交字节相同。三个模板在发布前使用原始 inputSchema 校验；profile/catalog 引用与对应 manifest 一致。
- 支持契约的 919 项 source pin 全部匹配当前文件，并精确匹配 `SOURCE_FILES` 与 `hepta/**/*.py` 的并集。契约不哈希自身；去掉 source-identity 文件表后，其余 metadata 与父提交相同。
- AST 定位后逐字比较：仅 `_profiles`、`_hia_describe` 和新增 `_verification_examples` 改变。核心 verify、receipt 消费、replay、subject/build/context/profile 检查与普通调用路径没有变化。
- manifest 最后生成；examples 只引用已经保留的 catalog 和 profiles，没有回指 manifest 或自身。发布前 catalog 摘要变化由 `E_HIA_CATALOG_STALE` 拒绝。
- examples 保留为 `discovery`，proof 消费仍要求 `verification-receipt`。占位身份没有变成 issued reference，模板没有取得执行权限。
- 六个报告绑定源文件的 before/after/current SHA 一致。trace/log 摘要与报告一致；原日志记录 103 项通过，217.237 秒，报告总观测时间 217.238041969 秒。该结果是已有执行记录，并非此次重新运行。

`REVIEW.json` 保留完整复核结论、来源路径、摘要、分页核对、原 trace 中的实际 claim/status/checker method，以及未证明义务 ID。

## 资格边界

已有 local service trace 显示：canonical admission 为 proved、canonical refinement 为 unsupported；有限域等价有 proved/refuted 对照；实际 shared artifact 的 encoding check 与 independent Safe Core refinement 分别返回 proved。所有 proof result 的全局安全和执行授权标记仍为 false。

此复核不等于 live MCP 升级、selected native owner 资格、新模型冷学习复验、整套 cold delivery 或绝对安全证明。后续冷学习实验应独立标注其环境和实际可见资源，不回填为既有实验的结果。
