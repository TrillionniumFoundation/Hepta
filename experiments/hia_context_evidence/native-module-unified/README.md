# 双模块标量控制器合并为一份正式验证的 HIA Core

**两份原始 v2 文本可以经同一次 `source_pair` 调用完成展开、整程序准入、组帧、对象生成与静态链接。** 此受限版本使用一个 Core v9 文档和一个由现有直接后端生成的控制器对象。原验证器接受其字典和规范序列化字节。全程无跨对象的 A/B 转交、外部中间 Core 输入或可替换的验证回调。只运行固定控制器和参考 VM，未加载或执行控制器产出的任何用户对象及镜像。

| 测量 | 结果 |
|---|---|
| 正式验证的控制器 Core SHA-256 | `9976d4461ac8bdac24f807a9dbef20498d8de08f8b9f635fdf0bbec8b5388996` |
| 完整 Core | 218 个函数，247,139 个节点，2,292,659 字节 |
| 原节点上限 | 262,144，尚余 15,005 |
| 主路径对照 | 31 次正式 Core VM 和 31 次隔离原生调用。各 9 个成功、22 个预期拒绝 |
| 额外观测 | 2 次原版 `invoke_byte_program`，6 次未参与原对照的生成器差分 |
| 目标平台 | Linux x86-64。控制器 ET_REL 摘要见 `candidate.json`，单导出镜像见 `private.json` |

## 一份 Core 里的责任划分

调用签名沿用 `source_pair(app:readbuf,lib:readbuf,out:mutbuf,proof:mutbuf) -> (u32)`。两份输入各 16 至 4,096 字节，两个输出精确为 16,384 和 8,208 字节。四块缓冲区必须独立且稳定，外部不得并发修改。示例取自相邻 `native-module-source/fixtures/launch.app.hepta` 和 `launch.lib.hepta`。调用者首行约定为 `#module app.entry use=lib.plus(u64)->u64`。成功时 `out` 的两个小端 u64 长度后依次是包含两份 ET_REL 的 HIALNK01 和 4,096 字节 ET_EXEC。另一块缓冲区用相同长度布局记录两份完整 HIAMODC1。

1. `build.py` 从固定的旧版 B 取 134 个源处理及发射函数、76 个原整程序准入函数。仅将 `frame_pair` 对 `make_frames` 的唯一调用转给 `authorize_frames`。保留 209 个完整函数记录，新增三个调度函数和五个小型 Core 生成函数。两份用户源码只需展开一次。
2. `gate.hepta` 依托已核实的模块头、声明与字段宽度，私有分配 16,376 字节生成区与 48 字节状态。生成成功且结果长度在 1 至 16,376 内时，复制精确有效区间交给原始 `admit_f0`。它检查实际整程序 Core。只有零状态才将原视图和原宽度交还 `make_frames`。调用前先回收所有本层临时缓冲区。
3. `materialize.hepta` 读取已经展开的两个函数，把导入别名和提供方定义都绑定到 `f1`，逐项写出 `core_workspace` 的 Core v8 JSON。该源码使用原 HIA 标识符、括号、匹配、输出与字节比较辅助函数。`author.py` 用仓库现有 Builder 生成这五个函数。构建时重生、逐字节比对并回读源码，作者工具不接收待处理的用户文本。这里采用受限生成器替换旧版 A 的通用工作区生成路径，没有修改验证器。
4. `candidate.py` 使用原 `build_program_machine`。默认镜像还导出 13 个标量辅助函数。`restrict.py` 再核对同一直接对象、默认产物和 libc 依赖，用 GNU ld 导出表只公开 `source_pair`。两种镜像的全部可执行区 `.text` 和 `.plt` 地址与内容分别完全一致，未手写机器码或重定位。控制器链接仍依赖宿主。辅助函数不是独立输入入口，特别是生成器依赖前序头部和声明校验。

**适用范围**为固定的双模块标量子集。两个模块各一个函数，应用导出 `entry`，一个导入别名，声明为 1 至 6 个 u64 参数和一个 u64 结果，无反向导入。仅处理展开后采用规定排版的单个 `b0` 块、空效果、单个 u64 返回值和 u64 局部结果。识别规范十进制常量、`int.add.wrap`、`int.sub.wrap`、`int.mul.wrap` 及应用中的一到两次导入调用。能读出 u32 形参以交给原验证器判定类型冲突。各侧展开和模块帧的 4,096 字节限额及下游原有标量 ABI 约束仍有效。生成器接受某一拼写不代表整程序或目标模块必然通过。

## 实验与可核对边界

`exercise.py` 对原 VM 的调用入口加观察记录，并将执行原样交回 VM。记录整程序输入和顺序，逐案比对两份输入及两块完整输出，分配、借用与回收平衡。峰值 5,395,477 步和 16,801,800 字节属于这组 VM 观测。`native.py` 固定同一单导出控制器，31 个独立子进程使用原 `hepta.hia_native_byte_runner` 协议，逐次核对执行器、镜像、完整标准输出和终止码。每次隔离上限 5 秒和 256 MiB。`upper.py` 另用未经改动的原始高层接口与默认镜像分别跑通 `launch` 和 `signature_mismatch`。31 次独立子进程是直接调用原执行器，未将其计作高层 API 的调用数。

| 在 VM 看到的最后阶段 | 数量 | 对照 |
|---|---:|---|
| 进入新增调度之前 | 14 | 原长度、版本、展开、语法或声明错误 |
| 生成器 | 4 | 未知符号、非法提供方、错误导出、未绑定别名 |
| 全程序准入 | 3 | 两个 E_HIA_CALL 和一个 E_HIA_SSA。模块依赖图相同仍会拒绝 |
| 后续模块检查 | 1 | 声明双参、实际单参。与成功例相同的完整 Core 通过，原模块 ABI 检查返回 3 |
| 完成 | 9 | 八个原例和将常量 30 改为 31 的变体，逐字节匹配旧组合的冻结结果 |

全部 22 个显式拒绝保持两个输出原值。离线 `check.py` 复用已固定的独立语法核对器，从两份源码重新构造实际到达准入器的 13 份 Core，核对状态、资源、输出及 33 条原生进程响应摘要。`controls.py` 在内存改动证据做十个负控。离线过程验证材料一致性，不能独立认证历史执行，也不会再次调用 Hepta 或求解器。

`differential.py` 用原 A 的 VM 入口及观察得到的展开内容、宽度，与新生成器的内部 VM 结果比较。改模块名、常量、算术操作和未定义返回值四例生成的整程序字节完全相同，未定义返回值被正式验证器拒绝。未知别名两边都拒绝。另一个有效样例把块名改成 `start`，通用版本生成且通过，新版本明确返回 31。这里没有证明任意文本等价，两种 VM 入口工作量也不同，不能用其步数推算加速比。

## 顺序证明和反例

`prove.py` 取实际通过校验的三个调度函数，核对六个关键被调用函数的唯一入边。按 LP64 正常返回语义展开六条结构路径，以任意 u32 返回码、u64 长度、位置和字段宽度检查调用前提、外部视图与参数身份、复制区间、所有权、错误传播、路径完备和互斥。Z3 与 cvc5 对违规条件均给出 unsat。对错误放行、生成失败仍验证、上界多一字节、复制偏移加一、传错声明参数个数五个仍通过正式 Core 类型验证的变体，两者均在指定输入上给出 sat。变体没有进入执行器。位向量查询与见证可在 `proof.json` 逐项复算。

假定调度从正确的 `frame_pair` 接收原始视图、各辅助函数按声明返回、分配和 Core 缓冲区原语正常工作。模型将 `joint_joined`、`admit_f0`、`make_frames` 作为有返回值的外部语义，未证明其内部算法、失败中断时的原子性、编译与机器指令精化、运行时、装载器或任意输入的安全。构建、来源核验、控制器编译链接、隔离与最终收据仍由可信宿主管理。此次没有变更发布、生产权限或平台支持。

## 通用组合和汇编文本的两个独立上限

`capacity.py` 把原有通用 A、B 和监督器作函数名替换后原样拼接，所有 373 个函数可达，共 430,722 节点。按操作、控制流、类型、效果和调用目标等价类精确复用 63 个函数后仍有 310 个函数、368,250 节点，超出 106,106。两种文档在字典和规范序列化路径上都被原验证器以 E_HIA_LIMIT 拒绝。此测量不能排除更有效的其他重写。

`partition.py` 仅供审阅通用版本。两个封闭投影分别放入 150 和 160 个真实函数体。跨组接口用相同声明、入口参数和 `trap user` 占位。原验证器分别检查每组，并逐项核对真实函数体恰有一个归属、896 处跨组调用和两侧接口身份。五项对照覆盖缺组、重复、错误接口、正式类型拒绝和可通过类型验证的错误函数体。**投影并未使超限程序取得整体验证收据**，也没有进入后端或执行器。上面 218 函数的单一实际程序不含上述投影占位。

普通单文件汇编另有 16,384 行上限。`portable.py` 对受限版 Core 的完整 v1 拼写实测为 924,766 字节、21,305 行，原 `assemble_program` 返回 E_HIA_ASSEMBLY_LIMIT。按函数切为 134 和 84 函数两个来源片段后，行数分别为 11,548 和 9,758。用原语法解析器独立读取两个片段，按固定顺序组合，再作完整 Core 验证，摘要和字典完全一致。两片均无独立执行资格。此处只有一份通过正式验证的 Core，保留原单文件行数限制。

## 重放

本目录和 `native-module-handoff`、`native-module-admit`、`native-module-source`、`native-module-frame`、`native-link-pair` 同级，路径可用 `--hand-dir`、`--admit-dir`、`--source-dir`、`--frame-dir`、`--pair-dir` 指定。下列命令在本目录运行。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B check.py | cmp - checked.json
python3 -I -S -B controls.py | cmp - controls.json
```

完整重建需干净 Hepta 检出 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`，将 CHECKOUT 设为检出根，清除 HIA_ 与 HEPTA_ 环境选择器。使用 Linux x86-64、CPython 3.12.16、Git 和 GNU Binutils 2.44。临时文件在本目录回收。工具或检出差异可能导致拒绝。证明使用 z3-solver 4.15.4 和 cvc5 1.3.1，包目录可用重复的 `--solver-dir` 指定。

```bash
set -euo pipefail
for name in capacity partition build portable candidate upper native differential
do
    python3 -I -B "$name.py" --checkout "$CHECKOUT" | cmp - "$name.json"
done
python3 -I -B restrict.py --checkout "$CHECKOUT" | cmp - private.json
python3 -I -B exercise.py --checkout "$CHECKOUT" | cmp - vm.json
python3 -I -B prove.py --checkout "$CHECKOUT" | cmp - proof.json
python3 -I -B portable.py --checkout "$CHECKOUT" --export core | sha256sum
```

最后一项输出上列单一 Core 的摘要。把 `--export core` 改成 `--export source` 或 `--export admission` 可取得两个固定的来源片段。程序只向标准输出写入指定字节。
