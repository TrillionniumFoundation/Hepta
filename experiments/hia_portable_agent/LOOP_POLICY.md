# 用 HIA 查询冻结的整循环策略

[建议器](recommend_loop.hepta) 使用[整循环实验](LOOP.md)的同一份 [strategy.json](strategy.json)。目标固定为 Linux x86-64 System V，输入表为 32,768 行，每行六个小端 u64 槽。业务函数为 Core v8 单导出 `combine`，按形参顺序各用一次，只做回绕加减，2 至 6 个 u32 或 u64 参数。调用方显式选择 stream 或 chain，并对输入表和 ABI 负责。

## 数据格式

一次调用输入 18 字节。输出是 [fold_loop.hepta](fold_loop.hepta) 能直接消费的 18 字节包，仅替换字节 2。

| 零起始偏移 | 输入 | 输出 |
|---|---|---|
| 0 | 位宽 32 或 64 | 原值 |
| 1 | stream 为 0，chain 为 1 | 原值 |
| 2 | 0xff，表示未选择 | serial 为 0，split 为 1 |
| 3 | 参数数量 n | 原值 |
| 4 至 8 | n−1 个 ASCII 加减号，余下填零 | 原值 |
| 9 至 17 | ASCII 字符串 fold_loop | 原值 |

字节 2 已填写或其余格式有误，建议器返回失败。固定 Linux 包装器对普通错误请求的退出状态为 2，标准输出为空。输入 `2001ff022b00000000666f6c645f6c6f6f70` 代表 chain、u32、a+b，冻结策略的输出是 `200100022b00000000666f6c645f6c6f6f70`。

首轮计时按模式、位宽和元数归为 20 组。仅当 split/serial 的配对耗时中位数小于 0.98 时选 split。每种模式及位宽用五个位表达，最低位对应二元，最高位对应六元。stream 的两个掩码均为 31，chain 的两个掩码均为 30。该版本在 248 个请求中选 serial 4 次、split 244 次。没有在线训练或为其他处理器预测收益的能力。建议器不读取历史时间文件，不引入随机性，不启用自动替换。新训练结果必须产生对应版本的建议器和独立复核材料。

## 权限和确认

[loop_policy.py](loop_policy.py) 中的 `query(core,width,plan,mode)` 验证已准入的业务 Core，生成查询字节。`verify(core,width,plan,mode,response)` 按原业务 Core、上下文、冻结策略允许的输出集合和完整产物清单判断建议是否可用。单独的 18 字节包表达函数形状与上下文，不能证明来源。即使一个改动后仍合法的包能得到建议，也不得把它的答复用于原上下文。

原生集成可用 `build_selector(compiler,cwd)` 从锁定源码和规范表示构建同一映像，然后调用 `recommend(selector,core,width,plan,mode,cwd)`。compiler 和 selector 都是完整不可变字节。cwd 是专用临时目录。现有程序负责 Core 复验、构建和建议身份检查。最终对象与映像应继续交给 `core_loop.bind(core,width,plan,mode,strategy,record_bytes(),obj,lib)` 独立检查。建议器没有部署、代码加载或执行用户程序的权限。

## 离线复核

在此目录使用已有 Node.js 22、Python 3.12、仓库依赖和 Z3。设置 X 为已核验的 Linux x86-64 原生 HIA 编译器绝对路径，其 SHA-256 为 `f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a`。

```sh
set -eu
umask 077
D="$(mktemp -d)"
node replay_loop_policy.cjs > "$D/policy-v8.json"
cmp "$D/policy-v8.json" policy-v8.json
python3 -IB prove_loop_policy.py > "$D/policy-proof.json"
python3 -IB trial_loop_policy.py "$X" > "$D/policy-native.json"
```

- V8 有界解释器复查 496 行产物清单，逐一将 248 个输出送入 HIA 发射器及链接器，核验对象、共享库和机器码摘要。测试包括所有有效请求的单个位翻转、每个上下文一个样本的逐字节替换、长度、预填写和输出空间错误。
- 符号检查直接读取建议器 Core。在输入、输出、工作区互不重叠且各自有效，usize 为 64 位的假设下，检查路径、访问范围、移位、长度检查顺序、拒绝不写、精确准入和完整输出。三个反例分别改动策略位、预填写检查及输入长度。范围止于受支持的 Core 语义，未证明编译器、ELF 或操作系统的完整正确性。
- Linux 复核重建固定编译器的三个工具输出，重新验证 124 份业务 Core，比较旧建议器、HIA 建议器和 V8 的 248 个选择，再把实际响应字节送入后续两段 HIA 工具并独立检查产物。拒绝测试各自核对原生协议和业务绑定。最终循环及错误变体均不执行。原整循环性能数据没有计入建议器调用耗时。
