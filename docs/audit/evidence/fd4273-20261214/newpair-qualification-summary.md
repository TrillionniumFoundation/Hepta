# 新 Hepta/runtime 精确源码配对：原定资格门禁 PASS

[GitHub run 49455054684](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49455054684) 的 attempt 1 已 SUCCESS；终态更新时间为美国东部 2026-12-14 23:05:44 EST。原 artifact 的独立只读复核完成，未发现本轮检查范围内的异常。

## 三份精确身份

| 对象 | commit | tree |
|---|---|---|
| 被测 Hepta | `f9d700967b7e2fdfe20e27c9a84b4d13892f623d` | `b8c630898aeee00372450b132e963ef8bf6bb450` |
| 被测 runtime | `70ff5927b1605cef632ea5c15c2bd6847a2d4886` | `4b1f8793faf5daca5f786f6c40ea04c86e903064` |
| 编排工作流 | `162231c1dda26c5dddf2c0e52f658c06494f83d4` | `b759863a40c6546bd34c95b2c54c36edee041054` |

来源文本记录、stage-outcomes、native报告执行前后快照、GitHub固定提交/tree相互一致。发布的YAML与审阅文件逐字节一致，SHA-256为 `fbbb232be488a1c5934fce52fc4ec464075fc66a8d6cd83963903457a253b736`。

## 原始资格阶段

| 阶段 | 原记录结果 |
|---|---|
| source_controls | SUCCESS；108 tests |
| build | SUCCESS；locked runtime build，运行记录与build digest一致 |
| cold | SUCCESS；11/11，104.889077973秒，保留180秒执行与3秒清理预算 |
| language | SUCCESS；1242/1242检查 |
| typed_installed | SUCCESS；3 tests |
| typed_agent | SUCCESS；3 tests |
| typed_selection | SUCCESS；原graph/object/linker三份manifest及原image绑定 |
| integration | SUCCESS；117/117检查，cleanup_errors为空 |

Cold嵌套原记录5149/5149、38/38阶段PASS。1143份source export原字节共40,836,415 bytes，全部逐项SHA-256匹配，并额外逐项与固定Hepta提交的Git blob身份比较，零差异。独立复核确认cold与language两套B1/B2/B3/M1/M2/M3的image、input、full-output、raw-receipt和request链一致；B链三代相同，M2=M3。

Native阶段耗时1818.811574069秒。原journal保留935组HIA请求/响应（904 completed、31预期rejected）、246组owner请求/响应、27组consumer请求/响应，全部有对应记录；27个transport sessions。Typed原3份manifest和image、27份readback、10份原build文件、4096-byte最终ELF逐项重算一致；原worker输出完整，replay保持原response和owner身份。

## 原artifact与复核文件

- Artifact ID：16841777743；大小151,112,441 bytes；5930 entries。
- ZIP SHA-256：`ed789ae0249f93df65522439a34ddf4d494a2ffe518f075b8eccf3a17b4d443d`，与GitHub登记digest一致。
- 最终Typed ELF SHA-256：`da54767b237828107afb718ecd7ef03ebc891a45eb7f8e2d57cf01be4cb2bd82`。
- 主要复核：`newpair-artifact-verification.json`。
- 源码与GitHub tree比较：`newpair-source-export-github-binding.json`。
- 独立cold/language复核：`pair-49455054684-cold-language-readback.json`。
- 保留的原记录：`newpair-stage-outcomes.original.json`、`newpair-cold-report.original.json`。

## 结论范围

本次闭合的是这对精确源码在原工作流范围内的GitHub托管Linux x86_64资格门禁，包括实际stdio MCP、loopback OpenSSH与选定native生命周期。Typed工作区仍为compile-only；本次没有Typed目标执行或独立机器码证明。ARM场景不等同于手机原生执行资格。

原报告仍明确production_deployed=false、whole_worker_native=false、fresh_model_learning_test=false、net_optimization_benefit_proved=false，worker JSON/journal仍由hosted Python负责。language的10项补充assertions明确additional_native_execution=false，不能累计为新native执行。

Runtime二进制SHA-256 `c2ca5c9ea2ab71a9503964a9b3494632d33da89c7fe1d62667aad96f825cbeb1` 在build记录和实际native测试报告中一致，但原artifact没有保存该runtime二进制原字节，本次没有对它做离线字节重算。这不改变原workflow的PASS条件，也不应被描述为发布包资格。

旧run49418260662继续保持原runtime70ff + Hepta dafd797的失败/HOLD；没有重写历史记录。分析过程中executor重连导致临时下载丢失，随后重新下载的是同一个原artifact，digest完全相同；没有重跑工作流、执行归档程序、修改仓库源码或部署。
