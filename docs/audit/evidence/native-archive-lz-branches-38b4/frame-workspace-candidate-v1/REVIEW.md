# 固定工作区写入候选与跨阶段共享边界

## 当前结论

此候选只减少普通 cold driver 三个固定工作区 helper 内的重复 `put` 调用。尚未生成新的 HIA/Core/机器码，没有执行目标，也没有改变正常默认作者或原 180 秒资格条件。原 1900 完整冷链仍 FAIL，后五个整阶段未执行。此前通用宽块、同值 stdout 宽块和 SHA8 均保持各自 HOLD，未混入本候选。

原时间线把可疑区间缩小到上一条 op5 receipt 结束之后、下一条 op5 request 的准确时钟之前。两 signed 可恢复区间内分别存在 7.083512152 / 7.073099337 秒 receipt 区间外时间；这些时间不能全部归因于 frame、压缩或最终 SHA。典型 node 78→96 中有 17 个中间节点，包含两次 concat、十份 header 小片、旧结果整体进入下一 verifier 请求，以及每个节点的完整 journal。`copying` 已使用 `sendfile`，本候选保留它。

## 三处源码变化

| 函数 | 原调用 | 新增完整范围条件 | 快路径 | 原回退 |
|---|---|---|---|---|
| frame | 连续 8 次 put，范围 3080..3143 | length(w) >= 3144 | 同序 8 次 word_store | 整个原写入和 call 正文逐字保留 |
| copying（count 非零） | 连续 5 次 put，范围 848..887 | length(w) >= 888 | 同序 5 次 word_store | 整个原写入和 call 正文逐字保留 |
| view | 连续 3 次 put，24 字节描述符 | index < 128 且完整 24 字节可写 | 计算一次地址，同序 3 次 word_store | 原任意 u64 index 的表达式及写入正文逐字保留 |

frame 原 count/size 拒绝先执行；copying 的零长度分支完全不变。put 的返回值原来均未使用。标量参数在进入 helper 前已经求值，快路径不从可能重叠的 view 重新读取参数。frame_step、transfer、advance、call、所有 plan node/journal/codec/SHA 函数共 70 份完整函数字节不变。三份原 fallback 是字面子串；完整逆变换恢复原 67761 字节 policy。

正常 generator 候选新增显式 `frame_workspace=False` 参数，默认关闭；只有显式 True 才在原 small-record 层之后调用新 helper。完整原作者可逆恢复。新 helper 绑定整个当前 policy SHA256 并核 8 个关键原函数，拒绝其他版本、重复应用或错位源。这份候选不写入 1900 或 Root 正在整合的产品源。

## 数据模型验证的实际边界

纯标准库 AST 数据模型执行了 9204 对原/新 helper：5148 frame、3432 copying、624 view。5525 组包含边界错误；短输出、短工作区、全部写入边界前后、输出与工作区重叠、最大 u64 标量和会发生 u64 地址回绕的超域 index 均被覆盖。每对完整比较原始写入顺序、每个改写后 backing byte、返回值及首次边界错误位置；全部相等。完整每例观察在 MODEL_CASES.json.gz 中，展开 8931479 字节。原始源码前后 pin 相同。

这验证的是所写标准库模型中的源语义，尚不验证实际 HIA lowering、native frame/budget、机器码正确性或性能。9204 是模型案例数量，不能计入原 source72、fresh61、normal11 或 cold 的通过数。模型用时 2.461604406 秒也不是产品运行时间。

## 60 个计划是否可以共享

基于已完整解析的原 60 个计划（479890 nodes / 25091 op5），存在 44 组不同完整 plan 字节，16 对 original/modified plan 完全同 pin，共重复 9399618 字节。其中尚未启动的 15 对重复 8146385 字节；逐项见 SHARED_PLAN_GROUPS.json。这只是数据重复，不能共享这些阶段的执行结果。

实际 master 作者已有两层共享：root 镜像在 admission 中物化并验证为 sealed memfd，然后各 phase 引用 rootfd；extract 在 producer phase/member 名完全相同时复用已有 48 字节缓存行（fd、size、digest），prepare_phase 通过 fd duplicate 保持同一 consumer phase 内重复别名的独立句柄。不能把这些已有路径描述为待从零建设。

同 plan 的两种标签仍绑定独立 compiler 来源。validate 明确要求 kind 3 的 original 标签从 base 的 B3.flat 取得 compiler，modified 标签从 M3.flat 取得 compiler；driver 的请求、import 验证、op5 运行和 journal receipt 仍各自执行。实际请求和回执还包含父 PID、deadline、fd、elapsed 以及 output/shared/work 数据，不能用另一阶段响应代替。

可共享的理论子域是不可变 plan 字节的纯解码索引，或同一已封存 producer/member 的内容；后者已经实现。前者当前没有独立、可验证、跨进程共享的 parsed-plan 接口：master 只验证 plan 完整 hash 和 32 字节头，driver 在各节点时按真实 offset 读取 32 字节 header 与 args/payload，且每个 node 前仍读时钟。若新增索引，必须完整绑定同一 sealed 源、保留各节点 admission、独立调用/输出和错误前 journal prefix，不能借缓存删除实际资格工作。当前没有源码依据证明它能消掉余下 15144 次 op5，或能填补 180 秒差距。

## 后继验证路线

先审这三 helper 的完整正逆及全部模型原件，再使用既有普通构建的同一 assembly/projector/backend/filter/packer 来源产生原/新完整 driver。原产品必须先全字节复现；每个原 30 秒调用和 180+3 owner 保持。只有该构建通过后，才讨论固定、有限正向普通 plan 的实际对照；不得重跑 fault/native 故障目标或 installed-entry fixture，也不因内部调用数减少直接宣称收益。
