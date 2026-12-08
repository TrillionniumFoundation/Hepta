# F2 原 formal 工作流：完整执行与证据边界

## 结论与身份

已发布 F2 `4ef0a2d360187b0ff05ed23257e071ff2ee25305`（tree `094e7bd9a8a12a75df110fc4195bd55a16bc3371`，唯一 parent `e8be82adc12824b0193fb544a5d74f2df086263f`）在 `ai395` 上完成本轮原 formal 流程。权威 job `1a25697dc08-e37d-1d362` 终态为 succeeded / exit 0，完整且持久，无超时。原 900 秒总预算内实际耗时 **209.1555822971277 秒**。7 个脚本块全部 exit 0；全 9324 文件、600281253 字节及 mode、Git HEAD、完整 staged path/mode/blob 在前后保持一致；每阶段与最终进程归属检查均观察到 ECHILD，无存活后代残留。

这是 operator 对该提交原协议的实际执行。GitHub Actions execution 为 false，run id / attempt 为 null。本摘要不将 operator job 改称 GitHub run。

## 原分母完整保留

本轮原测试为 **100 个唯一方法，6 + 94**，没有 skip、expected failure、unexpected success、failure 或 error。94 方法来自八个模块；加 scalar identity 六项，共九个模块：

| 模块 | 实际唯一方法 |
|---|---:|
| `tests.test_hia_formal_inventory` | 7 |
| `tests.test_hia_safe_core` | 32 |
| `tests.test_hia_safe_core_artifact` | 31 |
| `tests.test_hia_safe_core_cmovne` | 4 |
| `tests.test_hia_safe_core_loaded` | 5 |
| `tests.test_hia_safe_core_loader_contract` | 3 |
| `tests.test_hia_safe_core_snapshot` | 6 |
| `tests.test_hia_safe_core_unsigned_casts` | 6 |
| `tests.test_hia_scalar_proof_identity` | 6 |

另外执行了 5 个原 owner。抽象模型库存是 **7 个模型、114 项正向定理**；全部正向 Lean kernel 返回 0，正向输出没有 `sorryAx`。selected、register、initialization 三个 owner 分别报告 2、14、16 项定理和 2、3、3 个被拒绝的变异；inventory 还保留一个被拒绝的 capability-kind 变异。这些 owner 定理条目与库存有重合，不能将它们相加充当新的唯一证明总数。

loaded owner 的三个实际机器码案例为 scalar_add 64 次、guarded_update 262 次、read_byte 65 次，共 **391 次有限原生调用**。每个案例五条模型义务的结果都符合原预期，并绑定实际检查的最终 ELF 字节、加载前后映射、32 个 Python checker 源文件和四项 native helper 源码/映像身份。391 是运行观察次数，不能与 100 个测试或 114 项定理相加，也不能称为穷举全部输入的机器执行。

原 loaded 报告的顶层 solver 身份在 scalar_add/read_byte 为 HIA、guarded_update 为 Z3 4.15.4；三个案例的五条 obligation 均保留 `native_hia_circuit_cnf` 记录及本轮 CNF image hash。因此这里按原字段分别陈述，不把顶层 solver 身份当成全部底层步骤的执行归属证明。

## 本次 fresh cold 与验证环境

本次重新执行 matching native cold，并从这次 B3 和 cold 证据构造 decoder/CNF。没有继承 earlier cold 的资格。原内层 qualification **180 秒 + cleanup 3 秒** 保留；外层 native-distribution bootstrap/cold stage 各 **360 秒 + cleanup 3 秒**，这是原 builder 的两层预算。cold 的 60 个唯一阶段、19 个 family 的 original/modified compiler 范围、14 个检查全部通过，阶段 return code、cleanup、sealed 与完整 node 保留均已核实。内层 nested wall 为 80020800150 ns、cleanup 为 17932076 ns；报告整体 wall 为 95061477006 ns。这些字段是不同层次，不相加为新的预算。

本轮 B1/B2/B3 每个 645560 字节，SHA256 都为 `0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`。decoder image 为 598123 字节 / `a1ddb092f21bf50cdd91a1edb21db16f9a3b602d37091f3e96186422119db2a3`；CNF image 为 736246 字节 / `c08b868f02f1a8d679c06942bb720815328eb7bf12f835c927f081712f7f984a`。完整 manifest、构造报告与输入/映像 hash 详见配套 JSON。字节可能与以前相同，本次来源、构造和接受记录均独立形成。

原 workflow 要求 Python **3.14**，实测解释器 **3.14.4**；四个依赖是 setuptools 78.1.1、wheel 0.46.3、z3-solver 4.15.4.0、jsonschema 4.26.0。apt 命令没有执行，已存在的系统工具先被核查；原固定 pip 命令在隔离的现有环境以 offline 模式执行。Lean 通过原 installer 支持的 `--archive` 接口重新安装，官方归档为 343842845 字节 / `6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`。原报告字段 **`installed_files=809`**；exact F2 installer 实际计算 `len(members)`，即选中的归档成员名（kernel、评审的 `.olean` 与选中的 `.so` 条目）。这个计数包含库链接，不能声称有 809 个常规文件，也不是整个官方归档的总成员数。该 installer 为 4867 字节 / `b93de97d78535e0af9b9a8c724fd4e46dacc12f7a2af1c437dae37bde24968d0`。 验证块 1–6 与原 workflow 逐字相同，只有先决条件安装块采用上述明确的 operator 适配。

## 两次包装器失败原样保留

第一次 job `1a25689ad47-e37d-1d27c` 在 3.9754543798044324 秒后 failed / exit 1，原产品脚本尚未开始。新包装器用 Git traversal 的 `%P` 读取 depth-one checkout 的 parent，遇到 shallow 边界得到空结果。之后改为读取完整 raw commit、重算 Git commit SHA、检查确切 tree 和唯一 parent；F2 源码与 Git metadata 未改。

第二次 job `1a2568d3d71-e37d-1d2af` 在 268.05696171009913 秒后 failed / exit 1。其七个原脚本实际均 exit 0，但新包装器末端把外层 distribution 的 360 秒误与内层 cold 的 180 秒比较而拒绝。原 builder、原 F 报告和 F2 实际报告共同确认外层 360 / 内层 180 的既有契约。修复仅改变 observer 中这一 literal，所有原产品预算、源码、脚本、分母保持不变；完整重跑才得到本次成功终态。两次 failed RESULT 没有被覆盖或重标为 PASS。

## 证明已经覆盖的范围与仍未覆盖的条件

7 个 Lean 模型覆盖选择的抽象 Core、逻辑寄存器、capability rename/lifecycle/borrow、initialization prefix 和 NDU budget erasure 性质。selected Core 的全输入结论针对固定 u32 程序与明确 BitVec 语义。register safety 的逻辑寄存器读取和 dead-literal 值等价，不自动保证资源停机或 tick 行为完全相同。initialization prefix 是数学内存模型；实际 CFG、完整初始化的支配关系、allocation 身份、提前读取/逃逸与失败路径仍须另行验证。

loaded SafeCore 使用 unsigned、acyclic、single-borrow、supplied-ELF 的 x86-64 v1 profile，并校验模型中所有输入的返回/abort/caller bytes、访问边界和 SysV 条件。模型依赖调用者提供仍存活且满足别名条件的内存、足够且非绕回的栈、被检查字节的可靠加载、nonreturning abort 绑定，以及 checker/decoder/CNF/solver 的实现可信。其完整 x86 硬件语义、Python checker 健全性、全 HIA Core、任意 FFI/原生调用者、并发和信号、硬件故障、耗尽、时间与侧信道没有因此获得 kernel 证明。

因此本轮不能推出“绝对安全”“全语言安全超过 Rust”或“取消所有工具链信任”。serialized receipt 也不是代码执行授权。fresh cold 的 `cold_only` owner 明确没有授予完整 native distribution/whole worker stack 资格；默认 PEP517 omitted / `hia.reference-wheel=false` 入口、安装/重建/wheel 和 Runtime 整体资格仍须各自原流程验证。

## 完整原件与核验锚点

58 个归档成员已逐一完整 hash 核验，包含 22 份严格解析的 JSON、全部七块原脚本/实际脚本/原 stdout/stderr、前后完整 source maps、五 owner 报告、cold 与 helper 构造记录。独立 readback 只处理既有数据，没有重新运行产品或 Lean。

| 原件 | 字节 | SHA256 |
|---|---:|---|
| RESULT.json | 38150 | `626b5bafc10668ecd2a6d404fb153f947e317814e19ee2ea16f6ad680dcd6366` |
| READBACK.json | 23004 | `84285e4d2099efb8d127ec52c13a43f766fa40e50398b0d86c17bb74d5691a1d` |
| EVIDENCE.tar.xz | 2275920 | `968541ed655ac744065187ea722ee62e04d8ee4f5f70eb8b044d5920f3b7c4a8` |
| source before / after（各） | 2755863 | `0a335f1035f71f034ce0950e5892dd66678f3c5da75919a05c45245eb1e87d24` |
| initialization | 13009 | `62b3be43b8ac6dc5c4a2ee64b9e31d1c4a4a5c494509d6da5d96b0c890bd4771` |
| inventory | 46127 | `54f1a5154ae6edc9d00e60c96a66d50b8b0c7dc435e7c8cba9b8c930d170d15e` |
| loaded_machine | 94982 | `90227880859d6815e0008f072bbd675e03d2aa5558d6e2d5be301049656e4960` |
| register | 69859 | `e482ae82dd1742f668dbbd19f2f8ea1c9658386716a3f7b7f32a24417c51b483` |
| selected | 5629 | `778989054d4e23808e4d4f6126d1c46de37f9c570934c33f002e4aca8fd8702e` |

配套 `F2-formal-public-v2.json` 保留完整 100 个测试 ID、模块计数、各步骤时间与原日志 hash、native helper 的全部构造文件身份、两次失败记录和明确为 false 的未证明范围。
