# HIA discovery、Runtime 与原生归档推进记录

本记录补充此前的[整仓审计与组合状态](https://github.com/TrillionniumFoundation/Hepta/tree/32d8189972ad9f7a0aceb2f945d8fa963bcc4737/docs/audit/evidence/root-main-native-composition-38b4/v1)。原始执行时钟为 **2026-12-15 UTC**；此处保留运行记录的原时间，不把它改写为用户时区的“今天”。这是实际改动与验证记录；完整 native 产品的九项退出条件仍未全部闭合。

## 已落到默认分支的修复

- Hepta [PR 1312](https://github.com/TrillionniumFoundation/Hepta/pull/1312) 已合并，main 提交 `8b635141028a9feca8e5516e7ef1a23fa125e0bb`。文档路径检查正确区分远程 URL 与本地路径；原 Core、formal、NDU、CodeQL 门通过，未放宽本地文件检查。
- Runtime [PR 474](https://github.com/TrillionniumFoundation/hepta-runtime/pull/474) 已合并，main 提交 `ba5360fc033b82541e4d291b244910eedd581dc0`。独立 read-only OBSERVE 使用锁与身份约束，取消及 15 秒截止时间包括排队时间。根代理重新读取实际 merge、main ref、父提交及全部 16 个成功检查。
- Runtime [PR 475](https://github.com/TrillionniumFoundation/hepta-runtime/pull/475) 正在原 PR CI 上验证默认 contract 文档修正；截至本记录尚未合并。其候选为 `cd9cc00136ca5f4626d6ae2021ab069e91eefe6e`。
- Hepta [PR 1313](https://github.com/TrillionniumFoundation/Hepta/pull/1313) 的两个 formal 作业已经通过，Core 作业仍需取得实际终态；不把未结束的检查写成通过。其候选为 `d13d5271415bbd6d3ce651b68ed2c82c4ae5b589`。

这些闭合项解决各自明确的问题。它们不替代当前 1,913 源文件原生交付组合的完整冷构建和安装验证。

## 本轮实际修复：agent 发现五种构建后端

main 的公共 build profile 接口并入 native 候选后，旧 discovery 作者的封闭表达式语法不接受 `build_profiles()`。即使加入该调用，原表整数只接受 16 位值，无法编码真实后端的 1 MiB、8 MiB、16 MiB、64 MiB 上限。用截断值或降低描述精度会使 agent 收到错误能力信息。

新增 `tools/hia_build_profiles_source.py` 从固定源码声明投影五种真实 profile：完整函数形状、完整导入声明、常量唯一声明、目标与真实分派的一致性均被检查。投影过程不调用公共 profile 策略函数。它有意只接受所列的数据表达式和函数形状，不是一个任意 Python 求值器。

表增加明确的 kind 10，使用八字节小端无符号整数载荷；0 到 65,535 维持原表字节。完整 u64 读取单独实现，避免被原来只适用于游标和栈的 32 位 helper 改写。布尔值仍与整数分开；负值及大于等于 2^64 的值拒绝。

当前默认输入清单有 19 个直接文件，独立 capabilities 作者有 20 个，均包括本作者；后者还包括真实 stdio writer。成功返回前重读相同清单。历史显式输入维持原来的 12 项接口。文件内容绑定不等于已证明所有 Python 进程内代码与磁盘源码一致，也不等于完整传递导入闭包证明。

## 上限内的实际生成与执行

| 观察 | 实际结果 | 范围 |
|---|---|---|
| V1 描述投影与 u64 测试 | 8/8，0 skip | Core VM / 源码 |
| V1 默认生成 | 失败：8,230 operations > 8,192 | 原失败保留 |
| 四字初始化、旧完整程序 pin 尚未更新 | 4,919 operations；35 functions；257 blocks | 正常作者 + assembler |
| 最终完整程序 pin 与原有有界变换 | **4,771 operations；35 functions；254 blocks；max SSA 771；238,581 bytes** | 正常作者 + assembler |
| 最终 12 项测试 | **12/12，0 skip；外层 9.629252693 秒** | 实际 HIA Core VM，源文件内容及物理记录前后相同 |
| 最终默认正常生成 | 成功；2.888186466 秒 | 没有提高任何 compiler ceiling |
| 独立 capabilities | 271,030 字节 HIA；17,931 字节 JSON；四个完整输出/边界检查通过 | Core VM，2.505503529 秒 |

四字 helper 复用四次相邻 word store，减少重复初始化指令；仅默认 word profile 且存在新宽整数节点时选择。初始化测试检查完整工作区：表区域与规范编码逐字节一致，区域外数据不变。完整 capabilities JSON 与当前公共 API 的结果逐字节比较。u64 测试包含 2^32、2^63 和 2^64−1，且检查输出尾部 guard、只读请求和工作区不足拒绝。

默认生成使用原本的完整 AST 约束、完整反向变换检查与表界限检查。最终源 AST 为 `6bccc1be681b219c53257d43433c49870a9eb7d3a561a5c1e883395adb9918da`，表为 `30079000c542af68b0bd76374a5d23fa46e63cc6bc32566bc57802cd32731228`。这些是此具体程序的约束，不能推广成任意作者的优化正确性证明。

## 历史输出与保留失败

两个独立实际文件路径中的作者分别生成原 v8、v9 历史输入，完整 HIA 和完整报告字节均相等：

- v8：257,672 字节，SHA-256 `8e14590337e501c2315befe8dea1df9f6e7b02dbda28ca82d54b2f20959ed543`。
- v9：267,154 字节，SHA-256 `63a49512dd1fbb328feac7e301f43b34f6483f85028f0255d4c688116fafc114`。

原观察器误以为历史 12 项依赖包含作者本身，因没有发现预期中的作者行差异而报告 FAIL。这一 FAIL 原件保留；随后只读取既有完整输出和前后文件记录，确认完整输出相等，并单独写入 `LEGACY_ORIGINAL_READBACK.json`。没有重跑并覆盖原失败。

后续第 003 轮遇到共享 /tmp 空间耗尽，生成、stdout 和 RESULT 均未能保存，明确不计入成功。将已完成的旧 cold 证据逐文件哈希和模式校验后迁至有空间的工作目录；第 004 轮使用新的输出目录得到上述有效结果。空文件和空间故障观察也在本提交中保留。

## 独立审查及尚需集成的内容

Runtime 代理完整检查了 V1 到 V2 的源码和 AST 差异：原 8 个测试方法保留，新加 4 个；接受完整 import 声明、先投影拒绝再访问 profile、当前 19 / 独立 20 文件清单等修复均落实在实际源码。完整审查文件见本目录 `reviews/DISCOVERY_V2_PEER.json`，其公开 blob 为 `3fa58d48b577bc1fc10b84a35d6c2468e0ddfdf8`。

本提交中的 source-draft-v2 仍是待集成源码，尚不能称为默认 native 产品。接下来需要把新 helper、测试和实际生成 HIA 加入正确的打包及自举 source contract，完成当前 main/native 组合的普通门。原 selfhost、原 NDU runtime owner、原冷构建/安装路径的门必须继续按实际新组合执行。

## 归档性能的并行推进

旧 whole cold 已经明确在原 180 秒内层截止时间失败，完整 2,031 个原 artifact 成员被读取并校验；不改成更长预算来宣布闭合。其日志显示归档 LZ 校验有大量重复 token 工作。本轮只改一个固定归档函数，旧/新 45 个函数中的另 44 个逐字节不变，13 项源级控制通过。

新的 archive-only A/B 使用原两个输入计划、原四种 seed、原 driver、原 packer、180+3 秒 owner 和每次 compile 30 秒上限。完整 journal、64 字节 driver receipt、archive、128 字节 archive receipt 和成员 map 必须相等。两个计划顺序相反，只有一次配对，不宣称统计或 whole-cold 性能提升。实际 run 为 `49588145136` / job `152697704814`，本记录不预写其结果。该测试不包含此前被自动审批拒绝的额外 installed-entry fixture。

## 完整目标的剩余验收

仍须逐项闭合：当前默认五供应路径；同源完整 cold 与 post；普通安装及独立已安装重建；默认 CLI/Worker/Runtime；同 owner 与序列的选择/重启；真实静默后的持久退休；HIA 作者语义修改后的固定点；整个 Core/backend 与 parser/exporter/ISA 对应；各真实 OS/ISA/ABI 的产品交付。

HIA 的独立低层语言和直接机器码路径已有实际实现。局部自举、具体 Lean 定理、真实 Android/macOS 小程序、agent 发现调用都已有可区分的证据；这些能力尚不合成为“完整核心全 HIA 自闭环、绝对安全、普遍快于 Rust/C++、所有设备同一二进制”。下一步继续处理具体工程缺口，保持这些验收边界。
