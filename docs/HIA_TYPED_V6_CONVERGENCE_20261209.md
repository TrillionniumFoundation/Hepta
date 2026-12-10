# 当前源码下的 typed workspace v6 汇入与验证

## 最新审计：实际原生派生、源码组合与分支清理

当前整套 HIA 重写仍未闭合。以下结果按实际源码身份分别记录：B 的原生
合同已由真实 producer 生成并绑定；C 增加 COMMON、完整 u64 操作符与
workspace 功能，九个 native 输入已经变化，因此必须执行 C 自己的新一轮
producer、cold、发行和安装。旧 Python/LLVM 入口和尚有独有实现的分支
仍保留，不能把源码汇入或组件测试写成整套原生替换完成。

| 范围 | 实际结果 | 仍待完成 |
| --- | --- | --- |
| 阶段 A，`3f61e0887168f2a64993f7cc7da34999ea98868d` | 原七 roots 的 61 次 preseed 与原 15 次 preparation 均完成；24 个 native 输入实际变化，产物逐字取自 producer | 此次 A 只产生待审输出，不授予 cold 或发行资格 |
| B 来源绑定，`09df821813e531afc3b44612c36402236eb1732b` | 29 个完整逆关系绑定实际 A 记录、147 份来源快照和 37 个原始 Git 对象；10 项控制通过 | 完整九阶段仍须在干净 B 提交重跑 |
| B 实际别名，`974ca71201a3ccc1c2adbf659ed9e518687c529a` | 从两次实际 preparation 核对并补入两个遗漏的生成别名；新运行通过 source、preseed、preparation、products，源码保持干净 | 该次运行在 frontend author 的旧 owner pin 处失败，未进入完整构造成功状态 |
| B author 修复，`a2b18ab121ec3c955cb6bdbe87cf4f18d857b9f7` | 保留原作者及完整 owner 前驱，独立 source-only adapter 实际重生成五份 HIA 源码，逐字相同；12 项控制通过 | 对此固定提交重新执行九阶段；其结果须单独留存，不能继承前次部分通过 |
| C 组件汇入，`08a03d43957af86c115c90c4c471aca0e0852331` | COMMON 19 项、u64 frontend/CLI 24 项、52 次 Agent 进程调用及 workspace 5 项实际验证通过；完整 preparation 10 项、checkout observer 4 项通过 | 外层源码包、实际 C producer、新合同、全套 cold/安装仍须按同一来源完成 |
| 已合入 main 的六条旧分支 | 原 CI 实际一次原子、显式 lease 删除成功，原 13 项控制通过；独立复核 72 个 API 观察和完整原始产物 | 最新完整 refs 库存为 990 条；没有据此宣称单分支或其它 frontier 已吸收 |

B 当前实际 native source manifest 是 192903 字节、SHA256
`80613cc07ff63af623d0ec9909e52e87f345761de97c622397146168c1d43c2f`；
合同是 376111 字节、SHA256
`cc39b7bc05e3f4b5bc4f5f25f89a5834d9a04c82c41968606ad163c71ad5cd4a`。
1924 authority / 1923 cold 来源域均完整保留。普通 author 环境只公开其
完整请求摘要；唯一公开的原生 producer 请求保留实际 `PATH=""`。
这些摘要只对应 B，不是 C 改动后的有效合同。

C 组合保持原 5404 字节 preparation receipt 及其 17 输入域逐字不变。
新 operator 与 COMMON preparation 使用各自明确的实际来源捕获；checkout
观察器不进入 installed、sdist 或 native authority。外层源码包独立恢复
完整 B，另行记录 C 的真实九个改动和 pending 状态，不覆写历史物理捕获。
其源码提交为 `b2e65422365bdb47a738f82ba66874869f4a0086`，完整 30 个逆关系、
11 个新增支持文件和 2196 个实际输入已生成并只读再生核对；七项控制全部
通过（219.407 秒），覆盖完整 Git 前驱、功能保留、当前调用入口、来源替换、
终态 inode 替换和未生产状态拒绝。

六分支删除的原始运行是
[Actions 48468267251](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48468267251)，
来源提交 `b22418510aef3bfde7449f51961f806b63360922`，job
`148885722287`。原始产物 `16371357310` 为 5345278 字节、SHA256
`b33c6ac2511265ddbaa81bd50d07f8a7ebf25f1187f7ff7dc14c8aa335b0d394`；
实际报告为 58633 字节、SHA256
`81d3a3184fd173c6ca5970ebcf2559ae212486942253388451771aa7e026fd8d`。
删除前后 main 仍为 `cab4183f64d60ae2517fcd57e267d195678bca8a`，
三次完整 open-PR 观察各 296 条，六个端点均已被 main 包含。PR 状态与
main 的跨 API 观察没有被描述成 Git 原子事务内锁定。

对 108 个语义 frontier 的重新比较仍有 2502 个路径端点需要语义审查，
没有任何一个完整 frontier 被证明全部吸收。下一项实际源码缺口为显式
`hia-asm` source-input 的原生 adapter、构造接线与第五 packed image；
该工作必须独立登记新增 native 来源，不能偷偷扩大 C 的 1924 域。

## 历史阶段：protocol 03 安装入口和两阶段原生源码派生

本节代码验证身份为 `8e099394563ea77da646709bb8962a9c054b3ebb`，Git tree 为
`e124a8959b74be0929d31f741b12143dcffc676d`。它在独立验证分支接续完整
`8e7f88913c46e24c9aca3bf459c1e1cf7ee63409` 基线；两个本地基线合并只用于
验证，不需要重复移植。下表列出的实际代码提交可以依次移植到已有等价前序
源码的集成分支。其它成员正在集成的 MCP、borrowed-byte、包登记及其原生
产物仍须以各自实际提交和新一次运行记录核对。

**1924 当前 typed 来源的完整 cold、原生 release、installed typed Worker
和外部 runtime 路由尚未由本节验证。** 已实现源码和观察器不等于这些门禁
已通过。早先 1912 基线的实际运行和有限组件 main42 证据分别保留，不转移
为新 1924 来源的资格；本节没有修改线上控制器或远端 Git 引用。

| 顺序 | 提交 | 实际闭合的源码问题 |
| --- | --- | --- |
| 7 | `5da42a258c8b2b680b88fe63e06beb625da48033` | 将完整 Worker 构造接到外部摘要绑定的原生 protocol 03 安装入口；重建同轮 11 个 nominal semantic images，要求逐一存在于同一个已验证 package 的 nominal executable |
| 8 | `65e85b781340b7128bfe2395cb17ac87a5a1c6dc` | typed preparation 组合完整 current background-bridge successor、原 generation 和 borrowed-u64 选择器，保留原 owner/request、阶段、预算及失败条件 |
| 9 | `a3fcb4f1de12aa2f2d7ca4a4eaa8f8c3888bdb24` | 准确绑定 8e 的完整 generation/workflow 选择器，修复实际复现的旧 e46 pin 拒绝 |
| 10 | `f40b3a46f77fa5a62255e8a6e9d3f65971b1c920` | 阶段 A：从准确干净的 1924 来源实际执行原始七 root preseed、完整 typed/bridge preparation 和原产品捕获，保留待审的真实 native producer 输出 |
| 11 | `a3d7a5fde09cf40a02ea8e1c0679548da938f3fd` | 在启动前将 preparation adapter/owner 纳入原观察器完整模块 Git/descriptor 捕获，并显式复核实际 adapter 源码 |
| 12 | `8e099394563ea77da646709bb8962a9c054b3ebb` | 阶段 B：用新实际 manifest/contract 的明确字节数和摘要，在新干净提交上重跑完整九阶段、13 产物、两次 frontend 构建与 portable 完整逆关系 |

第 7 项修复了实际的构造依赖冲突：旧宿主 builder 要求 `.py` 出现在 cold
来源集合中，纯 HIA 的 1924 authority 无法满足。新入口执行原生
`hia-worker-install` 的完整 protocol 03 安装契约，原 basename、argv0 及四个
内嵌 companion 关系仍由原入口校验；实际 executable 通过封印 memfd 执行。
工作预算为原 3600 秒、外层观察为 3603 秒、cleanup 为 3 秒。任意 wait
异常都清理其进程组；清理未确认时不把输出流封存为终态证据。

原生安装返回后，构造器复核同一个 native package、六个原 Worker capsule、
完整 v24 的 18 个角色以及 controller 结果。它从同一个 package 取 nominal
executable，以同轮 compiler/cold 实际重编译全部 11 个 semantic images，
要求每个完整 image 在该 executable 中唯一存在，再输出五组 nominal
manifests 和 typed 六角色依赖。旧角色行和原对象身份保留；已有角色冲突
直接拒绝。这里没有创建一个接受历史 cold 的替代入口。

### 新观察器保留的实际边界

`tools/derive_hia_typed_current_publication.py` 是完整 checkout 的开发观察器，
与其测试均不进入 installed、sdist 或 native1924 来源域。原
`tools/derive_hia_background_bridge_publication.py` 仍为 27855 字节、SHA256
`fc646350d61a2685f653e896e69835a736cb0957920839fa1fac72b05e8f94ed`。
旧 1912/a05 预期未被放宽或替换。

阶段 A 保留完整初始 1924 Git blob/descriptor 清单、真实 before/after、
全部 original preseed 输入和 61 次调用、preparation 的 owner/request、
封存 stdin、stdout/stderr、实际源码产品和 diff。完整原 preparation reader
仍检查 60 phases、479890 nodes、原 metadata/catalog、recipe、producer 和
调用关系。HIASCG01 中的 1924 项必须对应实际准备后的来源；唯一的 contract
输入项仍对应实际准备前的 contract，避免合同自引用。新 contract 必须逐字
等于本轮原生 producer 的 stdout，宿主观察器不生成合同字段。

普通 author 的 owner 请求可能包含原进程环境，保留在私有证据目录。对外
来源关系应绑定其完整摘要，不把私有环境直接加入仓库。native contract
producer 的环境是明确的 `PATH=""`。所有 source/capture 物理记录保留原值；
待提交产物通过独立 `PreparedInputs` 视图读取，并且只能对应完整 after 清单。

阶段 A 的成功状态只是 `native-source-products-pending-reviewed-commit`。
审查这些实际产物后，仍需用独立显式 package successor 绑定新 producer
证据，完整逆回冻结的 pending package；不能修改旧 1912/a05 预期使其接受新
来源。新的 package/native 结果与源码提交完成后，阶段 B 才能开始。

阶段 B 必须明确提供阶段 A 实际产出的 manifest 和 contract 的完整摘要，
不能从旧常量借用，也不能省略。完整原 `main` 只在私有 namespace 中选择
新 typed 入口和 profile；独立控制逐节点逆向恢复整个旧 main。它严格用
`Source` 核对 Git 字节，准备前后 manifest 必须逐字相同，tracked 状态和
开发来源必须保持不变。原 180 秒 native 工作预算、3 秒 cleanup、360 秒
构造观察界限、原 trace、两次独立 frontend、全部 13 个文件的字节/mode、
archive 和 portable 完整逆关系均保留。cold、安装和回收资格仍单独为 false。

### 本增量实际验证

| 范围 | 实际结果 | 可以据此确认的范围 |
| --- | --- | --- |
| protocol 03 安装观察、完整 Worker 构造及 v24 bundle | 34/34，2.212 秒 | 实际封印进程、结果保管、元数据/拒绝；小 ELF fixture 不是一次 HIA 发行安装 |
| typed source/profile、完整 8e bridge 组合 | 36/36，40.521 秒 | 准确选择器源码、全部原控制和完整逆关系 |
| 阶段 A 最终 adapter/owner 源码保管 | 14/14，1.392 秒 | 实际 1924 Git 捕获、真实进程/owner、sealed stdin、物理替换和拒绝 |
| 阶段 B 与上述 A 控制合并 | 19/19，2.045 秒 | 完整九阶段 AST 逆关系、原 preparation body、明确 pin、真实 CLI 缺 pin 拒绝；包含前面的 14 项，不能累加 |

首次阶段 B 的 code-object 比较发现 Python 在完整导入模块与私有 AST 上下文
中选择的调用 opcode 不同。改为在同一私有编译上下文比较完整原函数体，
并独立逆向恢复完整原 main，最终 19 项全部通过；初次失败和重跑日志均
保留。这里没有报告一次尚未运行的原生 preseed/preparation 或九阶段成功。
完整指纹与原始日志位置在 JSON 的 `latest_protocol03_and_native_derivation`。

### 同源运行命令链

首先在准确、干净、已提交的 1924 pending 来源执行 A。Git transport 只提供
原始七 roots 的冻结对象，不提供旧 qualification。必须包含 carrier
`10d5d035788cf61cad9db5cb83063d4d0e777fa7` 及其唯一 parent
`5622dafbcfa10ad0c6f99214994ee7dcf71523e0`。观察器会复核两个完整 commit、
tree、3577 字节的原 manifest 及七个实际 blob/mode/pin。

```bash
python -I -B tools/derive_hia_typed_current_publication.py prepare \
  --source "$HIA_TYPED_SOURCE_A" --expected-head "$HIA_TYPED_HEAD_A" \
  --output "$HIA_TYPED_PHASE_A" --root-git-source "$HIA_ORIGINAL_ROOT_GIT"
```

审查 A 的实际产品并完成新 producer/package 来源绑定后，把新代码、实际
native 产物和来源 profile 合成新的干净提交 B。以下四个值分别取自 A 的
`observation.json` 中 `pending_preparation.source_manifest` 与
`pending_preparation.native_contract`，不要使用初始旧 contract 或虚构值。

```bash
python -I -B tools/derive_hia_typed_current_publication.py derive \
  --source "$HIA_TYPED_SOURCE_B" --expected-head "$HIA_TYPED_HEAD_B" \
  --output "$HIA_TYPED_PHASE_B" --root-git-source "$HIA_ORIGINAL_ROOT_GIT" \
  --native-manifest-bytes "$HIA_TYPED_MANIFEST_BYTES" \
  --native-manifest-sha256 "$HIA_TYPED_MANIFEST_SHA256" \
  --native-contract-bytes "$HIA_TYPED_CONTRACT_BYTES" \
  --native-contract-sha256 "$HIA_TYPED_CONTRACT_SHA256"
```

随后先用 B 刚构造的原生 exporter 实际生成完整 native-only 来源，再执行原
完整 cold/install/rebuild 链。这里的 `--export` 是本轮物理源码导出目录，
不是九阶段中的 bootstrap 产品目录：

```bash
python -I -B tools/hia_native_cold_export.py \
  --source "$HIA_TYPED_SOURCE_B" --preparation "$HIA_TYPED_PHASE_B/preparation" \
  --build "$HIA_TYPED_PHASE_B/build" --output "$HIA_TYPED_NATIVE_EXPORT"

python -I -B tools/hia_native_cold_chain.py \
  --source "$HIA_TYPED_SOURCE_B" --head "$HIA_TYPED_HEAD_B" \
  --preparation "$HIA_TYPED_PHASE_B/preparation" --build "$HIA_TYPED_PHASE_B/build" \
  --export "$HIA_TYPED_NATIVE_EXPORT" --output "$HIA_TYPED_COLD_STAGE" \
  --cold-storage "$HIA_TYPED_COLD_STORAGE"
```

新 cold-storage 的父目录须符合原私有目录检查。保留 60 phases、三代固定点
与 mutation、原 deadline 和所有安装阶段，不使用 `--stop-after-cold` 声称
整套通过。实际 release owner
必须完成已登记的 typed stage 并产出该轮 verified native package。最后才可
用同轮 compiler/cold/package 和同轮绑定原生安装入口构造完整 typed Worker：

```bash
python -I -B tools/build_hia_typed_current_worker.py \
  --output "$HIA_TYPED_WORKER" --compiler "$HIA_TYPED_COMPILER" \
  --cold-report "$HIA_TYPED_COLD_REPORT" --package "$HIA_TYPED_PACKAGE" \
  --package-sha256 "$HIA_TYPED_PACKAGE_SHA256" \
  --native-worker-install "$HIA_TYPED_NATIVE_INSTALL" \
  --native-worker-install-sha256 "$HIA_TYPED_NATIVE_INSTALL_SHA256"
```

真实无 checkout、无 tools、无宿主 HIA compiler/parser 的 installed typed
Worker 请求及 runtime 公开 route 仍是后续实际验收。A/B 的观察器、登记和
元数据控制都不能替代这些执行，也不能授权提前清理仍被调用的旧实现。

## 历史阶段：完整 v24 接口与独立 1924-source 原生登记（f05c3a62）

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


## Retained 8e native wheel: actual artifact-only installation readback

The original `8e7f88913c46e24c9aca3bf459c1e1cf7ee63409` full gate completed its native wheel build before the qualifier failed at temporary publication directory construction. The existing wheel was independently admitted and installed with that exact source's original, unchanged `qualify_hia_native_default_distribution.py` artifact-only entry. No native build was repeated and no original source or report was changed.

AI395 job `1a25e8551e2-10ced-147a` terminated successfully with exit 0 and complete durable output. The original qualifier reported `COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI`: pip installed 376 files, including 369 native command members, with all original bytes and executable status checks satisfied. It verified the exact archive inventory, original cold admission, native dispatcher reproduction, source manifest, pip metadata, absence of hosted runtime files, and unchanged terminal inputs.

All seven ordinary/installed pairs matched return code, stdout and stderr: help, version, capabilities, catalog, bad-command, check-assembly and import-assembly. Both bad-command calls returned the original status 2; every other command returned 0. All fourteen native captures had terminal process groups, their original 60-second budgets, and execution traces without a forbidden hosted runtime. The existing source-qualified ordinary depot supplied the comparison CLI; another installer was unnecessary.

The actual wheel is 316198304 bytes, SHA256 `50b42697f6b1cf283e796b0cc8368403cef64cd9ccd4eeb7718244d90ea928fb`. The original artifact readback result is 216687 bytes, SHA256 `6229336c00f2561aa33dc01c8e5986a95e6bee46f739923d0e273a45f3daba3d`. All 61 original selection, result, command, stdout, stderr and trace files were copied losslessly; their 79197-byte archive has SHA256 `d324e6cabe5bd0ee617f895d368be35fbdb6fb4acbe8b17fe9f17ad39f8676af`. Exact remote paths, argv, per-file identities and every command receipt are retained in the accompanying JSON entry.

The independent review of fix `6c72723055764954c033427c1f0f4df21a9c7518` also passed four actual publication, collision, cleanup and refusal controls. The publisher itself is unchanged. Only construction evidence remains retained; publication delegates to the real, previously captured `TemporaryDirectory` constructor and requires the exact destination parent.

This result qualifies the retained 8e artifact's installation and original seven CLI cases. It does not qualify the two default public build calls, the current 1924 source, typed Worker/business behavior, or whole-native delivery. Those scope flags remain false.
