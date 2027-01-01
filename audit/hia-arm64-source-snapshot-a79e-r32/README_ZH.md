# HIA ARM 源码快照修复与原始测量（R32）

## 已提交的源码

修复提交为 [86b0c565fae477b565e27238de317bc3eeaa1ce6](https://github.com/TrillionniumFoundation/Hepta/commit/86b0c565fae477b565e27238de317bc3eeaa1ce6)，分支 `codex/hia-arm64-package-snapshot-a79e-r1`，唯一父提交 `b9319740f37d115735655490a5f3a89a5132cd19`，新树 `1c3c8294dea7a5acf04d3578216a815feafe7137`。GitHub 回读确认只改动三个文件：

| 文件 | 修改 |
| --- | --- |
| `hepta/hia_arm64_scalar.py` | 在进入顶层 `_data` 前剪枝；严格传播目录与目录项 I/O 错误；保留普通文件、符号链接、每轮完整读取和排序哈希检查。 |
| `tests/test_hia_arm64_scalar.py` | 在原测试文件加入 12 项控制，原三个测试类的 AST 完全不变。 |
| `docs/HIA_SELFHOST_CORE_SUPPORT.json` | 用原生成器刷新以上两个文件的 SHA-256；其余合同字段相同，源域仍为 2,913 个文件。 |

本地从已保留发布包恢复的 7,452 个 Core 文件均已与原 manifest 对照，差异恰为上述三项。原生代码发射器、整数语义、Core schema、所有权与 effects 规则没有修改。

## 问题和修复边界

原 ARM 快照先以 `rglob("*.py")` 递归遍历整个包，再丢弃顶层 `_data` 下的匹配。正式打包钩子把文档和构建资源放入该目录，形成无效的目录遍历。原遍历还可能吞掉子目录的权限或 I/O 异常，导致未完整枚举的快照仍产生哈希。

修复使用逐目录枚举，在顶层 `_data` 处提前停止；嵌套目录里的 `_data` 仍属于 Python 源码域。后续逐文件 `is_symlink`、`is_file`、`read_bytes`、SHA-256 和最终排序 JSON 摘要保持原检查。所有调用边界和检查轮数保持不变，无时间戳或内容缓存。

扩展名选择使用平台 `normcase` 后的 `.py` 后缀；目录项名字不含路径分隔符，选择与该平台 `Path.match("*.py")` 相同。控制覆盖大小写、隐藏文件和特殊名字。完整路径仍按 `Path` 原排序处理。

12 项新控制还覆盖：同大小同时间戳内容变更、新增及删除文件、每轮全部文件重新读取、Python 文件符号链接、目录别名不跟随、悬空链接、匹配 `.py` 的目录拒绝、真实 EACCES、根和嵌套 EIO、目录项分类失败、文件读取失败、空和缺失包。

另对原函数与新函数做了实际 EACCES 对照：在普通 UID 1000 的自有临时目录中，一个包含 Python 文件的子目录不可读时，原函数仍返回了摘要；新函数明确抛出 errno 13 的 `PermissionError`。完整结果在 `original-eacces-comparison.json`，没有执行该临时目录中的源码或原生程序。

## 实际源码检查

所有命令均有完整 stdout/stderr 和执行元数据，见 `final-gates.json` 及对应日志。每个命令预算 60 秒，均正常退出 0，无超时。

| 检查 | 实际结果 |
| --- | --- |
| 原正式 `run_hia_unittest_gate.py tests.test_hia_arm64_scalar` | 34/34，通过；外层 9.599 秒。 |
| `generate_hia_language_registry.py --check` | 通过。 |
| `generate_hia_selfhost_contract.py --check` | 通过。 |
| `generate_hia_current_native_source_authority --check` | 通过。 |
| `generate_hia_current_release_inventory --check` | 通过。 |

本地 Python 为 3.12.16。新提交的云端 CI 已创建，初次读取仍在排队；这些本地检查不能替代云端 Python 3.14.10 或完整产品资格。初始 Core workflow 为 [53163912856](https://github.com/TrillionniumFoundation/Hepta/actions/runs/53163912856)。

## 两组原始成本测量

测量使用原 `setup.py build_py` 生成的布局，并把第二版候选叶更新到同一布局。布局共 577 个文件、36,072,997 字节，其中 `_data` 有 213 个资源文件、30,083,088 字节。每次快照仍读取全部 364 个 Python 源码文件。

比较捕获原文件与候选文件中实际的 `_package_source_snapshot` 函数，对同一批打包布局字节计算。组件比较每版为 7 组 ABBA，即原函数和候选函数各 14 次。没有清除操作系统缓存；未安装服务、未启动 Worker，也未执行原生对象。全量文件清单、各次值和时长在两份 comparison JSON 内。

| 候选 | 原函数中位数 | 候选中位数 | 相对原函数 |
| --- | ---: | ---: | ---: |
| 第一版，逐目录项构造 `Path.match` | 58.593 ms | 66.573 ms | 慢 13.6%。 |
| 第二版，使用等价的扩展名选择 | 61.030 ms | 53.271 ms | 快 12.7%。 |

第一版不利读数和源码原件完整保留。两组本地测量都有明显方差，因此这里只报告实际组件测量，尚不推断完整 ARM producer 的加速比例。两版比较中，同一布局下所有新旧快照值完全相同，每轮 364 次 fresh 源码读取。独立计数显示目录扫描 12 次降至 1 次，顶层资源域中的扫描 10 次降至 0 次。

第二版生产叶 SHA-256：`1d39ec4e0a8b7a58ff5409e63b736bae8f465d35bd0bcca554e3f54f88e4188c`。

## 原 180 秒 producer 失败的重新配对

本次读取的是已保存的 Runtime `53142682852`、attempt 2 失败原 artifact `18407772592`，原 ZIP SHA-256 为 `8e1f215a26300f0d08ec7c5601b61147a9f6df362a78420578830987a11d9dcc`。

逐行配对 1,783 条 timing 记录，得到 890 个完整区间和 3 个未返回的末尾 `process_status`，没有找不到起点的返回。三条 lane 均已在 176.911 秒前完成，末尾清单于 176.914 秒开始；随后完成 74 次 `process_status`，最后 3 次分别于约 179.826、179.829、179.829 秒开始。原 180 秒主体预算与 3 秒清理预算均保留。

该失败 producer 的 243 个 `hia_read` RPC 区间中位数为 0.805 秒；81 个父工具区间各含三次 RPC，中位数为 2.755 秒。记录存在跨 lane 并行和父子嵌套，合计数不能当作不重叠墙钟时间。完整配对结果和原 progress 行保存在 `producer-original-timing-review.json`。

这些观测定位了末尾检查余量不足。新提交仍须沿原完整 producer 验证，所有 replay、源身份、末尾清单与预算检查继续保留。

## 当前资格

固定发布组合仍为 Core `b9319740` / Runtime `db57d18f`；它的既有 Linux 发布成功结果不转移给本次新 Core。`86b0c565` 是新的源码候选，尚未完成同一 Core/Runtime 组合的完整 cold、自举、formal、MCP、真实消费者及恢复验证。此文件仅陈述上述源码修复、局部验证和原始记录分析。

