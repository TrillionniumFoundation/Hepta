# 同一 weighted 源在不同平台上能证明什么

这项离线检查固定 [Hepta 0b33b1a](https://github.com/TrillionniumFoundation/Hepta/tree/0b33b1aa5e42cec7638e614dc73b9decdeb91c66/experiments/hia_context_evidence) 的原始证据。它回答两个问题。各个包内实际参与计算的指令是否仍返回同一 u64 结果？能否把一个包的审阅或历史运行记录用于另一个包？第二问只在阶段、平台、容器摘要、成员摘要四项同时匹配唯一一条历史关系时返回命中。命中永远不授权部署。

## 复验

在可信、保留原始换行的仓库检出根目录运行，使用 Python 3.10 以上标准库，不依赖 Git、SDK、网络、求解器或目标设备。

```sh
python3 -I -B -S experiments/hia_platform_check/test_check.py -v
python3 -I -B -S experiments/hia_platform_check/check.py
```

以下查询对应一个 Linux x86-64 端点审阅输入。将阶段换为 `historical-run-input` 时应退出 2。两次的对象相同，但原生运行使用过另一份 ZIP。

```sh
python3 -I -B -S experiments/hia_platform_check/check.py \
  --claim endpoint-review x86_64-unknown-linux-gnu \
  5cae8a11b3008d9e49522c40b817616fe76ae94f1233dac6d426e3de2c504939 \
  33633e17df5689d8999dfd7551f2305e5c3c0a7bf2cd234d9b962a4e68d3d4ed
```

| 关系 | 条数 | 容器与被核对的成员 | 范围 |
|---|---:|---|---|
| linked-input | 7 | 七目标 ZIP 内的 ELF、Mach-O 或 COFF 对象 | 对应 9 个历史链接映像，当前映像运行记录为 0 |
| historical-run-input | 2 | 五目标 ZIP 摘要与相同的 Linux x86-64、macOS arm64 对象 | 旧运行收据，5 和 2 个配置槽位，未验证物理设备数 |
| endpoint-review | 2 | 七目标 ZIP 内的两种桌面对象 | 四个已配置端点各审阅一次，无安装与执行 |
| upgrade-v1-input | 2 | 两份 HIAREL01 v1 包各自的 Android 或 iOS 设备对象 | 只读历史批准材料，不接受为当前授权 |
| mobile-model-input | 3 | 移动开发包中的 Android 共享库及两个 Apple 静态库 | 模型输入，iOS 设备与模拟器分开 |

[原矩阵](../hia_context_evidence/six-linked-summary) 已核对六、七目标对象和早期运行收据。[移动检查](../hia_context_evidence/wsp-mobile-model) 已核对 892 行，其中 weighted 只有 4 行。本工具重新使用两者固定的 Python 输入检查函数，从实际 ZIP、开发包、JNI 转调、Apple 静态库和历史发布包建立上述关联。使用 Git blob ID 检查固定辅助代码与观察记录，使用 SHA-256 核对包与成员。仅解释这两份已知辅助模块的 Python 源，绝不导入包内的脚本。既有收据、签名、证明及目标编译的重新生成留给原实验。本检查没有生成密钥、验签、探测端点、执行机器码或调用系统加载器。

## 计算核验

`expression.py` 从固定 Core 的三个无符号环绕操作抽取返回表达式。对七目标包的 Windows x64 COFF，解码 REX、ModR/M、寄存器操作数和返回。Android 从真实 ELF 符号定位，核对 JNI 帧、实参 x2 至 x5 的顺序及 BL 目标。iOS 从设备和模拟器各自的 Mach-O 成员取指。三处 12 字节 AArch64 正文相同，分别核对 MADD、SUBS 和 RET。只支持该封闭指令集合。

四条路径分别要求解析出的表达式与 Core 结构相等，再用桌面历史语料逐行核对 `(x * gain + bias - charge) mod 2^64`。43 行旧语料加 8⁴ 行边界积共有 4,139 行，4,128 组不同输入。每条路径都应产生相同的小端 5×u64 流摘要 `e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5`。16,556 次比较来自两套算术指令、同一套输入，不能视为独立真机调用或通用形式证明。未建模异常、宿主内存、浮点、系统加载、完整 ABI 或所有未使用的标志位。

可选的独立快速检查使用 Node.js 18 以上，执行 `node experiments/hia_platform_check/smoke.cjs`。它针对独立 AAR、XCFramework 及七目标 ZIP 三个固定文件的精确偏移做字节模板校验，使用 BigInt 对照分步有符号乘法截断和融合乘加，并检测五处人为修改。完整的容器、表达式和历史关系检查以 Python 为准。

## 未闭合的工程项

- 同一源和 Core 可以产生不同对象。历史开发审批的 Android、iOS v1 对象与七目标包逐字节相等，移动开发包用的是另一套三指令叶函数。旧批准不覆盖新包。Android 仍需在正式构建中验收 NDK、D8、最终 APK 布局、ART 与设备加载。两份 Apple SDK 链接回执没有提供模拟器或设备执行结果。Windows、Linux arm64 等新链接映像也缺少在对应系统上的实际调用证据。
- 两个目标的 [回环 TLS](../hia_context_evidence/device-tls) 和 [外部水位](../hia_context_evidence/device-floor) 记录都有版本 1 → 2 → 1。只有第一步水位相同，后两步均不同，应分别审阅。数据不足以把两次实验拼成同一条端到端日志。所有见证同步回退时，原试验两次都能接受旧序号 1。
- [四端点收据](../hia_context_evidence/device-live) 的临时会话不证明长期设备身份。跨设备部署仍需显式登记、授权和撤销、独立可信时间及防回退状态、真正的分离故障域与获准的终端验收。这些历史材料没有证明任意 LAN 设备接入、任务派发、安装或恢复。
