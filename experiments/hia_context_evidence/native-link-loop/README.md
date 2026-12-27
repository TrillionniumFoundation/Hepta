# HIA 自行解析内部调用并回填位移

本实验新增 HIA 入口 `link_loop(source:readbuf,work:mutbuf,out:mutbuf) -> (u32)`。只读输入是上游 HIA 生成的完整 ELF64 ET_REL 对象。控制程序自行读节表、符号、函数边界及重定位，解析目标，在私有缓冲中回填调用，全部通过后发布已解析的 `.text`。调用者无需提供偏移表、符号地址、待写入的位移或重定位数量。

**37 个成功样例的最终正文与 GNU ld 独立链接的可执行段逐字节相同。** 其中有两组重复回归，按对象和正文去重后各 35 份。共检查 130 条函数记录、9 个内部调用点和 9,110 字节正文。52 次拒绝全部保持输出不变。测试在主机执行的新增 HIA 程序只有固定的链接控制器，所有目标对象与链接结果都未在主机加载执行。

## 限定格式

- 沿用 `native-call-object` 与 `native-batch-object` 生成的 Linux x86-64 SysV 小端对象。限单一对象、7 个节表项、1 至 4 个函数、至少 1 个公开函数、至多 3 条按调用点递增的内部重定位。只支持无环前向调用，不支持不同对象之间的链接、未定义符号、外部依赖、递归、一般控制流或其他 ABI。
- 只读源长 656 至 3,816 字节，私有工作区长 4,096，独立输出区长 2,584。成功时从偏移 8 开始写正文，最后在偏移 0 写 8 字节小端长度，尾部保持不变。正常拒绝不发布任何正文。长度不合规时工作区也保持不变，其余正常返回均先将工作区清零。调用方需提供互不重叠的独立缓冲。
- HIA 由对象长度减 448 推导节表位置。先限定尺寸，再重建并对照固定字段及填充。复用上游 8 个 Core 函数。符号名字限 1 至 128 字节 ASCII 标识符，检查字符串边界、唯一性、排序、可见性、所在节和连续的正文范围。按正文次序消费函数，按符号索引查找目标，两种顺序可以不同。
- 叶函数只接收限定的寄存器 MOV、ADD、SUB、IMUL 和末尾 RET，不接受栈指针或非易失寄存器作为运算寄存器。按完整指令宽度前进，立即数中的 E8 或 C3 仍是数据。调用函数限 14 字节的栈对齐、调用、恢复、返回序列，或 21 字节的返回前立即数加法形式。操作数初始值必须为零。
- 每个调用在正文偏移 P = 函数起点 + 5 有且仅有一条 R_X86_64_PLT32 记录，要求加数 −4，目标为局部隐藏且位于调用函数之后。HIA 读出该符号的节内偏移 S，在工作区的 64 + P 处写入小端有符号 32 位值 S − P − 4。实际使用一次 64 位读改写，保留紧邻的四字节栈恢复指令。仅在此局部限定下直接解析，无需 PLT 跳板。

例如 `pricing` 的第一个调用读到 P = 5 和 S = 35，写入 26。第二个调用在 P = 26 处写入 5。边界模块 `edge/maximum_span.hepta` 中，调用方长度 21，跨过两个 644 字节函数后抵达偏移 1,309。位移 1,300 编为 `14 05 00 00`。另一端 `edge/minimum.hepta` 产生 656 字节对象和 4 字节正文。批量回归中的最大对象恰好 3,816 字节，正文恰好 2,576 字节。

| 返回码 | 样例数 | 含义 |
|---:|---:|---|
| 0 | 37 | 已发布完整正文 |
| 1 | 4 | 输入、工作区或输出区长度不合规 |
| 2 | 8 | 节尺寸、符号数、首个全局索引或整体布局不合规 |
| 3 | 8 | 固定 ELF 元数据、空符号或填充不符 |
| 4 | 9 | 名字、绑定、可见性、节或符号长度不符 |
| 5 | 2 | 函数正文范围重叠或有空隙 |
| 6 | 8 | 指令、寄存器、占位值、恢复序列或返回不符 |
| 7 | 11 | 重定位缺失、多余，或位置、类型、目标索引、加数错误 |
| 8 | 2 | 调用自身或向后调用 |

后两类包含前面调用已在私有区回填、最后一条记录才失败的情况。输入、工作区和输出的结果均逐字节核对。

## 证据与边界

1. `controlled.json` 中的链接控制程序由正式 HIA 汇编器和 `verify_program` 核验，固定 Core 为 `5314419e3123b37a136d5bc687062b5a937070f0aa7a3318fc543907cd9f92b1`。37 个函数共 105 块、663 个操作。89 组输入先经正式 Core VM 和实际控制程序的 Unicorn 仿真，再通过项目的 `invoke_byte_program` 独立受限原生子进程比对三个缓冲及状态。每次原生测试限 5 秒、256 MiB。VM 峰值 145,829 步，上限 500,000，堆限额为零。
2. `audit.json` 独立使用 GNU readelf 检查原始重定位，GNU ld 链接全部成功样例，再核验最终唯一的 RX 段、正文、符号范围和 GNU objdump 指令边界及调用落点。无遗留重定位、GOT 或 PLT。错误样例不交给链接器。只有审计和构建控制程序时使用 GNU ld，待验证对象的内部位移由 HIA 单独计算。
3. 对上游 5 个调用阶段模块和新增 2 个边界模块的 11 个公开入口，复用 Hepta 的 `hia_safe_core_x64.Executor`，直接以 HIA 输出字节作为符号模型输入。每个入口有 1 个可满足的调用前提，以及 4 个不可满足的违规条件，覆盖模型内存边界、SysV 保存及对齐、终止覆盖、返回与调用方字节。前提沿用入口 RSP 模 16 为 8 和 16 KiB 栈模型。多入口时仅裁剪为该入口可达的函数集合并核对正文不变。再使用完整原模块进行每入口 64 组 VM 对照，共 704 组。其余 30 个批量回归只核验链接和字节，未在本阶段重复证明源语义。
4. `local.json` 对正式链接控制器 Core 中 17 个函数涉及的局部路径建模。8 组相应前提可满足，违规条件均不可满足。检查布局、包装器、全部四字节操作码窗口的宽度分类，以及 `apply_record` 的分支、带条件读写、拒绝不写、精确回填、相邻字节保存、游标和落点。读值作为独立任意输入，读地址和条件单独检查。假定先前已核验符号偏移落在正文内、游标有效和当前调用长度正确。最多两个中间函数且各长至多 644 字节时，位移范围为 5 至 1,300。两个端点都有可满足见证，漏算 −4、截成一字节、覆盖栈恢复指令也分别有反例。
5. `reconciled.json` 离线重建全部子进程标准输出摘要，并从原始 ELF 记录重新解析目标和复算所有位移。不依赖目标程序运行。它核对内部一致性，不能认证作者身份。

这一步只生成已回填的正文。完整 ET_DYN 的封装、加载和系统链接仍在范围外。ELF 不携带完整的源码参数签名和寄存器活性，单靠链接器无法确认目标是否符合源码意图。结构上合法的另一局部目标可能组成不同的合法对象。源与计划绑定、对象身份及语义校验仍须单独进行。上游输入序列化、正式控制器构建、独立审计及测试驱动仍使用宿主工具。局部证明不覆盖完整解析循环，现有生产证明规则、默认权限和检出均未变更。

## 复验

本目录需与 `native-call-object` 和 `native-batch-object` 同级。下列离线核对只需 Python 标准库。

```sh
python3 -I -B reconcile.py | cmp - reconciled.json
```

完整复验还需同级 `native-plan-loop`，以及干净的 Hepta 检出 `9628db1b819d5b7c1d2ea5fdb2836c347795802a`。设 CHECKOUT 为其根目录，清除 HIA 和 HEPTA 环境选择器。原环境为 Linux x86-64、CPython 3.12、Git、GNU Binutils 2.44、Unicorn 2.1.4、pyelftools 0.32、z3-solver 4.15.4.0。如依赖放在独立目录，在子命令前用 `--emulator-dir` 指明 Unicorn 和 pyelftools 所在目录，`local.py` 和 `audit.py` 可用 `--solver-dir` 指明 Z3 目录。版本和工具摘要需与回执一致。

```sh
for n in minimum maximum_span
do
    python3 -I -B ../native-call-object/run.py --checkout "$CHECKOUT" inspect "edge/$n.hepta" "edge/$n.plan.json" | cmp - "edge/$n.json"
done
python3 -I -B run.py --checkout "$CHECKOUT" campaign > sim.json
python3 -I -B reconcile.py --simulation-projection | cmp - sim.json
python3 -I -B local.py --checkout "$CHECKOUT" | cmp - local.json
python3 -I -B audit.py --checkout "$CHECKOUT" | cmp - audit.json
```

用 `inspect` 单独检查 1 至 4,096 字节的输入。此命令只使用控制器 VM 和仿真器，成功结果位于 `inspection.text_hex`。正常拒绝返回进程状态 2。下面以先前的定价样例重建原始对象。

```sh
python3 -I -B -c 'import json,pathlib; r=json.load(open("../native-call-object/controlled.json")); pathlib.Path("pricing.o").write_bytes(bytes.fromhex(next(x["object_hex"] for x in r["records"] if x["name"]=="pricing")))'
python3 -I -B run.py --checkout "$CHECKOUT" inspect pricing.o
```

显式隔离原生回放仅允许固定控制器和固定语料。它不启动生成的目标。

```sh
python3 -I -B run.py --checkout "$CHECKOUT" campaign --controlled > replay.json
cmp replay.json controlled.json
```
