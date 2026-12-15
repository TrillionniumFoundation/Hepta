# 生产 selected certificate：正式 Formal 终态复核口径

状态：静态解析说明，尚未收到本轮正式运行原件；不作通过结论。适用于随后实际正式 commit 中下列精确代码，运行 head/tree 由 Root 的新原件绑定。

## 已读来源

Hepta .github/workflows/hia-formal.yml：673297c2dd235f079f97841610c6ca6e5c44bdd4。
tools/qualify_hia_selected_formal.py：f0cedc264b087c4e879656996c7e6366bb7757e9。
tools/hia_selected_certificate.py：155aadb3e887e860ee65d1d693267689a4f868ee。
formal/toolchain-lock.json：86c50142561c3ab67dfa69ae051c09bc54649ebb。
formal/selected_u32_bias.core.hepta：1e1e912cb6d4389771cf1881d96380a95edbd580，1017 B，SHA256 e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377。

## 调用与计数

原 workflow 依序调用 selected_formal、register_safety、initialization_prefix 三个 Python qualifier。本说明只覆盖第一个 qualifier 内原有的三次 Lean 调用：一正、两实际 Core 变异。没有新增第四次 Lean 调用。

每份生成 Lean 先保留旧模型、selectedProgram、固定 specification 和旧 selected_program_correct，再拼接精确 Safety/reflection/generic 源以及实际 Core/mapping 的四个新桥。四个固定证明源本身没有 #print；新输出是旧2项加新4项，共6个具名 dependency 记录/调用。三次共18次 dependency 观测、6个不同报告名；不能沿用独立 generic40/41 的分母、四个 mapping 负控或794:2错误位置，也不能加进旧114/正式测试数字。

| Lean 输入 | qualification.json 原结果位置 | 必须观察 |
|---|---|---|
| positive.lean | positive；theorems；certificate_theorems | returncode 精确整数0；旧2项、新4项完整；整个 stdout+stderr 无 error:、无 sorryAx |
| first_add_becomes_sub.lean | negative_mutations 中同名 entry | 实际第一条 int.add.wrap 改 int.sub.wrap 后重新 verify/export；returncode 整数1、含 error:、status rejected_as_expected |
| return_first_argument.lean | negative_mutations 中同名 entry | 实际 ret 改为第一个函数参数后重新 verify/export；同样整数1、含 error:、status rejected_as_expected |

两个 mutation 名必须恰好各一次，不能用旧独立证书负控替换。每次仍是原 _run_lean：60秒 timeout，text=True；原输出门实际为 len(stdout)+len(stderr) <=1048576（字符计数），未新增另一字节监督层。

## 依赖规则与四个桥

旧命名空间 HiaSelectedCore 的2项：
- run_append：负例的完整 axiom 列表必须逐项等于本次 positive。
- selected_program_correct：正例只允许 propext、Quot.sound、Classical.choice；每个实际 Core 负例必须含 sorryAx，且不得出现其他未许可 axiom。

新命名空间 HiaSelectedProgramCertificate 恰好4项：
1. actual_certificate_checked：实际渲染 SSA/Certificate 通过原 checkCertificate 判定。
2. actual_export_matches_certificate：旧 selectedProgram 与 registerProgram actualCertificate 用 rfl 相连。
3. actual_export_matches_ssa：由原 checked_certificate_soundness 连接独立 SSA 与寄存器语义。
4. actual_ssa_meets_fixed_specification：经旧 selected_program_correct 连接固定算术 specification。

正例四项全部只允许原3个标准 axioms；不得出现 sorryAx。每个负例的前3项列表必须逐项等于本次正例，只有第4项允许且必须继承 sorryAx，并保持原3项标准允许集。这不是对整个负运行放开 broken=True。旧 selected_program_correct 和最后一桥是刻意错误 specification 的依赖链；不能将它们的预期 sorryAx 算作正例证明通过。

四个证明源完整 pins：Core 2f8db797ea34f0341c764c94545aee8c35d7413b；Safety b76f2d94d9975dde2449a59d0829628ad1900435；reflection e4fd1a4db19c3c261107a0d60c558a1b48383c0a；generic b5fadb6c34cca2a37515c5195b3c6eea413420ac。输入中均须与 helper 固定长度/SHA一致。实际错误应定位到该次变异 Lean 的旧 fixed-specification theorem；不预设独立 generic 负例的行号。现有产品 parser 仅要求上述错误与依赖条件，不宣称它实现了唯一错误行断言。

## 最小原件与身份接合

读取 $RUNNER_TEMP/hia-selected_formal/ 内10件完整正文：
source.core.hepta、program.core.hepta、positive.lean、instruction-map.json、lean-support-files.json、qualification.json，以及两个 mutation 各自的 .core.hepta 和 .lean。

Lean stdout/stderr/returncode 并非各有独立文件，而是完整嵌在 qualification.json 的 positive 和已接受 negative_mutations entry。逐项以 SHA256(UTF-8(stdout+stderr)) 接合 output_sha256；不能用普通 job 末尾 ok/negative_controls 摘要代替这些原文。

应核：
- 原输入SHA、canonical Core SHA、三个生成 Lean SHA、instruction-map.json 完整SHA与实际正文一致；两 mutation 对应真实输入变异，原算术 specification 保持。
- 映射 ssa_certificate 内 data/original-export/combined-Lean hashes 与实际拼接相连；preparation_only 仍应为 true，它是输入准备标记，实际 kernel 结果由上述4依赖另记。
- source_identity 的15条固定源与本次 head 相符，包括 helper 和3个新增证明源；最终资格代码会再次比较其身份。
- Lean4.19.0 executable SHA必须为92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023。lean-support-files.json 恰有原777个 .olean 加3个共享库身份，其完整SHA与report相连。代码在末尾重新计算并比较source/tool/support，但只保存初始支持清单，不能声称有两份分别保存的前后工具正文。
- qualification schema hepta.hia.selected-formal.v1，ok=true、status=passed；claims、limits、固定spec和2^64输入域均与本次源码一致，两个负例全闭合后才可接受。
- 原 workflow 未给 selected qualifier 传 --clang；其 native 必须是 performed:false、passed:false、refinement_proved:false 的精确三字段对象。本 selected 结果不签发272个native案例；整个 Formal workflow 的其他机器字节步骤另列范围。

若运行失败，按实际保留内容报告部分完成：timeout可能没有 _run_lean 返回结果；未通过依赖检查的负例也可能尚未 append。存在 .lean 文件不证明该次 kernel 已完成。不得用 Source9、CI96 generic40 或旧 Formal 通过补齐缺失原件。

结论边界：新桥将这次实际渲染的 Core→SSA/register 证书、原 selectedProgram 与固定算术spec连接起来；不证明 Python exporter/verifier、全部 Core、LLVM、最终机器码、资源生命周期或整个程序精化。当前只读静态说明，0新测试、Lean、Native、Actions原端点和ref操作。
