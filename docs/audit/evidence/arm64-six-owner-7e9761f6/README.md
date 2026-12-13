# 7e9761：六个原生组件、22 份 ARM 对象、两台真机及逐对象证明

本目录保存一组新产生、绑定同一精确来源的有限资格，保留原执行、原消费、原证明、先前失败以及一次状态未知的启动。证据所在报告分支本身不是被测源码树；本目录不宣布仓库完整 CI、完整语言或整个原生发行版合格。

## 精确来源

| 项目 | 身份 |
|---|---|
| 被测 Hepta commit | `7e9761f656f1ebb271f60927faa6514afbc70fcd` |
| 被测 Git tree | `79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca` |
| 完整源码 | 3,250 个跟踪文件；`source-manifest.json` SHA256 `8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81` |
| 严格 retained manifest | `subjects-manifest.json` SHA256 `910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7` |
| 本次 AI 主机原 cold | SHA256 `07bda1299c171e479d5a48590ad1bb0459f8529a3e5e16e4dd4241226af01773` |
| 本次 B3 | 673,413 B；SHA256 `9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e` |
| Catalog | SHA256 `ef8811bbcdc763c7cd8729a4429c624db92b1c04c045281fbd7955e35f76c55c` |

被测源码见 [固定 commit](https://github.com/TrillionniumFoundation/Hepta/commit/7e9761f656f1ebb271f60927faa6514afbc70fcd)。`source-manifest.json` 必须置于解包后的严格 bundle 之外；它不是 bundle 的第 211 个成员。

## 实际执行与原预算

| 阶段 | 原操作身份 | 实际结果与范围 |
|---|---|---|
| AI 主机 fresh classic cold | `1a26f22c37b-10ced-13403` | 11/11 外层与 5,049/5,049 内部检查；70.473280011 秒；原 180+3 秒；清理完成；3,250 文件前后相同。 |
| 六组件 prepare | `1a26f2597f1-10ced-1344a` | 实际构建 core admission、ARM scalar lowering、object container、JSON decode、JSON canonical、scalar packet；绑定上面的本机 cold/B3。 |
| macOS 目标对象生产 | `1a26f25fa4b-10ced-13457` | 11 个原对象；135 个实际 worker 进程；51.899677244 秒；原 180+3 秒；清理完成。 |
| Android 目标对象生产 | `dpty-4b2dc3c197af1b3d244c8ec0ac13602266fb1708be996a8247dff5032d2026ec` | 11 个原对象；135 个实际 worker 进程；80.366281368 秒；原 180+3 秒；清理完成。 |
| 严格 bundle 收口 | `dpty-bf27bb24e422ce8e12870407e0ff42336272746d3b5200e412df61fdc4168fa0` | 两 target 的原严格 reader 均通过；22 对象，210 文件。 |
| Android 真机消费 | `1a26f304c17-10ced-13532` | 原程序一次 invocation，11 程序、868 输入；原 240 秒整体预算含 45 秒清理预留；1.8071522898972034 秒；设备目录清理确认。 |
| Mac 真机消费 | `1a26f3a34e0-10ced-135d3` | 原 90 秒整体预算；11 程序、868 输入；原 native observer 成功；完整终态与 stdout 保留。 |
| 22 对象公共 CLI 证明 | `1a26f3bcfda-10ced-135ea` | 22/22 成功；110 项义务＝22 个 SAT 非空前提和 88 个 UNSAT；每对象 CLI 原 15 秒，外层 capture 15 秒及原 3 秒清理；无重试。 |
| Mac 独立后验审查 | `1a26f46c50d-10ced-136aa` | 只读原件，独立 stdlib 计算及 Mach-O 解析通过；不再执行目标、solver、编译器或链接器。 |

两个生产 owner 的原始、未增补收据分别是 `PRODUCER_OWNER_MACOS.json` 和 `PRODUCER_OWNER_ANDROID.json`。bundle 内另保留 returned/enriched 收据，二者未混为同一原件。worker 原 20 秒、每个 context 原 60,000 ms 均未扩大。生产阶段 ARM 目标调用数为 0；两台真机的 1,736 次函数调用属于后续消费者。上述时间是原执行记录，不是匹配性能实验。

## 五个完整二进制归档

| 文件 | 字节数 | SHA256 | 原件范围 |
|---|---:|---|---|
| `subjects-bundle.zip` | 529,209 | `c50568b041d76923468e4662c8e5867ba2601b1406dce3134741b4f31aafd640` | 210 个严格受核验文件：22 对象、实际 import/emit 输入输出、原 Core/cases、六组件 manifest、完整来源清单和 producer anchors。 |
| `ai-cold-original-v1.zip` | 3,211,686 | `2557cc6ddb2bacc1234f0231f12b9c4bcd816aa215ad7da307b0c6b0c68204ba` | 13 项白名单；完整原 cold、33,556,758 B 的完整 nested qualification JSON、B3、原 owner、命令与源码前后清单；原始总量 35,325,702 B。 |
| `mac-retained-original-v1.zip` | 609,461 | `a5bbd260734c1ffa50783c507cbaedc3f4ad7c48a4079583d28658869481a3a5` | 29 项；原 1,282,281 B summary、269,626 B observer stdout、11 对象、实际链接 observer、原观察/就绪记录和独立后验审查。 |
| `android-original-evidence.zip` | 548,399 | `656c4b3302e5d1d72719c949f020023a813cb2763d6db6946dd5c359b8841f1c` | 原 Android 消费及已核验清理证据；完整库存见 `ANDROID_ARCHIVE.json`。 |
| `supplied-object-proofs-v1.zip` | 1,138,412 | `8328c9b3246cf694ceb7aa90d10368df79b6a8d19fd5b3f0efc493ec29d78fe7` | 383 项；22 份原 attempt/worker、110 份实际 SMT2、真实 Core/对象快照、stdout/终态观察、前后清单及 driver；原始总量 4,187,635 B。 |

ZIP 均作为原二进制 Git blob 发布，不是 Base64 文本。逐成员字节数、SHA256、CRC 已核验。公开包排除原继承环境请求；必要的原路径用于字节绑定，公共摘要不带设备序列号。

Android 已由另一审查者完整读取并发布在 [固定来源目录](https://github.com/TrillionniumFoundation/Hepta/tree/7be4bd6bd976c23dcbe489fdab5507696f7cf6d3/docs/audit/evidence/common-7e9761f6-android-retained)。本目录复用其原字节和审查，没有重跑原资格。

## 物理消费者与后验审查

同一套 11 个 Core 程序覆盖 u8/u32/u64 常量、模加、模减、模乘，六参数 u64 及常量返回。三个 u8 程序分别穷举 256 个输入；较宽整数使用原边界样本，六参数使用原九组输入；每平台 868 次函数调用。

Mac 和 Android 均保留完整 X0、x18、x19–x29、SP，以及运行前后实际加载字节。独立审查从原 retained canonical Core 用 stdlib 模运算计算全部结果，逐行核对原观察，并绑定对象、实际链接函数和实际加载前后字节。审查自身不再执行函数。

Mac 的 6 整数映射字段分别是函数指针、image base、region、size、当前 protection、maximum protection。独立 Mach-O 解析核对符号区间、ASLR 地址关系、完整函数覆盖和前后相同的 RX=5 映射。Android 的实际加载映射权限未观察；ELF 段声明不能写成已测得运行时 RX。两者均没有完整 FP/SIMD 或整个 ABI 的证明。

`ROOT_MAC_REVIEW.json` 与 `ANDROID_INDEPENDENT_REVIEW.json` 是执行后的独立审查，不能倒写成当时运行前已经执行的 gate。此范围不包含 Bionic/JNI、App 安装、所有手机或任意局域网设备。

## 22 个原对象的有限模型证明

公共 `check_hia_arm64_scalar_object.py` 来自被测 commit 的 [tools 目录](https://github.com/TrillionniumFoundation/Hepta/tree/7e9761f656f1ebb271f60927faa6514afbc70fcd/tools)。driver 传入原 canonical Core、原对象、两者 SHA256、精确 target、全新输出和原 `--timeout-ms 15000`；不发射替代对象，不修改检查器。

每次成功同时要求原 CLI 退出 0、stdout 绑定实际 attempt 收据哈希、owned worker 原终态和清理、真实输入快照、checker/solver 身份前后不变，以及五项义务：调用者前提非空、栈访问处于已拥有且初始化的 frame、整数 callee 状态和 SP 保持、完整直线代码正常返回、完整 X0 等于 Core 结果零扩展。

入口整数寄存器可有任意 64 位值，逻辑实参由声明宽度低位决定。模型依赖有效私有且不回绕的 576 B 栈区、对齐 SP、有效 LR、已检查 text 按原字节映射，以及可信的 Python 模型、Core admission、CPython 和固定 Z3 4.15.4。它不是整个 Arm ISA、整个 ABI、整个编译器的机器证明；不覆盖浮点/SIMD、并发、信号、硬件故障、栈耗尽、时间/侧信道、PAC 或完整进程安全。

SMT 结论只针对 supplied object，不证明 linked/loaded 镜像，也不授予部署、执行或 adopt 权限。上节真机字节观察单独保留，不扩张这些 SMT 的证明范围。

## 原失败及未知状态

父候选 b59 的两个生产 owner 曾成功，但原 finalizer 拒绝 bundle：reader 完整安装角色漏掉 scalar-leaf 资产，与实际 worker 身份不一致。`B59_ORIGINAL_STRICT_READER_FAILURE.json` 保留原 2,048 B 诊断，SHA256 `c8783d21260380686f5b71e81f77e82f94b49e9919b6ed1149b658f34881bc60`。7e 另行修正 reader/publisher 角色并取得自己的新 cold、生产、消费和证明，未修改父候选原失败。

本次 Android 生产首次 durable launch `1a26f2755c0-10ced-13478` 是 launch_unknown。专用 retirement fence 阻止其未来启动后，历史结果仍 unknown，既不等于成功，也不证明从未产生副作用。重新核对相同 source/plan/driver 和输出条件后，独立新 PTY attempt 完成生产；原 key 未重放。`ANDROID_UNKNOWN_LAUNCH_PROJECTION.json` 明确是排除无关私有主机细节的投影，保留原响应哈希和 fence，不冒充完整原响应。

本目录未找回或改标 e857 约 875 MB 历史归档，不把新 7e 结果反授给837、b59、其他旧来源或今后修复来源。完整 source suite、官方 CI、共同 Runtime 生命周期、发行安装和更广语言能力均需各自精确来源证据。

归档和全部原收据/脚本的字节均保留。工作区离线后，尚未发布的本 README、汇总 JSON 和出版库存在 functions 中重建；它们是说明性派生文件，未冒充原执行收据。
