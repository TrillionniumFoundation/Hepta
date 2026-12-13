# 完整外层协议通过、A9源码门与真实Worker阻断原件

观察：2026-12-13 18:24 EST / 23:24 UTC。此处只发布已经发生的原执行及独立数据复核；没有启用生产，也没有宣称全部目标闭合。

## 完整外层协议

固定4af1服务、c5b显式stdio单首BOM profile、a041 Rust reference的原作业 `1a271919da2-10ced-15359` 完成全部1,146项，0失败、exit0、361.186637秒。原15/90秒单项限制和四路并发不变。原c703/历史profile的4项失败保持失败，见前一份[原记录](../root-review-20261213-2155-38b4/README.md)。

[original-receipts.tar.gz](whole-protocol/original-receipts.tar.gz) 为1,130,000字节，SHA256 `f14848e354d774b43e3cfa34e08c0ef43399eae71d7cbaaa707e4238916cbc36`。归档完整保存8,070个文件、385,568,921字节展开内容；[CAPSULE.json](whole-protocol/CAPSULE.json)逐个列出path/mode/size/SHA256。包含所有1,146组输入、双方完整stdout/stderr和配置、完整54,525,233字节results.jsonl、55,008,462字节qualification.json、冻结源码/命令、独立reader和原外层记录。案例私有状态树没有声称整包收录；初始化预检原件按原记录保留。

根数据复核[ROOT_DATA_RECHECK.json](whole-protocol/ROOT_DATA_RECHECK.json)读取全部8,022份案例文件，重构冻结输入203,211,289字节，核对stdout 61,975,067字节，重算所有原比较判据。18处顺序差异仅沿原pipeline规则关联完整消息；没有扩大允许差异。两侧各202项返回0、944项按冻结坏输入规则返回1；“测试通过”不表示每个坏输入进程都返回0。全部source/supply及原件前后身份保持一致。

原数据observer v1因错误要求已显式版本化的reader schema仍字节相同，先行失败；v2核对唯一schema改动和完整逆变换后完成原数据复核。两次终态及v1输出均保留，未重执行native/reference。归档作业只复制、压缩和逐成员读回原件；其独立300秒数据归档预算不是协议资格预算。

4af1完整服务的原native构造及289成员原证据已在[41048293](https://github.com/TrillionniumFoundation/Hepta/tree/410482936aec569b6e802730d16946d4a4f8a05d/docs/audit/evidence/mcp-whole-wire-4af1a081)公开。root核对完整原archive并核对新service全文；此处没有声称已经完成额外的适配器prefix静态再证明。当前通过范围为外层协议/分帧，不转授wholeWorker、HTTP整产品、普通发布、1889新来源或所有平台。

## A9普通构造源码门

[6e711135](https://github.com/TrillionniumFoundation/Hepta/commit/6e7111358cf738a4cbae58d1a1c5573b5b7303e8)只修改两个源文件。根完整获取并核对两份源码和全部新增代码。单一同步操作拥有一个实际reader，原四层load/三层predecessors函数体、signature和finally继续运行；每次借用和结束继续物理核对，无跨调用验证缓存。

完整原来源检查为3条命令、59项测试、0 skip，总146.174515秒；原900秒限制不变。首次有限控制因真实factory继承的future-annotations编译标志遗漏而在setUpClass失败，Ran0；原完整代码相等检查正确拒绝。修复编译来源后12项控制通过，随后原完整59项通过。[完整stdout/stderr及来源冻结](A9/SELECTED_ORIGINALS_INDEX.json)都保留。整份11,002文件before/after映射仍在执行端原目录，root没有另行下载该1.39MB映射；不能把选件索引称为完整执行目录归档。

A9没有新native调用，未执行普通1830秒整入口。统一1889候选必须消费自己的真实cold/post/13产品及正常C6supplier，不借旧1888绿色结果。

## 真实Runtime/Worker阻断

8c7固定源码17个完整文件已经由root获取核对。实际release为24,884,088字节，SHA256 `060a7c0bf020a00e532a5dd84c43f0f62b072fee1da14b87101d45c9d96a5a8d`，原1800秒限制内374.458190秒完成。四组目标测试仍在原作业内继续，未转授旧69d或45ce资格。

真实MCP原 `1a271b0bf4e-10ced-1549f` 得到HOLD、外层exit1；子任务 `1a271b0cd7f-177c1e-1` 在spawn前exit127，原stderr仅8字节 `'stdin'\n`。根完整读取[失败RESULT](runtime-core06/REAL_WORKER_FAILED_RESULT.original.json)、原binary-ready、子exit、stderr和[BOUND lease](runtime-core06/REAL_WORKER_BOUND_LEASE.original.json)。原native ledger确已ACQUIRE→BOUND、sequence3、464字节状态，私有lease和JobRecord已持久化；不能因此声称Worker已启动成功。

具体缺口是旧runner把stdin存入已打开的文件并移除request字段，而新Worker entry仍读取该字段。后继要捕获这个原文件句柄的精确bytes并恢复原位置，在原预算内完成原请求绑定。原失败owner和BOUND占用保持不变，不重放原任务。客户端收到isError的严格UNKNOWN仍只能观察原job。

旧任务保证限定同一持久controller namespace；跨目录继承、被认证的终态释放、退役和回收仍未资格。原生lease不向调用者授予任意进程启动或删除权限。

## 来源与范围

主线23:17 UTC只读确认仍为Hepta f501602a、Runtime388d6685。审计与候选不是主线合并。整仓闭环、全HIA作者、跨平台整产品、NDU完整因果收益、最终/装载机器码普遍健全性均未由此关闭。

本目录文件的完整公开身份见[FILES.json](FILES.json)。归档内容以CAPSULE独立逐成员身份为准。完整设计判断和下一门见[总审计](../../HIA_ARCHITECTURE_AUDIT_20261213_38B4_ZH.md)及[闭环计划](../../plans/CORE_CLOSURE_PLAN_C703_38B4.md)。
