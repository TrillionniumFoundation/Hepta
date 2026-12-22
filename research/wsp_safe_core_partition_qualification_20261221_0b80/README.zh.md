# HIA 终点分区精化：原 odd-v3 二进制的完整 SMT 资格

## 本次完成了什么

同一份已保存的 odd-v3 Core、ELF object 和最终 shared image，在单独固定身份的新 checker 下完成了全输入精化证明。原五项义务保持不变；前三类结构检查和双方实际终点的完整乘积共同替代最后一项的巨大合并式。实际共 13 个 solver query，无剪枝、无业务输入子集、无单例测试代替全域证明。所有预期结果成立，完整进程 durable exit 0，输出全部回收并逐字核对。

这关闭的是**该精确 odd-v3 artifact 在该新 checker 下的形式资格阻断**。本次没有运行候选 native/VM，没有评估神经网络或 NDU 收益，没有安装线上 checker。其他 risk-bound kernel 的资格、原 111 用例的实际 ABI 执行和生产事务接入仍须分别完成，不能由此推定。

## 结果与成本

| 项目 | 实际结果 |
|---|---|
| 唯一请求 | `wsp0b80-risk-odd-v3-partition-real-reviewed-once-v2` |
| 原 H job / host | `1a29be2f722-d253-7a1b` / x230 |
| durable 状态 | succeeded，exit 0；无 timeout/cancel；stdout/stderr 完整且同步 |
| checker 自身 elapsed | 0.2856656180229038 s |
| 整事件 post-fsync CPU / wall | 1.107886771 s / 1.1282400640193373 s |
| peak RSS | 103032 KiB |
| 保留输出 | 33 文件，共 70,944 B；含 13 query 与 13 sidecar |
| checker / solver query | 1 / 13 |
| compiler / native / VM / model / DP / fit | 均 0 |
| solver library load | 1；stdlib ctypes 初始化尝试/完成 1/1，分开计数 |

完整报告：`output/VALIDATION_REPORT.json`，SHA256 `dfcee2002fd84237cf5ed62cd4e4cdeb2031d3dc542d50b2cebee70d3128411d`。最终 post-fsync stdout 见 `execution/POST_FSYNC.json`，原始 durable 状态见 `execution/EXECUTION_STATUS_01.json`。

| 原证明义务 | 保留的预期结果 |
|---|---|
| caller_contract_nonvacuous | SAT |
| machine_memory_access_bounds | UNSAT |
| sysv_stack_alignment_and_preservation | UNSAT |
| all_inputs_reach_a_terminal_model_outcome | UNSAT |
| core_to_final_image_return_abort_and_caller_bytes | UNSAT，含下列 9 个完整子证明 |

最后一项由 domain coverage、Core paths disjoint、machine paths disjoint 三项独立 UNSAT，以及所有 2×3=6 个 Core/machine 终点单元 UNSAT 构成。实际模型仍是 207 条解码指令、308 symbolic steps、Core 2 个终点、machine 3 个终点，最大 stack 408 B。终点组合包含 abort 情形；比较完整返回 word、abort kind 和完整 caller memory array。

## 源码变化与为什么不弱化性质

基线是 `TrillionniumFoundation/Hepta@20c9403d03b2599699b7a1157d0d7ffb6417ed5d`。新增显式 opt-in 参数 `final_refinement_strategy="terminal-cross-product.v1"`；默认 None 保留原合并策略及五项 query。改变集中于 `hepta/hia_safe_core.py` 和新 `hepta/hia_safe_core_partitions.py`。没有修改 x64 executor、MCP 目录、已安装的 runtime 或线上 profile。

设既有 ABI 前提为 D，Core 终点 guards 为 C_i，machine guards 为 M_j。先独立证明 D 内两侧终点覆盖且各自互斥，再对每个 D∧C_i∧M_j 证明原不等价关系不成立。终点关系来自两边的实际 symbolic execution，不能只按 Core guard 假定机器走相同路径。六单元包含全部实际组合，不用合法业务值过滤掉 raw ABI 值，也不新增高 32 位为零的前提。原 machine memory fault、栈/ABI 条件仍在前四项义务中单独检验。

资源界限先于构造：每侧最多 32 终点，乘积最多 256 单元，最多 263 个 solver query。构造、原前四项、结构证明、每单元 solver、保留文件与最终身份检查共享同一个 60,000 ms checker deadline，不能按单元重置。任意 SAT 反例、UNKNOWN、超时后返回的 UNSAT、覆盖不全、重叠、超限或身份变化都会拒绝。本次实际仅 13 个查询。

固定新源 SHA256：

- `hepta/hia_safe_core.py`：`fbe0eaafdbfb7a7e17d0460105d8db07f55dbeb7d594a320dcb6b824f9e51b78`。
- `hepta/hia_safe_core_partitions.py`：`402e96f818070b4851875636a0c2282047e333bfea474c00051ad7ecb9e12f8a`。
- `tests/test_hia_safe_core_partitions.py`：`c0600b943cd42252df37cfea5688c63aa0b7f0ff31431d8aebfe758855ef495e`。

静态审阅保留原 `_Theory` 与原五项公式身份。报告记录的 51 份实际 source identity 全部与冻结输入逐一吻合。完整冻结包包含 292 个 checker Python 文件；Git 中只提交必要改动和证据，Library 档案另保留完整闭包 ZIP。

## 工程控制和唯一真实执行分开

此前已经完成一次 23 项有界工程控制：16 个分区控制和 7 个 observability 控制；93 次有限满足性检查、5,952 个赋值行、384 个公式比较，0 real Z3。控制包含 default 五项不变、raw 高位、machine abort 与 memory mismatch、双方覆盖/重叠、共享 deadline、UNKNOWN、late UNSAT、乘积与输出上限。这些控制不是机器精化证明。本次新增的真实 Z3 结果才是该 artifact 的全输入模型资格；没有重跑控制或旧未知事件。

准备 v1 从未进入真实 SMT。根审在首次 ctypes import 的 `PyDLL(None)` 初始化与 restrictive audit hook 之间发现真实依赖阻断。v2 仅把已经 pin 的 stdlib ctypes 初始化移到 hook 之前，仍在同一已 claim 的进程预算内，并记录模块来源与初始化完成。安装 hook 后只允许 exact pinned libz3 的 dlopen；没有把任意库加载放行，也不声称 hook 之前完整统计了全部 loader 事件。v1 原协议/driver 与逐字差分永久保留，292 个 checker 文件 v1/v2 完全相同。

正式协议 SHA256 `1633b34c9e5ce10027db5b5878474f9f50100382b13f522ce51a36d856e076fa`；driver `81647fcbd39d6f799e12760b848fc7aa6a614d11301bda3227901a9797a362b1`；303 输入 manifest `33eae421f519db4b1079a455609764dad30b3db76cd74c5b71946d6aa73a837b`。Root 完整源审和 v2 差分核对见 `protocol/ROOT_STATIC_REVIEW.json`。

## 与历史 UNKNOWN 的比较边界

本次没有重编译二进制，精确身份如下：

| 工件 | bytes | SHA256 |
|---|---:|---|
| canonical Core | 3397 | f87133bcb454eeeabf5d05c2bef5e365edad71955392392652f4c14f579d67d2 |
| ELF object | 1968 | b118125ebc0ec0e4c4d12706640dd06d55fd5d620c13284abeadfff7a09eb5b6 |
| final image | 13728 | e4730be1c5be69225be1fb1a9742a473def85b59631f6aa8908200f4b2748644 |

Z3 4.15.4 binding 与 library 字节均与旧证据一致：binding aggregate `47a3218e5e032a0d5b3ea0fdd581a721d1cb64f2ab7b7320549a8e2f41c86f61`，library `56d9977b9276bcb8cda9973a14058fcaa9f3bfee14ed57408b9faacd76d4d8f3`。当前解释器为已存在的 CPython 3.12.3；旧证据没有 Python 二进制 SHA，不能声称二进制身份也已对齐。

原 odd-v3 为约 60.0103 s UNKNOWN；该原回执和此前其他 UNKNOWN 均不被覆盖。**当前 checker 与历史 checker 的九个重叠 source identity 中八个不同**，虽然模型路径计数相同，也不能把 60 s 到当前耗时的差异归因为单一 partition 修改。可以确认的是：这份原 artifact 在显式新 checker 身份下，按原全输入 ABI 和全部五项义务完成了证明。它不是与旧源码严格匹配的速度消融实验。

## 预算、读回和留存

H 外层 100 s、1 CPU quota、MemoryMax 1 GiB、nice 15；driver 单 affinity、CPU 75/80 s、AS 1 GiB、内部 wall 90 s。SMT 的共享 60 s 上限没有扩大。query 文字逐文件 16 MiB 与合计 64 MiB 在写前检查；wrapper metadata 单文件 1 MiB 与合计 2 MiB 在写前检查。完整 output 的 68 MiB 是完成事件验收帽，不冒称跨 writer 的写前硬配额。本次实际只有 70,944 B。

所有文件和目录 fsync，终末资源收据包含自身长度，随后 stdout flush 后再次记 CPU/wall/resource_pass。H durable terminal、629 B stdout 和空 stderr 完整读取。33 文件均从原 host 正式 full-file read 接口回收；26 个 query/sidecar 全部与 manifest SHA 一致，总字节数等于终末收据，读回没有再次执行 solver。回收版本是逐文件一致性，不冒称原子跨文件 snapshot。

源码物化是独立的零 SMT 事件，CPU 1.287675932 s / wall 1.3714592949836515 s；准备、上传、物化及回收回执另存，不把主 checker elapsed 当全部研究成本。安装或生产采用仍为零。

## 后续接口边界

本提交把分区策略加入真实 verifier 的可执行 Python 入口，并提供原 artifact 的实证，尚未把策略接到当前 live MCP 的验证 profile 选择。因此不能宣称 live 已自动接受该 kernel。后续须分别核：原 odd-v3 的 111 固定功能输入能否在已明确 authority 下调用实际 native/VM；risk-bound kernel 是否具有自己的完整形式资格；以及该原语如何取代实际参数事务中的 host 算术，而不是成为与模型文件无关的另一个演示。

任何后续参数修改仍需 parent/candidate/generation/epoch 身份、质量拒绝与精确回滚。此处的编译精化通过不会撤销已经观察到的模型质量失败或未知成本，也不会关闭 fee-v3 原 UNKNOWN。
