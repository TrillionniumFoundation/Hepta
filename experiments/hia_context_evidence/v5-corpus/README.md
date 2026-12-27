# 405 份源码的通用计划与对象回放

**结论**　[Hepta 1f4cca1](https://github.com/TrillionniumFoundation/Hepta/tree/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636) 的 405 份 Git 跟踪 .hepta 文件均取得 Linux x86-64 可重定位对象。验证器比对原文和规范 v1 的 Core 字节。发射器有、无源码位置采集各执行一次，两次产物必须逐字节一致。两条路径共享后端。这里没有链接、加载或运行这批对象，没有证明所有输入的行为，也没有声称每个源码都能处理相同的调用约定。

## 三次观测

| 记录 | 成功 | 具体边界 |
| --- | ---: | --- |
| [首次运行](trial.ndjson) | 257 / 405 | 初稿只使用标量入口。134 份在对象阶段没有合格入口，14 份源程序需要显式适配。 |
| [支持借用入口后](explicit.ndjson) | 403 / 405 | 134 份选择一个借用入口，每段上限 1 MiB。9 份历史 Core 显式转换为 v6，逐字段核对除版本号外不变。5 份复合输入只取官方验证过的展开结果，核对原始规范 Core 字节。 |
| [两处重试](retry.ndjson) | 2 / 2 | 两份输入的首个函数 load64le 只返回 u64。明确改用 program_read_bias 和 affine159_q96，满足借用入口的 u32 返回要求。程序与 Core 均未变。 |

总计 49,931,745 字节，包括 342 份 v1、7 份 v2、56 份 JSON。共 404 个不同 Core，400 份不同 ELF。按文件累计 10,475 个函数、151,664 个基本块、886,243 个操作。257 份原有成功对象在第二轮全部保持相同。不同源可能得到相同对象，不能仅靠对象摘要识别源文件。

## 放置规则和位置覆盖

测试客户端选取每个基本块的首个整数或布尔定义，将它显式放置在 rbx，其他值留栈。立即数形式采用 mov32_if_exact 与 imm8_if_exact。最终计 151,620 次显式分配。后端负责校验，不搜索更快的策略。这是跨文件验证规则的压力测试，针对性能的改写需另行计时。

885,951 个原语有非空机器码区间。独立重发射 [42 个案例](no-code.json) 证实余下 292 个都是 loan.end，后端在这些位置不发指令。终结语句、序言、对齐和包装器不在该分母中。复合输入绑定到展开后的原语，不保留原始名义声明位置。

## 重放

将 HEPTA 设为上方指定的独立干净检出。第一条检查文件清单、SHA-256、观测一致性及计数。后续各命令在同目录重新发射。初稿由 corpus.py 加载同级 scalar_initial.py，后续使用正式提交的工具。完整运行耗时较长，异步记录的行顺序可变，按 path 字段比较。

```sh
python3 -I -B check.py "$HEPTA" | cmp - coverage.json
python3 -I -B corpus.py "$HEPTA" > "$FRESH/first.ndjson"
python3 -I -B explicit.py "$HEPTA" > "$FRESH/explicit.ndjson"
python3 -I -B resolve.py "$HEPTA" | cmp - retry.ndjson
python3 -I -B explain.py "$HEPTA" | cmp - no-code.json
```

[自举重建](../v5-bootstrap)使用的是额外显式指定 f0 的种子。其 JSON 机器计划可相同，借用入口和 ELF 仍不同。复验时须同时核对 ABI 与产物。
