# 固定7479的原生 HIA／C++／Rust 同机基准

## 结果和边界

四份 HIA 产物来自固定 `7479a34c3d33eb8dca133400d8fe962d68ebf4d5` 的实际 B3 `compile_stage`。相同 ABI 的配对比较中，HIA 耗时为 C++ 的 **4.74–8.39 倍**、Rust 的 **5.13–8.47 倍**。本实验没有证明 HIA 性能优势。

工作负载是 `u8 x -> (3*x+1) mod 256`。scalar 与 scalar 比较；buffer 与 buffer 比较，后者由调用者提供有效且互不重叠的输入、输出缓冲区。256 个输入穷尽的是 **u8 域**。运行时缓冲区边界、只读输入和 workspace 哨兵均核验，但本实验没有独立证明最终机器码的全部行为。

| HIA 变体 | 中位 ns/call | 配对耗时/C++ | 配对耗时/Rust |
| --- | ---: | ---: | ---: |
| scalar add | 16.0724025 | 8.3864569 | 8.4722321 |
| scalar mul | 13.5736855 | 7.1019443 | 7.1681095 |
| buffer add | 18.7406545 | 5.4420119 | 5.9235478 |
| buffer mul | 16.2865880 | 4.7412735 | 5.1334503 |

配对比值是每轮相同 ABI 的耗时比，再取中位数；不是两个中位数相除。C++ scalar/buffer 中位数为1.910715/3.4073615 ns；Rust为1.899262/3.1579565 ns。

## 可复核协议

Linux x86-64、Xeon E5-2673 v3、固定CPU47；CPU没有独占，频率和共租负载未受控制。GCC/G++13.3.0，Rust1.95.0，Python3.12.3。完整优化参数在 [commands.json](commands.json)：C++ `-O3 -flto -march=x86-64`；Rust opt-level3、fat LTO、codegen-units1和target-cpu x86-64。Rust的C FFI边界是unsafe，内部算术和slice索引使用普通Rust语义。无效buffer的trap行为不在计时域中。

每轮每个变体200万次依赖调用，先预热20万次；31轮全部8变体在同一进程按固定xorshift64种子764391交错，使用CLOCK_MONOTONIC_RAW。[248条原始观测](measurement.csv)全部保留，没有删离群值。10,000次配对bootstrap使用种子729412，完整区间在 [OBSERVED.json](OBSERVED.json)；它们描述本次31轮，不代表多主机样本。

根代理用独立有限状态环计算终值，复算全部248行、shuffle顺序、中位数和16个bootstrap区间，并逐SHA检查实际执行的C/Python/Rust/C++源码与命令。完整75成员私有归档和原61成员measurement manifest也逐字复核；完整二进制和反汇编已经保全。这里仅摘出Rust两个完整函数块，提取规则和全文SHA写在 [PROJECTION.json](PROJECTION.json)；HIA和C++原反汇编全文保留。

## 不能从这份结果推出的结论

B3产物的来源准入已在producer主机执行；timing主机核了固定字节，没有重新执行cold准入。固定7479的cold通过与完整安装失败仍是两个独立事实。本次没有执行v2–v4机器计划，没有测NDU，没有独立的最终机器码证明。

ns/call不包括构建、验证、搜索、模型、传输和部署成本，因此不是全成本净收益。这里也不对其他程序、其他平台或整个语言的性能作普遍排序。

反汇编给出可优化的具体位置：当前HIA scalar导出入口有80字节包装栈帧、参数数组和内部调用；该算术的C++和Rust入口只有少量算术指令与返回。这是当前默认构造的开销证据，不能据此把差距归于语言本质。

公开JSON中的私有路径用明确占位符作字面替换，数值、判断和失败边界不改；`MANIFEST.original.json`始终指原始文件，不能用它来校验路径投影后的新文件。原始／公开字节各自的SHA和大小在 `PROJECTION.json` 中。
