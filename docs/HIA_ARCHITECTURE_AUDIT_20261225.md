# HIA 架构与原生闭环审计 — 2026-12-25

## 结论与范围

HIA 已是具有独立语法、类型、显式控制流、effects 和资源约束的类型化抽象汇编语言，拥有直接编码机器指令与对象文件的实际后端。有限范围的真实自举已经实现；完整语言、工具链、普通 Agent 服务和整个 Runtime 的全 HIA 原生闭环尚未完成。形式化成果和独立最终字节验证是真实实现，但没有证明全语言或任意环境的绝对安全。当前实测不支持“全面超过 Rust/C++”。

| 冻结基线 | 提交 | 完整树条目 | 文件 |
| --- | --- | ---: | ---: |
| Hepta | 62649f3b05e84ef1309837de52958ca6df8fb923 | 4,828 | 4,456 |
| hepta-runtime | 4e0225bf4d426743ee800189d326e4d68fed0a59 | 12,722 | 11,318 |

两个 recursive tree 均未截断，已取得完整 main 工作树；另完整枚举 1,581 个 Hepta 与 853 个 Runtime branch refs。审计采用全树盘点、核心实现审查、源码验证、精确提交的 CI 原始结果、现网 MCP 观察和真实设备实验，不表示逐行审查每个历史文件或执行每条历史分支。

核心证据：[parser](../hepta/hia_agent_assembly.py)、[x86 encoder](../hepta/hia_machine_x64.py)、[direct lowering](../hepta/hia_program_native.py)、[selfhost consumer](../hepta/hia_program_selfhost.py)、[machine plans](../hepta/hia_machine_plan.py)、[optimization checker](../hepta/hia_optimization.py)、[Safe Core](../hepta/hia_safe_core.py)、[loaded observer](../hepta/hia_safe_core_loaded.py)，以及 Runtime source pair、server/provider、Worker、platform adapters、native registration 和 CI 调用路径。

## 1. 独立语言与直接机器码

parser 实际解析函数、类型、effects、returned loans、SSA blocks、operations 和 terminators，再调用完整 Core admission。assembly v2 简写确定展开为已有 Core，语义不随 Agent 临时上下文隐式改变。

x86 后端直接构造 REX、ModRM/SIB、立即数、relative branches 和 relocations，写出 ELF，没有把指令生成交给 LLVM、Rust、C++ 或另一个 assembler。shared 路径仍可能调用 GNU ld / C linker driver 链接已有对象；对象生成与系统链接是不同步骤。

默认 hia CLI 仍为 Python-hosted。宿主实现不否定语言独立性，但说明宿主职责尚未全部退出。准确定位是带类型、资源和可验证机器计划的抽象汇编。

## 2. 自举的真实范围

| 冻结 main 源 | 函数 / 上限 | blocks / 上限 | operations / 上限 |
| --- | ---: | ---: | ---: |
| classic selfhost | 126 / 128 | 1,520 / 1,536 | 8,057 / 8,192 |
| keyword semantic compiler | 126 / 128 | 1,509 / 1,536 | 7,615 / 8,192 |

两份源均为 primitive Core v9。54/54 opcode 名称并集不等于所有类型、资源、返回形状和目标组合的覆盖率。cold gate 要求 B1=B2=B3，以及修改后 M1≠M2、M2=M3、M3≠B3；successor loader 执行真实机器码，拒绝继承 compiler authoring modules。

本次云端两次完整 cold 均在原 180 秒预算到期：32/38 families 完成，无已记录 exception，清理正常。两次都实际生成上述固定点，但完整 gate 均为 FAIL。第二次只改用 tmpfs 输出，没有放宽预算，也未解决超时；其他主机的结果必须单独记录。

随后在 AMD Ryzen AI MAX+395 的 Linux x86-64 实机上，以相同冻结 main、原脚本和原 180+3 秒预算运行：cold 11/11、nested qualification 5,157/5,157 全部通过。冷回放实际 67.239538885 秒，包含前后源检查的总调用 67.999631698 秒；清理完成、源前后干净，2,065 个 source-only 导出文件身份一致。正常三代 SHA-256 均为 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96；自身修改后第二、三代均为 3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83，形成新的固定点。

[实机冷回放摘要](evidence/hia-system-audit-20261225/cold_linux_x86_64.json)保留全部范围声明与原件身份。其 profile 是 selfhost-core-linux-x86_64-v95-core-json-v9-word-memory64-owned-buffer-exec。successor compilation 使用 HIA parser、validator、x86 generator 和 ELF writer；完整资格链仍包含 B0 seed、Python 独立参考、GNU ld、动态加载器、libc 和单独 allocator witness 的 host C compiler。原报告明确 whole_HIA_language_self_hosted=false、compiler_correctness_formally_proved=false。该实机 PASS 不覆盖或抹去两次云端超时。

独立完整 language coverage 在冻结 main 上通过：1,330/1,330 checks，157.167 秒；B3/M3 各 170 个正例程序、286 个事务式拒绝、206 个真实 trap 观测，报告另有 1,183 个独立 scalar witnesses。这个有限 profile 的 PASS 不替代完整 cold 门槛。

普通 selfhost consumer 仍先做 hosted admission，再运行 pinned HIA compiler、检查 ELF imports/exports，由 Python 管理文件、预算和 publication。完整 nominal/module/resource 组合、一般链接、多目标、持久服务和安装仍需分别闭合。

本次将 keyword producer 文档中错误的 7,791 operations / 401 空余改为引用 CURRENT 自动生成容量表；实际当前值为 7,615 / 577。

## 3. Agent/MCP 与实际安装

Runtime main 已有 describe、read、artifact、context、candidate、inspect、verify、emit、evaluate、adopt、rollback、slot_status 共12个HIA工具。Agent 应先读实际安装的 manifest，冻结 workload/目标/预算，提出明确 Core 修改和 machine plan，经独立检查、直接生成、最终字节与实际加载验证、真实成本测量后再带 generation/epoch 采用和回滚。上下文选择候选，不改变语言语义；assembler 仍实现 instruction selection、register/stack/ABI、relocation 和 object emission。

[本次现网记录](evidence/hia-system-audit-20261225/live_discovery.json)返回 Core v1–v8、Linux x86-64、SysV AMD64、self_hosted=false，catalog 为61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8。本会话连接暴露11个HIA工具，未暴露slot_status；这是连接可见能力，不推断服务内部handler不存在。七个配置别名均通过SSH检查，别名数不等于独立设备数。

Runtime main 的Core pin 17a779bd…、Core main 62649f3…、候选a330067…和live installation hashes必须分别处理。仓库v9与live v8的差异是部署阻塞，不能仅改manifest声称已升级。

已有machine plan可以显式选择block/function布局、部分instruction forms、受限SSA寄存器映射和alignment；backend校验并实现这些选择，不进行盈利性搜索。它不是任意寄存器/裸字节接口，也不能从“选择有效”推出“更快”。[结构优化验证](HIA_V89_COMPOSITIONAL_OPTIMIZATION.md)已经支持保持完整接口、CFG及资源/call骨架的scalar重写：部分profile允许循环以及递归的有限执行前缀关系。这与任意CFG变换、终止证明、全后端语义保持和全程序全局最优是不同能力，不能将当前工作描述为只有常量折叠，也不能声称通用全局优化已经闭合。

## 4. 安全与验证

精确main的[formal run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820902)成功，[原始job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820902/job/159375402916)包含kernel replay、final-byte负控和多个有限profile。Safe Core的supplied-artifact入口validate_safe_core_artifact独立解释Core/object/final ELF，不调用emitter；build_safe_core仍调用producer，validate_safe_core_image仍包含重发射确认，不能将所有入口等同于独立artifact验证。独立验证中，caller非空查询须SAT，内存、SysV、终止、return/abort/memory一致性违反查询须UNSAT；UNKNOWN、timeout、缺solver、身份变化均拒绝。

普通profile限单函数、16 blocks、64 operations、至多一个borrowed range；scalar-call另限2–4无环函数。checker、Z3、loader、FFI、调用方有效内存、硬件和顺序执行仍在假设内，全语言、任意递归/并发和侧信道未获证明。

本次新增u32 source calls的fresh proof→sealed file→实际入口→完整live RX bytes接口。11个新控制与相邻回归共44项通过；加入source inventory和现有u32 normalization测试后，集成门禁54/54通过（5.804秒、零跳过）。新测试包含80次实际调用、溢出/高位、UNKNOWN、错误入口/descriptor等负控。旧u8/default边界不变，不自动激活Worker；新文档、测试已纳入发布manifest、formal workflow和selfhost source closure；5项安装资源source checks全部通过。

[Rust Reference](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)同样区分safe/unsafe与FFI责任。有限HIA功能/最终字节证明可强于普通类型级内存安全，但不推出全语言全面超过Rust。直接后端也须证明语义保持，可参照[CompCert边界](https://compcert.org/man/manual001.html)。

## 5. 当前 main 的性能实测

硬件AMD Ryzen AI MAX+395，Rust1.99.1/LLVM23.1.1，GCC15.2.0。复用原leaf-affine harness，只改expected HEAD到冻结main；O3、LTO、基线x86-64 target、31轮交错、每轮每变体200万调用和warmup不变。u8语义为(3*x+1) mod256，计时前穷举256输入；六种HIA输出均重做独立最终字节证明和sealed/live观察。独立复核248行结果、8种median及309个源文件前后不变。

| 输出 | median ns/call | 配对耗时/C++ | 配对耗时/Rust |
| --- | ---: | ---: | ---: |
| HIA canonical add | 2.905652 | 2.012804 | 2.012087 |
| HIA canonical multiply | 2.703642 | 1.872809 | 1.869744 |
| HIA explicit plan v3 | 2.696737 | 1.868409 | 1.869065 |
| HIA explicit plan v4 | 2.687437 | 1.862403 | 1.861779 |
| HIA scalar leaf v1 | 1.443121 | 1.000142 | 0.999355 |
| HIA scalar leaf v2 | 1.444391 | 1.000767 | 1.000027 |
| Rust O3+LTO | 1.443861 | 1.000232 | 1.000000 |
| C++ O3+LTO | 1.443526 | 1.000000 | 0.999768 |

比值越小越快。leaf结果和置信区间表示本例基本持平；通用输出明显更慢。leaf是显式独立producer API，不是默认MCP自动选择的实现。本例不能排名所有程序，但否定当前已有“全面超越”的证据。

[公开数值](evidence/hia-system-audit-20261225/performance.json)、[248行原CSV](evidence/hia-system-audit-20261225/measurements.csv)保留。完整原包405,356字节、60个顶层manifest文件均回读校验，SHA256为ca61a991a442f7c7125a4d2ce057f139149a76ce1b93cbaa054a2d3e622809c2。

本例仅scalar ABI microbenchmark，CPU共用、频率未锁定，不计搜索/构建/证明/部署成本；HIA额外检查完整RAX，C/Rust narrow ABI只要求低位结果。NDU应比较预期调用数N乘单次节省Δt与所有一次性成本及风险，未知成本不能当零。

## 6. 跨平台与手机

| 平台 | 已有进展 | 未闭合 |
| --- | --- | --- |
| Portable Core | 独立语义和资源契约 | 完整nominal/resource及目标差异契约 |
| Linux x86-64 | 直接ELF、装载/调用、自举、普通Worker | 完整native服务与当前产品资格 |
| Linux ARM64 | 精确main直接ELF/resource/ABI CI lane成功 | 完整普通Agent/Runtime组合及目标域 |
| macOS ARM64 | 本轮Apple M5实机scalar通过11程序/868cases；Mach-O链接/装载 | 当前完整Rust/MCP/Worker；取消的CI不算通过 |
| Android ARM64 | 本轮Android 16实机scalar通过11程序/868cases；ELF/PIE与ADB adapter | 资源ABI、服务/应用交付、后台生命周期 |
| Windows | Runtime Platform仅Linux/Macos | PE/COFF、Win64 ABI、loader、系统效果与实机验证 |
| iOS / iPhone | 低层Mach-O writer有iOS metadata | 公开scalar target与CLI拒绝arm64-apple-ios16；应用交付、平台准入及实机资格未建立 |

合理目标是一套portable source为不同target生成不同机器码；同一x86 ELF不会直接通用于ARM、Mach-O、PE及Android sandbox。能连接设备或生成对象，不等于完整原生交付。

[本轮Android原生验证](evidence/hia-system-audit-20261225/android_arm64.json)在Motorola XT2551-3、Android 16/API36、arm64-v8a上完成。使用冻结main的4,456个tracked files，前后identity不变；原240秒预算内外保持，实际1.917443302秒，11个程序、868cases、24个C mapping parser controls（含正负控）全部通过。一次请求、一次设备原生调用，实际x0/x18/x19–x29/SP及完整HIA函数RX private/nonwritable映射和字节在调用前后符合预期，设备临时产物清理确认。对象producer仍hosted Python；此次不是完整backend自举、JNI/Bionic应用交付、FP/SIMD ABI或全release资格，也不是性能benchmark。

[本轮macOS原生验证](evidence/hia-system-audit-20261225/macos_arm64.json)在Apple M5 / Darwin ARM64上，以同一4,456文件完整source identity和同一fixture bundle完成11个程序、868cases。原180秒预算内用时3.772658625秒，实际x0/x18/x19–x29/SP、Mach-O对象到linked image再到完整live function bytes在调用前后符合预期。Mach VM观察包含read/execute/nonwritable、basic_shared=false和VM_INHERIT_COPY；这不等同Linux proc-maps private，不证明物理页独占或整个ABI。初始GitHub取源超时单独记为网络失败，随后复用现有LAN SSH取得并校验精确源。平台执行仍使用hosted Python object producer，没有因此取得完整MCP/Worker或安装恢复资格。

精确main的[平台run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/51566820759)整体为failure：全部4个job中3个Linux成功、Mac取消且无执行步骤；没有可归因的代码failure step。日志不可用，取消细因未知。本轮Mac实机结果单独记录，不改写该CI历史状态。

Runtime [PR729](https://github.com/TrillionniumFoundation/hepta-runtime/pull/729)的8dadd4d…/Core a330067…仍为draft，正文记录Core native步骤86失败。部分Ubuntu lanes成功，整体仍含queued/in_progress/cancelled/skipped。有限macOS scalar mode和Android static adapter不能推出全语言平台支持。新增设备实验须按对应source/profile单独记录。

## 7. Runtime本次修复

已发布 [PR #731](https://github.com/TrillionniumFoundation/hepta-runtime/pull/731)，提交 [cc9ce55](https://github.com/TrillionniumFoundation/hepta-runtime/commit/cc9ce55ad9d98589e64bc322c84516c7957658b7)，正常继承冻结Runtime main。这是可审查的修复分支，不表示已部署或完整release获得资格。

**公开观测身份导致CI失败。** main的Rust job在3010 tests通过后，check-mapping因stdout identity mismatch失败，hygiene同样失败。五份已脱敏observation改变路径字符串，却仍按原stdout摘要校验。

新增显式public projection：保留七个原摘要，公开表示使用独立摘要，声明原stdout/job/脱敏关系/当前环境未重验。原schema和operation qualification consumer不放宽。普通映射恢复通过；严格parity仍exit3，229 OPEN/0 QUALIFIED。

**当前声明遗漏。** 这里统计整个Runtime MCP server声明，不限于12个hia_工具。历史136/39/97是frozen registration输入，当前server.rs实际138/39/99，hia_slot_status和process_retire_unobserved均未source registered。修复保留全部历史字段，新增当前源码投影，默认门禁拒绝缺失、漂移和伪造资格。39是source registration，不是生产替代资格；strict source-complete仍exit2。

本地83项相关Python tests通过：33 ledger、16 coverage、7 CI contract、4 source pair、23 catalog。历史compact registry通过，独立审查重跑严格拒绝门槛。本次未修改Rust行为代码，也未凭源级测试宣称完整release通过。

## 8. 下一步与验收出口

| 优先级 | 工作 | 完成条件 |
| --- | --- | --- |
| P0 | 统一release source pair | 保留main独有提交正常集成，冻结Core/Runtime/Worker/catalog tuple |
| P0 | cold/native owners | 当前main的Linux x86-64实机cold已通过；集成后的精确source pair仍须在原预算重验，保留云端时限差异 |
| P0 | CI及MCP/Worker | 原门禁、真实Rust MCP→SSH Worker、默认/显式profile、重启、未知结果和回滚通过 |
| P0 | 安装发现同步 | live身份对应声明tuple，v9/12 tools可发现，旧请求可恢复 |
| P1 | 完整native ownership | 99未注册及已注册未qualified路线逐项验证行为/effects/存储/进程职责 |
| P1 | 分平台交付 | ABI、最终链接、加载、执行、安装、升级、回滚和真实设备验证 |
| P1 | 证明域扩展 | borrowed calls、循环/递归、nominal/module/resource组合及实现对应 |
| P1 | 性能/NDU | 多workload、多设备、同语义强基线、完整成本与holdout |
| P2 | 语法增量 | canonical Core稳定；统一imports/exports、签名/effects/returned loans、target ABI、source maps、版本协商 |

a330067相对冻结main领先106个提交、落后4个提交，形成分叉；9bf9b57 import是另一开发线。多分支单项成功不组成一个已测产品；集成后重验同一个source pair，不能用候选树覆盖main制造统一状态。

语法升级优先可发现、确定展开、可诊断、可追踪。owner/borrow/move/drop可有有限便利语法，但展开为明确Core/effects。寄存器、栈、alignment、ABI和instruction forms放在独立machine plan；上下文选择候选，不改变语义。

本次完成实际审计、源码验证、现网观察、当前main性能对照与修复。完整产品、现网升级、跨平台及其余owners仍按上述出口验收，局部通过不表示所有blocker闭合。
