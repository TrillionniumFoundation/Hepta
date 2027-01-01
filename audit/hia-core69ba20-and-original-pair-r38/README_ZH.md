# Core69 与固定原发布组合的原件及复核

本检查点保存已经发生的代码改动、原始运行和独立复核。它不是整套系统全部闭合的声明。

## 两组版本身份

| 用途 | Core | Runtime | 当前结果 |
| --- | --- | --- | --- |
| 已执行发布资格的固定组合 | 616daa53ec42f0e155ece0bd0d0af9f102ffdbbc | a787e29f70a38a722ed809cbedf1e46af55a7b19 | 原 release 53180834208 的 verify、六 formal、package 全部成功；包与 MCP 原件已独立核对 |
| 本次代码集成线 | 69ba20ce81f3145cccdcd785db3cbc18cae9a64c | e41497dca8d07573c36e2175826022af970ffd89 | Core 六 formal、MCP、对象服务、三个 Linux 平台与 cross-host 成功；source/native 尚在原任务。Runtime 新生成门失败于两项旧测试输入，修复中 |

Core 的 sole parent 是 616daa53，完整树为 33398686d46206fbc5cc370a81c83d6d8c8acfc0。Runtime 种子 e414 的 sole parent 是 c03b732a，完整树为 b2cd639e3612d4a986b8f63676ae84afb5ff7bd2。c03b 只加入已经实际通过 105 项控制的 ARM 原件保留代码。此审计提交不修改两仓 main，也不把父版本资格移给新版本。

## 已实际闭合的本次项

- Core 13 个文件的全部前后原文、可逆修改和 Git 树已复核。共同原运行 R4 有 422 个自然发现并完成的控制，原时限与收尾要求保持。
- module-source-map 的 CLI 显式传入 graph manifest 和目标；SDK、canonical Core 与统一 registry 的对应保持。系统工具的特殊输入只限明确固定的两个 root-owned 工具对象，普通输入规则保持。
- 固定 616/a787 发布包的全部 13994 个普通文件已逐字节与摘要核对。三轮 cold、自举、language 和六 formal 原结果关联到同一源码身份。
- 发布 MCP 原件有 303 个已报告公共调用、9 个会话和 809 对实际协议记录。80 组完整分页读取重建出 76 个原产物。4 个纯标量 fixture 的 1024 个 native 用例、4096 次完整返回寄存器 ABI 探针、对象到最终 ELF 和实际 RX 字节均已对应。
- Android 同一 616/a787 组合的 11 个对象、868 个用例、22 条原命令已成功。完整 363 个原件、canonical Core 的整数运算与设备返回值、对象和 ELF 到调用前后 RX 字节均经独立复核。
- Mac no-default 的原 H 1a2d2c8a4b3-5600-1d44 已成功：check、strict Clippy、nextest 全部返回 0，whole 2783.460 秒 / 9000 秒，收尾为空。all-features 原 H 1a2d2f731bc-5600-2034 已启动。
- Mac retained868 的 20 原件和唯一请求已独立复核。原 H 1a2d2f80f46-5600-2043 已返回 SUCCESS / 0 / full / durable，868 用例，outer 6.240 秒 / 180 秒。完整报告及执行字节复核仍在收取。本检查点不提前声称其全部原件复核完成。

## 新生成门的实际失败与修复

Runtime 原 run 53193421556、attempt 1、head e414 在第 7 步环境/投影控制失败：原 9 个方法中 7 个成功，两项 SuccessorSourceIdentityTests 使用旧 exporter/qualifier，却调用当前固定完整前像的 factory，导致 1 ERROR 和 1 FAIL。完整前像校验发挥了作用，0 个生成 writer 被执行。

修复保留原 7 项控制和旧 2 项断言，为旧 2 项明确绑定其完整历史 factory，并补充当前 BASE 两个实际文件的正向投影、字节逆变换、修改拒绝和旧前像拒绝。生产 factory 仅随新提交更新 SEED_PARENT 身份；BASE、完整输入拒绝规则、26 个函数和 180/+3/570 原预算保持。修复需经过实际新控制和一次新 push 的原生成门；不会重跑失败旧任务来覆盖记录。

## 仍需闭合

1. Core69 原 source/native 的终态与原件；该 head 的 Mac 平台任务仍需实际结果。
2. Runtime 修复后的原生成门、实际生成输出和唯一源码组合，再执行该组合的完整 source/cold/自举/formal/CLI/API/MCP/消费者与包门。
3. Mac all-features 原门及 Mac868 完整原件独立复核。
4. 当前组合的实际安装、服务启用、跨启动恢复和完整原生 Worker 资格。已有 import/admit/help smoke 不代表安装或恢复；旧环境拒绝记录继续保留。
5. 全语言、无界循环/heap/并发和完整硬件语义证明，以及同预算的性能与 NDU 总成本比较。

v8/v9 标量优化已经在固定 616 的显式 scalar-CFG/resource relation 模型中处理，不再只是改版本头。但有限模型及标量执行结果不等同于上述全语言证明。

## 原件与复核方式

MANIFEST.json 列出此目录每份既有原件的完整字节数、SHA256 和 Git blob。所有 JSON 原件保留原 UTF-8，不重新序列化 native9 或 64 位数。MAC868_BOUND_REQUEST_VERIFY.js 接收完整 packet/candidate/peer/ready/report 和实际 live status；ROOT_UTF8_INTEGRITY.js 提供 UTF-8 与已有 SHA256/Git blob 完整性算法。该根复核不执行产品，也不改变原时限。

发布包、build、qualification、source 的四份完整原 ZIP，以及 Android 完整 ZIP，已分别保留在用户保存文件中。较大的父 Core native 原 ZIP 已完成全部 CRC/SHA 核对，Library 写入结果不确定，已停止重试并保留原件；不将其写成成功保存。
