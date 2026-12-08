# 最终 formal 环境准备：S 身份记录，F 尚未执行

本记录只证明已核对的工具链元数据、源码入口和安装文件名清单。**尚未运行最终 F 的 formal workflow、Lean owner、fresh cold 或 decoder/CNF 构造。** S 的原生派生目前有保留的失败记录，后续要等待单独冻结并发布的 S2/F，重新核对其源码身份后才能执行。

## 源码与 workflow

已从公开 Git 提交核对 S `2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5`，tree `245c8d19029b2c7631643b84d19455e15cf80803`。其父提交为 `9680a6e9951e815125dac24fbcd97a81613db380` 与 `56a6b17d4a01da4b11ebba547575e9b7981a9600`。

[`hia-formal.yml`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/.github/workflows/hia-formal.yml) 使用 Python **3.14**，总预算 **15 分钟**。[`hia-verified-kernels.yml`](https://github.com/TrillionniumFoundation/Hepta/blob/2bb265f9f7833fe0b541e20337a75ad8a6c8a7c5/.github/workflows/hia-verified-kernels.yml) 是独立的 Python **3.12.14**、10 分钟工作流；二者不能互相代替。

五个原 owner 的 S 全文字节与已保存的精确 D 版本一致。完整 CLI 模板、Git blob 身份与逐项边界保存在同名 JSON 中：

| 原 owner | 原责任与边界 |
|---|---|
| `tools/qualify_hia_formal_inventory.py` | 七个保留模型、原 axiom 检查及变异控制；有 `--expected-head` |
| `tools/qualify_hia_selected_formal.py` | 原 selected-u32 模型与两个变异；保留原参数，不额外启用可选 clang |
| `tools/qualify_hia_register_safety.py` | 原 register 模型、三个变异与 272 个 VM 对照 |
| `tools/qualify_hia_initialization_prefix.py` | 原初始化前缀模型与三个变异；模型内存边界按原声明 |
| `tools/qualify_hia_safe_core_loaded.py` | 原三个 loaded-code 例子、391 次有限调用及实际映射字节控制；有 `--expected-head` |

其余三个 owner 原 CLI 没有 `--expected-head`。最终执行时使用原 checkout identity helper 在外层绑定精确 F 前后身份，不伪造它们不存在的参数。

## 必须完整执行的原 workflow

F 就绪后应保留整个原工作流，而不是仅选五个 owner：

1. 在隔离环境使用 F 自带原 installer 和固定官方 Lean archive。
2. 运行 formal inventory、selected、register、initialization 四个原 owner。
3. 运行独立 scalar proof identity 门禁。
4. 在精确 F 上执行该 workflow **自己的 fresh cold**。
5. 从这次 cold report 构造精确 `safe-core-x64-decode` 与 `cnf` 组件，设置原两个 manifest 环境变量。
6. 运行原八模块：formal inventory、SafeCore、artifact、snapshot、loader contract、unsigned casts、cmovne、loaded。
7. 运行第五个 `safe-core-loaded` owner，并保留全部原输出及失败 artifact。

15 分钟总预算、Lean 单进程 60 秒/合并输出 1 MiB、cold 的原 180+3 窗口与其它所有内层限制保持不变。进入和退出 cold 窗口时须与总负责人协调，避免与其它重门禁同时运行。已存在的 D/S cold、编译器同 SHA、旧组件或旧通过结果都不能替代 F 自身的新验收。

## 隔离 Python 的元数据

已只读核对现有私有 venv：`pyvenv.cfg` 记录 Python **3.14.4**，`include-system-site-packages = false`。四个完整 distribution METADATA 均匹配原 pins：

| 依赖 | 版本 |
|---|---|
| setuptools | 78.1.1 |
| wheel | 0.46.3 |
| z3-solver | 4.15.4.0 |
| jsonschema | 4.26.0 |

完整 METADATA 文件的长度与 SHA-256 在 JSON 中保存。此次未再次安装包，未执行导入验证或原生 solver 身份测试；这些需要在最终 F 执行时重新核对。现有系统工具要求包括 git、tar、zstd、binutils 的 ld 和 strace。

## Lean 4.19.0：809 项安装清单的准确口径

原锁文件固定官方 Linux archive SHA-256：

`6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe`

总负责人已独立完整回读现存 343,842,845 B 官方 archive，结果与该锁一致；本记录没有重复哈希这个 archive。将来只能通过原 installer 的 `--archive` 参数复用它，不复用旧安装报告作为新 F 执行资格。

已完成的只读名称清单核对为：

- 777 个锁定 `.olean` 路径全部存在，无缺项、无额外 `.olean`；
- 1 个 Lean kernel 文件；
- 31 个以 `.so` 名称匹配的安装成员；
- 合计 **809 个原安装成员名称**；
- 其中 797 个普通文件、12 个 symlink 成员。外加 `installation.json`，普通文件搜索结果为 798。

`.so` 名称匹配成员包含 linker script，不能据此称它们全部是 ELF 动态库。本次没有跟随或认证十二个 symlink 的目标，也没有重新哈希全部 809 成员。完整路径清单保存在 `formal-S-lean-installation-inventory-v1.json`：54,379 B，SHA-256 `fadf285bdedb83010aa89172e844d0e4025eba41848d8294e1c489a2498ee691`。

独立完整哈希了 Lean kernel 和原 runner 使用的三个主共享库。kernel 为 8,880 B，SHA-256 `92c3d35b5bfaa5e0fea413a775d504cf46cd95e1345df61c2274f76779e7e023`，与锁一致。原 owner 后续会在执行前后再绑定 **777 个 olean + 3 个共享库 = 780 个 support 输入**，kernel 的固定 SHA 另查。

## 保留原计划与资格范围

原 `formal-final-exacthead-plan-v1.json`（10,064 B，SHA-256 `1ad68fa7454c1d8b7000e4327ae0b25ffe7d3223be6a280ee03b745a956d032e`）和 Markdown（9,362 B，SHA-256 `b0cc79bf3065000987b5d1d1dacc24c1f615235a97a1bd1f812b089801000d7c`）保持原件。本准备记录补充 S 的实际 workflow、scalar identity 和 snapshot 范围，不覆盖旧计划。

目前 `S_formal_qualified`、`F_formal_qualified`、`fresh_cold_qualified`、`installed_distribution_qualified` 均为 false。完整硬件 ISA 证明、全部 Python 版本资格也没有由本记录取得。
