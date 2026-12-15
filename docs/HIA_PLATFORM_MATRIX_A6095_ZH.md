# 平台、LAN 与手机：固定源码与只读观察

## R57 当前已核结果

已完成的真实 MCP 验收绑定 [Hepta 4e49ae94](https://github.com/TrillionniumFoundation/Hepta/commit/4e49ae94601dfc000218a929ac12c354da412134) 与 [Runtime 85be54b0](https://github.com/TrillionniumFoundation/hepta-runtime/commit/85be54b00fbe151c7bae272e3cd63dda5ca372c2)。CI157 的 151 个选中单元测试全部通过、零跳过；三个场景各自的 18／41／15 项断言全真，实际调用 11 项 HIA 工具。冷启动 11 项及语言覆盖 1,242 项分别通过；两个有限自举执行方案各覆盖全部 256 个 u8 输入。Worker 的 JSON／日志层仍使用 Python，compiler-owned 完整 f0 与 complete-pipeline source 场景仍是编译对象边界。三份大报告的完整正文和所选原件已核，不把归档全部 8,272 个成员声称为已独立完成语义审计。[真实 MCP 原件复核](audit/evidence/v38/r57-ci157-real-mcp-root-review.json)

Runtime 的四项 HIA 合同矩阵全部通过：两个 default 模式各 193 项、两个 c703 模式各 179 项，共 744 次观察、193 个不同测试 ID，零选中失败／跳过。该提交普通 Rust CI159 也已成功结束：all-features／no-default-features 分别 2,885／2,840 次通过，去重为 2,887 个 binary/test ID；分别报告 46／34 次跳过。34 组 Python 共 952 次观察，951 通过、1 跳过，其中 742 个可逐名核对。23 段实际 shell 命令与冻结工作流逐字相等。三个原始 artifact、43 个完整成员核对了取消与同 owner 恢复、stderr 背压回复及有限 ZIP 结构检查。[矩阵](audit/evidence/v38/r57-runtime85be-contract-matrix.json)、[CI159](audit/evidence/v38/r57-ci159-runtime-root-review.json)、[artifact 复核](audit/evidence/v38/r57-ci159-artifact-root-review.json)

[Hepta 70bcd773](https://github.com/TrillionniumFoundation/Hepta/commit/70bcd773ce063419eee533abfd3532efb2356e19) 自身完整 Source 已在 CI158 通过：17 组、1,059 个不同测试 ID、零跳过。CI154 的 selected 证明链也已通过：Source29、证据检查7，以及九次 Lean 检查中预期的五接受／四拒绝。独立复核重建了实际 Lean 输入、真实 Core／SSA 绑定及全部九次检查。它证明限定程序在明确模型中的性质，不扩展为整个 Python 实现或物理 ISA 的正确性。该提交自己的 Native CI156 在原 180 秒 keyword 总限额内超时，失败保留。原归档已定位相邻重复源码扫描；四路径修复候选 7f5566b1 已双审，保持全部 38 阶段、两 worker、固定点、前后来源验证和原限额。正式生成载体 b50c4b10 的十条官方命令全部成功，两轮及最终的五份派生正文逐字相同；随后 Source8 因测试夹具漏接原 PROFILES 常量报 10 项 NameError，原失败及缺少 after-tests 映射的证据 HOLD 保留。夹具修复 [f5b629c1](https://github.com/TrillionniumFoundation/hepta-runtime/commit/f5b629c1077c1ebcb0f78c92f352ee8d3205151f) 已双审并发布，仅恢复受原源码 AST 约束的常量绑定和相关身份；产品源码、八方法、两轮生成及限额均不变，等待新提交自己的结果。[首次失败](audit/evidence/v38/r57-ci162-generation-failure-root-review.json)、[夹具后继](audit/evidence/v38/r57-native-scan-r2-publication.json)[Source](audit/evidence/v38/r57-ci158-source-root-review.json)、[证明 Root](audit/evidence/v38/r57-ci154-selected-proof-root-review.json)、[证明独审](audit/evidence/v38/r57-ci154-selected-proof-peer.json)

与 main 的接口冲突已实现为 [bd5874cc](https://github.com/TrillionniumFoundation/Hepta/commit/bd5874ccb94fd4419ce6555224d269672c9d0ac2)：以 de567cf3 为唯一父，13 个路径改变，3,415 个原叶及全部 1,142 项 SUPPORT authority 保持；来源闭包和新的五字段输出均已接合。新提交自己的 Formal CI160 已通过 152 个不同测试、零跳过，八段命令与该提交的工作流逐字相等；selected CI161 的 Source29、证据7及九次 Lean 中五接受／四预期拒绝也已通过，96 份完整原件与 3,428 叶完整 Git 树已核。Source／Native 仍须各自终态，旧提交结果不转授。[自身 Formal](audit/evidence/v38/r57-ci160-main-formal-root-review.json)、[自身 selected](audit/evidence/v38/r57-ci161-main-selected-root-review.json)[移植复核](audit/evidence/v38/r57-selected-main-port-root-review.json)、[发布](audit/evidence/v38/r57-selected-main-port-publication.json)

Android R4 的浮点 timeout 被 API 拒绝，历史链接和目标执行次数仍为零。R5 对请求剩余 timeout 取整数下界，12 项 Source 控制和独审后，唯一一次实际运行的五阶段均成功。两个准备阶段先于原 120 秒验收时钟；链接／部署／执行在不重置时钟的 57.535 秒内验收，8 个实际 C ABI 返回值匹配。结束后的原件回读错误及 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION 保留；独立保存恢复已完成，3,327,172 B 完整状态从保存端逐字回读相同。Root 的 1,672 项数据核对及独审核到全部 89 份阶段原件、13 次内部捕获和 7,192 B 最终文件与手机前后完整回读相同；恢复没有重跑链接、ADB 或目标。[R4](audit/evidence/v38/r57-android-r4-hold-root-review.json)、[R5 修复](audit/evidence/v38/r57-android-r5-source-root-review.json)、[R5 原件与恢复 Root](audit/evidence/v38/r57-android-r5-actual-root-review.json)、[独审](audit/evidence/v38/r57-android-r5-actual-peer.json)

ARM64 固定对象的实际五项证明已通过并经 Root 独立复核：一项 SAT 非空性、四项 UNSAT，完整 172 B／43 指令与原 864 B ET_REL 对象绑定，owner／worker／outer 均为 0，13 份 owner 原件齐全。实际捕获 2.3021994028240442 秒。它只覆盖原 Python／Z3 模型中的固定对象；R5 的最终 PIE 中完整函数仍为相同 172 B，八处实际 C 调用和动态重定位不覆盖函数均由独立 ELF 解析核实；这项文件绑定尚不等于 PIE／ET_DYN 装载内存、C 调用方或整个进程的语义证明。[实际对象证明](audit/evidence/v38/r57-arm64-actual-root-review.json)

整套 Core／Worker 自托管和逐设备交付仍有具体缺口。高性能以明确工作负载、设备和全部成本下的净收益验收；无条件绝对安全、对所有程序普遍超过 Rust／C++ 不作为可保证关闭的工程结论。

下文的 b602、R53 至 R56 段落是各自封存时点的源码与证据记录；其中“当前”“待”不能覆盖本节的新终态。历史失败和原预算保留。

**下文平台源码深读基线**：Hepta `b6020051d146601d8ba2a270f9d0f76c0331ec47`，tree `2ae3add5a324e44976ffabbcd09109ee20fa765f`，3446 文件；不代表当前 main。源码/Core 可交换、格式/ABI 产物、OS 装载/RX、Runtime 远程执行、GPU/NPU 是五项独立能力。该基线的设备观察属于只读发现；后续R54已实际生成Linux x64、macOS ARM64和Android ARM64三种对象，并完成桌面C ABI的8项有限输入调用；R54时Mac/Android执行尚待；R55已取得Mac有限C ABI8通过，Android另验。设备观察、安装版身份和固定源码分别记录，不互相转授资格。[本轮只读观察][readonly]

## 1. 五个 build profiles 到哪里为止

[当前 Core API][api] 的集合如下。所有 CLI build 都只输出 object；仅 `native` API 另支持 shared。target 不自动选 backend，也没有隐式 fallback；discovery 不签发执行资格。

| 显式 backend | producer 与输入范围 | 格式/ABI 与公共交付边界 |
|---|---|---|
| `native` | Hosted Python，当前 x64 lowerer；默认路线 | `x86_64-unknown-linux-gnu` / ELF64；API object/shared，shared 链接宿主须 Linux x86-64 LP64 |
| `selfhost` | 固定 manifest＋SHA 的 HIA 编译器；有界 primitive v8、scalar exports | 同一 x86 Linux target，object-only；编译器宿主须 Linux x86-64 LP64，不代表整个语言自举 |
| `aarch64-direct` | Hosted Python；primitive v1–v8、当前控制流/资源子集；拒 machine plan/composite/native-helper 选择 | `aarch64-unknown-linux-gnu` / ELF64、AAPCS64，**仅对象** |
| `macos-arm64-scalar-object-hosted` | Hosted Python；v8、单函数/块，u8/u32/u64、const/包装加减乘，≤6 参数/64 操作 | `arm64-apple-macos13` / Mach-O64、A64，**仅对象** |
| `android-arm64-scalar-object-hosted` | 同一有限标量域；无 imports/relocations | `aarch64-linux-android` / ELF64、A64，**仅对象**；未签发 Bionic/JNI/App 交付 |

三个 ARM 公共入口都是 hosted object producer；源码可移植也须落在目标 profile 的输入交集内。不能把 Linux ARM 资源支持移给 Mac/Android 标量域，或把对象存在当成 OS 已加载/RX。[ARM][arm] / [Mac][mac] / [Android][android] 合同仍信任 Python、依赖和文件与已加载代码的对应关系。

历史 b32 的新对话 CLI 试用另外保留了同一 u32 程序的四目标原对象，Linux x64 由独立 C caller 通过 4,108 个有限输入；三个 ARM 对象未执行。该记录来源与本页 b602 不同，不新增当前设备资格。[原件复核](audit/evidence/v38/main9821-fresh-agent-peer.md)

## 2. 本轮设备观察与必需接线

下表只用人类别名。硬件与 OS 读取成功不证明已安装本页源码或完成 HIA 目标执行。

| 设备别名 | 实际只读观察 | 可准备路线与尚缺验收 |
|---|---|---|
| **ai395** | Linux x86_64；Ryzen AI MAX+395 | 按 Linux x64 准备 `native`；另核 LP64、安装与依赖、linked/loaded bytes、RX/ABI、owner 时限与清理。`selfhost` 须另有合格的固定编译器 |
| **desktop** | Linux x86_64；Xeon E5-2673 v3；固定799来源的C链接和8输入调用已通过 | 已有有限整数ABI证据；完整当前安装、全输入和其他设备资格仍另验，不由该用例推断性能 |
| **pocket4** | Linux x86_64；Ryzen AI 9 HX370 | 按实际 x86-64 身份准备 Linux x64 路线；仍须该设备、该安装的完整执行验收 |
| **Mac** | Darwin arm64；Apple M5；32 GiB；固定799a的有限C ABI已8/8通过 | 对象、工具、最终Mach-O及原始调用结果已接合；当前分支、全输入、安装、签名密码学及实测页权限仍另验，不借Linux ARM资源能力 |
| **ROG** | 本次固定硬件读取失败 | OS/ISA 与可用性未确认，不能计为可用 HIA 宿主，也不由别名猜 Windows 或 Linux |
| **AI MAX 所连 Motorola** | 既有USB只读补充：XT2551-3；Android16/API36；arm64-v8a；QTI SM8750 | R56的Android R1／R2都在ai395准备控制文件时因errno122停止，尚未进入链接／ADB／目标阶段；没有新增Android运行资格。普通App仍需Bionic/JNI和系统策略，加速器另验 |

手机补观测在原只读 inventory 之后执行：先取得唯一 USB 授权设备列表，再按实际 serial 读取八项 getprop；原两个任务均 exit0、完整 EOF、空 stderr。公开补充省略 serial 与私有操作身份；未启动 App、安装目标或运行 HIA 程序。[手机只读补充](audit/evidence/v38/attached-android-readonly-observation.json) 原投影中“尚未观察手机”保留其早先时点含义。

对另行确认的 x86-64 Windows 宿主，这五项仍没有 PE/COFF＋Win64 原生路线。已有 Linux VM/WSL 可作为独立 Linux 环境验收，不能把 Linux ELF 当作 Windows 原生 binary。

**历史严格分开**：既有审计表为 Mac **11 程序/22 输入/868 用例，22 loaded-text＋22 RX**；Android 同 **11/22/868、22 object→loaded-text，RX 未资格**。此次未重读设备回执。[Mac retained review][mac-history] / [Android retained review][android-history] 此次全文核过，直接支持各 11/868 与有限 loaded-byte/整数 ABI 记录，Android 明示 `loaded_mapping_permissions_observed=false`。“22 RX”只沿用历史审计表，不能从这两 review 额外推导；22 输入不是 22 程序。旧 source 的结果均不转授 b602。

## 3. 已安装服务的只读发现、LAN 与 GPU/NPU

本轮实际 `h_hia_describe` 与通过服务器引用发起的 `h_hia_read` 已读回 manifest、backend、compiler、target。安装版返回的 SHA256 为：

| 安装版身份 | SHA256 |
|---|---|
| catalog | `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8` |
| worker | `7f767953145e722f4cf62cbb4e3617fa2f9b388f3940ad926b5bb9a7309ae642` |
| backend | `929d12c5e99c8df5cc8c138aad7e9d527560b31dd8953126beec0a2920f0febe` |

该安装声明 target 为 `x86_64-unknown-linux-gnu`、Linux、SysV AMD64；backend 提供 primitive v1–v8 object，`self_hosted=false`、`universal_backend_refinement_proved=false`。运行时 imports 为 `abort/calloc/free/malloc/memcpy/memmove/memset`；compiler 声明不使用外部 assembler、LLVM 或隐式 profitability optimizer。**这些是读回的合同，不是新编译或执行收据。** 该历史安装观察未与R56的Hepta4e49／Runtime22394完整来源闭合，不能签发当前源码的部署资格；该次只读观察没有调用verify、emit、evaluate或adopt。[公开投影][readonly] 保留完整三项 profile 内容，省略私有地址、配置和操作标识。

**Runtime/LAN**：[当前路由][routes] 允许 Mac/Android 经独立管理员 `--hosted-scalar-object-profile` 选择对象 producer，但 `mcp_evaluate_adopt_supported=false`；`aarch64-direct` 的 MCP producer 为 false。五个 build profile 不是远端执行权限清单。目标须另有匹配 installed source/profile、授权、请求/产物身份、资源所有权及超时/撤销/清理回读；源机指针、RX 状态和 operator 可达性不成为另一进程/设备的权限。

**GPU/NPU**：ai395 与 pocket4 本次可见 `/dev/accel/accel0`，只证明设备节点存在，不证明 HIA 已有 NPU backend、算子映射或运行收据。这五项 build profiles 都是 CPU target；不据此断言仓库没有其他研究代码。官方 [Android ABI][android-abi] 与 [Qualcomm CPU/GPU/HTP 后端][qnn] 只说明外部平台条件，不证明 HIA 已接入。未来加速器路线须独立 vendor/device driver、运行库、算子/内存/传输映射和设备资格；手机拥有 NPU 不等于 HIA 自动使用它。

下一步按设备固定 OS/ISA 与源码，选 profile，再验对象/ABI、OS loaded bytes/RX/owner，最后验 Runtime 远程调用。未覆盖平台可显式改用另一已验 CPU 环境，或另验适配宿主上的 Core interpreter；不是隐式退路。**不承诺一份 binary 跑全部，也不由跨平台对象生成推断跨设备性能。**

## 4. complete-pipeline的公开对象与MCP分别验收

公开 `hepta.hia_core_api.build_core_pipeline_object` 保持单模块primitive-v8、Linux x64 object-only、独立manifest SHA、实际源码绑定及从公开入口开始的同一至多20秒期限。Source14 R2已14/14通过；7e741自己的CI142公开Native1实际完成同源cold、原四阶段builder和公开API对象构建，核完整capture及对象接口。它没有执行新生成的对象，也没有授予当前Agent/MCP或安装资格。[Source14](audit/evidence/v38/complete-source14-r2-root-review.json)、[CI142独审](audit/evidence/v38/r56-ci142-7e741-native-peer-review.json)

新Agent source-object接线已经在4e49形成实际发布源码；CI141十条正式生成命令及原Source8均通过，原120秒门保持。4e49完整Source已由CI143实际通过17组1,059个唯一ID，公开Source9与Agent8包含其中；Runtime22394同源MCP已由CI148原日志确认取消；前两场景部分完成，尚无全作业资格。[CI148](audit/evidence/v38/r56-ci148-mcp-cancelled-root-review.json)[CI143](audit/evidence/v38/r56-ci143-4e49-full-source-root-review.json) 该MCP载体仅改58f0的一份工作流，原cold180秒、两worker、对象未执行限制和重启重放不变。原五个build profiles的默认行为与允许域保持，不把这个显式source-export入口当成第六个通用backend或全部平台迁移。[CI141](audit/evidence/v38/r56-ci141-generation-source8-root-review.json)、[同源准入](audit/evidence/v38/r56-current-pair-admission.json)、[当前接线合同](https://github.com/TrillionniumFoundation/Hepta/blob/4e49ae94601dfc000218a929ac12c354da412134/docs/HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)

[readonly]: audit/evidence/v38/installed-mcp-and-lan-readonly-observation.json
[api]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_core_api.py
[routes]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_routes.py
[arm]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_AARCH64_MAIN.md
[mac]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_ARM64_SCALAR.md
[android]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_ANDROID_ARM64_SCALAR.md
[mac-history]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/evidence/hia-aarch64-main-20261211/PR1265_MAC_REVIEW.json
[android-history]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/evidence/hia-aarch64-main-20261211/PR1265_ANDROID_REVIEW.json
[android-abi]: https://developer.android.com/ndk/guides/abis
[qnn]: https://docs.qualcomm.com/nav/home/QNN_general_overview.html?product=924033590759186372

## 5. R54：三种实际对象与设备执行边界

桌面首轮Linux对象已生成，但脚本错误要求空引用而拒绝，原R1 HOLD保留。后继R2复用已核验的固定源码，在独立的小控制目录中实际完成三个目标：Linux x64 ELF 1,024 B、macOS ARM64 Mach-O 524 B、Android ARM64 ELF 864 B，三个子进程及原outer均exit0。Root与独立审阅分别核对完整二进制、59个逻辑记录/31份正文、8份260文件来源快照、83个已加载模块，以及控制/Python前后身份；两个ARM对象的172 B文本相同，格式与符号约定不同。Linux精确保留abort导入，两ARM无未定义符号。原R1 HOLD及旧复制准备UNKNOWN保留，未知任务没有重启。桌面后续C阶段已完成一次链接和一次8输入调用：完整144 B stdout与Root独立BigInt oracle一致，stderr空，原outer与目标均exit0；16,344 B PIE前后逐字一致。Root另读全部45名字/34正文及9份原transport响应，并将247 B HIA文本接合到最终PIE：239字节不变，两处共8字节PLT32重定位逐项算符号地址。260源文件、16项工具、4份前后快照与4个加载模块身份一致，原同一120秒case实际15.849秒，含编排与回读，不作性能成绩。该有限桌面ABI结果不覆盖Mac/Android执行、JNI/App或全部输入安全。[C完整原件](audit/evidence/v38/lan-desktop-c-capsule.json)、[C Root复核](audit/evidence/v38/lan-desktop-c-root-review.json)[R2完整原件](audit/evidence/v38/lan-desktop-r2-capsule.json)、[Root](audit/evidence/v38/lan-desktop-r2-root-review.json)、[独审](audit/evidence/v38/lan-desktop-r2-peer-review.json)、[C阶段准入](audit/evidence/v38/lan-desktop-c-root-admission.json)

Android原timeout帮助命令返回125与完整帮助文本；它未执行HIA对象、App、GPU或NPU程序。跨平台的下一项是原对象与各机链接器/SDK/ABI、实际加载及八项有限输入的结果逐台接合；手机CPU、JNI/App及GPU/NPU各自需要验收。当前主线快照及后继结果见[CURRENT](CURRENT.md)。

## R55 实际设备更新（历史时点）

Mac33,736B PIE及172B HIA文本、8次C调用目标与完整144B oracle输出均已核对；52名字／41正文及私有原传输完整保留。这是固定799a有限ABI结果，不覆盖当前分支、全输入或性能。Android新唯一授权USB匹配XT2551-3/API36/arm64-v8a/SM8750；实际4096页、UID2000、五个Bionic/linker/toybox文件及/data挂载已核，尚无HIA链接或目标执行。[Mac Root](audit/evidence/v38/lan-mac-c-r2-root-review.json)、[Android Root](audit/evidence/v38/android-readonly-root-review.json)

## R56：Android准备失败与机器证明边界

Android C阶段仍无运行结果。R1与改用另一tmpfs的R2，两次desktop准备均通过；固定260份源／12项工具保持。两次ai395都在写android_case.py时返回errno122（EDQUOT），尚未进入120秒case时钟、链接、ADB或目标。它们是已知准备失败，不是目标ABI失败、UNKNOWN或Android运行PASS。两份Root回执分别记录1,303,940／1,320,978 B私有wire本地保存；本版不据此声称后续耐久归档已读回。R3实际第一次desktop状态观察遇到SSH255，随后只恢复同一个原job，取得outer0、完整420 B stdout及124,408 B准备结果；Root已接合全部260源。控制器没有恢复派发后续阶段，仍为HOLD：relay、120秒case时钟、链接、ADB与目标均未开始。恢复成功的准备结果不改写R1／R2，也不构成Android执行资格。后继保存回执已确认R2／R3共七份私有原件、2,109,217 B完成保存与完整字节读回；本版核对的是公开保存回执及原pin，不重新展开私有原件，也不扩大执行资格。[七份原件保存回执](audit/evidence/v38/r56-android-r2-r3-private-preservation-receipt.json)[R3实际Root复核](audit/evidence/v38/r56-android-r3-actual-root-review.json)[R1 Root](audit/evidence/v38/r56-android-r1-preparation-root-review.json)、[R2 Root](audit/evidence/v38/r56-android-r2-preparation-root-review.json)、[desktop完整准备](audit/evidence/v38/r56-android-r1-desktop-preparation.json)

| 要证明的层次 | 当前可使用的依据 | 仍须取得的结果 |
|---|---|---|
| 同Core的ARM对象 | 原864 B Android ELF对象、有限AArch64编码／符号checker的明确支持域 | 不能因此声称任意Core、完整ISA或所有对象性质已证明 |
| Android链接后文件 | 控制器要求实际ELF、工具／设备身份及完整172 B HIA文本接合 | 当前尚未链接；动态ET_DYN／PIE不符合现有静态linked validator的接受合同，不能跳过该拒绝来签发证明 |
| 实际加载与C ABI | 原设备OS/ISA/资源只读记录可用于固定下一case | 新linked bytes、loader依赖、八项有限调用原流和期限／清理结果；仍不是全输入证明 |
| App、Runtime与GPU/NPU | 官方平台ABI和各自驱动／运行库条件 | JNI/App权限、当前源码服务安装及每个加速器backend独立验收 |

原对象checker可用于它实际接受的ET_REL子集。新载体固定799a的原公开CLI、261份来源和同一15,000 ms owner总期限，五查询仍是一个SAT非空前提加四个UNSAT义务；目前只完成静态核对，未运行solver。其Python／Core／A64整数栈模型、CPython及固定Z3仍是可信基础，不称Lean或完整ISA证明。现有linked parser明确要求ET_EXEC并拒绝动态段、解释器及未定义导入，故Bionic／linker64的动态ET_DYN PIE须另补合适连接命题。仅比对文本、读ELF头或看到一次C输出，不能替代完整链接语义证明。[对象载体独审](audit/evidence/v38/r56-arm64-object-proof-controller-peer.json)

Mac R2新增独审已将控制、原请求／终态、完整Mach-O和144 B oracle接合，支持固定799a的这八项有限ABI调用。原R1环境拒绝仍保留；HDG1内层link/run返回值与外层任务exit0分别核对，没有把未单独序列化的OS waitid当原始receipt，也没有把段标志当实时RX权限。[Mac独审](audit/evidence/v38/r56-mac-r2-peer-review.json)

后续按当前已授权设备和固定输入修复准备条件，再用明确的新控制版本进入链接／执行；不换身份、不延长预算，也不由主机空闲总容量推断用户quota已足。跨设备共享的是受支持的源码和合同，目标对象、系统加载、服务和加速器仍逐项验收。

## R57 平台执行与证明状态

同一 Core 的三种目标对象已经取得；桌面、Mac 和 Android 的有限 C ABI 结果属于各自原机记录。Android R4 在链接任务创建前因浮点 timeout 被 API 拒绝，历史执行数保持为零。R5 使用原剩余时钟的整数下界，12 项 Source 控制和独审后完成唯一一次实机验证：五阶段均 succeeded，8 输入返回值匹配；两个准备阶段在原 120 秒验收时钟开始前完成，链接／部署／执行在该窗口的 57.535 秒内验收。完整 7,192 B 最终文件与手机端前后回读已由 Root 独立核对。原件保存回读错误单列为 EVIDENCE_HOLD_AFTER_FINITE_OBSERVATION；完整状态已完成保存端逐字回读；Root1,672 项数据核对与独审均完成，恢复未重新运行链接或目标。[修复与 Source](audit/evidence/v38/r57-android-r5-source-root-review.json)

ARM64 原固定 ET_REL 对象的五项义务已实际取得一 SAT 与四 UNSAT，完整 172 B／43 条指令、Core 与对象 SHA、261 份来源和固定 Python／Z3 的前后身份均接合。13 份必需 owner 原件齐全，owner、worker、outer 均退出 0。原 isolated validation 文件仍是 partial_diagnostic；成功依据是完整 owner／worker 报告、stdout receipt SHA 和实际 outer 终态的共同接合。[Root 独立复核](audit/evidence/v38/r57-arm64-actual-root-review.json)

这五项证明针对固定对象的明确整数、栈、callee-state、返回地址和结果模型。Android R5 针对 Bionic、PIE／ET_DYN 与当前设备的八次有限 C ABI 观察；当前实际 4 KiB 页面及单一 ELF 布局不能自动证明其他页面配置、设备或完整 ABI。对象证明没有覆盖加载后的内存与文件字节对应；八个输入也不是对全部输入或整个进程的证明。

GPU／Hexagon NPU 需要独立 kernel／算子 lowering、执行接口与数值语义验收；LAN 提供连接，逐设备的 OS／ISA／ABI／Runtime 仍要接线。CPU 标量验证不签发手机 App、GPU 或 NPU 能力。
