# 五个重阶段的只读源码候选审查

本记录只形成后续设计，不是新实现或性能验收。冻结输入 `c5ba1b963bc6c0b993c4b0ed79591526fa154d94` 未改动，没有执行作者、组件、原生程序或新工作流。当前唯一正常 package 链优先继续。

## 从现有证据补充确定的事实

当前计划驱动器、通用归档解码器、LZ codec、共享 owner 作者、driver frame、digest memo、短记录合并及私有 codec 改写，与旧失败源码 `da664843dc2673e731a3d3cc0086ca8d3741c4e8` 的对应文件全文相等。这里读取的是作者源码；没有重新生成机器码。

原完整 artifact 成员清单中，base 目录有 15 个直接文件，其余 original/modified signed 和 scalar-casts 目录各只有 evidence.hiaqj。目录排序的 4096 项通用上限不是这些阶段的实际负载，因此不优先改排序或名称查找。

五份完整计划合计 96,022 个节点、6,482,942 字节。旧运行记录了 85,049 个零状态节点，另外两个节点以 status 74 结束，合计 85,051 个完整记录。驱动器 dispatch 对每个访问节点单独读取 32 字节头，再在正文非空时另读参数和载荷。这提供了顺序读窗口的源码候选，但原 trace 没有 syscall 时长，不能把调用数换算成节省秒数。

需要继续保留一个归因边界：旧运行有 26 个 phase driver、24 个 phase archiver；两条 original/modified scalar-casts 在 driver 失败，尚未进入归档。此前对全部 26 份日志统计的字节和 token 包括这两条失败前缀，不能说成 24 个归档进程实际处理了全部这些工作。归档优化只能通过节省较早阶段的全局预算间接帮助后续 scalar-casts。

## 可审查的小范围候选

| 顺序 | 设计范围 | 为什么值得看 | 尚需闭合的证明条件 |
|---|---|---|---|
| 1 | 归档器内联完整、单返回的 get 包装器 | driver 已显式将同类调用改为 word_load；archive 仍保留包装调用 | 完整原函数和调用形状准入、求值顺序与内存检查一致、完整原件可恢复；不改变任何状态或输出 |
| 2 | 归档器完整 syscall frame 的有界快路径 | 当前 call 通过 put 写入九个 word；driver 已有保留原回退的有界写法 | 重新准入 archive 的 call/put 全文，保留参数捕获、九次写顺序、短视图和重叠行为，所有 syscall 参数不变 |
| 3 | driver 已封存计划的顺序读取窗口 | 约 6.48 MB 的五个计划包含 96,022 个密集小节点，当前分开读取头和正文 | 先完成整个 4 MiB 工作区生存期证明，再选窗口；保留每节点时钟、完整 source SHA/封存准入、短读/EINTR、边界回退和全部实际执行 |

这里只给出了候选与证明义务，没有指定未经验证的空闲地址，没有生成补丁，也没有借用 driver 的旧资格证明 archive 新实现。三个方向的实际收益目前未知。

## 已有优化不再重复计算

现有 driver 已有完整字节比较后的 digest memo、物理原件再读与独立解码的 pre-encode 命中、受限 uniform bypass、syscall frame 快路径、1–32 字节参数记录合并和私有 codec 字访问改写。archive 已有 64 KiB 顺序日志窗口、opaque payload 的不落地验证、token word 复用；冻结源码新增的窄 LZ branch 改写尚待这次全链验证。不能把它们再次包装成新增收益。

## 下一步的使用条件

先完成正常 package、当前真实 final source 的 source53、原 61/11、严格同一源码 construct/export 和完整 cold。若真实新 cold 仍超过原期限，再根据其完整证据选一个候选。任何候选都保留全部节点、实际目标进程、比较结果、拒绝控制、owner/finally、全局及单调用预算；不会通过减少实际执行或延长预算获取通过。

## 固定来源

- [当前 driver 作者](https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/generate_hia_cold_qualification_driver.py)
- [当前 archive 作者](https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/generate_hia_cold_master_archive.py)
- [当前共享 archive helpers](https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/generate_hia_cold_master_common.py)
- [当前完整 driver frame 改写](https://github.com/TrillionniumFoundation/Hepta/blob/c5ba1b963bc6c0b993c4b0ed79591526fa154d94/tools/hia_cold_driver_frame.py)
- [原完整 artifact 成员清单](https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/archive-parts/ORIGINAL_MEMBER_MANIFEST.json)
- [原两条终止日志及计划记录](https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/journal-progress-v1/RESULT-diagnostic-v4.json)
- [原完整 header coverage](https://github.com/TrillionniumFoundation/Hepta/blob/6a42be13233f424a6b71d6d6fbf4b0c0afa2c8b1/docs/audit/evidence/native-da664-full-cold-post-actions-38b4/cost-readback-v1/HEADER_COVERAGE.json)

全部源码 blob、数据原件、数量和范围限制另见同目录 JSON。读取与静态设计不授予任何 CORE 出口资格。
