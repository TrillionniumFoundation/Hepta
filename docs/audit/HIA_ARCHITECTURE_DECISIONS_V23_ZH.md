# HIA 架构结论与下一阶段验收计划（V23）

**HIA 已有独立的抽象汇编语言、自有直接机器码路径和有限编译器自举；旧 Runtime23aa／Hepta048 配对及 consumer e857 的原普通 CI 已通过。当前新增的 Typed 工作区链仍处于源码、生成物接合和新配对验收阶段，不能据此宣称整个后端、Core、Runtime、全部设备或优化闭环已经完成。** 各项结论应带上源码、profile、目标和原始运行身份；“提交了代码”“生成成功”“测试通过”“在设备执行”分别记账。

状态快照：2026-12-13T08:54:05Z。九路径修复 [c673187](https://github.com/TrillionniumFoundation/Hepta/commit/c6731872ef49825d557d4126a0d04dedd4c7613d)、Runtime 六路径 [fbf1a55](https://github.com/TrillionniumFoundation/hepta-runtime/commit/fbf1a551202bdb0b3270f331b08ff9485e5a64db) 均已实际发布。新43作者派生生成控制器 [ef60d2f](https://github.com/TrillionniumFoundation/Hepta/commit/ef60d2faf2d42a62cbfbba16d088b42dc81ec3c5) 的原运行49088766304/job151000256578仍排队；结果不可预先接受。当前原始证据与机器可读阻塞表见[总审计第22节](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md)和[状态JSON](HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.json)。

## 1. 语言独立性与直接机器码

HIA 可以准确称为面向 agent 的、带类型和显式控制流的抽象汇编语言。它具有自己的表示、整数语义、类型及控制流约束；语言是否独立，不取决于首个编译器用了什么实现语言。已有直接后端能生成机器指令和目标文件，指定路径无需先转成 C/Rust 再调用其编译器。[语言与直接后端范围][architecture]

“抽象汇编”仍需要确定的降级、寄存器／栈安排、调用约定和对象封装。Python 构建驱动、Rust 服务和 HIA 目标代码可以同时存在，须按实际职责说明。有限原生入口不依赖某些宿主语言运行时，也仍依赖它所声明的操作系统、机器、装载和引导条件；不能把六命令入口的性质推广到整个安装产品。

## 2. 自举闭环到了哪一层

原资格中已有 B1＝B2＝B3，以及修改源码后得到另一组稳定产物的证据。这支持固定源码闭包和受支持语言子集的可重复自举，价值明显高于复制既有二进制；它没有证明引导种子绝对正确，也没有完成全部作者工具和服务的迁移。[原自举与所有权边界][bootstrap]

需要分别验收编译器自身、后端、Core、服务调用方、打包安装、升级恢复和规范性作者源。一段由 Python 生成、随后真正以 HIA 机器码运行的组件，可以具有 HIA 执行所有权；其维护权威仍可能属于 Python 生成器。文件后缀、文件数和固定点都不能换算为“整个项目重写完成百分比”。

## 3. 新 agent 从哪里学会使用它

已有 11 项 HIA 工具和版本化目录。新 agent 应先读取当前工具 schema 与 hia_describe 返回的能力、profile、目标和资源引用，再按返回的 URI 阅读语言定义、示例、限制与诊断，最后创建候选、验证和构建。工具名相同不表示各 profile 都支持执行、证明、采用或回滚。[入口与学习边界][agent]

已通过的23aa／048场景保留原资格。新 Typed 路线已有 Hepta 服务／worker 源码及 Runtime 六文件作者稿：默认关闭，七项管理员选择全有或全无，由三个固定原生组件（图准入、对象生成、链接）构建未执行 ELF；evaluate、adopt、rollback 和旧证明扩展均在拒绝范围。当前旧目录不能验证新请求／结果正例，必须接入真实官方新目录及精确安装身份，不能跳过正例或手改目录让测试通过。[Runtime 实际产品][runtime] [目录阻断][catalog]

## 4. Agent 与 NDU 应负责什么优化

Agent 适合提出算法、数据布局、分块与机器计划，NDU 可安排候选搜索、证明顺序、预算和停止条件。后端仍负责确定性翻译；独立检查和实际测量决定是否接受候选。优化由模型提出，不会自动消除规格、验证器或目标实现的错误。

历史上确有新会话 agent 通过工具完成有限数学任务的观察，但不能由此证明它训练时从未接触 HIA，或对任意程序都可靠。保留的64例 NDU 选择器实验中模型调用为0，候选选择相同且 NDU 路径更慢；普通 NDU CI 通过也不等于真实 agent 已产生净优化收益。[Agent 与 NDU 原范围][ndu]

下一阶段应对同一批任务、同等预算比较普通策略和 NDU，记录失败、超时、模型 token、构建、证明、测量及部署成本。目标程序快了多少与获得该产物花了多少成本必须分别报告；未知项继续记为未知。

## 5. 形式化安全、可信计算基与 Rust 的比较

可承诺的是明确语义模型和假设下的具体性质，例如有限函数的结果、规定的内存约束或实际供给字节与 Core 的对应。必须继续串起用户规格、Core、降级、目标对象、链接／ABI、真实加载字节和服务状态；其中一层成功不能代替其他层。[证明与可信基][formal]

现有114项抽象 Lean 定理不能直接变成完整实现精化证明。旧翻译验证的 v1–v7 范围不能转给 Typed v8 跨模块调用；新 v8 leaf 的20项 Source／7项 SMT 定义仍须实际验收。查询文本、hash 和 solver 回执也不能一概称作由独立小 checker 验证的证明证书。

可信基仍包括适用的语义和检查实现、编译／解码／证明工具、链接与装载、OS、硬件和明确外部假设。原生 RX 映射不等于 OS 隔离沙箱。有限 HIA 功能证明可能强于仅编译普通 Rust 对某项业务性质的保证；公平比较须使用相同程序、性质和环境，也允许 Rust 使用验证工具。无条件绝对安全不能成为这一阶段可勾选的成果。

## 6. 相对 Rust／C++ 的性能结论

已有数据支持局部优势和局部劣势，并不支持普遍胜出。历史三内核记录中，leaf v2 的 quad 对两种对照较好；bitmix 对 Rust 较好、对 C++ 较差；affine 没有全面优势，canonical 路径还明显较慢。这些有限、特定源码和 ABI 的观察不能转给当前默认 MCP 或新 Typed 链；其中私有保留原件的复核范围也须继续注明。[性能口径和保留数据][performance]

相同 ISA 上不同语言可以产生相同机器码，因此“每个程序都严格更快”不能由语言身份保证。下一次测量应覆盖循环、内存、调用、向量化、并发和真实应用，使用同语义、同目标、合理优化配置，记录硬件与干扰条件，并把搜索及验证成本纳入收益判断。

## 7. 跨平台和手机支持

历史 Linux x64、Mac ARM64、Android ARM64 的有限标量内核已有真实运行和部分 ABI／加载字节证据。它们支持相应源码、目标和设备上的有限能力，不覆盖完整 App、所有 Core 操作或全部系统接口。[平台矩阵][platform]

当前 consumer e857 普通 CI 全通过，证明其覆盖的消费工具和控制成立；合成22对象 fixture不是新 producer 产物。Host843 仍在 prepare 阶段失败，这一新链没有产出或执行新的22个目标对象。不能把历史手机执行、consumer CI 或修复提交借给新048设备验收。[Consumer 产品][consumer] [Host 原运行][host]

Android 的 Bionic／JNI、应用生命周期、系统权限、GPU／NPU，及 Windows PE、其他 ABI、手机本机编译均需独立接入与验收。x64 主机生成 ARM 对象，也不等于编译器已经在 ARM 手机上原生运行。

## 8. “一套源码”的可实现边界

可共享的是语言语义、算法和满足可移植约束的模块；ISA、ABI、对象格式、OS 接口与驱动应保留明确的目标适配。一份源程序分别生成多个目标产物，与同一份二进制在所有设备直接运行是两种目标。需要用同一语义输入、各目标实际产物和独立预期来检验前者。

全产品自持有还涉及作者工具、安装、并发、取消、持久状态和恢复。现存 Python／Rust 路径应在真实替代调用方通过原契约后再移除。REA 仍为229 OPEN／0 qualified／NOT_REVERIFIED；这描述该迁移账本的资格，并不否定已有有限产品场景的通过，也不能靠改字段关闭。

## 9. 下一阶段按什么证据验收

**第一，取得并接合真实生成物。** de049 的原40作者 metadata 已 PASS，但六份派生文件完整原字节尚未全部取得。保留原运行，恢复所需原件，逐项核目录、schema、HIA 生成源、coverage、support、完整 map 与 tree。读到摘要、通过传输校验和成功生成分别报告，不新增一次无意义的资格运行。[原 metadata][metadata]

**第二，让修复进入新的完整源码身份。** c673 已实际保存九路径修复；它仍是供审阅的源码快照。资源／导入登记和已知 Path→text 边界修复合入后，统一作者集合为43项。须重新以这组明确字节完成原五条官方命令的双轮生成和全源冻结，保留既定工作与清理期限；不能沿用40作者 de049 的结果。1063闭包、38 Core 路径和95 loader ID 等守卫不得被写成测试通过数。[修复快照][repairs]

**第三，完成新的产品和 Runtime 配对。** 在实际新 Hepta 产品、catalog、worker、backend 身份齐全后，复制官方目录原字节，执行原 family／REA 生成、格式化和全源检查，再运行该新源码的完整 CI、真实安装包、worker 与 MCP 控制。Rust 六文件已发布为 fbf1 审阅快照（[skip ci]），完整禁用控制器也已写成；它们仍不能越过目录和身份前置。[Runtime 作者快照][runtime-preview] 必须保留旧23aa结果及各次失败，不把旧八标志场景称为 Typed 联调。此 profile 的交付终点是有完整来源的未执行 ELF；执行能力另立契约。

**第四，单独关闭048新设备链。** 先取得 Host 准备成功和真实同源新对象，再分别验 Mac／Android 的输入、结果、ABI、最终／加载字节及清理。准备失败保持原失败；不以旧对象或 hosted emitter 替代。

**第五，推进一般化与价值验证。** 逐片迁移一般 CFG、内存／资源／效果和作者工具，并补实现级证明联系；最后用代表性任务验证 agent／NDU 的净收益和跨平台性能。每一片均须有源码、原始输出、明确上限、正负例和退出条件。上述是逐项验收顺序；全部目标仍未闭合，已用时以原始时间记录为准。

[architecture]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[bootstrap]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/evidence/a7a68d6-qualification-summary.json
[agent]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[ndu]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[formal]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[performance]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[platform]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/HIA_ARCHITECTURE_AUDIT_20261211_A6095_ZH.md
[runtime]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/23aa91f83e29c2da9f7cf70516b797fdf91fac92
[catalog]: https://github.com/TrillionniumFoundation/Hepta/blob/cd81b3f627a39b91d3c0291a9258683d4521d104/docs/audit/evidence/v22/runtime-typed-catalog-dependency-review.json
[consumer]: https://github.com/TrillionniumFoundation/Hepta/pull/1298
[host]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49079560780
[metadata]: https://github.com/TrillionniumFoundation/Hepta/actions/runs/49079230701
[repairs]: https://github.com/TrillionniumFoundation/Hepta/commit/c6731872ef49825d557d4126a0d04dedd4c7613d
[runtime-preview]: https://github.com/TrillionniumFoundation/hepta-runtime/commit/fbf1a551202bdb0b3270f331b08ff9485e5a64db
