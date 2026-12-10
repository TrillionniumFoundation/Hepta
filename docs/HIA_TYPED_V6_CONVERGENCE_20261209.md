# 当前源码下的 typed workspace v6 汇入与验证

## 最新阶段：完整 v24 接口与独立 1924-source 原生登记

本阶段源码为 `f05c3a62d11f16c6ca0483349befc3f60a4d53db`，完整 Git tree 为
`88cb416f535d7a639778616b207e22b2ee4e38f8`。显式 typed Worker 现在保留当前
`hepta.hia.native-helpers.v24` 的全部 18 项 native 属性和原对象同一性，
原来只接受 v6 Store 的接口缺口已在源码层补齐。新完整依赖构造器、1924
源码配置、原生 release owner/table 及源码派生观察器均已实现并分别提交。

**新的 matching-source cold、完整原生 release 和 installed typed Worker
尚未实际通过。** 本阶段没有重写 `HIA_SELFHOST_CORE_SUPPORT.json`；实际
contract 检查仍拒绝当前修改后的完整 source closure。现有组件结果不会变成
1924 cold 或生产资格。原 1912 默认源保留在独立 host 分支，只有明确选取
以下第 5 个 native 提交才会修改该工作树的 authority 和 release 表。

### 可移植提交顺序

下面六个提交的共同起点为
`8403a68e1aae8ae47b3ea757206ed423c9169376`。如果集成分支已有等价源码，
应先核对实际 diff，再按依赖顺序移植，不以旧分支名称替代实际内容审查。

| 顺序 | 提交 | 实际改动 |
| --- | --- | --- |
| 1 | `d0ca26c58bb3e1b8c9cdc8d045e48c822c68228b` | 为已经在 typed Agent owner 集合里的 `hia_program_selfhost` 补上真实 loaded-source 登记；修复实际 `E_HIA_VERIFIED_SOURCE` 拒绝 |
| 2 | `56bdfe6240beb8588da9731fa1400c72cc8c20bb` | 新增显式 current typed-v3/v6 schema，完整保留 v24 Store、Evaluate、reference、terminal、admission 和所有既有 helper |
| 3 | `e6324ebc2896dc2e425c84078e92e4baf9949dec` | 新增独立 1924 source profile/preparer，恢复精确的 typed 原生 manifest/release 作者和 formatter qualifier |
| 4 | `5b80c74416ee6bb2831d7b7092dbe3f07db24256` | 同一次 cold/package 的完整 typed Worker 依赖构造器与拒绝控制 |
| 5 | `33ff4ec87f49e8d3343f6ca9c8c7660fe3ceb75e` | 在独立 native 分支登记完整 1912+12 并集、stage 36 typed recipe、真实 cold descriptor import、四份重新生成的 HIA owner/DAG |
| 6 | `f05c3a62d11f16c6ca0483349befc3f60a4d53db` | 保留完整 Git/descriptor 与原产物观察器的 1924 capture/product 入口，以及严格可逆的 Worker 记录关系 |

前四个提交位于 `integration/typed-current-worker-20261210`，结束于 `5b80c744`；
后两个位于 `integration/typed-native-release-1924-20261210`。本轮未推送、
部署或启用任何线上控制器。

### 新接口与完整依赖构造

两个新 schema 是 `hepta.hia.typed-current-workspace-worker-bundle.v3` 和
`hepta.hia.typed-current-program-worker-bundle.v6`。旧 v3/v6 的固定 schema、
legacy base 约束和默认 discovery 保留；新选择器只接受明确列出的准确类型。
缺失、增加或重新绑定任意 current native role 都会拒绝。v24 的原 constructor
继续检查全部 original manifest、image、standalone association 和不同 Evaluate
角色，不能通过降级到旧六角色 Store 绕过当前检查。

`tools/build_hia_typed_current_worker.py` 先执行原完整 v24 Worker 构造器，
再从同一个已经验证的 native release package 读取三个 typed 产品。它用同一
compiler/cold 重建完整 nominal executable，与 package 中的 executable
逐字比较；随后构造五组 nominal manifests、全部 11 个实际 semantic images
及 typed 六角色。base 图的旧 helper 行保留原值，已有角色冲突直接拒绝。
开发 coordinator 或 `cold_report_sha256: null` 不会被这个入口接受。

以上构造器的元数据/拒绝控制已运行。缺少新的实际 1924 cold/package，因此
完整正向构造和 installed typed 请求尚未执行。

### 原生 authority、manifest 与 owner 的实际变化

新增路径就是下文登记清单中的 12 项，未删除原 1912 的任何成员。完整
authority 为 115983 字节，SHA256
`07b69e011a3861d861e13505714cdb822c65ab3a03979abe906e8d6f6e2f2efd`。
cold source list 为 1923 项；生成出的 source contract 不得成为自身的 cold
输入。新检查会明确拒绝这种自引用，而不是悄悄删去输入。

第 5 个提交修改的已有登记文件为：

- `docs/HIA_NATIVE_SOURCE_AUTHORITY.json` 和 `docs/HIA_COLD_NATIVE_SOURCE_FILES.json`。
- `examples/hia_bootstrap/release_stage_sources.tsv`：30 个明确排序的 DAG、36 个阶段、155 个公开产品。
- `release_owner.hepta`、`release_dag.hepta`、`native_wheel_owner.hepta` 和 `native_wheel_dag.hepta`：全部由当前作者实际重新生成，未移入旧归档 contract。
- `tools/generate_hia_release_owner.py`、`tools/generate_hia_release_extension_catalog.py` 和 `tools/hia_native_release_dependencies.py` 的最小登记变化。

新增三个产品是 `hia-typed-workspace`、`hia-typed-workspace-nominal.json` 和
`hia-typed-workspace.json`。typed recipe 从本轮 release 已准入的产品 registry
导入完整 nominal executable，并从 owner 实际持有的 cold report descriptor
读取同轮 cold。它没有任意 pathname 的宿主 DAG 执行捷径。

产品的 38-source 集合保持完整。开发协调器的 39-source 集合中，本轮又修改了
`hepta/hia_program_selfhost.py`，所以此前 `2ade756f…` 开发 manifest 是历史
记录，不能继续声称覆盖最新的 39 份 host/native 源。其旧机器码及实际测试
记录保留，不重标为最新完整产品。

### 本阶段实际验证与证据

| 范围 | 实际结果 | 资格限界 |
| --- | --- | --- |
| v24/typed Agent 与 host/source 控制 | 117 项通过，6.080 秒 | 包含真实原 constructor 元数据检查；dummy image 仅用于不执行机器码的 fixture |
| 原 selfhost-source 与 deadline 控制 | 17 项通过，0.215 秒 | 原断言和预算不变 |
| 新 source profile 与保留的 current profile | 22 项通过，53.347 秒 | 独立 host/source 控制 |
| 完整 Worker 构造器元数据与拒绝 | 10 项通过，2.088 秒 | 包括无真实 cold 时在创建输出目录前拒绝 |
| manifest formatter | 当前 B3 实际编译并执行 26 项，2.340 秒 | 原生组件结果 |
| release owner/table | 当前 B3 实际编译四个角色，140 项原生调用通过，0.514 秒 | 检查策略输出与 descriptor 选择；没有执行这些策略规划的完整 release syscalls |
| 原生登记与 self-hash 控制 | 17 项通过，1.162 秒 | 包含前述 11 项 source profile 控制，不能再次当成独立累计总数 |
| 1924 源/产物保管 | 13 项通过，12.269 秒 | 实际 Git、文件 descriptor、partial 产品与拒绝；合成 fixture 不提供 cold 资格 |

这些范围分别记录，不与历史 545 项相加。首次派生控制有一项 code-object
比较方式不匹配；改为比较同一个冻结原函数经原 retained factory 重建后的
完整 code object，再实际重跑得到最终 13/13。第一次失败日志保留。

此外，已对真实 `f05c3a62` 工作树运行完整 capture，核对全部 1924 个 Git blob
与实际 descriptor 字节，开始/结束身份相同且 tracked tree clean。
`source-manifest.hiasxm` 为 192903 字节，SHA256
`bb484280f9433231847bf8ce904c3bb4e42d3936648892d67158536d1df7c1f9`。
这是真实源捕获，仍不是 cold 执行。

Worker protocol 02 的 record/table/policy 由原作者用新 authority 实际生成。
完整 record 只增加这 12 个 native/runtime 路径并更新 table bytes、table SHA256
和 policy SHA256；删去这 12 项并恢复三字段即可逐字恢复原 1912 记录。
14079 字节的固定关系覆盖全部三个输出，来源与 SHA256 在 JSON 的
`latest_current_worker_convergence` 中。实际 preparation 将自己重新生成这些
产物；本轮作者输出没有被当成一次不存在的 preparation receipt。

### 下一次同源真实运行的入口

在集成已审查的其它当前 native 修改后，先冻结准确 Git head/tree，并使用
现有原始 root receipt 重新执行 preseed。下面参数变量表示那一次运行自己的
source、head、tree、preseed 和输出目录，不能指向旧 cold 的产物。

```bash
python -I -B tools/hia_typed_current_source_derivation.py capture-inputs \
  --source "$HIA_TYPED_SOURCE" --expected-head "$HIA_TYPED_HEAD" \
  --expected-tree "$HIA_TYPED_TREE" --output "$HIA_TYPED_INPUTS" \
  --authority-profile typed-current-worker-source-1924-v1

python -I -B tools/hia_typed_current_native_prepare.py \
  --source "$HIA_TYPED_SOURCE" --base "$HIA_TYPED_HEAD" \
  --preseed "$HIA_TYPED_PRESEED" --output "$HIA_TYPED_PREPARATION" \
  --frontend-vm-profile inline-read-guarded-word-c2-service-borrowed-u64-v1 \
  --native-source-profile typed-current-worker-source-1924-v1 \
  --generation-composite-profile generation-borrowed-composites-v1

python -I -B tools/hia_typed_current_source_derivation.py capture-products \
  --source "$HIA_TYPED_SOURCE" --expected-head "$HIA_TYPED_HEAD" \
  --source-input "$HIA_TYPED_INPUTS" --preparation "$HIA_TYPED_PREPARATION" \
  --output "$HIA_TYPED_PRODUCTS" \
  --authority-profile typed-current-worker-source-1924-v1
```

准备后的实际修改仍须经过原有完整 diff/产物重放、源码冻结和原七阶段
`hia_native_cold_construct.py`。bootstrap export 前后的 preparation selection
核对应调用本次 `tools.hia_typed_current_source_derivation.validate_preparation_selection`。
原 `export_hia_borrowed_u64_bootstrap.py` 保留其原 borrowed source-profile 参数、
全部原始报告摘要、root/contract producer/构造阶段和 deadline 检查。60 个 phase、
479890 个 node、原预算、trace 与后续完整 cold/installed 门禁均不能省略。

只有同轮 cold 通过、实际 native release owner 完成并发布包含三个 typed 产品
的 verified package 后，才可调用：

```bash
python -I -B tools/build_hia_typed_current_worker.py \
  --output "$HIA_TYPED_WORKER" --compiler "$HIA_TYPED_COMPILER" \
  --cold-report "$HIA_TYPED_COLD_REPORT" --package "$HIA_TYPED_PACKAGE" \
  --package-sha256 "$HIA_TYPED_PACKAGE_SHA256"
```

随后仍需执行真正无 checkout、无 tools package、无宿主 HIA compiler/parser 的
完整 installed typed Worker 请求。此前 16 模块隔离组件 `main(42)==42` 只是
其历史组件证据，不能替代这一步。

### 证据空间整理补充

另外四个已完成的旧目录 `coordinator`、`coordinator-installed-layout`、
`installed-component-e2e`、`installed-component-e2e-v2` 已按所有成员的字节、
SHA256 和 mode 核对后压缩。归档为 `superseded-component-builds-20261210.tar.gz`，
19342938 字节，SHA256
`992fed63ed39f8605d84f15b2542793eb159f042cbfba80eed4c802c2c66c611`；
原展开字节数 116810336。完整索引保留。当前 nominal、当前 coordinator、
最新 installed-component-e2e-v3、实际原生 E2E 产物和新报告均未删除。

## 历史阶段：545 项显式 Agent 控制与实际 main42

本阶段所验证源码提交为 `3db5efac5de625c25dc552041f1a5b08db47f871`，基于
`882a55233bfe557418a545ed233105fa4adb32af` 和前述 E2E 驱动。下方最初的
413 项记录属于先前的加法式组件阶段；本节说明随后完成的实际接口移植。
机器可读的 44 个变更源码指纹、恢复来源、19 个证据指纹及完整登记清单见
JSON 的 `latest_agent_integration`。

**当前完整 source contract 尚未通过。** 对这份源码实际调用
`validate_release_contract` 会拒绝 `release source contract differs from the
current source closure`。原 native authority/cold 清单及默认 release DAG
没有被旧归档覆盖。新代码和组件测试不能提升 matching-source cold、默认
发行、完整 installed Worker 或外部 MCP 的资格。

| 可独立复核的提交 | 实际修改 |
| --- | --- |
| `dd07909e2a4c092b554595fb3078cb88fa6e0ba2` | 最新 v5r2 安装选择器；canonical adapter record 检查不再 import 作者工具；严格的 38-source、five-hash 产品选择器；两个隔离包控制 |
| `bcb58eedf221d0a578da7b5c45bd832e59dbd44d` | 恢复缺少的 v3 adapters/base Worker；移植显式 v3/v6 candidate、inspection、discovery 和 Worker 绑定；保留默认发现协议 |
| `3db5efac5de625c25dc552041f1a5b08db47f871` | 补入完整产品尚缺的 11 个 package source resources；验证 38 个 source 的真实安装目录布局 |

v3 基础取自同仓真实提交
`85d684b9f79759e60050225c2cac343f2572b519`，v6 接口来自原 Agent host 作者包；
installed 修复取自最新证据分支的
`3f5179d02cc18538256224077ac834e447d16d8b` archive。所有恢复源与当前修改的
差异均逐项保留。特别保留当前 nominal 的绝对 deadline、实际 Worker/importer
同一性、完整五组 nominal authority、既有 Store/Core/scheduler 对象与调用者。
生产 product 的预期 manifest、compiler、cold、authority、source-contract
五个摘要都必须由外部已准入的调用者提供。开发 manifest 不会被提升成生产
capsule，工具参数也不能选择程序路径。

### 默认入口兼容与显式 typed discovery

最初直接拼接旧 v3 discovery 会使当前 HIA bootstrap 的 receipts/resource
inventory 失配；真实回归观察到了该失败。最终移植保持以下五个当前文件
与 `882a5523` 逐字相同：

- `hepta/hia_agent_discovery_native.py`
- `hepta/hia_agent_describe_answer_native.py`
- `tools/generate_hia_agent_discovery.py`
- `examples/hia_bootstrap/agent_discovery.hepta`
- `examples/hia_bootstrap/agent_describe_answer.hepta`

默认 24 个 resource roles、72 KiB workspace 和原 bootstrap receipts 不变。
只有显式选择完整 typed Worker 时才发布 v3 的三个资源；v6 Worker 再发布
一个带真实 issued references 的短索引。它们通过现有 Service discovery
metadata ports 返回。默认或不完整选择在写入 language profile 之前以
`E_HIA_NATIVE_UNAVAILABLE` 拒绝。没有把 v3/v6 grammar 塞入默认 native 表，
没有删除 bootstrap 断言，也没有把缺少资源变成成功响应。

### 本次最终源码的实际验证

| 验证范围 | 数量 | 结果与限界 |
| --- | ---: | --- |
| v2–v6 lineage 原生组件 | 362 | 六组全部再次执行，无跳过；typed 77、JSON 82、nested 50、resource 50、returned 60、chain 43 |
| 当前协调器原生控制 | 51 | 34 个固定 workspace 与 17 个控制全部通过，实际启动 native executable |
| Agent/Worker host、deadline、bootstrap、installed layout、package 控制 | 132 | 全部通过；其中原 host 34、v3 路由 34、bundle identity 5、base bundle 23、deadline 12、bootstrap 9、无作者工具安装布局 2、显式 discovery 10、package source 3 |
| 当前三模块实际机器调用 | 1 个正例 | `main(42) == 42`，实际封印 memfd 装载 ELF |
| 同一 E2E 的编译前拒绝 | 2 个反例 | consumed chain 再使用、live read-head loan 时 drop；完整原诊断一致，无 object/library 产出 |

545 项是前三行控制的合计，最后两行功能路径另列，避免混用方法数与程序数。
Host/mock 控制并未被记为 native qualifier。中断的第一次重跑没有完整报告，
未计入通过；最终 `coordinator-agent-current-v2-tests.json` 才是本阶段的
完整 51 项结果。

协调器由当前 39-source 开发契约重新构建，manifest SHA256 为
`2ade756fe5ce73a59502f44528d7f37489b77dbc2680d9ab4fe1870f2b59132f`。
该 39-source 集合中已有文件的新修改为 `hia_typed_native_coordinator.py` 和
`hia_nominal_program_native.py`；实际 native executable 仍是 7615015 字节，
SHA256 `66867d0e45da8f85de398b10445699757da6667d643b0ca79532206e6d9c9c67`。
这不等同于产品的 38-source 原生 custody 契约。

真实 timeout 控制停住 `hia-admit-agent-json`，实际 30.244526064 秒后由原
30 秒 timer 返回 timeout。外层仍 35 秒、cleanup 仍 3 秒；终态 ECHILD，
没有外层 kill 剩余子进程。v6 runner 的 Linux seal/procfs 兼容只复用已有
ABI 常量和有界同父进程身份观察，不改变运行预算或信号权限。

新 `coordinator-agent-current-e2e` 重跑 native frontend、B3 compiler 和 HIA
shared linker，再从真实共享库执行 `main(42)`。Core 仍为 7313 字节，最终
ELF 仍为 13072 字节、SHA256
`3ea50f6922c349904a08293a9a4f448814960059e50e794dc70b2dc316b7826e`。
仅有动态 export `main`；allocator 导入仍为 `calloc/free`。该路径使用当前
开发构建，不包含完整生产 Worker、外部 MCP 或通用资源 ABI 的资格。

### 下一次统一来源登记的精确并集

本次默认 native authority 仍有 1912 个路径。仅 typed 新增的正确集合为以下
12 项，并集应为 1924；与其他当前 native 修改合入后应重新计算，不能直接
采用旧 archive 的整个 authority。

```text
examples/hia_bootstrap/core_chain_workspace.hepta
examples/hia_bootstrap/core_chain_workspace_json.hepta
examples/hia_bootstrap/core_chain_workspace_materializer.hepta
examples/hia_bootstrap/core_chain_workspace_projector.hepta
examples/hia_bootstrap/core_typed_workspace.hepta
examples/hia_bootstrap/core_typed_workspace_json.hepta
examples/hia_bootstrap/core_typed_workspace_materializer.hepta
examples/hia_bootstrap/core_typed_workspace_projector.hepta
examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd
examples/hia_bootstrap/typed_native_coordinator_manifest.hepta
examples/hia_bootstrap/typed_native_coordinator_packer.hepta
tools/hia_typed_native_coordinator.S
```

完整产品 38 路径、开发 coordinator 39 路径和已有 SOURCE_FILES 修改列表，
都保存在 JSON 的 `latest_agent_integration.native_registration`。开发 Python
owner/author 文件属于显式开发契约，不能因该列表自动混入原生 authority。
需要随后用当前 source producer 统一再生 source contract，加入实际 native
release 阶段，构造同 cold 的完整 nominal/v3 Worker/v6 product，再执行真正
无 checkout、无作者 tools、无宿主 compiler/parser 的 installed Worker 路径。
此前或本节没有声称这些尚未执行的门禁通过。

### 无 checkout/tools 的实际安装目录组件 E2E

新增驱动 `tests/hia_typed_installed_component_e2e.py` 已在独立目录真实执行。
它只安装 16 个机械 byte/source/process 桥模块、明确的数据资源和实际 native
产物；目录没有 `pyproject.toml`、`.git` 或 `tools` package。执行进程使用
`-I -S -B`，PATH 为空。import allowlist 实际拒绝 tools、host HIA parser 和
emitter 导入；audit hook 实际拒绝读取原 checkout。缺失已安装 HIA source
的测试直接拒绝，没有从仍存在的源仓库补读。这里并不声称新 OS sandbox。

同一真实安装目录先执行两个原 native 拒绝，再执行 coordinator → native
Core frontend → B3 → native shared linker → native ELF inventory，最后经封印
memfd 调用 `main(42)`，实际返回 42。初次尝试发现 final ELF inspection 的
确需要原生 inventory owner；随后由当前 B3 实际编译原
`safe_core_elf_inventory.hepta`，image SHA256 为
`1d0bd74c4220650dd8c1db30d634a43cda8a75367c65259da5cafd50fbc337cf`。
最终实际选择该 native inspector，未借默认 package fallback 补环境。最终
共享库字节与此前 E2E 完全相同，动态 exports/imports 仍为 main 与 calloc/free。

编译观察器是原 `tools/hia_selfhost_child.py` 的逐字副本，以独立文件安装；
它只导入标准库并调用固定 native byte ABI。它不是 tools package 或宿主
HIA 编译器。原 20 秒/1 MiB compiler 边界与 coordinator 的进程回收约束不变。
最终 `installed-component-e2e-v3/RESULT.json` 和 `TERMINAL.json` 记录成功，
包含实际 guard 拒绝、三次 native 调用、native compiler receipt 和模块路径。

这一新结果闭合的是安装目录中的有限组件功能链。完整生产 Worker 仍未通过：
现有 typed-v3 wrapper 只接受原 `hepta.hia.native-helpers.v6`，而当前完整
ordinary Worker 发布 `hepta.hia.native-helpers.v24`。需要新的显式当前 profile
完整绑定，保留 v24 的所有 native role、reference、Store、Evaluate、terminal
与 admission 约束，不能靠降级到旧 v6 选择关闭差距。此外还需要与同一次
1924-source cold 对应的 5 组 nominal manifests、11 个 semantic image pins、
相同完整 nominal executable、typed 六角色和 inspection helper/base 图。
代码与实际构建将继续补齐；本记录未重用旧 cold 或把开发 capsule 改称生产。

### 已完成证据的空间整理

为给完整门禁释放空间，已将五组较早或中断的 coordinator 观察目录中
1601 个文件压缩到 `prior-coordinator-observations.tar.gz`；原始总字节数
772290152，归档 107454020 字节。归档逐文件重新核对长度与 SHA256 后才
移除相应展开目录；完整文件索引与归档指纹保留。当前 coordinator manifest、
当前 v2 完整观察、两个 main42 E2E 产物及全部报告仍展开保留。

已发布的独立 runtime fixture 修复也核实本地 `257f6a9` 与远端 `c740c51`
树均为 `6f41be97b8ca443889996f62620d65d2c131ae95`，工作树无修改；保留
已验证的唯一提交 bundle、补丁和测试日志后，回收该可重建旧 checkout。
没有删除其他任务目录、当前 HIA checkout 或未发布的新接口提交。

## 最初的 lineage/coordinator 加法式组件阶段


此记录对应 `03be269353d305d9022dd623a5df33bd89fd7d43` 上的加法式源码汇入。
原有类型、资源、返回借用、chain 共 362 项控制和原生协调器 51 项控制已经
在本轮重新执行并全部通过。机器可读来源、源码 SHA256、报告指纹和限制见
`HIA_TYPED_V6_CONVERGENCE_20261209.json`。

这 413 项是当前源码的有限组件验证。默认发行、Agent/Worker 安装选择、完整
matching-source cold 和整套 HIA 重写尚未因此获得资格。原有文档中的历史
通过记录仍只属于其原执行；本记录补充当前执行，不把历史结果重新标记。

## 汇入边界

62 个 lineage 文件取自公开提交
`5be2d4a900361ede2589b77ce13b9c21c0f354d2`：15 份 HIA 所有者及其作者程序、
5 个有限字节绑定器、原始测试与 fixture、6 份范围文档。它们包括 v2 类型与
名义身份、v3 嵌套记录、v4 既有资源、v5 返回借用和 v6 chain 所有权。

另 9 个协调器文件取自恢复材料中最新 protocol-v2 的
`native-v2/protocol/NEW-9-SOURCE.tar.xz`，外层归档 git blob 为
`e66ab0739f2405374784f7108b1be3a7384aa909`。六个 HIA 阶段与完整 nominal
ELF 由新的 HIA packer 组合，`.S` 系统调用适配器保留为明确的可信边界。
它接收原始 workspace-v6 JSON，最终通过 primitive admission 后才输出 Core。

71 个源码路径此前均不存在。本次没有覆盖已有生产实现，特别没有回退当前
nominal、program-selfhost 和 loaded-source 的截止时间与来源捕获修复。

汇入和两处观察器修复分别提交，便于独立复核：

| 提交 | 内容 |
| --- | --- |
| `efba979b75ac20ca907f4f3da7dac824e31fa13f` | 原样汇入 71 个文件 |
| `98e15a58338a5757ed9c94e79ed351f5469cae6a` | 测试 owner 复用已有 Linux seal 常量 |
| `74cbf24854a6acfffa63ef2ab088ad8f7c004040` | procfs 无 task/children 时保留有界父子身份观察 |

## 本轮实际执行

当前源码生成的 B1/B2/B3 编译器字节相同，B3 为 646696 字节，SHA256 为
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`。
这些是由已声明 B0 信任起点产生的当前编译器组件，不是本轮完整 cold 报告。

17 个 lineage image、协调器的 7 次编译均使用该 B3 实际执行。完整 nominal
也从当前源码重建：21 个组件、3 个 transport 和 1 个 embedder，随后使用
原有 native embed/link 操作。每次编译保留原 20 秒及 1 MiB 边界，并复核
原有完整 receipt；没有调用宿主语义实现生成成功结果。nominal 成品为
5980873 字节，SHA256 为
`84619bd15d8408f52c04519af11664cc4fa52cac352e7ad6680b6d50429123c6`。
其显式开发 manifest 的 `cold_report_sha256` 为 `null`。生产 cold 构建入口
没有修改，也没有合成 cold 报告。

| 当前测试组 | 原有方法数 | 本轮结果 |
| --- | ---: | --- |
| typed workspace | 77 | 全通过 |
| native JSON | 82 | 全通过 |
| nested records | 50 | 全通过 |
| resources | 50 | 全通过 |
| returned loans | 60 | 全通过 |
| chain workspace | 43 | 全通过 |
| native coordinator | 51 | 全通过 |

全部 fixture、语义断言和方法库存未更改，无跳过。15 个 lineage 作者程序的
输出与已保存 HIA 源逐字节一致；协调器作者程序也通过 `--check`。

协调器原 helper 在此 Linux/Python 构建上有两个可复现的执行前问题。Python
未导出 `fcntl.F_ADD_SEALS/F_GET_SEALS`，原版 39 项在原生执行前报错；改用
现有 `hia_program_selfhost` 中相同 Linux ABI 常量后，50 项通过。此 procfs
还省略 `/proc/<pid>/task/<pid>/children`，原停止子进程控制会立即退出观察。
后继仅在该文件缺失时，复用 owner 已采用的有界 `/proc/<pid>/stat` 身份
机制，筛选同一协调器的直接子进程。发送信号前仍验证父子、start ticks
及保留 pidfd，没有扩大信号目标范围。

最终 deadline 控制确实停止 `hia-admit-agent-json` 子进程，原 30 秒绝对
定时器返回 timeout 拒绝，实测 30.149778849 秒。stdout 为零字节；stderr
为原有 32 字节拒绝帧。外层仍为 35 秒，cleanup 仍为 3 秒；终态 ECHILD
成立，外层未杀死任何剩余子进程。修改前、仅 seal 修改后和最终报告分别保留。

在最初加法式阶段，native authority 仍为原有 1912 路径，当时的
`validate_release_contract` 通过；这不是随后 Agent 源码修改后的验证。上述
新增文件当时尚未成为默认发行或默认 Worker 产品，因此这项检查
不能代替下一阶段的完整来源登记与发行执行。

## 当前三模块 chain 的实际机器码调用

随后已补跑原 `three_module_nested_chain_roundtrip` 的完整有限功能路径。
原始 9504 字节 workspace-v6 JSON 经本轮 coordinator 生成 7313 字节 primitive
Core，逐字节匹配原固定黄金结果。当前 HIA Core frontend 与 shared linker
也由当前 B3 实际重新编译；Core 再经 native frontend 与 HIA compiler 生成
ELF object，最后由 native shared linker 生成 13072 字节共享库，SHA256 为
`3ea50f6922c349904a08293a9a4f448814960059e50e794dc70b2dc316b7826e`。

对实际 ELF 复核，仅导出 `main`，未解析导入仅为 `calloc` 和 `free`；私有
push/write/read/pop/empty 和 f1–f5 未成为动态导出。独立子进程从封印 memfd
装载这个实际 ELF，以原 scalar `u64(u64)` ABI 调用 `main(42)`，实际返回 42。
动态装载器和外部 allocator 仍是明确的运行可信依赖，不声称 freestanding
资源 ABI、性能、新 ABI 或完整语言证明。

同一 E2E 先实际执行两个拒绝输入：consumed chain 再使用，以及存在 live
read-head loan 时 drop owner。两者都在程序编译前被 native nominal 拒绝，
stdout 为空，完整 HIATERR1 与原诊断字节和结构一致，未产生 object 或共享库。
宿主只做字节与 manifest 编排、ELF 元数据检查和真实函数调用；没有宿主 IR
解析器、语义解释器、代码发射器、系统 C 编译器或系统链接器参与该成功路径。

可复用驱动为 `tests/hia_typed_native_coordinator_e2e.py`，其显式 baseline
分别绑定当前源码、编译器、coordinator、固定输入、Core/诊断黄金值及实际
Python 版本。以 `python -I -B` 顺序执行 `--mode build`、`--mode pipeline`、
`--mode execute`；机器可读记录包含本轮 baseline 与全部输出报告指纹。
原 archived driver 的 Python 3.14.4 路径要求已替换为本轮 baseline 的明确
版本绑定，并复用已有 Linux seal 常量；原20秒编译/执行和35秒coordinator
调用边界及原语义断言保留。这一功能正例与两个拒绝程序单独记账，不增加
上面的413项库存，也不把它们算作 installed Worker/CLI/MCP 通过。

## 默认发行和 Worker 的具体接续

恢复材料保留了发行、Agent 和 runtime 的作者实现，但它们基于较早源码。
接续需按语义移植，重新产生当前来源绑定，不能覆盖当前清单或沿用旧成功记录。

1. **原生发行阶段。** 从 release-author 归档 git blob
   `61db400f20a10468a43a6e0a463d388a412e5291` 取出新增 formatter、recipe、
   generator 与控制。将 `typed_coordinator_v6` 接入当前 release extension
   catalog、release owner、wheel DAG 和 stage-source 表，保留所有已有阶段。
   原设计增加一个阶段、发布 coordinator、nominal manifest、product manifest
   三件。recipe 对每个 HIA 输入执行两次实际编译并比较，导入同一发行调用
   的完整 nominal，独立构造并比较整个 ELF，再由 native formatter 输出两份
   manifest。旧 archive 的阶段数量只作输入历史，当前数量必须重新求得。

2. **当前来源登记。** 将当前实际使用的四份 chain HIA、四份 typed-v3
   HIA、coordinator packer/manifest、release recipe 和 `.S` adapter 纳入
   当前 native authority/cold-source 的并集。归档清单相对当前还含三项无关
   carrier/unpack 差异，并删除了当前 background-rank-error packer；不能
   整份替换。继续使用当前原生 source producer 重新生成完整 source contract
   和所需导出；保留当前来源域、原 caller 和容量限制。若新增消费者需要
   其他输入，应从实际导入闭包补齐并完整复核。

3. **Agent/Worker 源码已移植，安装未准入。** 本节原规划的 v3 adapters、
   base bundle 与显式 v6 接口已经由上方三提交落实，当前 132 项 host/source
   控制及原生组件重新通过。生产产品仍需完整 cold-bound capsule 与同一
   nominal authority，不能用开发 manifest 替代；完整 Worker 安装与实际
   公开 route 仍须随后执行。

4. **runtime 对接。** runtime-author git blob
   `dfa994c5b6461d6aad9ce199a7bdab3f332588be` 含 28 个作者路径，基于旧
   runtime `90431713506d19b98409f6874b7ae09941a08b3d`。应移植公开 catalog、
   configuration validator、route source binding 和 Rust 集成断言，并按当前
   runtime 身份重新生成 source relation。不能直接覆盖当前 candidate 的
   build/prepare 路径或把旧生成清单算作已执行结果。

5. **实际闭合门禁。** 完成上面登记后，使用新的完整来源重跑 native cold、
   完整发行 DAG、安装和 bundle 构造；原 34 个 Agent host controls 已纳入
   本轮 132 项通过记录，仍须随后进行实际
   Worker 正例/拒绝与泄漏检查、公开 runtime route，并把本轮已通过的
   main(42)=42 有限 E2E 接到实际安装产品身份。
   需要当前调用身份与结果全部对应后才能提升安装/运行资格和清理旧实现。

这次汇入没有新增公共资源 ABI。公共 entry 仍是原 scalar ABI，chain/buffer
参数和结果仍拒绝；task resource 不在此 chain slice。它也没有扩大原语言的
function、block、operation、signature、单 image 或 JSON/scratch 边界。
