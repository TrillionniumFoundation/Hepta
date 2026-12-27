# HIA 只读 Agent 工具试验

给 Agent 的输入是一个 JSON 请求，输出是一个 JSON 结果。适合逐次查询目标、定位校验错误和恢复已知版本的笔误。工具在内存中走 Hepta 的真实汇编、Core 回验及对象生成路径。它不执行目标文件，不改写源码，不发布 MCP 服务，也不授予部署权限。

## 重放

在本目录运行。将环境变量 `HEPTA` 指向可信、完整、独立且干净的 Hepta Git 检出，提交须为 `0ef53ce37e3faf910b85c13d7d74c731cc16f481`。不要把试验目录放进受检工作树。使用 Linux、Git 和 CPython 标准库，已在 Python 3.12.16 及 3.13.5 上复核。清除非空的 `HEPTA_*` 和 `HIA_*` 环境选择器。仅整套回放另需相邻的 `../six-targets/six.json` 或 `../release-evidence/six-targets/six.json`。

```sh
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < catalog.request.json
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < inspect.request.json
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < repair.request.json
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < apply.request.json
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < package.request.json
python3 -I -S -B agent_contract.py --checkout "$HEPTA" < validate_package.request.json
python3 -I -S -B replay.py "$HEPTA" | cmp - observed.json
```

退出码 0 表示请求成功。正式拒绝返回 2，查看 `diagnostic.code` 与 `diagnostic.phase`。单个请求最多 256 KiB，每段源码最多 32 KiB，使用 UTF-8。拒绝未知字段和重复键。源码直接放在 `source`，请求不能指定文件路径、运行程序、加载二进制或覆盖执行器。输出的 `executed` 指生成物是否执行。

## 如何使用结果

| 动作 | 输入与核验 |
| --- | --- |
| `catalog` | 可选 `backend`、`target`、`opcode` 精确过滤。省略操作码可列举公开的 HIA Core 操作码。还返回各动作的必需字段和可选字段。 |
| `inspect` | 指定后端、目标和源码。返回 Core、对象及代码段摘要，附前 64 条指令的原文范围。可用 `core_path` 指定节点。 |
| `repair` | 对已被拒绝的源码另提供独立可信的 `expected_core_sha256`。仅处理一个操作码或一个 SSA 使用点中两个相邻 ASCII 字母颠倒。SSA 需提供有效的 `reference` 原文。无参照时只尝试目标声明中的唯一操作码匹配。 |
| `apply` | 复用原修复请求，改变动作并传入完整的 `result.proposal`。重新生成并逐字段核验提案，成功后只返回 `candidate_source` 文本及证据。 |
| `package` | 仅处理 Linux x86-64 的单个闭合原始 Core 模块，需提供非空 `exports`。由正式 API 从函数派生接口，包含参数、返回类型、效果和借用归属。 |
| `validate_package` | 复用打包请求，改变动作并传入完整的 `result.bundle`。先用官方接口验证器比对提供的签名与真实函数，再以原文重建并比较整个包。 |

`hepta.hia_core_api.build_profiles()` 给出 6 种构建配置。4 种可直接在内存中生成对象。自举与完整流水线需要另行固定的清单，这里仅提供描述。冻结版本的该 API 未登记 Windows 和 iOS，查询会被拒绝。ABI 范围来自对应后端源码，附模块名和源文件 SHA-256。x86 的寄存器和指令选择来自 `hepta.hia_machine_plan`，仍受计划版本、活跃区间和叶函数约束。AArch64 计划只支持布局。配置中未声明的操作码表记为未知。工具不探测主机 CPU 特性，`cpu_features` 为 null。操作码列举不能代替逐程序目标检查。

所有成功的源码请求均调用 `diagnose_assembly`、`assemble_program_with_map`、`canonicalize_assembly`、`assemble_program` 和 `verify_core`，核对规范 Core 字节和身份。修复还要求候选与参考 Core 字节相同，且候选对象与规范文本生成的对象逐字节相同。无原始可信摘要、原文已合法、修改超出指定位置或无法确定唯一修复时拒绝。工具无法为调用方自行指定的摘要背书。

闭合模块测试复用 `describe_module_interface`、`validate_module_interface` 以及冻结版本内部的 `hepta.hia_module_package._load_package`。仅向解析器提供固定的两项内存映射。`module.hepta` 对应请求的原文字节，`hia.package.json` 对应 `bundle.manifest` 经 `agent_contract.wire` 序列化得到的无换行 JSON。包快照含二者摘要及工作区摘要。模块可见性与外部 ABI 导出是两个概念。此步没有运行原生模块图、解析开放依赖、生成锁文件或链接整包。

## 实测与限制

- `weighted.hepta` 在 Linux x86-64、Linux AArch64、macOS arm64、Android arm64 上重新生成的对象摘要逐一匹配既存六目标记录。第 5 行的 `int.add.wrap` 在源码字节区间 [175, 213)，在 x86-64 ELF 的 `.text` 内为 [112, 136)，文件内为 [176, 200)。逐段比较了实际字节及摘要。行列从 1 开始，字节偏移从 0 开始，右端不含。其他后端只有源码位置，未声称运行时地址。
- 同一程序将 `int.add.warp` 恢复为 `int.add.wrap` 后，四个目标都重现了原对象。另测中文注释及 CRLF，修正 SSA 使用点 `prdouct` 后，其余字节保持不变。
- 直接读取上游 `examples/hia_ndu_root_coin/root_coin.hepta`。两个 Linux 后端生成对象，并能恢复 `copmare.lt`。macOS 和 Android 的标量后端拒绝该有效 Core，诊断定位于第 4 行 `compare.lt` 和第 7 行 `select`。这给出了同源程序跨后端的明确反例。
- `observed.json` 包含 32 项拒绝测试及正例结果。覆盖失效提案、篡改的对象和接口、错误目标、缺少效果等。回放在处理请求期间用 Python 审计钩子检测写入、联网、子进程启动和动态库加载等事件。它不能隔离恶意宿主。
- 每次调用前后均以已固定 SHA-256 的 `tools/hia_core_source_identity.py` 核验 Git 提交、树、状态、4,555 个文件的原始内容和执行位。需要可信的本地 Python、Git 配置及没有并发写入的工作树。该试验不证明后端语义等价、设备兼容性、绝对安全或加速效果。
