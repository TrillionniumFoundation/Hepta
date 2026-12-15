# HIA：Lean 定理到最终与加载字节的只读链路审计

## 结论与工作范围

HIA 已有真实的形式模型、真实的独立机器码翻译验证器，以及部分入口的实际加载字节绑定。**现有材料不能组成覆盖整个 HIA 语言的、从源字节直到 CPU 执行的端到端 Lean 证明。** 主要缺口是实现与模型之间的精化定理，而不是再增加一个“verified”标签。

本次只读冻结源为 **866adb290d6ccabdec3313cb3f3430ad92e734a2**，树 **aab19b64e1359ff0d25f32a062ed77f3deec60e2**。共读取并复核 49 个相关文件的完整字节、长度、SHA256 与 Git blob；语义检查集中在下述实际函数。完整清单见 SOURCE_PINS.json。这不是重新授予该整仓、后续组合源、机器后端或安装链资格。

本轮没有执行 Lean、仓库测试、HIA、候选机器码、旧失败复现或新的 fixture；没有创建 runner、运行分支或触发 workflow。既有 PID 事实 CI 的读取和公开单列在末节；它与形式证明不是同一证据。

## 1. 七个 Lean 模型到底证明了什么

| 模型 | 当前具名定理数 | 已有数学结论 | 尚未覆盖的实现 |
|---|---:|---|---|
| HiaSelectedCore | 1 | BitVec 32 的 literal/add/sub 寄存器程序及 run_append；程序对应的 selected_program_correct 由独立 qualifier 另行生成 | 真实 JSON/Core 解析器、SSA 导出器、机器码 |
| HiaRegisterSafety | 7 | 选定寄存器程序的良构性、运行总性、寄存器增长、追加死 literal 不改变已有结果 | 生产 verifier、完整优化器、后端 |
| HiaCapabilityRenaming | 31 | 注入重命名、图闭合、类型/来源保持、局部资源库存和有秩无环性 | 块内指令、实际堆、调用、FFI、机器实现 |
| HiaCapabilityLifecycle | 22 | 分配/借用/结束/丢弃的抽象图结构步骤保持闭合、唯一性与有秩性质 | 单凭此模型不证明借用排他性，更不证明真实分配器与内存访问 |
| HiaCapabilityBorrow | 32 | 带显式 BorrowGuard 的轨迹保持兼容性与可访问排他性；子借用使父借用暂停 | 真实指针来源/存活性、生产 checker、硬件与并发 |
| HiaInitializationPrefix | 16 | 连续写入前缀的初始化、完成 fill 的结果独立于原内存、确切边界 | CFG 到该写入序列的对应、有限整数/分配器/原生 lowering |
| HiaNduBudgetErasure | 5 | 有限确定性、非负自然数成本树：逐步预算过滤等价于先求最小成本再过滤；较便宜后缀保持可行性 | 实际 NDU 的模型输入、有限机器整数、缓存状态完整性、测量时间、多目标与随机策略 |

七模型的 **114** 个当前具名定理，与既有原 kernel report 的 114 个输出名字逐一相同。原报告位于 [formal-inventory-report.original.json](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/docs/evidence/hia-architecture-audit-20261210/verifier/formal-inventory-report.original.json)，Git blob **06dac05d86a91edd03a511d604ddcd08a44dc720**：

- 原 positive returncode 为 0，stderr 为空，完整 stdout 摘要复算匹配。
- 七模型全部源 SHA 与本次冻结源相同。
- 原唯一语义负控制 capability_kind_changed 为 returncode 1；目标 kind_preserved 依赖 sorryAx，原流程将其作为拒绝证据，不将其当成正向证明。
- 正向依赖集合为 propext、Quot.sound、Classical.choice；未把这些标准公理依赖隐藏为“零假设”。
- 原报告的整仓 expected_head 是 **421c2ca28c664cedc14fe3b840bedaa29f9d47c8**，不是本次 866 源。因此这里只确认相同模型拥有那份真实历史内核记录，**不宣称本轮重跑，也不转移整仓资格**。

[qualify_hia_formal_inventory.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/tools/qualify_hia_formal_inventory.py) 的 assemble_models 确实固定七文件完整哈希，展开本地 imports，枚举所有定理，再由 qualify 调用固定 Lean 二进制并读取逐定理公理。它同时明确将 python_checker_soundness_proved、isa_elf_abi_implementation_refinement_proved、whole_language_soundness_proved 保持为 false。当前 toolchain-lock 固定 Lean 4.19.0；源锁与内核真实性、宿主正确性仍是外部假设。

### 实际 Core 导入已有做到哪一步

[qualify_hia_selected_formal.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/tools/qualify_hia_selected_formal.py) 的 export_program 并非复制期望答案。它重新 verify_core，限定两 u32 参数、一块直线程序和 const/add.wrap/sub.wrap，把实际 SSA 名字映射为位置寄存器，生成 Lean Program 与逐指令映射，再证明固定外部规格 x+y mod 2^32。其历史 [selected-qualification.json](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/docs/evidence/hia-audit-20261206/formal/raw/selected-qualification.json) 实际 positive rc0，两项改动 Core 的控制均 rc1，native.performed 为 false。

但是，**Python export_program 正确反映真实 Core 语义这一点，没有成为 Lean 定理**。报告也明确 exporter/verifier/native refinement 为 false。哈希绑定证明“这份程序由这份导出器处理”，不证明导出器没有共同语义错误。

此外，旧导入报告里的生产代码已与冻结 866 不同：

| 文件 | 旧报告 SHA256 | 866 SHA256 |
|---|---|---|
| hepta/hia_program.py | 76a222745e13fe29825a661be206243f137ada7b57292b07ab7513a40146fb92 | cde910805097c0d12bd198be5c69d8bbb453185b25f4f476fe063cfd94f8f096 |
| hepta/hia_capability_flow.py | 305b5f747761f72c57dd5ff726ef6ef1350242cbdd5524931b7548eb5d7a5587 | 5c6d46a9a0134208de153ea769b64f126ea734d5ebb0f59becdbf6925fcf3c00 |

导出工具本身和对应 Lean 模型相同，选定原输入的完整 SHA 也相同；这些事实仍不足以把旧导入资格转给新的生产 checker。READBACK.json 保留逐项相同、不同与未读取项，不将未读取记为匹配。

## 2. 从模型到真实字节：逐段存在性与证明边界

| 链段 | 实际实现接点 | 已有对应 | 尚未建立的证明 |
|---|---|---|---|
| 原输入 → 生产 Core | hia_program.verify_program / _verify_program_reference / _decode | 重新解析与检查；手工构造 VerifiedProgram 不能仅凭类型跳过完整复核；部分显式选择可用实际 HIA admission owner | 输入解析、规范化、原生 admission 与 Lean Core 语义的精化 |
| Core 资源检查 → capability 模型 | _verify_function、_BlockCheck.borrow/access/transfer；hia_capability_flow.rename_capabilities | 生产 CFG 检查真实调用重命名；保留父/根/类型/origin，拒绝不一致的前驱状态 | 所有生产操作、返回 loan 与图步骤的一一模拟；真实 heap/provenance |
| Core → emitter → object | emit_program_machine / _emit_program_machine_with_encoding | 重查不可变 Core，选择 lowering/emitter/encoding owner，生成实际 text/object，并检查对象与实现身份 | emitter 的所有输出对 Core 语义保持；HIA 作者到其执行代码的精化 |
| supplied Core + object/final ELF → 独立模型 | validate_safe_core_artifact | 不要求调用 emitter；分别解释 Core 和最终 linked bytes；检查五个明确义务 | 模型、decoder、ELF binder、solver 本身的内核健全性 |
| object → final ELF 的字节/重定位关系 | bind_final_artifact / bind_final_image | 从实际 bytes 读取 section/symbol/relocation，确认完整可执行区、entry、loader 表和选定 abort 调用域 | 通用 linker/loader/ABI 定理；此实现只接受限定 ELF 形状 |
| final ELF → sealed fd → live mapping | bind_loaded_safe_core_artifact / verify_loaded_symbols | 完整 fd bytes、seal、inode、entry offset、完整 RX 覆盖、实际 /proc/self/mem 字节与前后 mapping 对应 | OS、loader、FFI、CPU 以及观察之后任意并发改动的证明 |
| proof → 实际调用 | hia_agent_leaf_execution.execute、hia_agent_selfhost_execution.execute | 显式 profile 下，同 child 先新算独立验证、再 sealed load；核对 image_binding；调用前后检查完整 RX；不把旧 receipt 当 load permit | 不是所有产品入口都自动获得这条链，也没有证明整个宿主调用过程的实现 |

### 生产 checker 与 capability 定理确有工程接点

[hia_capability_flow.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_capability_flow.py) 的说明直接指向 HiaCapabilityRenaming，但同时准确声明这只是关系规格，未证明 Python 解释器或完整指令/LLVM 语义。其 _reference_rename_capabilities 检查内部精确类型、映射注入、根/父随行、本地资源完整保留；显式 native selector 使用独立 owner。

[hia_program.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_program.py) 的 _verify_function 从入口 capability 状态遍历全部块；_BlockCheck 在每条实际指令上更新状态，finish/transfer 检查出口与边，前驱资源状态必须一致。这是可定位的实现基础。Lean 的图定理没有自动证明这组可执行函数，而是为今后逐操作模拟与 CFG 归纳提供了候选不变量。

## 3. Safe Core 的独立机器验证是实物，但有明确接受域

[hia_safe_core.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core.py) 的 validate_safe_core_artifact 使用输入的不可变 object/final bytes，而不是把 producer receipt 或“重生成相等”当成语义证明。主要流程是：

1. verify_program 和 _profile 限定输入域。
2. ELF binder 从 supplied bytes 取得最终机器入口与正文。
3. _Theory.reference 计算 Core 的符号行为；Executor.run 从最终字节独立解码并计算机器行为。
4. 对同一输入、调用者内存与 ABI 假设，检查完整且有序的五义务。
5. 保留每份原始查询与结果；身份变化、未知、超时或未完成不能变成通过。

五义务分别要求：调用者前提存在 SAT 模型；机器内存访问越界 UNSAT；SysV 栈对齐与保存状态违规 UNSAT；所有输入缺少终态 UNSAT；Core 与机器的 return/abort/调用者字节不一致 UNSAT。**非空前提检查是真实存在的**，避免仅在无可行输入的条件下得到空泛结论。

其通用 Safe Core 上限包括一函数、16 块、64 操作、6 个 ABI 参数字、最多一个 borrowed range、无环 CFG；机器正文 64 KiB、模型栈 16 KiB、跨路径 65536 步与 4096 条机器路径。版本 1–6 扩展所选整数操作，但没有变成任意 HIA、任意汇编或任意循环的证明。

[hia_safe_core_x64.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core_x64.py) 的 decode 读取包括不可达区域在内的完整字节，拒绝未审编码；Executor 对所选有限语义求值，未知入口、环或递归被拒绝。源码没有把这套独立 x86 模型冒充经过内核证明的 Intel ISA 实现。

### 原生 HIA decoder/solver 不等于模型已被证明

当前代码确有 HIA-owned 路线：

- _try_native_scalar_artifact 使用 HIA Core/machine projection、五义务 wire 和 HIA CNF solver。
- [hia_safe_core_leaf_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core_leaf_native.py) 的 validate_native_leaf_artifact 明确让 HIA 负责 leaf ELF binding、解码、policy、Core/machine circuits、bit-blast、SAT 与 witness 检查；宿主保留输入 admission、选择、编排和证据保存。
- 该 leaf API 是单独命名的开发接口；其报告明确 installed_native_service_qualified、loaded_bytes_observed、execution_authority_granted 为 false。不能把它等同于上表中 hosted leaf execution 的全部安装/调用资格。

[hia_optimization.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_optimization.py) 的 _native_circuit_result 保留 SAT/UNSAT verdict、原 formula SHA、变量/子句/搜索步数和 solver image 身份。这里没有将一个独立内核检查过的 UNSAT 证明对象串到 Lean 定理；模型和 solver 仍在可信基础内。对 SAT witness 的重算，也不能替代 UNSAT 健全性证明。

### emitter 可以不进入“每个已验产物”的语义可信基础

[build_safe_core](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core.py) 会先产生私有候选，再对实际最终 bytes 做独立验证，成功后发布这些确切 bytes。validate_safe_core_image 另外核对规范重发身份，但把 producer_provenance.semantic_proof 保持为 false。

因此，**对被独立验证器完整接受的那个产物**，可以把 emitter/agent 当作候选生产者：其语义错误应由消费者的独立验证拒绝。这为 AI 自主优化留下了真实位置。尚未推出的结论是“emitter 对所有输入正确”或“所有产品入口都会执行这组验证”。

[hia_program_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_program_native.py) 的普通 build/compile 报告仍把 backend_refinement_proved 和 whole_language_soundness_proved 设为 false。它的 direct-machine API 与 HIA-owned object-ABI 控制层也不是同一个自闭环资格；[hia_core_emitter_native.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_core_emitter_native.py) 明确仍有宿主对象 ABI。

## 4. final 与 loaded bytes 已有强绑定；其语义仍是有条件的

[hia_safe_core_elf.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core_elf.py) 的 binder 检查的是实际 object/final 文件内容，包括完整 text、符号、重定位、动态表、PLT/GOT、entry 和可执行段几何。它接受闭合的所选 ELF 形状，假设 loader 照该合同映射、libc abort 不返回；这不是通用 ELF 或动态链接器证明。

[hia_safe_core_loaded.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_safe_core_loaded.py) 进一步做了文件哈希所不能单独代表的观察：拥有 fd 副本并逐块比较全部 final bytes；由实际函数地址定位 checked entry；核对完整 r-xp 代码范围的 inode/offset；读取本进程 /proc/self/mem 的实际完整代码字节；最后再次检查 mapping。它明确声明自己不调用入口、不执行语义验证、不授予权限。

[leaf execute](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_agent_leaf_execution.py) 和 [selfhost execute](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_agent_selfhost_execution.py) 确实把这些部件串在一起：先 fresh supplied-byte validation，consume 精确 subject；再 sealed image load；比较 binding；有限调用后再次观察。这是具体工程链，不应贬成仅文件哈希。与此同时，源码明示 sequential host、live caller stack、ABI/FFI、kernel/loader 与无并发代码改变等假设。调用前后相等不是对任意恶意宿主、异步信号或物理故障的全时刻不变定理。

[hia_proof_contract.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_proof_contract.py) 会核对 subject/profile/consumer/solver、原查询身份、五义务顺序及期限，区分 proved/refuted/unknown/unsupported，且全局安全与执行权限标志仍为 false。协议中的 proved 必须连同 domain 与 assumptions 阅读，不能单独提升为整个语言安全。

## 5. AArch64 有单独的 object 验证，不可借 x86 loaded 结论补齐

[hia_arm64_object_validation.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_arm64_object_validation.py) 的 _validate 实际比较 supplied object 的 A64 模型与 Core，涵盖非空调用前提、初始化私有栈范围、整数保存状态/SP、恢复 LR 的有限返回，以及完整 x0 与 Core 结果。它限定所选直线 scalar object 与整数操作。

其 scope 明确保留 supplied_object_only=true，同时 final_image_checked、loaded_image_checked、native_execution_observed、whole_isa_proved、whole_abi_proved、lean_kernel_proved=false。Agent adapter [hia_arm64_object_proof.py](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/hepta/hia_arm64_object_proof.py) 的 consume 会核对这些完整限制，不能把原始 scope 扩大。

[AArch64 wide-move proof](https://github.com/TrillionniumFoundation/Hepta/blob/866adb290d6ccabdec3313cb3f3430ad92e734a2/docs/HIA_AARCH64_WIDE_MOVE_PROOF.md) 另有对固定 Python author AST 的 MOVZ/MOVN/MOVK 符号检查。它是更具体的 author→所建指令模型检查，不等于作者到 HIA、HIA 到机器、ELF loader 的证明，也没有独立求解器证书。两个分支各有价值，但都不能自动带来“同一代码在所有手机/平台安全执行”的结论。

## 6. 下一批可实施的证明工作

应先选一个现存且很小的接受域，建立真正可组合的精化，而不是一次声称完成全语言。建议首个对象为既有无调用、无显式堆/栈访问的纯 u8 leaf；它与当前两 u32 参数的 SelectedCore 模型不同，必须新增明确 profile，不能直接挪用旧定理。

| 顺序 | 具体工作与代码接点 | 完成时必须新增的可审证据 |
|---|---|---|
| 1 | 把真实窄 Core 的语法、名字/类型检查与语义定义放入 Lean；针对 export_program 的 SSA→位置寄存器转换给出正式关系。若选择 u8 leaf，显式定义独立 u8 模型与接受域 | 对每个被接受的转换，证明原 Core 求值等于目标 Lean 求值；不仅生成期望等式。将实际输入字节/解析结果/证明对象绑定，并保留 parser 为证明对象或明确剩余假设 |
| 2 | 为所选 leaf 解码器实现独立的形式化 byte→instruction 解析和指令语义；与 _leaf_machine_profile / native policy 的完整正文规则对应 | 精确字节边界、寄存器写域、全 RAX 归一化、RET 条件与 Core 结果的组合定理；明确排除调用/内存/分支，旧通用 profile 不因此扩大 |
| 3 | 形式化 word circuit / bit-blast 的语义保持；solver 输出可独立检查的证明证书，由小型已证明检查器校验 | 证明“证书检查接受 ⇒ 原公式 UNSAT”；formula、certificate、checker 身份完整绑定。保存 query SHA 和 solver verdict 仍不足以替代此项 |
| 4 | 为闭合零导入/零重定位 leaf ELF 先定义 byte-slice、entry、可执行段映射的形式合同，再扩到现有 abort/wrapper/relocation 域 | 证明被验证的 instruction bytes 正是指定 final ELF 的完整可执行范围；loader 实现仍可暂列明确外部假设 |
| 5 | 在资源路线补 _BlockCheck 的每操作模拟，并把 rename/lifecycle/borrow 定理串成生产 CFG 的不变量证明；初始化模型另补真实循环/写入/完成支配关系 | 真实资源类型、origin、根/父、返回 loan、内存初始化与访问之间的对应；不得把图无环性单独称为内存安全 |
| 6 | 对实际 NDU 的成本表达、完整 continuation 状态与缓存键建立到有限非负成本树的精化 | 模型输入与表示边界的定理；预算擦除仅用于满足其前提的域。宏观行为优化的性能仍须独立测量，不能由该定理推出 |
| 7 | 把 profile、source/object/final、证明对象和实际加载观察作为同一不可混用的交付记录，继续保留 fresh validation 与明确执行选择 | 跨层 subject 一致的消费者合同；已执行的独立原件与模型证明分开。对环境/硬件无法消除的假设明确列出 |

步骤 1–4 可以形成一个很小但真实的端到端形式化子集。复杂 heap、FFI、并发、系统调用、调度、异常和资源耗尽随后逐域扩展。即使完成这些工作，结论也应写成“在列出的机器/环境合同下，对该接受域证明哪些性质”；现阶段不支持绝对安全、全语言优于其他语言安全性、或验证器自身无风险的表述。

## 7. 与已存在 PID 事实和入口修复的关系

唯一已存在事实 CI **49515441001 / job 152440771764 / attempt 1** 原终态成功。原 24 字节 [parent-facts.stdout](https://github.com/TrillionniumFoundation/Hepta/blob/e524d1ba1a7f74adcaaf4fe673c94f889490803b/docs/audit/evidence/release-entry-visible-parent-38b4/pid-facts-v1/raw/child/output/parent-facts.stdout) 为 HIAPID01、PID=2、PPID=1；Git blob **c504b2d0008c125937642e2ebbbc82800014c681**，SHA256 **43cafdd02efef007aaffb32e45b6872a61507adfcab004b645c8469da43df126**。完整 14 成员 artifact、原 streams、owner 与两版 reader 已在 evidence commit **e524d1ba1a7f74adcaaf4fe673c94f889490803b** 全文读回。

初版纯数据 reader 误把外层空 stdout 选为事实 payload，末端断言失败；原失败已保存。后继只读取精确 child/output/parent-facts.stdout 并核原件，没有重跑探针。

9e430b0df0fe4de8f4863338e0e844baca50e4fe 的入口修复只允许合法可见 parent PID 1；原 author/HIA 其余字节、PDEATHSIG、父 PID 二次比较、自 PID>=2、原 deadline 与 owner 字段均保留。其正常作者与七源码控制证据在 e1b1495d9ba451bd5ad06f682494af96b189b3e5，已由 root 独立复核。**源码/作者和 PID 事实支持该修复理由；修复后的 native/installed gate 仍未由本线完成。** 原安装 release-build rc65 和旧 UNKNOWN materialization 保持原状态，不能被这份形式链审计覆盖。

## 8. 本次保留文件

- REPORT.md：本报告，含固定源码接点和可实施证明任务。
- SOURCE_PINS.json：49 个完整读取文件的字节数、SHA256、Git blob、固定 commit URL。
- READBACK.json：114 定理名字、公理集合、原 positive 输出摘要、原负控制、历史/当前 source 身份比较。它是纯数据读回记录，不是新的 Lean 或产品运行报告。
- STATUS.json：本轮执行边界与仍未闭合事项。
