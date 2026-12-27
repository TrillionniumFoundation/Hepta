# 两份原始 HIA v2 文本直接进入组合控制器

本目录在相邻 `native-module-frame` 的 108 函数组合入口上增加两个步骤。HIA 从调用方第一行提取可读声明，再用仓库原有 HIA 前端分别展开两个源文件。调用方只提供两个原始 v2 文件及两块独立输出缓冲区。**固定控制器已在正式 Core VM 与隔离原生子进程各跑 25 例。8 例成功，17 例按预期拒绝，未加载或执行任何样例生成的对象和镜像。**

## 接口与限制

```text
source_pair(app:readbuf,lib:readbuf,out:mutbuf,proof:mutbuf) -> (u32)
```

- 见 `fixtures/launch.app.hepta` 与 `fixtures/launch.lib.hepta`。调用方起始两行依次为 `#module app.entry use=lib.plus(u64)->u64` 和 `hia-asm.v2 hepta.hia.program.v8 app`。提供方第一行为 `hia-asm.v2 hepta.hia.program.v8 lib`。首行声明遵循本实验输入约定，现有 v2 语法将其视作注释，无需增加语言关键字。声明以单个 LF 结束，去掉八字节前缀后含 LF 共 24 至 576 字节。入口须为 `entry`，一个导入别名指向另一模块的一个同名导出，1 至 6 个 u64 参数、单个 u64 结果，无反向导入。标识符限 1 至 128 字节的 ASCII 字母、下划线或数字，首字符禁用数字。
- 四个缓冲区须稳定、独立且无外部改写。两份输入各 16 至 4096 字节。控制器要求指定位置以 `hia-asm.v2 ` 开头，防止前端按原有 v1 兼容模式直接透传。每侧使用 4096 字节暂存和 128 字节工作区。展开后先检查返回值在 1 至 4096，再收窄和复制有效部分。后续受限 v1 标量程序、每侧 4096 字节模块帧及对象布局仍须通过 `frame_pair` 和 `pair` 原约束。
- `out` 精确 16384 字节。前两个小端 u64 为 HIALNK01 长度和镜像长度，随后是含两份 ET_REL 的包及 4096 字节 Linux x86-64 ET_EXEC。另一个 `proof` 精确 8208 字节，先写两个小端 u64 的长度，再写两份 HIAMODC1。它记录实际中间帧以便复核。样本使用 0xa5 与 0x5a 填充原缓冲区，成功时未占用尾部保持原字节，17 个显式拒绝均保持两块完整缓冲区不变。这项观察不涵盖异常进程退出或外部并发改写。

## 验证边界

`source.hepta` 是组合用片段。宿主在构建时装配 5 个新函数、仓库 `examples/hia_bootstrap/assembly_v2_frontend.hepta` 的 21 个函数和原有 108 个函数。以 `v2_` 为前缀重命名前端函数与调用标签，逐项核对全部 129 个继承函数的 Core 函数对象。固定 134 函数控制器通过 `assemble_program` 及 `verify_program`，Core SHA-256 为 `31dd5fb1d77362b1f114d8222af76004d540b6b14d4d51db54c5352afd806fed`。运行时从两个只读文本到帧、对象、链接和结果写入均在同一次 HIA 调用中完成。测试宿主仍负责控制器源码拼接、初始汇编、验证和构建、隔离子进程、缓冲区收发与参考结果对照。该路径未解决种子自举、通用模块、全输入形式证明、生产发布或 Runtime 权限。

六组原始样例使用 v2 入口块参数、常量与调用简写。另两组变体覆盖 CRLF、UTF-8 注释、末尾无 LF 及别名变更。原始源文件均有独立字节摘要。阳性参考只在控制器返回后使用，按旧样例逐行去除缩进再复核展开内容和声明。v2 展开后的空白会改变帧内源码。16 份帧同时匹配仓库 `module_packet` 和独立参考，8 份完整链接输出与原有六组结果一致。主 VM 上限 500 万步及 32 MiB，峰值 1,599,963 步及 16,801,800 字节。所有 VM 账本的借用与释放配平。每个原生子进程限 5 秒及 256 MiB，主机构建另计。

| 状态 | 数量 | 核对项 |
|---:|---:|---|
| 0 | 8 | 六组原始样例以及注释、别名变体 |
| 20 | 3 | 输入或证据缓冲区长度 |
| 21 | 4 | 声明缺失、超长、调用方或提供方使用 v1 |
| 22 | 2 | 调用方非规范字面量、展开溢出 |
| 23 | 2 | 提供方错误 UTF-8、入口块不匹配 |
| 11、12 | 3 | 声明类型、模块名及 Core 版本 |
| 3、4、7 | 3 | 调用实参数量、提供方引用及签名类型 |

## 独立整程序检查

`graph_check.py` 是额外对照，未插入主控制器。宿主以仓库汇编解析器解析真实两份 v2 文本和声明。阳性用例逐项比对相邻原始 v1 文本解析出的语法对象。随后由仓库 `link_workspace` 编制图输入，固定 HIA `core_module_graph.hepta` 分别在 VM 和隔离进程解析，输出索引一致，再由宿主据此合并真实定义，交给正式整程序 Core 验证器。未为导入构造占位函数体。8 例通过，对应 6 个不同整程序 Core，另外 3 例被拒绝。

`wrong_call_arity`、`invalid_provider`、`signature_mismatch` 与正确的 `launch` 具有相同图输入、图输出及图子进程 stdout 摘要。单靠图索引无法证明类型、实参和定义有效。整程序检查在三例均抛出 `HIAProgramRejected`。主控制器也分别返回 3、4、7。此实验对两条路径作独立比较，尚未把整程序验证建成发射前置条件。

## 复验

本目录与 `native-module-frame`、`native-link-pair` 默认同级，各脚本也支持 `--frame-dir` 和 `--pair-dir`。在本目录使用 Bash 开启流水线错误传播。离线脚本仅需 Python 标准库。负控在本目录创建一次性临时副本，完成即清除。

```bash
set -euo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B reconcile_source.py | cmp - reconciled.json
python3 -I -S -B controls.py | cmp - controls.json
```

离线核对重建两份帧的所有字段与展开源码、25 份原生子进程 stdout 摘要和所有 VM 资源配平条件，并从声明重建 11 份图输入与相应目标索引。10 个独立变更应全部按指定原因被拒。离线核对只证明所给材料内部一致，不能认证报告，也没有重新执行正式验证器。

完整复验要求干净 Hepta 检出 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`，将 CHECKOUT 设为其根目录并清除 HIA_、HEPTA_ 环境选择器。原环境为 Linux x86-64、CPython 3.12.16、Git 和 GNU Binutils 2.44。驱动校验检出清单、各片段、原控制器、目标构建及执行器摘要，构建条件改变可能使摘要失配。

```bash
set -euo pipefail
python3 -I -B run_source.py --checkout "$CHECKOUT" | cmp - vm.json
python3 -I -B run_source.py --checkout "$CHECKOUT" --controlled | cmp - controlled.json
python3 -I -B graph_check.py --checkout "$CHECKOUT" | cmp - graph.json
```
