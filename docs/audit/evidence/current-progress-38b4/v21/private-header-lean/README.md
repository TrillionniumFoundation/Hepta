# 私有头部 word32 局部形式化检查

当前实际结果：11 条局部模型命题通过固定 Lean 4.19.0 检查。实际 source 为 3d99b2dab43b3021a1587c4a9d7a985521b929de；run 49809615029 / job 153462864403 / attempt 1。检查总耗时 4.070009655 秒。

证明覆盖低32位掩码、小端八字节/四字节打包关系、字段界、完整256字节前缀的初始化、单次写与写序列保持初始化，以及字段八字节落在已声明workspace内。它没有把实际编译器CFG、目标机器码、完整ABI、调用预算耗尽语义或外部生命周期自动接入证明。

## 实际检查与原件

| 原运行 | 结果 | 原件 |
| --- | --- | --- |
| 49805697358 / 153449090506 | FAIL，保留字 at 误作局部变量 | attempt001/ORIGINAL.zip，229650 B，Git 5bfba70dbe2b93888e0664d700420d85564e3c36 |
| 49809615029 / 153462864403 | MODEL_THEOREMS_CHECKED，十一条齐全 | attempt002/ORIGINAL.zip，289396 B，Git 1974e480ff0197974a662c1f1454a0eee61dcce7 |

第一轮的诊断和失败状态全部保留。第二轮只修正26处绑定变量命名，alpha逆变换完整恢复旧源；命题、假设、固定checker、原180+3秒owner均未改变。两轮每个命题文件都由真实Lean处理，不使用模拟结果。

第二轮两个模块均rc0、未超时，清理分别5082948和6615845ns，均观察ECHILD。源记录7件，checker记录809件，前后完整记录分别相同；安装archive和Lean可执行文件均使用原锁中SHA。所有十一条axiom输出只有propext、Classical.choice、Quot.sound，没有sorryAx、Lean.ofReduceBool或Lean.trustCompiler。

Root独立读完首轮24成员/852886展开字节，以及第二轮25成员/1037185展开字节，核对全部CRC、字节、source pins、实际request/owner/streams关联与原预算。ZIP含三个实际源文件和两份工作副本、完整checker/source捕获记录及诊断；它没有装入809份checker二进制本体。Root reader没有重新运行Lean或HIA产品。Python执行中代码未被本观察器证明为不可替换。

## 仍待接入的桥

实际f0初始化支配与w传递已有单独源码/数据分析，但未由这里的Lean模型机器检查。实际word_load与buffer加载的机器语义、内部slots ABI、物理借用存活及非并发失效、预算和全编译器等价均保留为独立义务。局部证明不转授完整冷链、原生发行、安装、Worker或全平台资格。

一次AI MAX环境准备在写首个ENVIRONMENT.json时遇到磁盘配额已满，源码获取、Lean安装和Lean检查均未开始；独立环境失败没有计入通过。当前成功来自上述唯一修正源CI原件。
