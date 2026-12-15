# b602 跨平台、LAN 与手机：能力与验收矩阵

**固定审计分支**：Hepta `b6020051d146601d8ba2a270f9d0f76c0331ec47`，tree `2ae3add5a324e44976ffabbcd09109ee20fa765f`，3446 文件；不代表当前 main。源码/Core 可交换、格式/ABI 产物、OS 装载/RX、Runtime 远程执行、GPU/NPU 是五项独立能力。本页未新增设备探测、执行、solver 或 artifact 下载。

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

## 2. 设备条件与必需外部接线

| 设备/条件 | 当前可准备路线 | 尚需该设备、该源码的验收；显式退路 |
|---|---|---|
| ROG / AI MAX / 其他 **x86-64＋Linux** | `native`；固定编译器合格后才选 `selfhost` | 核 OS/LP64、安装与依赖身份、实际 linked/loaded bytes、RX/ABI、owner 时限/清理；机型名和 LAN 可达不算部署 |
| ROG / AI MAX / 其他 **x86-64＋Windows** | 五项中无 PE/COFF＋Win64 路线 | 原生需独立 Win ABI/loader/backend。已配置 Linux VM/WSL 可另按 Linux 环境验收，不把 Linux ELF 当 Windows 原生 binary |
| **Mac ARM64** | 有限标量 Mach-O 对象 | Apple linker/SDK、适用签名/装载策略、loaded bytes/RX/整数 ABI 与 owner；不借 Linux ARM 的资源能力 |
| **pocket4 Linux** | ISA 为 x86-64 则走 Linux x64；为 AArch64 则走 ARM 对象路线 | 不由名称猜 ISA/安装；确认目标 ABI，再验链接、实际装载/执行与 owner |
| **razr Android ARM** | 确认为 AArch64/arm64-v8a 后，Android 有限标量 ELF | 核用户态/ABI/API、受控运行宿主及系统执行策略；普通 App 另需 NDK/linker、Bionic/JNI 等接线，历史 syscall observer 不等于 App 已交付 |

**历史严格分开**：既有审计表为 Mac **11 程序/22 输入/868 用例，22 loaded-text＋22 RX**；Android 同 **11/22/868、22 object→loaded-text，RX 未资格**。此次未重读设备回执。[Mac retained review][mac-history] / [Android retained review][android-history] 此次全文核过，直接支持各 11/868 与有限 loaded-byte/整数 ABI 记录，Android 明示 `loaded_mapping_permissions_observed=false`。“22 RX”只沿用历史审计表，不能从这两 review 额外推导；22 输入不是 22 程序。旧 source 的结果均不转授 b602。

## 3. LAN 与 GPU/NPU

**Runtime/LAN**：[当前路由][routes] 允许 Mac/Android 经独立管理员 `--hosted-scalar-object-profile` 选择对象 producer，但 `mcp_evaluate_adopt_supported=false`；`aarch64-direct` 的 MCP producer 为 false。五个 build profile 不是远端执行权限清单。目标须另有匹配 installed source/profile、授权、请求/产物身份、资源所有权及超时/撤销/清理回读；源机指针、RX 状态和 operator 可达性不成为另一进程/设备的权限。

**GPU/NPU**：这五项都是 CPU target；不据此断言仓库没有其他研究代码。官方 [Android ABI][android-abi] 与 [Qualcomm CPU/GPU/HTP 后端][qnn] 只说明外部平台条件，不证明 HIA 已接入。未来加速器路线须独立 vendor/device driver、运行库、算子/内存/传输映射和设备资格；手机拥有 NPU 不等于 HIA 自动使用它。

下一步按设备固定 OS/ISA 与源码，选 profile，再验对象/ABI、OS loaded bytes/RX/owner，最后验 Runtime 远程调用。未覆盖平台可显式改用另一已验 CPU 环境，或另验适配宿主上的 Core interpreter；不是隐式退路。**不承诺一份 binary 跑全部，也不由跨平台对象生成推断跨设备性能。**

[api]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_core_api.py
[routes]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/hepta/hia_routes.py
[arm]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_AARCH64_MAIN.md
[mac]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_ARM64_SCALAR.md
[android]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/HIA_DIRECT_ANDROID_ARM64_SCALAR.md
[mac-history]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/evidence/hia-aarch64-main-20261211/PR1265_MAC_REVIEW.json
[android-history]: https://github.com/TrillionniumFoundation/Hepta/blob/b6020051d146601d8ba2a270f9d0f76c0331ec47/docs/evidence/hia-aarch64-main-20261211/PR1265_ANDROID_REVIEW.json
[android-abi]: https://developer.android.com/ndk/guides/abis
[qnn]: https://docs.qualcomm.com/nav/home/QNN_general_overview.html?product=924033590759186372
