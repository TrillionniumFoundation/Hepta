# 最终同源 native 构建路线

本文件是源码与原工作流的只读执行计划。没有创建新 runner/ref，没有执行新的源码门、HIA 产品或安装 fixture。最终组合的 commit、tree、完整来源图和该源自己的控制结果仍未绑定。

## 已可交接的正常作者修复

LZ 最小候选为 `edc6dd09529e20241b59c21cd8cb195228926c6c`，tree `c6c6b8c1bf5b7fdc3a60fe25d90300d2a6d38f1f`，唯一代码父为 `307db4c5cc79d931f86914a502f2dde0895095b8`。完整树为 11,251 文件、704,727,201 B。它只修改正常 archive 作者、生成的 archive HIA、两份 host 注册，并新增 `tools/hia_cold_archive_lz_branches.py`。

原模块的完整 `main()` 在两个隔离的真实依赖目录中已经分别执行，返回值均为 0。原作者重生 218,095 B 的 `9e25e412…`；候选重生 217,398 B 的 `e1fbdc0e…`；两边 packer 完整保持 21,669 B / `fccd763a…`。这是实际普通模块生成，包含原 4 个 host assembler 命令；没有运行 HIA 原生产品。两处注册是在这次生成之后作出的完整可逆源码变更，不能把该执行描述为整棵 5 路径候选的资格。

完整源码、执行流、capture、源前后图与最终 13,072 B 差分已保存于证据提交 `3cb67c7caba962eba6ccc0384aff8f87448d1072` 的 `docs/audit/evidence/native-archive-lz-branches-38b4/`。该证据提交另以代码候选为父，保管了真实代码对象，没有创建产品分支。

archive HIA 不在 preseed 的原 16 个 HIA 输入中。真实 `build-plan.json` 的第 1 阶段 `orchestration` 读取它及原 packer，发布 `roots/artifact-001-archive`。因此原 61 次 preseed 的工作域不因这个优化扩大；最终 HEAD 仍需自己的真实预种来源记录。

## 工作流选择和自动 CI

当前 307/edc 的 `.github/workflows/hia-core.yml` 为 Git blob `45d25fd20a94e0538355efb956122daf8a18c53e`，369,188 B。它的触发值是 `[push, pull_request, workflow_dispatch]`，没有 push 分支或路径过滤。`source`、`native` 和 `cold-native-transport-candidate` 都没有 job-level `if` 或 `needs`。

**把完整候选推到一个分支就会自动开始 Core 源码、原生及 cold transport 工作；不需要先开 PR。** 官方 API 中 workflow `413220734` 的当前状态也已核实为 `active`，原响应保存在 `CORE_WORKFLOW_STATE.json`。它也会开始 extended variant 和依赖它的两域工作。最终组合若修改该 workflow，须按最终字节再核一次；这里没有声称已经读取尚未冻结的未来版本。

若本次只启动已审的原 61/11 和 7 阶段门，现成路线是两个独立的、各只含 observer 与单分支 push workflow 的 runner tree；真实完整产品分别 checkout 固定 commit。代码 commit 对象本身可以先保存，待明确选择后再移动产品分支。这个安排不删除或弱化产品中的原 CI。

## 原环境和预算

| 部分 | 原配置 |
|---|---|
| Runner | `ubuntu-24.04`；实际可用 CPU 集中选 1 核并记录；nice 10 |
| Python | `3.12.12`；隔离 venv、TMPDIR、产品、观察器与证据目录 |
| 依赖 | `jsonschema==4.26.0`、`setuptools==78.1.1`、`z3-solver==4.15.4.0` |
| 新 preseed | 61 次；每次 30 秒；外层 600 + TERM 3 + KILL 3 秒 |
| 正常准备 | 原 11 次；host 模块各 120 秒、native contract producer 30 秒；另一个 600 + 3 + 3 秒 owner |
| 七阶段构造 | packer 各 30 秒；原 native 180 + cleanup 3 秒；内部 observer 360 秒、外层调用 480 秒 |
| 两模式源导出 | mode 0、1 各 60 秒；外层调用 180 秒 |
| Actions 外层 | 两个 job 各 30 分钟；实际运行 step 分别 25 和 15 分钟 |
| 原件 | 无论成功失败均上传；30 日留存；随后完整读回并永久保管 |

两个正常准备 owner 的完整 1,347 B 代码块已实际取出，全文相等，SHA256 为 `70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259`。它们记录 leader、进程组消失与直接 ECHILD；本计划不把这些字段扩大解释为历史逃逸后代的完整枚举。

## 原输入和实际命令

原 7 根运输 ZIP 已公开在 `a9796f70e97bf96363186886ad62233e89bb18bf` 的 `docs/audit/evidence/current1913-short-arguments-preseed-inputs-38b4/v1/preseed-inputs-v1/original-seven-roots-transport.zip`。完整 325,975 B、Git `6ccdbcba26b6527c4e5d707437167e86371ee3dd`；其中保留真实 2,059 B 原 receipt。完整七件字节可复用作为输入，旧执行资格不随运输转移。原 driver 是 515,477 B、原 owner 是 169,691 B；不能用已有派生产品替代。

下列是原真实 argv 的参数模板，不是已经启动的命令。`FINAL_HEAD` 必须取根实际冻结的组合身份，所有产品路径都是新独占目录。

```text
PYTHON -B -m tools.hia_native_cold_preseed
  --source SOURCE --output PRESEED
  --root-receipt PROJECTED_ORIGINAL_ROOT_RECEIPT

PYTHON -B -m tools.hia_native_cold_prepare
  --source SOURCE --base FINAL_HEAD --preseed PRESEED --output PREPARATION
  --ndu-profile current-composition-ndu-v1
  --source-phase-profile current-source-length-frame-v1
  --qualification-factory-profile current-word-factory-v1

PYTHON -B -m tools.hia_native_cold_construct
  --source SOURCE --head FINAL_HEAD --preparation PREPARATION
  --preseed PRESEED --output BUILD

PYTHON -B -m tools.hia_native_cold_export
  --source SOURCE --build BUILD --preparation PREPARATION --output EXPORT
```

可直接复用的原正常 observer 是 `b6d1ae494c650152c6b71c8c923db63bb1b860d0`，52,011 B，来自实际 run `49527365936` 的 runner `63e3b41204ff3f8f2bd86effbdc607e97db962db`。原构造 observer 是 `9093b3e7390e32f0729b89a249e2f2c643915516`，53,993 B，来自实际 run `49538392332` 的 runner `c76226bf0c7384ac78e6195d4760e391e7bb55ff`。两份 workflow 和全部产品入口的完整 bytes/SHA/Git 在 `PLAN_INPUT_PINS.json` 中。

原 61 个 label、16 个源码 pin、6 个产品名、7 根完整 pin 和 11 个正常 label 全部保留在机器可读计划中。最终来源改变时应绑定实际固定源码和它自己的原件，不能把原 source52 的成功 literal 改成新 HEAD。

## HEAD 与正常生成的边界

当前 canonical selector 明确要求 `preparation.base_commit == current HEAD`，且 `changed_sources`、`changed_development_artifacts` 都为空；bootstrap exporter 还要求实际 owner 派生记录的 `helper_source_head == current HEAD`，以及 construction 的 `source_head == current HEAD`。这是三个实际消费接点，不能只比较最终 HIA 字节相等。

如果第一轮正常 11 步真实产生了合同或其它生成差量，须保留该轮原件并将真实差量冻结为新提交。它仍是原输入 HEAD 的正常作者结果。要经过严格 canonical 同 HEAD 路径，就需要在该生成后提交上取得新的实际 preseed 和无差量正常 preparation。计划没有自动启动第二次运行，也不建议改报告 HEAD、预填合同或借旧结果。若最终源已含全部匹配的真实生成物，正常准备无差量，则可以直接保持同一 HEAD 继续后继。

这与原 raw construct/export 的允许范围不同：原构造观察器已经支持“正常作者输入源 → 真实生成后 successor”的完整关系，并将构造绑定到 successor。其成功本身不证明后面的严格 canonical 同 HEAD 条件已满足。

已有 native source contract 不能由 `generate_hia_selfhost_contract.py` 的 hosted 写入口覆盖；原代码会明确拒绝。新合同必须由正常 preparation 的真实 inventory/contract producer 输出。所有正常生成的实际变化都需保管，不能为了保持预期变化数量而漏报或改回字节。

## 验收与仍待绑定的输入

新 preseed 保留完整源码 bytes/modes、物理图、HEAD/index 的前后核验。正常准备仍逐个捕获所有输入：完整 pin 必须相等；只有原 `physical_identity_required=True` 项要求物理 stamp 相等。preseed 的完整物理图另行保持相等，不能把这两种范围混同。

七阶段仍是当前 7 个阶段、4,751 节点、48 个安装产品；源码仍为闭合的 1,913 域。实际计划和全部产品清单若在最终组合中变化，应先明确审阅真实生成关系，不能用动态长度放宽旧域。构造须保留原 HIATBOK1、HIACOR01、每件完整 bytes/mode、7 份 journal、源码/tool manifests 和原 exec trace。源导出须完整对应实际 HIASXM，不在 export 内混入额外报告。

执行前剩余项是：根最终组合 commit/tree/完整图；该精确源的实际控制原件；针对原 observer 的窄字面与输入差量审阅。其后先取得真实 61/11 原件，核清是否需要生成后 HEAD 的身份收敛，再绑定 7 阶段输入。完整 cold/post/canonical 仍各保留原独立门，旧 180 秒 fullcold 失败不被这些步骤改写。
