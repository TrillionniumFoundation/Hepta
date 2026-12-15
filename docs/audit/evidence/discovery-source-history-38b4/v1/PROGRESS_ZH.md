# HIA discovery 当前源码域及最新 main 合源进展

本补充承接已公开的 [V2 discovery 作者与原件](https://github.com/TrillionniumFoundation/Hepta/tree/d5b3d534c9b8c0c0472cad903fbd1f2266b1f0c4/docs/audit/evidence/discovery-build-profiles-38b4/v1)。它固定本次真实源码、成功与失败记录、历史数据关系和独立复审。完整 native 构造、冷启动、安装和运行中 Worker 的资格仍分别验收。

## 已完成的实际改动

新增 `BuildProfilesSourceHistory` 显式源码域，供当前 discovery qualifier 使用。原 32,965 B 的 SourceHistory、四个旧 fixture、反向与正向重放引擎均保持原字节。新入口只改变两行导入；把这两行逆回后，整个原 7,199 B qualifier 完全相同。原测试集合、180 秒组预算、3 秒清理预算、冷启动与安装准入、finally 清理和运行期 fixture guards 都保留。

新域捕获 41 个实际物理文件，分别保存当前字节与历史比较视图。九个完整当前文件都能逆回 native `307db4c5cc79d931f86914a502f2dde0895095b8` 的完整对应文件，也能逆回旧固定控制所需的完整原文件；两个作者中间态另行精确保留。回调必须等于实际文件的完整读取结果，历史字节不能充当物理输入。

普通 CLI 的能力表和原生 standalone 能力表各有真实来源：普通生成捕获 19 个源，standalone 在相同 19 个源上增加实际 stdio 作者，共 20 个。两者的 implementation、hosted CLI 状态和 SIMD 选择描述不同，必须分别核对。

| 最终文件 | 完整 Git blob | 字节 |
| --- | --- | ---: |
| 新源码历史 reader | `e4d0982a8ffdd327bf4444255eddc285520e78eb` | 15,004 |
| 新固定关系 fixture | `e80927b96210501b724dedca1668f3c0f17c9ad0` | 681,006 |
| 十项实际源控制 | `27a0137f7f67519f72a4931b18229c1d89cc37db` | 8,395 |
| 当前 qualifier 入口 | `9d47a7eedbe80700113f6af7748313c91f144785` | 7,277 |

## 实际运行与独立审读

`source-controls-002` 的十项控制全部执行并通过，零跳过，外层实测 8,529,827,554 ns；整个局部源码目录的字节、权限、inode、mtime 和 ctime 在执行前后相同。

功能检查使用真实普通模块导入：普通 CLI 能力表等于固定普通域；正常 discovery 作者输出等于完整 238,581 B HIA、报告和 19 源清单；正常 standalone 作者输出等于完整 271,030 B HIA及 20 源清单。最终作者 `ed9631c64b0ed0d581e94edcd02a2adaa2020ae0` 又实际生成了两个保留输入：v8 的完整 257,672 B/SHA256 `8e14590337e501c2315befe8dea1df9f6e7b02dbda28ca82d54b2f20959ed543`，v9 的完整 267,154 B/SHA256 `63a49512dd1fbb328feac7e301f43b34f6483f85028f0255d4c688116fafc114`，均与原实际结果一致，原 12 源显式历史接口不变。

拒绝检查覆盖实际作者或描述文件变动、历史回调替换物理内容、文件模式漂移、非独立文件、fixture 资格字段被修改、捕获后的历史视图和能力表变化。完整原控制及测试 AST 反演也通过。

独立审读报告是 `df1da3e0663451baf581cc64c1ae7f835d2c8a3e`，14,396 B。审读者没有代跑项目测试；其独立数据读取核对了全部 41 个文件、九条双分支完整逆向/正向关系、native307 的真实全树端点、两个作者中间态和 19/20 源清单，结论仅为固定数据域的源码守卫可继续集成。

## 保留的失败和范围

第一轮 `source-controls-001` 实际是 9 通过、1 失败，外层 4,788,320,700 ns。fixture 作者错误地把 standalone 预期能力表当作普通 CLI oracle；两者本来就有不同入口语义。修复将二者分开冻结，并增加实际 standalone 来源和完整输出核对。第一轮全部输入、stderr、测试结果和完整前后图保留；没有删除失败或放宽断言。

最初单段字节关系生成了 1,101,697 B fixture。随后改为完整不相交的行差分，每条仍交给原引擎验证完整逆向和正向，减少重复数据。其原作者、fixture 和身份记录同样保留。这是数据表达改变，不能赋予语义等价或产品执行资格。

本地目录是部分真实源码材料化，完整产品仍由其 Git 全树定义。其未材料化的原 `tools/hia_cli_fixture_snapshot.py` 及原 custody 依赖必须在最终完整合源中保留；不能为让局部目录执行而做 stub。41 个输入域没有被描述为整个发行包闭包，也没有把磁盘字节绑定描述为任意 Python 运行时代码证明。

## 最新 main 的实际合源

Hepta [PR #1313](https://github.com/TrillionniumFoundation/Hepta/pull/1313) 已通过原四条工作流、六个 job 的全部 268 个步骤并正常合并。实际 main/merge 是 `de567cf3f21b6f80865ee087923d3c24c76a362c`，实际 tree 是 `d9ca535b4f67fd12db748cb4e64285482aaff4c7`，两个父为 `8b635141028a9feca8e5516e7ef1a23fa125e0bb` 和 `d13d5271415bbd6d3ce651b68ed2c82c4ae5b589`。根已重新读取正式 main ref 和 commit。其原数学结果继续绑定 `f15cb510f3a1d741c5f317e5a2cd0836d051b591`，没有改写为新整树证明。

以共同祖先 `29ce89eda8ecfaf914f458db23f361bee2314cf7` 重新比较最新 main 和 native307，全树出现 86 个自动可选项与 25 个冲突，新增的两个冲突来自已合并的文档路径检查修复。现已保留完整 native checker，因为它已支持大小写 HTTP/S 远端引用，并进一步检查 `.py.txt.gz` 等完整本地路径；同时合入 main 新增的两个测试。native 原 21 个方法 AST 全同，main 新增两个方法 AST 全同，最终 23 方法；相关十个原测试实际零跳过通过，218,221,194 ns，四个输入完整物理图前后相同。

这些合源记录只关闭这两处明确冲突。全部包登记、其显式当前 source-history 域、派生合同和最终合源的完整源码门仍在进行。

## 归档机器码优化的独立原件回读

原生 A/B 原 run [49588145136](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49588145136) 已完成 47 次实际编译和十项控制。根又独立读取了完整 ZIP 的 189 成员、173 个 gzip 对象、356 个捕获事件和 27,033,914 B 原始对象数据，核对归档内完整原始记录、物理/逻辑 journal、归档、成员内容、64/128 B receipt 和完整源码前后图。

| 原计划 | 旧归档调用 | 新归档调用 | 单次变化 |
| --- | ---: | ---: | ---: |
| 161 节点边界计划 | 7.482774 ms | 7.154472 ms | 降低约 4.39% |
| 8,192 节点小记录计划 | 129.821516 ms | 122.660533 ms | 降低约 5.52% |

边界计划的 driver 同时从 21.639432 ms 增至 27.973434 ms；不能把单次 archive 变化当成整个流水线的稳定收益。两条计划顺序相反，但还不是统计充分的基准。原实际源是 `aa91273099b1b7e4b358d7e4e19bb2b3263753d3`，候选作者基于307；该组件成功没有授予新的完整合源冷启动资格。

正常 archive 作者完整 main 也已实际分别执行，生成旧/新 HIA 和逐字相同的 packer。最小五路径代码候选为 `edc6dd09529e20241b59c21cd8cb195228926c6c`，唯一新增路径是 LZ helper。它由[完整原件与代码保管提交](https://github.com/TrillionniumFoundation/Hepta/commit/3cb67c7caba962eba6ccc0384aff8f87448d1072)保留。

## 接着推进的实际链

先合并源码登记、当前包输入域、discovery、LZ 和 main 已接受改动，取得唯一实际 commit/tree，再取得该源自己的原 61 次 preseed、11 次正常 preparation 和七阶段构造结果。原预算保持：两个独立 600+3+3 秒 owner、每次 preseed 30 秒、正常 host 模块 120 秒、native producer 30 秒，七阶段 native 180+3 秒。

严格 canonical 要求 preseed 的 helper_source_head、preparation 的 base_commit、construction 的 source_head 都等于最终 HEAD，且 preparation 的两个 changed 清单为空。若正常作者产生真实派生差量，必须先保存、提交，再取得生成后 HEAD 自己的真实来源记录。不能把旧成功结果改个 HEAD，也不能用 hosted writer 覆盖明确拒绝覆盖的 native contract。

原 180 秒完整 cold 失败、独立安装重建 rc65、默认 Worker/MCP 接入、持久化退役、HIA 作者语义修改闭环、完整 Core/ISA 证明与真实平台验收仍各有独立出口。这个补充没有将这些尚缺的证据标成成功。
