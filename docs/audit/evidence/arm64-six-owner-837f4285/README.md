# 837 新生产的六组件 ARM 对象与 Mac / Android 真机证据

本目录绑定源码 `837f428583b8c2c781385220b2e18531b9cfc2ed`、tree `a776963e320ae41b522c78125d241a101bed17a2`，共 3,231 个跟踪文件。结论为有限标量 profile 的新生产与真实消费 PASS：Linux x86-64 上实际运行六个 HIA 组件产生两种目标共 22 个对象，Mac ARM64 与 Android ARM64 各消费其中 11 个对象并完成 868 次正确函数调用，合计 1,736 次。

这批对象是本轮从 837 新生产的工件。e857 原 CI 约 875 MB 归档仍未取回逐件核验，不能将新结果改标为旧归档的保管链证明，也不能转移给 ac8 + 837 的未来共同源码。

## 来源与各阶段的原作业

| 阶段 | 原作业 | 原预算与结果 |
| --- | --- | --- |
| 匹配源码 classic cold | `1a26ea89dc0-10ced-12bcf` | 已有独立 837 记录，11 / 5,049 通过；本次未重复执行 |
| 六组件与输入准备 | `1a26ed04379-10ced-12e57` | 成功，固定新 B3 及六组件 source/image/compiler pins |
| macOS 对象生产 | `1a26ed0e88d-10ced-12e61` | 原 180 + 3 秒；60.320000312 秒，11 对象、135 个实际 worker 进程，完整回收 |
| Android 对象生产 | `1a26ed22f2e-10ced-12e79` | 原 180 + 3 秒；59.974416980 秒，11 对象、135 个实际 worker 进程，完整回收 |
| 严格 retained reader 收口 | `1a26ed37a3c-10ced-12e94` | 成功，两个目标均核对完整 22 行及 210 个保留文件 |
| Mac 真机原消费者 | `1a26edba555-10ced-12f20` | 原整体 90 秒；3.2899074158631265 秒，成功退出，11 程序 / 868 次调用 |
| Android 原消费者 v1 | `1a26ee15596-10ced-12f8e` | FAIL；compile-assembly 报 Disk quota exceeded，尚未调用目标程序 |
| Android 原消费者 v2 | `1a26ee509ce-10ced-12fd4` | 原整体 240 秒（内含 45 秒清理预留）；3.192405809648335 秒，成功退出，11 程序 / 868 次调用，设备目录清理确认 |

匹配 cold 报告 SHA-256 为 `595f9cf44960d6241b299c0ef3d203fc3ca7a87cb57c767b08a221381af2ea2a`，B3 为 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e`。完整 cold 的原证据另见 [已公开记录](https://github.com/TrillionniumFoundation/Hepta/tree/a4f4ed05948411fdc0b62e6fbbafcc25dbe41cb5/docs/audit/evidence/arm64-cli-adapter-837f4285/cold-v1)。

六组件为 JSON decode、canonicalize、Core admission、scalar packet、whole-function ARM lowering 与 object container。生产 driver 调用实际 builder 和原 one-request worker，使用官方 Session / ToolClient；未使用 SyntheticSubjects。每个 worker 保持 20 秒、每个 context 保持原 60,000 ms。生产阶段 `target_native_calls=0`，真实 ARM 执行仅发生在后续消费者阶段。

Android v1 的原 FAIL、诊断和 v2 均保留在同一消费者 ZIP。诊断将失败定位到 `/tmp` 用户配额；只把 `TMPDIR` 改到独占任务目录，探针成功后单独运行 v2，没有修改 837 源码、消费者或预算。v1 原 summary SHA-256 为 `6c6082eacf98d769b015de0cd3fd3643a9b54ca2e48a7f34c0c08fc70e9bc2da`。v2 不是覆盖、重标 v1 的成功记录。

## 实际观察与范围

| 项目 | Mac ARM64 | Android ARM64 |
| --- | --- | --- |
| 原 summary SHA-256 | `9141f1dc42d132da1823823c68989253608f7ae23732c8d0fca8fc2bde1795ee` | `8ce41afdcf1ef4e3cf731725c2efe2607bdf6acbb130e6e90a659e97e9714a99` |
| 原 observer stdout SHA-256 | `944e5e7b6ace5533b14df6780fd88148b32557afb1cd37efab9c1cbd6f7a1e39` | `f7be5748d5a4c938cf47835e5c928044e4153873827e79a80ad5cdf3291ef858` |
| 正确结果 | 11 程序，868 次完整 X0 观察 | 11 程序，868 次完整 X0 观察 |
| 整数 ABI | x18、x19–x29、SP 恢复及对齐 | x18、x19–x29、SP 恢复及对齐 |
| 目标字节 | 对象 text、最终链接函数与加载前后字节绑定 | 对象 text、最终链接函数与加载前后字节绑定 |
| 实际映射权限 | 执行前后 RX；不主张永久不可变 | 未观察；ELF 段声明检查不等于实际页权限 |
| 清理 | 原进程终态与 capture 回收 | 原进程终态、设备执行终态、设备目录清理确认 |

两台消费者都核对完整 3,231 文件源码清单及 fixture/工件的前后身份，不在目标机重新生成这 22 个对象，也不在目标机映射 Linux 六组件 image。Mac 使用预先观察的 Apple SDK 与 clang 构建独立 observer；完整 SDK 树未逐文件哈希。Android 使用实际设备与独立 observer；一次目标程序 invocation 内完成 868 次函数调用。

这组记录没有授予整个 ABI 的形式化证明、FP/SIMD 寄存器覆盖、ARM 编译器宿主自举、完整 HIA 语言覆盖、手机应用/Bionic/JNI 交付、Rust Runtime MCP/SSH 联合资格或整套原生发布资格；没有以这些短任务的 wall time 声称性能优势。目标机器码的执行也不等于 refinement proof 或绝对安全证明。

## 文件清单与恢复

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `PRODUCER_TRANSFER.json` | 714 | `35fb307afc754eb66ee91c7111bd333aea38ca75d109f89d9ef2bf3f37df1743` |
| `PUBLIC_ANDROID_SUMMARY.json` | 20,618 | `88444b47c73c6feddcb67dc5aac2f8ce3866b067353517eb3eb521a278d5ef95` |
| `PUBLIC_MAC_SUMMARY.json` | 11,746 | `eb074f82d3583b03e7b30aa6c320895e62c83690af777a5b6c00af1f164bb8bd` |
| `PUBLIC_PRODUCER_SUMMARY.json` | 4,588 | `9de5b69bf530ea52ea89a9614775c4fa7277d5d6eb736e001d4a7aa65e9cbe01` |
| `ROOT_PLATFORM_REVIEW.json` | 1,642 | `fe2b28b1e1a048b337384827146ff0c4b216ee751c16fafcba2e5d589d608f64` |
| `android-original-evidence.zip` | 613,304 | `ef17405fa4aec813692d71e49443fef28e7aeb2d9569eb3faf04ce761fbf6b71` |
| `mac-original-evidence.zip` | 531,297 | `2659a09c093e66b861e63e11191d8936fda951c6e21f14b57944e39b5c633c44` |
| `producer_driver.py` | 25,077 | `e0c1ee21cfbbbb094fe1b8d507a6991d09e162a78321a1aad8c69d54d9a09376` |
| `source-manifest.json` | 406,144 | `c82dfff53655ace5028c94a34d1b4614928c39f2ef31f81939e8837c73ce8ccf` |
| `strict-reader.json` | 1,748 | `6913fad8912baa54b74e7ed00c92db9c6202d9347a64e86a23500fc481e2fa58` |
| `subjects-bundle.zip` | 528,040 | `f0f521e043f7f1ce326c5a9eb885c369621a5e2311cc56f5d4d2d049a0710628` |

三个 ZIP 均以原 binary Git blob 发布，未转换为文本分片。`subjects-bundle.zip` 内含 210 个原文件；`subjects-manifest.json` SHA-256 为 `b3347bb50f6edc4117d60e4790f82dea9a6af413674f86ce10a7cb28c849e287`。它固定两目标各 11 行的顺序，以及原 import/emit 请求、报告、诊断、canonical Core、build receipt、对象、六组件来源与完整 Git 源映射。它不含原 Linux 组件 image 或继承环境请求。

`source-manifest.json` 是供原消费者核对的完整 `{path: sha256}` 清单，特意放在 ZIP 和严格 bundle 目录之外，避免改变严格 reader 的精确文件库存。源映射含 3,231 项、406,144 字节，SHA-256 为 `c82dfff53655ace5028c94a34d1b4614928c39f2ef31f81939e8837c73ce8ccf`。

Mac ZIP 含原 summary、observer stdout/stderr、observer 源码/可执行文件、11 个对象、准备与原作业终态记录。Android ZIP 含 v1 FAIL、配额诊断、TMPDIR 修正记录、v2 原 summary/observer/对象和清理记录。设备身份原始输出已按原 qualifier 的公开保留规则省略，并保留其原摘要；没有发布设备序列号、凭据或原继承环境。Mac 明示的工具 PATH 与 `PYTHONDONTWRITEBYTECODE=1` 是准备命令的一部分；工件内的原绝对路径为来源绑定保留，不代表恢复时必须复用旧私有目录。

恢复时先按表核对 ZIP 摘要，再在新空目录解压：拒绝绝对路径、`..`、重复路径和符号链接；保留原文件字节。把源清单留在 bundle 外。读取这些证据不需要运行归档中的任何二进制。`strict-reader.json` 只是严格读取观察，不能独自证明历史生产发生；实际生产作业终态及两台消费者记录分别提供本次新观察。`ROOT_PLATFORM_REVIEW.json` 记录根审计对原摘要、868 + 868 结果、ABI 和加载字节的独立读取，没有再次执行目标代码。
