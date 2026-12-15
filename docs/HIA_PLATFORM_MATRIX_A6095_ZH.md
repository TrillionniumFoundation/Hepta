# 平台、LAN 与手机：固定源码与只读观察

**固定审计分支**：Hepta `b6020051d146601d8ba2a270f9d0f76c0331ec47`，tree `2ae3add5a324e44976ffabbcd09109ee20fa765f`，3446 文件；不代表当前 main。源码/Core 可交换、格式/ABI 产物、OS 装载/RX、Runtime 远程执行、GPU/NPU 是五项独立能力。本轮新增设备硬件信息与已安装服务的只读发现，没有新增编译、目标执行、solver 或 artifact 下载。设备观察、安装版身份和固定源码分别记录，不互相转授资格。[本轮只读观察][readonly]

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
| **desktop** | Linux x86_64；Xeon E5-2673 v3 | 同一 Linux x64 路线；本次未执行 HIA 程序，不由 CPU 型号推断已部署或性能 |
| **pocket4** | Linux x86_64；Ryzen AI 9 HX370 | 按实际 x86-64 身份准备 Linux x64 路线；仍须该设备、该安装的完整执行验收 |
| **Mac** | Darwin arm64；Apple M5；32 GiB | 可准备有限标量 Mach-O 对象；还需 Apple linker/SDK、适用签名/装载策略、loaded bytes/RX/整数 ABI 与 owner；不借 Linux ARM 资源能力 |
| **ROG** | 本次固定硬件读取失败 | OS/ISA 与可用性未确认，不能计为可用 HIA 宿主，也不由别名猜 Windows 或 Linux |
| **AI MAX 所连 Motorola** | 后续 USB 只读补充：XT2551-3；Android 16/API 36；arm64-v8a；QTI SM8750 | 已确认该连接设备报告的 OS/ABI；当前 HIA 安装、对象装载、生成目标执行与 NPU 尚未验收。普通 App 仍需 NDK/linker、Bionic/JNI 和系统策略接线 |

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

该安装声明 target 为 `x86_64-unknown-linux-gnu`、Linux、SysV AMD64；backend 提供 primitive v1–v8 object，`self_hosted=false`、`universal_backend_refinement_proved=false`。运行时 imports 为 `abort/calloc/free/malloc/memcpy/memmove/memset`；compiler 声明不使用外部 assembler、LLVM 或隐式 profitability optimizer。**这些是读回的合同，不是新编译或执行收据。** 该安装尚未与本轮 Hepta b602／5be8 或 Runtime a4b8 的完整来源对应，不能签发这些源码的部署资格；本次没有调用 verify、emit、evaluate 或 adopt。[公开投影][readonly] 保留完整三项 profile 内容，省略私有地址、配置和操作标识。

**Runtime/LAN**：[当前路由][routes] 允许 Mac/Android 经独立管理员 `--hosted-scalar-object-profile` 选择对象 producer，但 `mcp_evaluate_adopt_supported=false`；`aarch64-direct` 的 MCP producer 为 false。五个 build profile 不是远端执行权限清单。目标须另有匹配 installed source/profile、授权、请求/产物身份、资源所有权及超时/撤销/清理回读；源机指针、RX 状态和 operator 可达性不成为另一进程/设备的权限。

**GPU/NPU**：ai395 与 pocket4 本次可见 `/dev/accel/accel0`，只证明设备节点存在，不证明 HIA 已有 NPU backend、算子映射或运行收据。这五项 build profiles 都是 CPU target；不据此断言仓库没有其他研究代码。官方 [Android ABI][android-abi] 与 [Qualcomm CPU/GPU/HTP 后端][qnn] 只说明外部平台条件，不证明 HIA 已接入。未来加速器路线须独立 vendor/device driver、运行库、算子/内存/传输映射和设备资格；手机拥有 NPU 不等于 HIA 自动使用它。

下一步按设备固定 OS/ISA 与源码，选 profile，再验对象/ABI、OS loaded bytes/RX/owner，最后验 Runtime 远程调用。未覆盖平台可显式改用另一已验 CPU 环境，或另验适配宿主上的 Core interpreter；不是隐式退路。**不承诺一份 binary 跑全部，也不由跨平台对象生成推断跨设备性能。**

## 4. complete-pipeline 已实现，当前仍待执行验收

新公开 `hepta.hia_core_api.build_core_pipeline_object` 已完成静态合流候选a246515：显式source-export、primitive-v8单模块Core、Linux x86-64 ELF object-only，要求独立operator manifest SHA及同一入口期限。当前快照尚未移动代码分支，Source14与真实Native1也未执行。原五个 `build_profiles()`、`build_core()` 和CLI选择保持原合同；候选不是第六个可选profile，也未接入Agent/MCP或安装版。[完整来源及边界](audit/evidence/v38/complete-source-candidate-index.json)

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
