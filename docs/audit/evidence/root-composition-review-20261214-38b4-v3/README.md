# 本轮源码组合与原始记录

本目录保管真实的源码整合工作及结果，不授予完整产品资格。

- `source-drafts/`：八份根审阅草稿，包括固定原生入口、1,909 路径 authority、完整 manifest 并集和当前接口文档。它们仍需完整组合及正常生成。
- `normal-catalog-generation-v1/`：两套固定 profile 的真实正常生成结果、schema 检查及原日志；112/252 是设计契约检查，不能代替实现。
- `clean-source-inputs/`：44 份原始文本合并候选的完整压缩包和逐成员回读，34 份 Python 仅作 AST 解析；生成出的 HIA 仍须由正常作者工具重新生成。
- `b9-cost-profile-v1/`：唯一 60 秒只读诊断，59 秒采样检查点；原 pstats 完整保留，projection 明确是派生数据。没有重跑旧 B9，没有 ordinary 或原生调用。
- `PROGRESS.json`：精确来源、历史失败及当前未闭合项。Runtime 新整合 8b6 已完成自身 104+29 源码测试及格式/映射检查；9224 四模式结果仍归原提交。

当前完整结论见[中文审计](../../HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md)和[闭环计划](../../plans/CORE_CLOSURE_PLAN_C703_38B4.md)。旧记录在不可变提交 `bfec7a859319aa30e10a2f29dcb12dd43ff8524b`、`bfac97c938198214162c07be62c1a1393e36268f` 保留；未通过项不会用旧组件资格替换。
