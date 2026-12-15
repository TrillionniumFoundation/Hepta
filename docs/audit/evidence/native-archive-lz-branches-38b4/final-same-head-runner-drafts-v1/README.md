# 最终来源 source52 与 normal61/11 草稿

状态：未绑定、未 dispatch。没有运行项目模块、source52、原生产品或安装 fixture。原 construct observer 与 workflow 完整保留且未修改。

## 完整原件与草稿

- `source52-original/`：原 runner `6a481ae730e2a0f674c24c2844640ffa719e82ea` 的两个完整文件。原 observer 为 19,240 B / `9ccba5481b01d5be6d11db9accf3a5a1202b66a8`，workflow 为 2,935 B / `959ef35f04b27fe6e42b7ffa157f70ae9e2713b2`。原实际 run/job 是 `49522808508` / `152466485990`。
- `before/`：原 normal `b6d1ae494c650152c6b71c8c923db63bb1b860d0`、原 construct `9093b3e7390e32f0729b89a249e2f2c643915516` 及各自完整 workflow。
- `source52-after/`：新 source52 两文件草稿。`SOURCE52.diff` 完整正逆相等；9 原函数、2,144 B owner、完整 except/finally 不变。52 方法、0 skip、180+3+3 保留。
- `after/`：新 normal 两文件草稿。`SOURCE.diff` 完整正逆相等；20 原函数中18逐字同，另外2仅把四条 source denominator 语句换成明确冻结槽。两个1,347 B owner、整个5,398 B except/finally逐字不变。61/16/6、11、每次30、host120、producer30、双600+3+3均保留。

两份 workflow 的产品 ref 都是 `UNBOUND_FINAL_PRODUCT_COMMIT`。所有目标来源和新控制原件身份均为 `None`，守卫位于任何输出目录写入、测试和产品动作之前。原7根 transport 完整不变。没有使用环境变量自动选择来源，也没有创建两个预定 runner 分支。

## 原 source52 实际流程

原 workflow checkout 两文件 runner 与精确完整产品，建立产品外 venv/TMPDIR，执行 `observe_current1913.py --audit-root AUDIT --source SOURCE --evidence EVIDENCE`。观察器真实调用 `PYTHON -B tools/run_hia_unittest_gate.py`，传入原9个selector；完整列表仍在 observer 的 `INPUT.test_selectors`。必须真实52/0skip/rc0，且PG/ECHILD、完整source before/after、raw commit、runner before/after、stdout/stderr全部成功。

最终冻结后先明确绑定 source52 的 HEAD、tree、完整文件数/总字节、实际 committed contract 的完整 pin，以及该合同与真实1912 native输入的精确差量列表。旧52的376045B合同和authority/driver/entry三差量不适用于新合成源，不能只改HEAD，也不能用任意数量替代完整差量比较。1913/1912、原 exact authority 与原52协议均保持。

新source52真实原件完整读回后，normal草稿只绑定该新run/job/runner/artifact和同一来源。它保留原52的完整准入，不借旧52成功。pending字段见 `PENDING_BINDINGS.json`。若最终控制协议本身改变，应另审明确reader差量。

normal保持原 fresh61→normal11。若第一次normal产生tracked差量，必须冻结真实生成后来源G；严格canonical需要G自己的source receipt、fresh preseed和无差量normal报告。旧F报告不能重标G。本草稿没有自动重复任何门。

## HEAD具体写入关系

`HEAD_FLOW_REVIEW.json` 与 `HEAD_FLOW_SOURCE_SCAN.json` 完整绑定39来源、819617B。normal主入口对`head`的三次load只在assert的比较/诊断tuple及`report.base_commit`。preseed先完成owner deriver，再将helper_source_head写入外部report。当前HEAD不传给owner policy、native compiler/packer frame或正常生成作者。

当前HEAD具体存在于 `PRESEED/report.json` 的owner来源字段、`PREPARATION/report.json.base_commit`、observer RESULT与raw commit证据。tracked写入读取的是源码字节、相对路径、catalog和metadata。合同frame为metadata+path/hash inventory，没有HEAD字段；预期合同填来源digest时排除合同自身。metadata中的旧revision/commit是固定历史出处，完整保留。

所以所审固定链不存在“仅Git HEAD变化导致tracked HIA/contract再变化”的边。该结论不许可复用旧来源报告，也不替尚未冻结的组合作者作假设；最终改动的作者需再比对。独立owner旁证为 `3db1054b7538b14cb79b5b4973535ac67a44fcf8`。

本地静态检查器的初稿计数错误及原脚本已保留在 `STATIC_FAILURE_*`、`SOURCE52_STATIC_FAILURE_V1.json`、`HEAD_FLOW_STATIC_FAILURE_V1.json`；均在emit新runner或执行产品之前拒绝。最终机械正逆与固定来源读取已通过。
