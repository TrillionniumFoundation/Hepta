# Hepta a860 → 9821：最新主线与首次 CLI 观察的独立只读复核

## 结论

**9821 是文档与历史证据增量，无生产代码合流前置。** 当前 b602 的四个 v2 owner、compiler-owned 路径、公开 API、机器验证接线和所有原预算均未因这次 main 更新而改变。应当更新用户报告中“首次接触是否有实际观察”的论述：这里存在一名新对话参与者使用公开 hosted CLI 的有界记录，并保留两次格式拒绝；不能再笼统写成完全没有首次使用证据。它不授予 b602、完整 MCP、keyword 新候选、跨设备运行或全 Core 自托管资格。

本复核只读取固定 Git 对象和归档数据，进行了哈希、完整清单、JSON、原命令/结果链接及对象头检查。未运行归档中的任何 Python、HIA、owner、编译器、目标程序、C 调用者或资格任务；未请求原 Actions 端点，未写 ref。

## 1. 实际来源与完整差异

| 来源 | commit | tree | 文件数 / 总字节 |
| --- | --- | --- | ---: |
| 原 main | `a860309959ca8a37475ec9b239ac566687b0a826` | `19503dfa93ef07780ac0a59d8aa067d329410bcd` | 3,372 / 91,083,415 |
| 新 main | `9821f0f6e07612eab26e564580aa465ecda02eb0` | `dc01ef4df64fbfcb7720aadc1ea9c92751d9b4f2` | 3,409 / 93,097,897 |
| 当前固定产品 | `b6020051d146601d8ba2a270f9d0f76c0331ec47` | `2ae3add5a324e44976ffabbcd09109ee20fa765f` | 3,446 / 93,996,115 |

实际 Git commit 的唯一父为 a860。两份完整递归 tree 均未截断，已独立按 Git 的 mode/name/NUL/blob 格式重算出上述树；两树叶差异与 compare 的文件集合相同。共 **40 路径：3 修改、37 新增、0 删除**，全部在 docs 内。三个修改是 CURRENT、中文架构审计及其 JSON ledger。

全部40路径与 b602 的 **1,206 项 SUPPORT.source_identity.files 交集为零**。b602 的三个对应文档仍为 a860 原字节，37新增无同名冲突。因此 docs-only 三方并集可以机械完成，未计算或修改任何产品字段。仅作为未发布的静态结果，其真树为 `cfbc44d59fa3bebc18e4e4cb69c54a028e386564`，3,483 文件 / 96,010,597 字节。本侧未创建该树/commit/ref。

当前 CURRENT 提到的 keyword 实现位于独立候选 Hepta PR #1311 / `e71c27caf97847c8b0442f8edc25177c8ba455e8` 与 Runtime PR #472 / `cd828b0139bff7be183b8f614de28362eb5059b7`。这些源码没有通过此次 docs commit 合入 main。文档保留 b32 的资源断言失败、原 cold timeout、精确配对 run 49471813877 的 cold prerequisite 失败及 keyword MCP 未进入；本次没有重新下载这些 Actions 原件，不把其文档转述重新签为本线程的运行资格。

## 2. 首次 CLI 观察：本次已直接核到原件

实验固定 **b32f8a1f90cee77c64b9caca076d99540c957d69** / tree **70686b9781897c19a05ca4617e63111f2b674a88**，不是 b602。已额外读取 actual b32 Git commit，确认其 tree 及唯一父 `8b09f6f660ab873e0d328ea959ea8253532b605b`。

本次完整取得新 main 中的 `fresh-agent-b32-original-evidence.tar.xz`：

- Git blob `25ccf13d8e937311aed008d6e296ad57fd331cde`；256300 字节；SHA-256 `79f084e44e1b54df401e098afbb9cb05b56b9eac0c2fccb1fbb67a739d31c952`。
- 153 个唯一普通成员，解压 TAR 1,423,360 字节，成员内容共1,158,551字节；全部逐项长度/SHA 与完整 manifest 相符，无符号链接或硬链接。
- 参与者报告、readback、原包装器、公开入口、两个错误源、最终源、15套原命令/请求/owner/结果/流、四个对象、独立 C 调用者源/映像及两个原进程记录均在其中。本侧读了这些记录及相关代码文本，未执行它们。
- 原 input-manifest 的3,376个完整 Git 叶可重建 actual b32 tree，总91,162,549字节。本次没有重新获取3,376份产品文件全文，故不把旧 reviewer 的逐文件字节核对当成本次重复完成；这里只独立验证了完整叶图与 actual commit 的连接。
- 参与者报告和原 readback 与归档中同名正文一致；ledger 的 fresh_context_agent_trial 共同字段与 readback 全等；先前 independent-review 的 participant/readback/source-manifest/archive/object摘要均接合。

原 wrapper 确实转发到固定 checkout 的 `hepta.cli.hia_main`，以 Python `-I -S -B` 运行。它只封装命令计数、记录及原 process owner，没有在 wrapper 中嵌入这道数学题的成功源码。参与者有20次命令预算，实际15次；另有一个试验前 help 预检，原记录明确属于控制器准备，不混入15次参与者调用。

原15套 request→owner→result→stdout/stderr 全部逐一核对，包括 request 完整 SHA、真实 argv、同一固定 owner implementation SHA、30秒执行/3秒清理界、退出码及原流摘要。13次rc0，2次rc2；所有15原 owner 记载 deadline 前观察到退出、清理完成、leader已回收和 ECHILD。原 owner 自身 stdout/stderr 均为空；产品 CLI stdout 单独保留。首次只读分析曾错误假设 owner stdout 为 JSON，遇空流后停止；已按实际格式修正读法，未改任何原件或重跑任务。

实际记录分配顺序如下；报告对两组并行发现调用的叙述序号2/3与4/5相反，已明确按原记录为准：

| 原调用 | 内容 | 原结果 |
| --- | --- | --- |
| 1–8 | --help；catalog --help；capabilities；build --help；catalog --schema hepta.hia.program.v8；verify --help；import-assembly --help；check-assembly --help | 8次rc0 |
| 9 | verify mix_attempt1.core.json | rc2；block 应为 id/ops/params/term |
| 10 | verify mix_attempt2.core.json | rc2；instruction 应为 args/attrs/op/out |
| 11 | verify mix.core.json | rc0；standalone_core_checked |
| 12–15 | 同一 mix.core.json，显式 backend/target，kind=object | 4次rc0 |

两项拒绝来自各自完整原 stdout：`E_DRIVER / E_HIA_FORMAT: block: expected exactly id, ops, params, term`；`E_DRIVER / E_HIA_FORMAT: instruction: expected exactly args, attrs, op, out`。不是后来补写的简短错误标签。最终 JSON 确为一个无 effects、一个函数/一个 block 的 u32 程序：两 const、int.mul.wrap、int.add.wrap、ret，实现 `(29*x + 0x9e3779b9) mod 2^32`。本侧使用标准 JSON 独立重算其规范字节摘要，与 verify 和四 build 完整响应一致；原文件摘要与规范 Core 摘要明确不同。

| 同一 Core 的目标 | backend | 完整对象 | 本次原件中所证范围 |
| --- | --- | ---: | --- |
| Linux x86-64 | native | 1,024 B；ELF64 EM_X86_64 | 原对象/receipt完整摘要；另有独立 C caller 有限输入观察 |
| Linux AArch64 | aarch64-direct | 1,088 B；ELF64 EM_AARCH64 | 对象生成和原头部，未执行 |
| macOS arm64 | macos-arm64-scalar-object-hosted | 518 B；Mach-O64 arm64 | hosted scalar 对象生成，未执行 |
| Android arm64 | android-arm64-scalar-object-hosted | 856 B；ELF64 EM_AARCH64 | hosted scalar 对象生成，未执行 |

四份对象完整字节与各原 receipt、参与者报告、readback 和 prior review 的 SHA/长度/目标/profile全部相符。ELF/Mach-O 头部类型和machine也从实际原字节核对。原 verifier/build 明确 `self_hosted=false`、未证明 backend refinement/whole-language soundness，ARM hosted响应也不授予 MCP producer/native delivery。对象头一致不是机器语义证明。

## 3. 独立 C caller 与 Agent 学习不能合并统计

C caller 属于控制者后续两条独立 owned command，**不在 Agent 的15次调用中**。本侧读了原 C 源：它外部声明 `mix`，以 uint64 乘加后转换 uint32 作为数学预期，12个边界输入与4,096个确定性 xorshift 输入每次实际调用 mix，失败返回先于 PASS输出。原 gcc 命令编译 C caller 并链接保留的 HIA x86对象；没有从C替代生成 mix 函数。

两条原 request/owner/流均接合且rc0、清理/ECHILD完整。原调用者完整 stdout 为：
`{"status":"PASS","edge_cases":12,"deterministic_cases":4096,"total_cases":4108,"all_u32_inputs_exhausted":false}`。
原 C 源和原链接映像摘要均核对。没有重新运行二进制，也没有重新进行 prior reviewer 所述反汇编检查，因此不把该条旧静态反汇编结论列为本次独立工作。

这些原件支持一个有限的实际试用结论：公开入口上发生了发现、两次格式拒绝、修改输入、成功验证、四种对象产出。它超出了仅列一段预写成功脚本的证据范围，但“fork_turns=none”“未读实现/审计”等知识边界仍由实验控制设置和参与者报告说明；153成员没有独立模型全对话/文件访问审计。不能据此证明OS隔离、排除预训练知识、普遍Agent学习能力或保证每个用户首次成功。

**15是 CLI 命令数，不是模型轮数/token数/费用。** 逐命令的墙钟也不是端到端Agent学习时间，记录没有成本基线或公平性能对照。4108是有限机器运行样例，不是全部2^32输入、机器码等价证明或跨平台设备资格。此入口是固定 checkout 的 hosted CLI，不是 installed native CLI、完整MCP/SSH会话、keyword自举producer或四owner全f0资格。

旧独立review含 section14摘要，但没有给出精确切片边界。本次当前Markdown的“十四”到下一补充标题切片不等该旧摘要；本侧未将其当作当前整段文本的逐字签名。当前段落已直接与原记录复核，无需推断未定义的历史切片或修改旧摘要。

## 4. 对 b602、架构论述和下一动作的影响

1. **保持 b602 固定源正在进行的门。** 新main没有修改产品，不能把b32试用/keyword候选结果转到b602，也不需要为了此次docs变更重绑四owner、新API或机器证明输入。
2. **立即补正R52首次使用结论。** 建议表述：已有一个固定b32、新对话参与者的公开hosted CLI试用，15次命令含两次可诊断格式修正，同一小型u32 Core产出四目标对象；随后独立Linux调用者通过4108有限样例。完整MCP、ARM执行、模型成本和一般首次学习仍未由该试验证立。
3. **保留自托管和平台边界。** 当前编译/验证/链接/装载职责矩阵不变；对象生成不消除ABI、编码或可信宿主义务。有限固定点、历史125函数f0、Agent能作者一个JSON Core和整套当前语言/后端/宿主退役是不同条件。
4. **如要同步main文档，单独合40个docs路径。** 本次已核无文字基线冲突、无产品authority交集；可按原字节保留历史证据和身份。不要因为文档提到PR1311/472就暗含合入其实现。任何随后合流commit仍是新的完整源身份，应按既有发布规则处理，而非改写已完成/正在进行的固定源结果。

## 5. 本次完整审读的关键Git正文

固定链接前缀：`https://github.com/TrillionniumFoundation/Hepta/blob/9821f0f6e07612eab26e564580aa465ecda02eb0/`。下表均完整GET并重算Git blob/长度；归档另如上完整读回。

| 路径 | 字节 | Git blob |
| --- | ---: | --- |
| `docs/CURRENT.md` | 30858 | `39077f707d5f230e4d457f7c0264626317629a48` |
| `docs/audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_RESULTS.json` | 88858 | `f49ed8d550032617b9580463324d685998a96538` |
| `docs/audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_ZH.md` | 70091 | `5158f6736a1caac0ab9393a18e8c9c6a31a00536` |
| `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-participant-report.json` | 13056 | `fcae1f6e6505bc30002f052e533d810810bd77dd` |
| `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-independent-review.json` | 6695 | `815f72064ca6cbd80d4bff355a5ca30a7e0597fd` |
| `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-original-evidence-manifest.json` | 26294 | `0e7312436579f7dc72016f5fff62f43c4502491b` |
| `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-readback.json` | 10253 | `4e40164f9030a80505476583a0c6bffefe5b2072` |

## 附：完整40路径delta（无遗漏产品变化）

| 变更 | 路径 | after字节 | after Git blob |
| --- | --- | ---: | --- |
| modified | `docs/CURRENT.md` | 30858 | `39077f707d5f230e4d457f7c0264626317629a48` |
| modified | `docs/audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_RESULTS.json` | 88858 | `f49ed8d550032617b9580463324d685998a96538` |
| modified | `docs/audit/HIA_ARCHITECTURE_AUDIT_20261214_FD4273_ZH.md` | 70091 | `5158f6736a1caac0ab9393a18e8c9c6a31a00536` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/device-discovery-timeout.json` | 1087 | `89ec068e939774a53a88bf8871e153324808fab4` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-independent-review.json` | 6695 | `815f72064ca6cbd80d4bff355a5ca30a7e0597fd` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-original-evidence-manifest.json` | 26294 | `0e7312436579f7dc72016f5fff62f43c4502491b` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-original-evidence.tar.xz` | 256300 | `25ccf13d8e937311aed008d6e296ad57fd331cde` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-participant-report.json` | 13056 | `fcae1f6e6505bc30002f052e533d810810bd77dd` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/fresh-agent-b32-readback.json` | 10253 | `4e40164f9030a80505476583a0c6bffefe5b2072` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-cold-timing-comparison.json` | 10440 | `f8c9b77d167c52985e3869b1704b37fe2b2f0a6e` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-original-positive-stage-archives.json` | 1191 | `258b15d29921137a157e20ef613b2961a38c5aa0` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-original-pr-cold-archive.json` | 534 | `dd6f4a1014f2d851cbbf18dd396efc4cc6e810c4` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-original-readbacks-manifest.json` | 3490 | `9c7c0a82cbfe89ac81e43a858894f38fe731ef03` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-original-readbacks.tar.xz` | 938900 | `7208cc4f978b15fd67bf1a51a33d8adb292efa56` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-pr-cold-readback.json` | 22465 | `718296b8e138a0153974cc63becba8fc7776c8d3` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-8b-push-readback.json` | 6646 | `a1e7074ace7b53ec4d5e0a8735e253406c46a8c3` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-a-local-cancelled-13067-archive.json` | 1544 | `7df84233c4fdee4d20df3db912e9edef2b446f88` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-a-local-cancelled-13067.tar.xz` | 49176 | `7e8d1e8b188ff05f35cff30b6a46b0807ec9d0b2` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-a3-resource-repair-review.json` | 2365 | `abc4140dec92e03d2603920465fbed034fe53cbd` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-a8b-r2-independent-review.json` | 13098 | `cd2975a1b46f9a86f74a13f8a161ac1fba70bd9a` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-ci-terminal-summary.json` | 5369 | `df1759f44415c25990541f6b395d7f528ef2f782` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-original-logs-manifest.json` | 4606 | `da959ab2f4580fb816eaa970ae70839f18ddaf5d` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-original-logs.tar.xz` | 171900 | `1467f41d58509445c2865b9a655c03dc0c83c75c` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-original-positive-archive.json` | 693 | `06e5f7719c0f9fd55a70a9f1e0fceb26a87857d3` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-original-positive-readback.json` | 11159 | `ae710668c0849c4ed3018458f0630cbff6983722` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-b32-w2-original-failure-archives.json` | 1536 | `196a5ce89c7ce66bcb705d11dd97409496635132` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-inventory-metadata-repair-review.json` | 5410 | `3c65c64f6cc44a84ed008f28d5f0a99d47e044d2` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-inventory-repair-source-controls.json` | 1166 | `a83753d9d79c66fe3c067618c937660dbcc737f4` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-inventory-repair-source-controls.log` | 4363 | `f9356ccce9d4809295126000679111502e63c81f` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/01.log` | 136 | `d67012243ed5ece8b7ae7bc9c4b03935a09bbb22` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/02.log` | 152 | `2d945d23b8ef9c25dcb836b025c3aa21546fd1a1` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/03.log` | 152 | `992a1b682422694a19b125bb97eedbef685851cd` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/04.log` | 136 | `d67012243ed5ece8b7ae7bc9c4b03935a09bbb22` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/05.log` | 5483 | `7cda262cc3d5ec8717231d457098c533734e2314` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-resource-closure-source-controls/report.json` | 2960 | `b5359d90fa843155a01902cad865e7b2faf639b7` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-runtime-source-test-original.json` | 1384 | `ec816fa0619345f14505c2cdf751c9f14c0cdde2` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-w2-original-artifact-readback.json` | 81863 | `44a3fa8619049211068220b1c40b3d6b599f9de3` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/keyword-w2-static-review-summary.json` | 6702 | `c7ac807df8bdeb4472b7dd17e50953be12578db4` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/runtime-r2-and-b32-cold-original-archives.json` | 1478 | `fbd163a34f11045166055407269ca26bf174c809` |
| added | `docs/audit/evidence/fd4273-keyword-20261215/runtime-r2-audited-original-readback.json` | 256527 | `3b935d035cbcbbde5ec16f21589661e8b67953ac` |
