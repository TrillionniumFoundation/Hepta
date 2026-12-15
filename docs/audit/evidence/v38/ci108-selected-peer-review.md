# CI108：selected Core → SSA/register certificate → final-image model 独立原件复核

状态：**本次限定原件连接闭合，未发现确认矛盾。** 本结论只覆盖 Hepta `4d3e67afd390eef77a48da6e2dd1428a1def8e0a` 的两个 selected-machine 实际测试，以及同一 Formal 作业的三次 selected Lean 调用。没有重新执行编译器、Lean、Z3 或机器码。

## 固定原件与实际读取范围

- source tree：`5bb692360cf54cb2ae92a19a2b164a2c39e93583`；3446 叶来源图 `8c50e6cd356001cc4533e184d32ce2c45949620c`，953007 B / SHA-256 `83212f1fa629ab1383421d470b0b8e16ba4007769af757ba95869e9fd77fd29a`。
- 原作业：run `49481691356` / job `152326483624`；artifact `16854786001`。
- 原 ZIP：5678443 B / SHA-256 `30b7ed1780a4bfb0ee6dd47e71fa5b1349122a47705b077a1887f51b8ebfd741`。独立核完整归档 SHA 和 1363 个唯一目录项，总解压尺寸 25003356 B。
- 本侧实际完整读取并逐项核 CRC/SHA-256/Git-blob 的范围为 `hia-selected_formal/` 10 件加 `hia-selected-machine-validation/` 48 件，共 **58 件、386159 B**，含 5 个完整二进制数据文件。没有解压或执行它们。
- 58 件逐字等于 Root 已封原文 capsule `1c156c6fb1d80d4591ffdf1cf54a28e87e6ed95c`，435661 B / SHA-256 `88028e34647f801d36487f3e34803844976ba103c18e1fd61777109b297b7598`。本侧先独立读取 ZIP，再读取该 Git capsule 并全字节比较。
- 本侧没有独立读取其余 1305 件正文，也不把 Root 的全部 1363 件 CRC 检查记成本侧执行。没有再次请求或下载 Actions 原件。Lean/Z3/linker 可执行体与 780 个 support 文件的二进制正文不在本次读取范围。

完整 58 项 pin 和机械连接摘要在本次独立 readset capsule `1fcfdb15e0eb05adc25bdaef68521721a1976160`（41263 B / SHA-256 `dea6f8b0e09058a99ceebf71e2b3803bbc53c29305eba497f20f84a12c605e0d`）。它是复核清单与推导结果，原始正文仍引用上面的不可变原件 capsule。

## 1. 同一次实际输入的连接

四份 common 正文在两前缀间逐字相同：`source.core.hepta`、`program.core.hepta`、`instruction-map.json`、`positive.lean`。原始 JSON 和 canonical Core 结构相同；仅序列化排版不同。

| 输入 | 字节 | 实际 SHA-256 |
|---|---:|---|
| 原始 Core | 1017 | `e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377` |
| canonical Core | 745 | `dc4bd02b9ef128369c341128ccf151e2e844ca5a1d4addc9024b605cdc4ff340` |
| instruction map | 3320 | `8ffc7eac8e56491e31764057f5f376bd1bc461e128d8c462e2eb8263c0b33463` |
| combined positive Lean | 37938 | `f57ca60e8e99aeeb64b6510efcf59132b0618b47dc4f83b0fffd60a2a74c3aa2` |
| actual SSA/certificate data | 885 | `dc9a0d5a54cade54cd800fb6f7a50f1db5adb1af516b80719683cd35c7c4d240` |
| 闭合 register certificate | 56 | `099f8cad9a18f21b47b10126c5811ab829e2124e0536e526a4975a3b772f8e54` |

实际程序是 v6、两个 u32 参数、一个无 effects 的 straight-line 函数；四操作依次为 add(left,right)、literal(17)、add(sum,bias)、sub(biased,bias)，返回寄存器 5。独立从 Core 的名字与 mapping 的位置核得封闭数据：

```json
[[["add",0,1],["literal",17],["add",2,3],["sub",4,3]],5]
```

没有从 Lean 文本猜测这份机器查询语义。逐行核实际 Core 操作、参数位置、结果新鲜性、result slot 和 certificate 字节；其 canonical mapping SHA 同 wrapper 回执相同。随后将完整 Lean 输入按实际 Core、固定四个 proof source body 和已审 extension 格式逐字重建，正例及两个实际 Core mutation 都完全相同。这是原件构造一致性检查，不是 Python exporter 的形式化证明。

15 项 selected 来源、16 项 exporter/bridge 来源、50 项 machine 来源与 1 项测试来源均逐 SHA 接到固定 4d3 图；两份 source-before/after 原文完全相同。嵌套 Safe Core 46 项来源也各自接到该图且两例一致。machine 的 `original-files.json` 精确列出其他 47 件，排除它自身，无缺件或额外正文。两请求的 9 份 common input pins 与顶层 qualification 原件一致；负例另以顶层 object/final hash 绑定两份变更产物，未把 common 正例 pin 冒充负例文件。

## 2. 实际 Lean 三调用与新增四桥

实际 `selected_formal/qualification.json` 为 passed/ok。它保留原来的三个调用：positive rc0；`first_add_becomes_sub` 与 `return_first_argument` 各 rc1。三者 stdout、stderr、`SHA256(stdout + stderr)` 和对应完整 Lean/Core 文件均闭合；stderr 均空。

正例实际有 **6 份 dependency 报告**，即原来的 2 项加新增 4 桥：

| 声明 | 正例实际 axioms |
|---|---|
| HiaSelectedCore.run_append | propext |
| HiaSelectedCore.selected_program_correct | propext, Quot.sound |
| actual_certificate_checked | propext |
| actual_export_matches_certificate | propext |
| actual_export_matches_ssa | propext, Classical.choice, Quot.sound |
| actual_ssa_meets_fixed_specification | propext, Classical.choice, Quot.sound |

正例没有 error 或 sorryAx。两个负例的唯一错误均定位自身 Lean 输入的 62:65：分别是 `x - y = x + y` 与 `y = 0#32` 无法成立。实际 canonical Core 也独立核为仅第一个 add 改 sub、或仅 return 改为第一个参数。原 run_append 依赖不变；新增前三桥逐项等正例；只允许最后一桥继承原 fixed-specification 失败的 sorryAx。原 selected_program_correct 同样含该预期 sorryAx。

这不是旧独立 generic40/41 批次，也不把 6 份依赖报告另加进普通 154 个 unittest 数。精确 Lean 4.19.0 binary SHA 接到实际 `formal/toolchain-lock.json`；support manifest 的 777 个 .olean 与 3 个共享库名称精确等于固定 `proof-dependencies.txt` 加原三库。本文只读取这些声明的 hashes；没有重新读取所列工具二进制。

依据：原 `hia-selected_formal/qualification.json`、三份 Lean 和三份 Core；固定 exporter `f0cedc264b087c4e879656996c7e6366bb7757e9`、certificate helper `155aadb3e887e860ee65d1d693267689a4f868ee`。两个 helper 的完整正文和相应 source-map 身份已核。

## 3. 实际产物与六项 SMT

build request 固定 direct `emit_program_machine` 与 `compile_program_machine`，GNU ld 链接、60 秒链接期限、无 machine plan、无 foreign-buffer export、`execute_output=false`。实际两个捕获命令均 `completed / rc0`，完整 stdout/stderr 与长度闭合：版本命令 stdout 281 B，链接命令两流均 0 B；parent-death guard profile 保留。没有把这些 capture 状态写成独立 ECHILD/subreaper 资格。

实际 object 为 1088 B、最终 ELF 为 13728 B、原 object .text 为 293 B，回执状态 `native_emitted_not_executed`。完整文件 hashes 与 build/positive request/validation/original-files 一致；记录的 backend aggregate digest 已保留，但本次不声称重算其全部实现闭包。记录的 linker 为 GNU ld 2.46；Z3 为 4.15.4，binding/library identities 在两例与 checker 字段相同。本次没有读回或执行这些工具的二进制。

| 顺序 | 原始 obligation | 正例实际 | 字节负例实际 |
|---:|---|---|---|
| 1 | caller_contract_nonvacuous | sat | sat |
| 2 | machine_memory_access_bounds | unsat | unsat |
| 3 | sysv_stack_alignment_and_preservation | unsat | unsat |
| 4 | all_inputs_reach_a_terminal_model_outcome | unsat | unsat |
| 5 | core_to_final_image_return_abort_and_caller_bytes | unsat | **sat** |
| 6 | selected_register_certificate_to_final_image | **unsat** | 未到达 |

全部 11 份完整 SMT 文本及 11 份终态 JSON 的 bytes/SHA、query name、expected/result、对应 result-index pins，与 report 中各 row 全字段相同。两例前四份 query 字节相同，第五份真实改变；负例目录没有第六份 query/terminal。Z3 使用进程内 Solver.check，终态是 sat/unsat 的实际返回记录，**不存在被省略的 solver 子进程 rc**。全部 reason_unknown 为 null。

原每例共享 15000 ms 总期限未变；传给正例各 query 的剩余时间为 14968、14966、14965、14964、14964、14963 ms，负例为 14969、14967、14966、14965、14964 ms。它们正且不递增。记录的正例 wrapper 总耗时 0.05574677799999961 s，内层 Safe Core 0.0334877180000035 s；负例内层 Safe Core 0.017256457000002 s。这里没有新的计时，也不把验证耗时当生成代码性能。

正例原五项保持，第六项对实际 register certificate 与从最终 ELF 解码的 machine model 建立等价。固定程序的约束与表达式在原 SMT 文本中可直接检查；外部 requirement 仍是模 2^32 加法。它不是借第一项空前提获得其余 unsat。

## 4. 原字节负对照与反例

本侧完整比较原/负两个 object 和两个 ELF：

- object 仅 file offset 138 改 `01 → 29`；
- 最终 ELF 仅 file offset 4202 改 `01 → 29`；
- 长度完全相同，其他所有字节相同；
- 对应指令由 `48 01 c8` 变为 `48 29 c8`，即本范围 add rax,rcx → sub rax,rcx。

独立读取 ELF64 小端 section headers，object .text 文件起点为 64，最终 .text 起点/虚址为 4128，两者都是 293 B。原 mutation 记录的 text_offset 73 是指令起点，实际 opcode 为 text offset 74；两个 file offsets 正好是各 text 起点 + 74，不能把该字段当成改动字节的直接相对偏移。

object 原 .text 与单独 `program.text.bin` 全字节相同。object 到已链接 .text 的差异严格只在 offsets 196..199 和 272..275，原占位均零；两处 signed displacement 分别 -216/-276，接到原记录的 abort / __hia_native_fn_0 目标 4112/4128。没有调用 disassembler、ELF loader 或目标程序。

负例第五项原始 SAT witness 的 ABI words 为 0 与 1073741824。在模 2^32 算术下，原式返回 1073741824，变更式返回 3221225472；剩余 +17/-17 抵消。精确原 initial_rsp 为十进制字符串 `9223372036854775816`，满足记录的栈范围/对齐前提；保留为字符串避免 JavaScript Number 舍入。反例检查本身是算术核对，未执行机器码。

实际拒绝为 `SafeCoreRejected: core_to_final_image_return_abort_and_caller_bytes: sat`，negative report 的 complete/ok 均 false，claims 为空，selected certificate obligation 为 null。顶层将它记为预期第五项反例，**不声称负例执行或检验了第六项**。

## 5. 可以闭合与仍然不能宣称的范围

同一次原件现在连接了：实际选定 Core → 实际 SSA/register certificate → 原 Lean kernel 的固定算术证明；同一 certificate → 原六项 SMT → 被完整 hash 绑定的最终 ELF 解码模型。输入、工具声明、来源和原始输出的连接已经实际完成，不能再把这两项新 SMT 方法写成未运行。

连接仍依赖已声明的 TCB：Python Core/ELF/x86 模型和 exporter、Z3、Lean kernel/toolchain、合规 SysV caller 与栈、loader 映射/权限、立即绑定且不返回的 abort。该纯 scalar 实例不把其他 memory/resource、ARM、并发、信号、硬件故障或 side-channel 性质一并证明。它没有证明完整 ISA 或整个 Python checker，也没有提供实际机器码速度比较。

尤其保留原 six false flags：`lean_kernel_result_consumed`、`loaded_image_checked`、`native_execution_observed`、`execution_authority`、`complete_isa_refinement_proved`、`python_checker_soundness_proved`。本文独立将同次 Lean 结果连接起来，不改写 wrapper 原来的 consumed=false。证明/验证回执本身不授予加载或运行权限。

原 log `7c70288d7f680e0fa11b514eefb81ae22149b0d4` 的独立日志审阅 `9e9e60248b66064253660165d17cfd3934b13ea7` 已记录 7+114+21+12=154 个实际 unittest 观察、两项新增 SelectedMachineBridgeSmtTests 均 OK。本文补闭原先日志审阅中 pending 的 58 件 artifact 范围，不修改其历史正文，也不把作业内其他 NativeLoaded 步骤归给这两个不执行目标的测试。

## 审阅操作边界

仅 stdlib ZIP 数据读取、V8 字节/文本/JSON 算术与固定 Git blob 读取。无产品 imports、无测试/Lean/SMT/Native 重跑、无新 artifact 下载、无 Actions 原日志端点请求、无 ref 写入。两处本侧审阅 parser 假设（capture 状态 literal 与 capsule indexed-record 结构）按原字段修正；它们不是产品失败，也没有触发任何产品操作。
