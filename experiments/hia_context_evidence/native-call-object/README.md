# HIA 内部调用、ELF 重定位和链接前核验

`call_loop.hepta` 使用正式 HIA v2 一次处理一份带调用的程序。它按名字解析内部目标，检查参数、可见性和调用方向，产生 x86-64 调用序列及 ELF64 的 `.rela.text`。五个项目内样例得到 5 个完整对象、14 条函数记录和 8 条真实的 R_X86_64_PLT32 重定位。GNU ld 独立完成最后链接，解析后的每个调用都准确到达对应函数起点。

控制程序在正式 Core VM、Unicorn 和项目隔离原生测试入口中执行。**新生成的目标程序只做静态链接、字节解析和符号求值，没有加载或在主机执行。** 本目录不改变 Hepta 语法、生产后端、执行权限或已有的 Safe Core 接受规则。

## 使用现有语言表达调用

`example/pricing.hepta` 具有两个导出函数和一个内部函数。以下节选保留原有正式语法。

```text
fn score(x:u64,gain:u64,bias:u64,charge:u64) -> (u64) effects() entry(entry)
block entry(*)
  call_result:u64 = call weighted(x,gain,bias,charge)
  fee:u64 = const 7
  result:u64 = int.add.wrap(call_result,fee)
  ret(result)
end
```

对应计划为 `example/pricing.plan.json`。完整 Core 摘要约束模块，叶函数沿用寄存器计划，调用函数注明形式和目标名字。源码和计划不一致就拒绝。宿主从正式汇编器验证后的函数体提取调用事实，不能传入目标机器码、符号索引或预计算的调用位移。传输绑定正确性仍是宿主责任。

| 样例 | 公开入口 | 调用关系 | 重定位 | 对象字节 |
|---|---|---|---:|---:|
| pricing | score、forward | 两个入口调用同一个 weighted，前者再加 7 | 2 | 824 |
| cascade | outer | 经 step1、step2 进入 identity，覆盖有符号 32 位立即数两端 | 3 | 880 |
| dispatch | first、second | 分别调用 square、identity，目标次序与符号排名相反 | 2 | 848 |
| six | pick | 六个 u64 参数透传，内部函数返回第六个 | 1 | 736 |
| plain | weighted | 单叶回归，完整对象与此前相同 | 0 | 672 |

## 发码与链接

沿用批量入口的 HBATCH01 结构。每个成员由 24 字节范围和绑定记录及 4,296 字节帧组成。叶函数使用原 HPLAN001。新增 HCALL001 是这个独立实验的内部传输格式。正式源码仍使用已有的 `call` 和 `int.add.wrap`。

| HCALL001 字节偏移 | 内容 |
|---:|---|
| 0 | 八字节 ASCII 标记 |
| 8、16、24 | 小端 u64 参数个数、形式、回绕加法常量 |
| 32 至 55 | 保留零字 |
| 56、64 | 目标名字长度和 128 字节补零名字 |
| 192 至 4,159 | 零填充 |
| 4,160、4,168 | 当前函数名字长度和 128 字节补零名字 |

- 工作区 7,696 字节，输出 3,824 字节，参数为独立的只读输入、工作区和输出。HIA 先生成所有成员，拒绝重复名字、范围不符和寄存器冲突，再逐字比较目标名字和填充。内部调用限定为调用后续成员、相同 u64 参数列表、局部隐藏目标。顺序限制排除递归。最多 4 个函数，最多 3 层内部调用。
- 普通调用保存栈对齐，使用 `sub rsp,8`、`call rel32`、`add rsp,8` 和 `ret`，共 14 字节。可在返回前加一次 `add rax,imm32`，共 21 字节。常量必须恰好等于其低 32 位的符号扩展。加法显式采用 `48 81 c0` 形式，以复用 Hepta 已有的机器指令解码器。
- 每个调用操作数的起点为函数相对正文偏移加 5。HIA 填写零占位符、目标函数实际符号索引、重定位类型 4 和加数 −4。每项 24 字节。只允许局部定义，无外部符号。全部校验完成后提交整个对象，最后写入长度。正常拒绝保持输出原样。
- 新增状态 20 至 24 依次表示调用记录无效、目标未解析、目标非局部、签名不符、目标没有排在调用者之后。1 至 19 沿用前一批量入口。
- 独立解析器 `elf_check.py` 复查原始 ELF 中每个调用点、占位字节、目标、加数和表项。对局部目标独立按 S + A − P 计算位移。以 pricing 为例，score 的操作数在偏移 5，weighted 位于偏移 35。因此写入 26，下一指令偏移 9 加 26 恰为 35。forward 的操作数在偏移 26，写入 5。GNU ld 链接后的整个可执行段均与独立计算相同。无剩余重定位、动态依赖和 PLT 跳板。

## 验证范围

控制程序由 63 个函数、189 个块、1,372 条 Core 操作组成，保留旧版的 50 个原始函数体。正式检查绑定干净 Hepta 提交 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`。

1. `controlled.json` 记录 25 次独立测试。5 份成功对象与 Hepta Python 参考写入器逐字节相同。20 份错误帧均未改动公开输出。另有 7 项输入在绑定阶段被拒绝。每次先运行正式 Core VM 和控制程序实际镜像的 Unicorn 仿真，再由 `invoke_byte_program` 在受限子进程内调用固定的 HIA 控制程序。单次原生调用限制 5 秒和 256 MiB，VM 峰值为 103,883 步，上限 500,000，堆限额为零。
2. `linked.json` 保留 GNU readelf 的重定位记录、GNU ld 最终正文和 GNU objdump 指令边界。最后的机器语义由 Hepta 的 `hia_safe_core_x64.Executor` 对已链接精确字节建模。7 个导出入口各有 1 个可满足的调用前提，以及 4 个不可满足的违规条件，分别涉及模型内存范围、SysV 栈对齐与保存、终止覆盖、返回值及调用方字节。最大额外栈深度为 48 字节。前提沿用 64 位 SysV 栈约定，初始 RSP 模 16 为 8，栈模型预留 16 KiB。
3. 正式标量调用参考求值器要求单导出、所有函数可达。对于 pricing、dispatch 的每个公开入口，复核器另外构建只含该入口可达函数的单导出 Core 视图，并逐一核对函数体不变。六参数及三级链样例直接使用原有单导出 Core。每个入口另用未裁剪的原始模块在官方解释器上测试 64 组具体输入，共 448 次，均与已链接字节的符号结果一致。Z3 结论基于此处的独立绑定和受限模型，正式现有的完整 ELF 证明入口没有为这种多符号重定位布局签发证明。
4. `local.json` 检查调用形状、已解析边、精确编码、重定位字段和落点，补充了对象容量及补零名字比较的算术引理。7 组前提均可满足，违规条件均不可满足。另有 2 项错误边界反例。这些局部检查没有证明整个控制循环。
5. 6 个变异对象均在链接前被拒绝，包括错误符号索引、占位字节和加数。符号模型还分别识别出改变目标及破坏栈对齐的两个反例。变异对象没有被链接或加载。

剩余边界包括前端和数据绑定、控制程序本身的构建、GNU 最终链接以及独立验证工具。当前只支持单块纯函数、完整参数按原顺序透传、单次调用和可选立即数加法。未涵盖重排参数、一般调用后数据流、任意分支、外部函数、递归及其他 ABI。该阶段没有给出全语言或端到端绝对安全结论。

## 复验

默认离线核对仅使用 Python 标准库，重建 25 份官方子进程输出摘要，重新解析对象并逐条复算最终位移。该过程检查内部一致性，不认证报告作者身份。

```sh
python3 -I -B reconcile.py | cmp - reconciled.json
```

完整重放需同级 `native-plan-loop` 和 `native-batch-object`，以及上述完整干净的 Hepta 检出。环境使用 Linux x86-64、CPython 3.12、Git、GNU Binutils 2.44、Unicorn 2.1.4、pyelftools 0.32、z3-solver 4.15.4.0。令 CHECKOUT 指向检出根目录，清除 HIA 和 HEPTA 环境选择器。分目录安装的 Python 依赖可由 `--emulator-dir` 与 `--solver-dir` 指定。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" inspect example/pricing.hepta example/pricing.plan.json
python3 -I -B reconcile.py --rebuild-frames "$CHECKOUT" | cmp - frames.json
python3 -I -B run.py --checkout "$CHECKOUT" campaign > sim.json
python3 -I -B reconcile.py --simulation-projection | cmp - sim.json
python3 -I -B local.py --checkout "$CHECKOUT" | cmp - local.json
python3 -I -B verify_link.py --checkout "$CHECKOUT" | cmp - linked.json
```

`inspect` 只使用解释器与控制程序仿真，结果中的 `inspection.object_hex` 为完整对象。静态链接和符号复核只允许 5 份固定对象。以下显式原生测试也只接受固定样例。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign --controlled > replay.json
cmp replay.json controlled.json
```
