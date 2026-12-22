# HIA 最终精化分区：隔离源码与有限工程资格

## 当前结论

已准备可审源码，并完成唯一一次轻量工程检查：23 个测试函数全部通过。新增有限枚举检查执行 93 次，覆盖 5,952 个枚举赋值行；六组公式对照共 384 个逐赋值比较。七个已有 observability 回归控制也在这 23 个函数中。实际 Z3、编译器、native、VM、神经模型调用均为 0；未安装 live checker，未重跑或改写三个旧 UNKNOWN。

唯一工程事件协议 SHA256：`74c528c344b8bf6aa2224e38b0f54fb3300bac776d899f297cff34a2fa35ec17`。终末 exit 0，fsync 后 CPU 0.573910169 秒、wall 0.5745031590013241 秒，峰值 RSS 25,252 KiB。测试结果 SHA256：`4a306b381af4f1d32861ffa6c1aaf3fe656623264f282bab93e15f50bacbf68b`。

这说明源码分区和控制流在冻结夹具中符合预期，尚未证明任何实际 ELF 或风险算子，也没有 SMT 性能改善实证。

## 基线身份与入口

实际重新读取的 Hepta main 为 `20c9403d03b2599699b7a1157d0d7ffb6417ed5d`；`hepta/hia_safe_core.py` Git blob `570d621f1a06bd70e8652491d6f5974791f669dc`，54027 B、SHA256 `b7b107bc1ae0d90d1ced3c7ff1f50cc79200863f0ec27ed3edbd6172c977508e`。未发现该当前入口已有最终义务分区。它已经包含前次观测性补丁，与旧风险事件的历史 live checker 身份不同。

拟议源码位于 `proposed/hepta/hia_safe_core.py` 与 `proposed/hepta/hia_safe_core_partitions.py`；测试为 `proposed/tests/test_hia_safe_core_partitions.py`。新策略仅在 Python API 显式传入 `final_refinement_strategy="terminal-cross-product.v1"` 时启用。默认 `None` 仍走原五个合并查询。没有新增 MCP、CLI、catalog/profile 路由，没有部署或替换正式工具。

新 helper 加入 checker 源码身份清单；策略名称及限制进入 subject/checker/最终义务记录。不得复用旧 checker 的 source identity 来解释新策略结果。

## 不变的证明合同

原五项顶层义务名称、期望值和公式清单 AST 均逐项相同：非空 caller 合同、机器内存边界、SysV 保存/对齐、两模型全输入终点覆盖、Core→机器的返回/abort/全部 caller bytes 精化。原 `_Theory` 完整 AST 相同，含任意 BV64 ABI 原字与 u32 归一化；原 x86 Executor 源码未改。没有假设输入高 32 位为零，没有只验证合法业务输入。

前四义务仍先完整执行。机器 faults 与 ABI faults 没有转移到 Core guard 下面，也没有从分区中过滤。原第五义务仍保留为同名父记录，只有它的证明策略变为下述子义务的合取。

## 分区构造

从真实 Core terminal outcomes 和真实 machine terminal outcomes 两份清单生成完整笛卡尔积。每格 guard 是 `Core_i.path AND machine_j.path`，包含返回和 abort；不接受调用者自带 predicate，不按样例、简化结果或“不可达”启发式删格。

独立求解三项结构义务：生成的格子联合覆盖全部 caller 合同域；Core guards 在该域两两不交；machine guards 在该域两两不交。之后每个格子求解其 guard 下的 abort 种类差异、非 abort 的完整返回字差异、整个 caller memory array 差异。包括 abort 前已写入的 bytes。若两个模型的 guard 不能独立证明互斥，新策略拒绝，即便旧 priority merge 可能仍可验证；不把该拒绝误称为已发现实际参数错误。

每个新 query 沿用同一 `t.deadline`。模型构造、分区构造、结构证明、所有格子、保留证据和最终身份检查共享原最大 60 秒，不是每格 60 秒。仍在 solver 返回后记录 reason/实际 timeout，再执行原 deadline 成功门。任何 UNKNOWN、反例、晚到 UNSAT、身份变化、预算耗尽都不能 PASS。

## 新的明确限额

可选分区策略分别限制 Core terminal paths≤32、machine terminal paths≤32，完整乘积≤256。超界返回明确 unsupported；不截断清单或扩大原模型语言。普通五义务最多 4+3+256=263 次 solver 查询；原 static-startup 扩展如显式选用，其四项额外义务仍保留、仍共享同一总预算。每查询原 16 MiB 限额不变；新策略另加所有查询累计 64 MiB 证据上限，在写入前检查。不存在按分区申请新 deadline 的路径。

更小查询也可能总开销更高，不能凭分区结构承诺解决原 60 秒瓶颈。只有冻结实际 Core/ELF、当前完整 checker/solver 身份、同总预算的独立新资格事件，才能判断该策略是否有帮助。

## 检查范围

小位宽独立 oracle 逐赋值计算原 priority-merge 可观察量，与分区违反公式比较；原始域为 6 位，值用 3 位归一化，故包含高位不为零的反例。覆盖正常返回、abort、返回不符、机器多 abort、全部 caller memory 和 abort 前写入差异。其数学结构由 `MATHEMATICAL_EQUIVALENCE.md` 给出；384 个有限检查不是任意 BV64 的替代证明。

控制流检查覆盖默认五查询不变、两模型缺覆盖、两模型 guard 重叠、机器内存/ABI 故障先拒绝、任意高位差异、UNKNOWN 及其落盘原因、晚到 UNSAT、分区构造超时、两侧/乘积上限和累计 query 字节帽。测试中的 `smt_validated` 是 mocked validator 的控制输出，报告明确不把它称为真实 SMT 通过。

## 待 root 审阅后的最小后续

先审核完整 source diff、原五公式/ABI/截止时间不变的静态证据和本次测试原字。实际 Z3/ELF 新资格尚未授权和执行。后续如开展，需新完整 source identity 和独立事件，保留旧三个 UNKNOWN；不安装 live、不放宽时间或证明门，不把工程通过当模型质量接纳。
