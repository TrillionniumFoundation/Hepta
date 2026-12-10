# HIA 原生 Mach-O 的实际 macOS 执行

日期：2026-12-10。结论：限定输入与调用范围内的原生对象构造和 Mac 实机执行通过。
完整冷链、安装 Worker、所有 ISA/ABI 性质及 iOS 真机执行尚未验收。

## 固定源码与对象

生产对象的本地固定候选提交为 `d4cdf0ceb3aac6fb7103596f89802bc841540f63`。使用的开发 B3 是 646,696 字节，SHA-256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`；开发组件选择不构成此候选的完整冷资格。
原 `tests/test_hia_selfhost_aarch64_macho.py` 的 11 项测试在 11.228 秒内通过，80 次真实原生调用包括 27 个拒绝案例、容量/guard 和污染 workspace 控制。
[原测试日志](macos-object-tests.log)、[原生调用观察](macos-object-observations.json)及[固定输入清单](macos-input-manifest.json)均保留原始字节。

| HIA 生成对象 | 字节 | SHA-256 |
| --- | ---: | --- |
| scalar.o | 38776 | 31f8df16055c674abb6d903a62c82c7a9bca5e4e301c8663f2968125f344becd |
| allocator.o | 1592 | 4cb786d558df1539ca3831bc5300fc43b4f880084e65c7beaaaa3883bf91e4ff |
| dense.o | 48856 | 3e0fdee461ec5d780c144757d6dd8ac9ac1300974aaa1c90c56399a05814b6fc |
| ios-scalar.o | 38776 | eeb087464586e60f7b45e3dbb9bc114db1951b75d40666205b51511b38fdaaa3 |

## 实机执行与独立调用方

实际机器报告 macOS 26.6.2、build 25G83、ARM64；Apple Clang 21.0.0（clang-2100.4.1.1）只编译独立 C 调用方并链接既有 HIA 对象。
[调用方原文](macos-independent-caller.c) 15,852 字节，SHA-256 `dbf6a0c11234fc08bf889ff09a2483b628dbadff626ec4aeb8c2dffcaa8495b9`。

检查覆盖 11 种标量 identity、0–16 个 u64 参数求和、混合 16 参数中的窄整数/有符号/bool/栈参数、私有 helper、owned allocator 的 calloc/free 和 128 个导出。
总数为 `512 + 1024*30 + 2 + 128 = 31,362`：全部 u8/i8 输入各 256 项，1,024 轮确定性随机输入每轮 30 项，另有 allocator 2 项与 exports 128 项。
两个 void/unit 函数另有实际调用，不计入 CHECK 数。

| 实际命令 | 退出码 |
| --- | ---: |
| compiler-version | 0 |
| os-version | 0 |
| link-macos | 0 |
| run-macos | 0 |
| link-oracle-negative | 0 |
| run-oracle-negative | 23 |
| link-ios-as-macos | 1 |

正向执行返回 ok=true、checks=31362、rounds=1024。错误预期值控制在第一个检查退出 23；iOS 对象误用于 macOS 链接退出 1，stderr 明确拒绝 OS 不一致。
执行后四个输入对象摘要不变。正向调用方耗时 4.374646917 秒，这不是与其他语言比较的性能指标。
[原始命令、返回和机器信息](macos-native-observation.json)为 3,771 字节，SHA-256 `697c9c9b664f1058019c7edc0c7e1a29008dc7ba8719aad3dc73b35952a6779b`。
输入 manifest 的 apple_target_execution=false 记录的是执行前时点；之后实际运行的证据在独立 target observation，未改写历史 manifest。

## 范围与保留物

本实验未逐项检查全部 callee-saved 寄存器、异常/信号、所有指令或所有 Core 操作，也未进行 Mach-O 的独立 ISA 语义 refinement、iOS 真机执行、完整冷链或 Mac Worker 安装。
iOS 错误目标链接的拒绝不能当作 iOS 执行通过。

完整原对象、C 源码、两个实际可执行文件、每条命令 stdout/stderr、对象门禁日志、观察和逐文件 SHA 清单保留于 `Hepta_HIA_MacOS_Execution_20261210_6e0.tar.gz`，60,284 字节，SHA-256 `11260e6b243c44e60e97134849afe5db83932e343f4cf29b5bac229ff9d203dd`。
独立复核已检查调用方期望值、31,362 计数、Core fixtures 和交付文件摘要。
