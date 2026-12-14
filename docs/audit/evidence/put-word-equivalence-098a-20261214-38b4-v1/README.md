# 098a put 等价模型原件

绑定源码：acac3d05dead7fa667df9afe1fadc14b51b3112a → 098aade8bc17e7a953576919fcf088e0116ed3a0。

这一次独立 Z3 4.15.4 检查的 11 个义务全部返回 unsat，原报告耗时 1.958720616 秒。每份 SMT2 均来自实际这一次求解，完整回读与原报告 SHA256 一致。exact-executed-driver.py 是当时通过 stdin 执行的完整原文，内含两份完整作者源码及原 put 片段，不依赖现在移动的分支。

## 证明的范围

- 64 位无符号偏移、长度和值；算术按 64 位回绕。
- 顺序 Core 语义和独占可变缓冲区。
- 原逐字节写在首次非法地址停止，已完成的前缀写保留。
- 完整 64 位写会先检查全部 8 个字节。
- 求值预算足够；不主张相同指令数量，也不主张任意微小预算中断时状态等价。

义务分别为完整范围守卫等价、8 个小端字节值等价、首次 fault 下标等价、任意观察地址的最终字节等价。最后一项使用任意初始字节数组和任意观察地址。模型人工写出并绑定实际源码片段；没有从源码自动提取语义，也没有证明 Python AST 作者、汇编器、寄存器分配、ABI、机器指令、装载器或硬件正确性。

## 与实际执行的关系

独立实际 Core VM 对照来自 098a 这一候选的正常 document / verify / render / assemble 路径：127 个函数、1526 个基本块、8185 条操作；原上限 128 / 1536 / 8192 不变。2744 个 put 案例、702 个固定宽度输出案例，以及原来的 4 个 word-memory VM/准入控制通过。它们的原件由单独的 put-compaction-098a-controls-v1 保存，本目录不把有限测试升级为普遍语义证明。

这不是新的原生自举验收，不是整个语言的形式化证明，也不授予 Worker、跨平台或整个交付链资格。原先 acac 超过 8192 条操作的失败仍被保留。

## 原始执行身份

- configured host: ai395
- durable job: 1a2743f16c3-10ced-1876a
- idempotency key: hia-put-word-equivalence-098a-38b4-v1
- CPU affinity: 28; CPU quota: 100%; memory limit: 1 GiB; outer limit: 190 seconds
- 每个 SMT 义务原限制：15 秒
- RESULT.json: 3874 bytes; SHA256 ac388393f0bb23154257cc859194ba13d4210bd642043f203cd18ad8e68a38f8

原 stdout 已完整 EOF，stderr 为空；独立 process_status 读取先返回 INVALID_ARGUMENT，另一代理读取为 SSH255 Connection closed。终态状态确认单独记录，未重跑原任务。SMT2 可直接由兼容 SMT-LIB2 求解器再次检查；原执行器使用 create-only 输出目录，不能拿已存在目录重复执行并覆盖原件。
