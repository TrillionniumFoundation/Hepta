# ARM64 交付前的对象验证

使用 [Apple 工具提交](https://github.com/TrillionniumFoundation/Hepta/tree/e4d959311828f184f84b3455e9154c4cd07ce8e7) 和 [v97 统一提交](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a)，各自从相同的 [weighted](../six-targets/weighted.hepta) 生成六成员包。两包的来源清单不同，规范 Core 和全部六个目标对象逐字节相同。本检查只验证其中四个 ARM64 对象。四者的算术正文相同，不应视为四种独立算法。

| 目标 | 格式 | 结果 |
| --- | --- | --- |
| Android arm64 | ELF64 | 五项符合预期 |
| macOS arm64 | Mach-O | 五项符合预期 |
| iPhoneOS arm64 | Mach-O 平台 2 | 五项符合预期，作为模拟器输入拒绝 |
| iOS Simulator arm64 | Mach-O 平台 7 | 五项符合预期，作为设备输入拒绝 |

正式 CLI 消费实际对象的全部 164 字节指令段。校验调用前提有解，并在给定模型内排除了访问未初始化或越界的私有栈、破坏受保护整数状态及 SP、偏离正常返回、X0 与 Core 结果不同。调用方假设和对象解析器都是证明边界。每次记录均核对终端退出和持久化回执的摘要。cvc5 对 Z3 导出的同一组断言加上 QF_BV 逻辑声明后重新求解，不能据此认定建模正确。另将相同完整目标对象与错误的加法 Core 配对。四次均在返回值义务出现反例，两种求解器均返回 sat。

使用 Linux、Python 3.12、z3-solver 4.15.4.0 与 cvc5 1.3.1。在本目录执行以下命令，两个参数分别是独立干净的 Git 检出。

```sh
python3 -B check.py "$APPLE" | cmp - apple.json
python3 -B check.py "$UNIFIED" | cmp - unified.json
```

未链接或执行目标程序，未改变 MCP 权限。链接后映像、动态加载、操作系统、浮点、并发与完整 ISA 均在本检查之外。
