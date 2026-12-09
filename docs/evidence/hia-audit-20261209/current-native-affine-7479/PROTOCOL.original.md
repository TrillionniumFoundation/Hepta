# 当前 HIA 原生 affine 性能实验：事先固定的协议

## 问题与范围

本实验只回答：在同一台 x86-64 Linux 主机、同一调用约定、同一有效输入域内，当前已通过冷启动自举准入的 HIA B3 所生成的 affine 程序，与优化后的 C++、Rust 实现相比，每次调用实际耗时多少。

语义固定为 f(x) = (3*x + 1) mod 256，x 为 u8。两种 ABI 分别报告：
1. scalar：u8 -> u8 的原生 SysV 函数；
2. buffer：六个 ABI machine words 表示输入、输出、工作区的地址及长度；本次有效域为互不重叠的输入/输出长度各 1、工作区长度 0，返回该 u8 值并写入输出第 0 字节。

不把 scalar 与 buffer 的绝对时长直接作为语言比较；两种 ABI 的装载和调用成本不同。Rust 缓冲区包装器具有不可避免的 unsafe C FFI 边界，内部使用普通 slice indexing 与 wrapping arithmetic；本实验不根据该 FFI 包装器推断整个语言的安全性。无效缓冲区的 trap 行为不在本次等价域内。

## 固定原生来源

HIA 源 HEAD 为 7479a34c3d33eb8dca133400d8fe962d68ebf4d5，tree 为 bb393fd4fa83a61a3da7af123c30ab76043ff833。
原冷启动报告 SHA256 为 a92aa1fe20533ddf7d48d03f159260f6af69c45f95d7ecc83b8836dc411f0887。
实际 B3 为 646696 字节，SHA256 cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03。

四个程序由原 compiler_from_cold_report 和 read_cold_build_inputs 接纳后，在原 release_compiler_calls 上下文中通过 compile_stage 实际执行 B3 产生。保留原 native observer 收据、源码、输出原件以及编译器/源码前后固定身份。HIA 两种写法分别为加法链和乘加，同一 ABI 内二者具有相同 u8 语义。

本次实际使用 canonical native B3 输入路径，没有把 hosted Python emitter 的输出冒充原生编译产物，也没有执行 explicit machine plan v2/v3/v4。后者必须单独构造与当前冷启动 tuple 匹配的原生 encoder/emitter/object-owner bundle，并证实计划实际传入原生构造；完成前不得将其计为优化实验臂。

当前匹配原生 decoder/CNF 的 107 项源测试通过，与这四个 affine 产物的独立机器码证明不同。本实验会穷举有效 u8 值并检查缓冲区哨兵，但不声称由此完成形式化安全证明或整个已安装产品的资格认证。

第一轮构造中，审计员输入遗漏了 HIA 无结果语句必须具有的 "_ ="，B3 正确拒绝。该失败请求、日志与已经生成的两份 scalar 原件保留；修正输入后的第二个独立目录才提供本实验四产物。该输入错误不记为产品漏洞，不覆盖旧失败。

## 同机参考实现与测量

C++ 使用 g++，优化为 -O3 -flto -march=x86-64 -mtune=generic。
Rust 使用 rustc，优化为 opt-level=3、lto=fat、codegen-units=1、target-cpu=x86-64、panic=abort。
完整参数、实际工具版本、编译/链接 stdout/stderr、所有产物及反汇编都保留。HIA ELF object 只用主机链接器形成可装载共享对象；原始 buffer flat image 从不可变 sealed memfd 映射为 RX。所有参考共享对象也从独立 sealed memfd 装载。

8 个实际变体（4 HIA、2 C++、2 Rust）在同一 C 驱动进程运行。函数由动态装载的间接指针调用；热循环中没有 Python 或 ctypes。驱动使用 -O3 -fno-lto，且不能跨共享对象内联待比较函数。

先逐变体穷举 256 个输入，并检查输出、输入不变和工作区/缓冲区外哨兵。任何实际图像错误都会在产生计时 CSV 前失败。再运行 31 轮；每轮每变体先热身 200000 次、计时 2000000 次。各轮初值不同，循环结果必须符合独立 affine composition oracle。

进程固定到 allowed affinity 中编号最大的逻辑 CPU。计时为 CLOCK_MONOTONIC_RAW。各轮包含全部 8 个变体，顺序由固定 xorshift64 seed 764391 打乱。保留全部 248 个样本，不移除异常值，不根据结果重跑选择更好的一轮。

统计只在同一轮、同一 ABI 内计算比值。报告每种变体的 ns/call 中位数、最小/最大值，以及对 C++、Rust 的配对比值中位数。10000 次 paired bootstrap 使用固定 seed 729412，区间只描述这次 31 轮，不能当作跨机器总体结论。

CPU 被固定，但未独占其物理核，频率、SMT 邻居和其他租户不受本实验控制。短内核对函数调用开销敏感，这正是该 ABI 工作负载的测量边界；结果不能直接推广到向量化、内存密集、多线程、系统调用、跨设备或整个应用。

## 成本与结论边界

ns/call 不包含模型推理、候选搜索、证明、冷启动、自举、构建、传输、安装和部署成本。原生构造和参考编译分别保存 elapsed time，但其环境/责任域不同，不据此宣称编译速度胜负。

只运行一次预先固定的正式测量。执行或语义检查失败时保留完整失败目录，诊断后若必须修正 harness，使用新输入哈希与新目录并公开原因。禁止把不完整矩阵或失败样本拼成成功。旧版本 affine 性能负证据保留；新结果只增加当前确定 tuple 与这台主机的证据。

## NDU 宏观行为收益应另立的实验

NDU 是否能优化 agent 的宏观行为，必须测量控制策略的净收益，不能只看最终机器码的一次热点耗时。至少需要：

- 固定任务集、初始信息、工具版本、候选池、实际验证器/编译器 tuple，以及相同训练/测试划分。若允许 agent 生成新候选，两种控制策略必须获得相同动作权限与信息，不能把一方预先提供的优质答案计为调度收益。
- 以同样的总 wall time、模型 token、工具调用和 CPU 预算比较原策略与 NDU；候选评估、错误重试、证明失败、安装和传输均记账。超时/失败保留在分母中。
- 配对固定随机种子并交错运行两种控制器；在互不泄漏的 holdout 工作负载上考察最终正确程序的性能、成功率、达到目标的总成本，以及成本扣除后的收益。
- 区分排名 owner 的局部排序与完整宏观 controller 的行为。本次 affine 实验没有运行 NDU，也没有为已退休的宏观 provider/campaign 路径授予当前安装资格。
- 报告分任务结果、预算敏感性、无改进与回退比例。不能用单一成功内核推出 NDU 稳定增益，更不能直接推出 HIA 普遍快于 C++ 或 Rust。
