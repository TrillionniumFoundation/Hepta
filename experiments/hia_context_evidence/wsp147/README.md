# 147 个 binary64 字的 HIA 参数事务

本实验对照 Runtime 主线 [c863d1f](https://github.com/TrillionniumFoundation/hepta-runtime/tree/c863d1f96d8e12b28a7f650946dffb65c4ae6bdb/tools/wsp-quality/hia_parameter_transaction_v1) 与[整合分支 d4c9c74](https://github.com/TrillionniumFoundation/hepta-runtime/tree/d4c9c74533e8840648ea3178148823e082662ea6)。前一个基准 92c904a 到此次主线的差异覆盖 80 份 WSP 文件。整合分支在这版主线之上变更 72 份文件，路径无交集。该参数组件 Git 树完全相同。官方历史编译器的 21 个文件中，5 个在新检出上保持原字节，16 个改变。

| 项目 | 历史后端 | 新后端 |
|---|---|---|
| Hepta 提交 | 321daf28ef230a532f0f382469a9f6fc4f4fa249 | 0785eef9cebb818efdf88cfb31617acaeb839466 |
| 规范 Core | 11,563 字节 | 完全相同 |
| 可重定位对象 | 5,712 字节 | 完全相同 |
| 机器码正文 | 4,917 字节 | 完全相同 |
| 链接后的 .text | c1db0df1…955cc | 完全相同 |
| ELF 共享库 | 17,760 字节 | 17,824 字节 |
| 动态符号查找 | GNU | System V 和 GNU |

原版 build.py 不作改动，检查其全部编译器源文件身份和公开产物摘要。新版显式通过相同的 borrowed-byte 导出调用 verify_program 和 emit_program_machine。控制实验将同一个 program.o 各链接一次，仅将 --hash-style 从 gnu 改为 both。两份共享库都完整复现。保留输入文件名很重要，改变对象文件名也会改变静态符号表。不依赖最终产物文件名判断等价。不能将旧整库签名或准入摘要沿用到新库。

## 写回测试

以 480 字节头部和 147 个小端 binary64 字组成 1,656 字节合成工件。每版独立启动加载器，在核对固定整库摘要和内核封印后调用已有外借内存接口。每个位置依次核对有限值前向写回与逆变换、旧值不一致、正负无穷、两种 NaN 等条件。逐次核对完整工件、只读输入及精确状态字。

每版分别有 1,473 次成功和 1,333 次拒绝，共 2,806 次。所有拒绝均保持完整工件不变。回放轨迹摘要相同。这里没有使用或发布实际模型权重。原始上游私有事务日志及模型样本未在本次重放。实际 checkpoint 的 87 个变更字和持久恢复结果仅见上游的公开报告。该回放不覆盖真实文件锁、断电、并发写入或跨主机一致性。调用方仍须保证指针有效、可写范围独占及输入生命周期。

## 复算

使用 Linux x86-64、Python 3.12 和 GNU binutils 2.44。OLD 与 H 是上表两份干净的 Hepta 检出。R 是干净的 Runtime 整合分支，另需本地存在 92c904ad19a899a29a84b2d2b1113ebe1b9437bf 和 c863d1f96d8e12b28a7f650946dffb65c4ae6bdb 对象以核对路径。脚本离线执行，不修改这些检出。第一条不加载编译结果。第二条在临时目录运行两份固定的原生库，逐字节重查归档结果。不同链接器可能因整库身份不一致而中止，不应放宽白名单。

~~~sh
set -eo pipefail
python3 -I -S -B review.py "$OLD" "$H" "$R"
python3 -I -S -B review.py "$OLD" "$H" "$R" --native | cmp - observed.json
~~~
