# HIA 程序结构诊断：精确 7fb3 的永久原生资格

**PASS：原永久入口 exit 0，17 组全通过，2,274 次诊断原生调用完成，完整归档已核验并一次保存。** 本文从原记录提取，没有为写摘要重跑原生代码。

## 源码、主机与范围

提交 `7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894`，树 `745085c145d4964b6682cdec52f4a6b51b15b481`。完整 6,372 个 tracked 文件、214,657,323 字节逐项核对 Git 原始 blob、Git 可执行位和实际物理身份；源码前后相等。检出无 promisor、无外部对象 alternates，完整 fsck strict 通过。保留真实浅历史标记，当前源码树完整。

Source contract 为 2,214 个成员，validated_snapshot 加合同本体共 2,215 项。实际主机是 Linux x86-64 / CPython 3.12.16。永久入口为 `tools/qualify_hia_program_admission_result.py`，SHA256 `60a60eb08436063eed1475aec2133b81523b9ca79fddd6619d52f4736d5fd608`。

组件覆盖 raw primitive program v1–v9、完整现有 function-shape 诊断、重复函数和显式 exports 的结构拒绝。结果 `structure_accepted` 不赋予 body、资源语义、对象生成、execute/adopt 或默认后端切换权限。

## 实际编译与镜像

沿原 build_seed → B1 → B2 → compile_stage，B1 与 B2 字节完全相同。B0 保留明确的宿主引导信任边界。

| 阶段 | 镜像字节 | SHA256 |
|---|---:|---|
| B0 | 719784 | `453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7` |
| B1 | 628108 | `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96` |
| B2 | 628108 | `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96` |
| program-admission-result | 291517 | `66358904028a85a2daad941624e41ea0deb20e7078165dcf058142585f61fdd7` |

HIA 作者源 228,736 字节，SHA256 `32d105cdf0d74f3391c3a69c94d7d76d67e0b1d246cc3361750144af1838fca2`。新诊断镜像 291,517 字节，在所有组实际映射为 RX，加载字节与 manifest 对应，前后身份相同。

模块 55 函数、838 blocks、3,662 operations；含 terminators 为 4,500 instructions。最大单函数 121 blocks、8 个函数参数、15 个块参数。原 compiler 的 128 函数、1,536 总 blocks、8,192 总 instructions、256 blocks/function、16 参数上限保持。

## 精确分母

1,131 个冻结输入各做 direct 与显式 Selection 两次调用，共 2,262 次；协议／custody 另有 12 次，合计 **2,274 次诊断入口**。编译器调用不计在这一分母。观察共 2,368 条；协议组的 106 条包含纯 packet 和映射检查，不等于 106 次原生调用。

| 组 | 冻结案例 | 观察 | 诊断入口 | 原 owner |
|---|---:|---:|---:|---|
| fixed | 80 | 160 | 160 | PASS / 0 |
| json | 28 | 56 | 56 | PASS / 0 |
| features-1 | 147 | 294 | 294 | PASS / 0 |
| features-2 | 147 | 294 | 294 | PASS / 0 |
| features-3 | 147 | 294 | 294 | PASS / 0 |
| names | 33 | 66 | 66 | PASS / 0 |
| structure | 37 | 74 | 74 | PASS / 0 |
| multifault-1 | 100 | 200 | 200 | PASS / 0 |
| multifault-2 | 100 | 200 | 200 | PASS / 0 |
| multifault-3 | 100 | 200 | 200 | PASS / 0 |
| multifault-4 | 100 | 200 | 200 | PASS / 0 |
| multifault-5 | 100 | 200 | 200 | PASS / 0 |
| limits | 9 | 18 | 18 | PASS / 0 |
| name-boundary-ascii | 1 | 2 | 2 | PASS / 0 |
| name-boundary-unicode | 1 | 2 | 2 | PASS / 0 |
| name-boundary-nonBMP | 1 | 2 | 2 | PASS / 0 |
| protocol-and-custody | — | 106 | 12 | PASS / 0 |

异常 type、code、message、原始 location 字段顺序／None、有序 related_values 全部与冻结参考一致。2,268 个完整 tuple 文件按调用保存为 UTF-8，父入口独立与原 fixture 逐字比对。空串、Unicode、非 BMP、JSON 转义及三个完整 8 MiB 输入／原始函数名边界实际通过，没有截断，没有增大原 16 MiB 单文件上限。

协议组为 90 个 ResultProtocolError、6 个 ValueError、3 个映射观察、7 个有效返回诊断。12 个真实入口分别是 6 个 raw baseline、2 个短 scratch、1 个 raw-ABI byte-limit、3 个调用期间真实文件漂移。公共 API 超字节输入先拒绝，raw ABI 的 BYTE_LIMIT 单独说明。

## 原约束与解释边界

每组保持 20 秒 wall、3 秒 cleanup、10 秒 CPU、256 MiB 地址空间、8 MiB 栈、16 MiB 单文件、32 描述符；stdout/stderr 各 1 MiB。没有加时或重试刷通过。输入仍为 8 MiB、262,144 节点、64 深度、1,024 函数及每函数 4,096 blocks。

调用期间禁止宿主 payload parser、_decode、function/program reference policy 和宿主 verifier。Owner 校验协议及本次绑定，只渲染 HIA 选择的字段。Nonce 是同调用标签；输入／源／镜像由 caller 保管，不是可转移证明。

全部组 returncode 为 0，2,274 次输入未变检查通过，原清理完成。ECHILD 只指直接子进程。失败组缺报告时调用总数可能低估，setup 可在 child result 之前失败；整体 PASS 必须同时有原 owner exit 0 与 archive 成功。

## 原件与未覆盖部分

stdout 19,151 字节，SHA256 `73c4b73ebbb07c82383c0cdb264c281f370c03fe2243973a48c298592af1837d`；stderr 0 字节。原 result SHA256 `c10e765e4105d2e53410dddd758f26bac79a8436c831da05073d9142d5dca270`；owner 记录 SHA256 `584fb48aa7f09f42e69d23ae9ef63a5d08850b7fa4da6878893e33428f1bf42c`。约 81.057 秒是资格执行记录，不是性能比较。

首次 TLS 信任链拒绝与一次准备脚本的 2,214／2,215 计数错误都保留，均发生在 native 之前。采用环境已有受信 CA 并保持 TLS 验证取得真实对象；原资格源码未因此改变。执行后一次 workspace 副本写入 ENOSPC，未把 partial 当原件；完整包从私有临时存储一次保存。另一份预执行离线控制临时记录在执行器重置时丢失，没有根据摘要重建或替代本次 native 证据。

范围不含 whole Core body／指令／资源、完整 _decode 数字物化、installed wheel、M3／Runtime MCP／SSH 产品闭环和其他架构。既有 source/VM 的 4,301 位 opaque attrs 整数例仍揭示 raw structure 与完整输入链的区别；本次没有抹去或新增验收该边界。没有绝对安全、全语言形式化证明或 Rust／C++ 性能结论。

原包 `HIA_Program_Structure_Result_7fb3_Permanent_CLI_20261231.private.tar.gz`：1,941,656 字节、2,440 项，SHA256 `b1e7fba83c9e1b9a874d3044066e605156a43cabbcb4109a61fa534550938079`。内部 manifest 423,758 字节，SHA256 `eebe0b20d9f03e4fe2ddc2b4034c20ebed2e8b033aec9fac7127233061f440ab`。Library 已一次保存且 xattrs 验证；私有回执另存。副本不替代原 inode 或活 owner。

源码：[永久资格器](https://github.com/TrillionniumFoundation/Hepta/blob/7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894/tools/qualify_hia_program_admission_result.py)；[原生结果 consumer](https://github.com/TrillionniumFoundation/Hepta/blob/7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894/hepta/hia_program_admission_result.py)。

