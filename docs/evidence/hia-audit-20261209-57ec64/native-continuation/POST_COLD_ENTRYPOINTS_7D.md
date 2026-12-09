# 固定 7d 原生 cold 之后的验收入口与独立 continuation

## 范围和已经完成的工作

本文针对 Hepta commit `7dffa867f8fa6cea68ecc1eafb373196850c0468`、Git tree `130667e9d57b92df699d141ce003bfbfa786fa96`。只读原源码，未改候选仓库、原门禁、原预算或阶段列表。新脚本放在仓库外的 `audit-results/backend/post-cold-observer-7d`。

`post_cold_observer.py` 是**新的外部观察脚本**。它接收另一观察器实际执行的 cold 产物，完整回读，再调用原生 post-bootstrap/release/install/rebuild。它没有执行 `tools/hia_native_cold_chain.py` 的整个 `main`，也没有生成该入口要求的三份 preparation/build/export 成功报告。输出明确记录这三份报告为 `MISSING_NOT_EXECUTED_BY_THIS_ROUTE`。constructor 本身的完整七阶段 readback 由 backend 的单独观察器负责；本脚本额外核对实际 constructor receipt、source/tool manifests、所有已发布工具字节和模式。

已完成的静态验证只证明观察脚本的输入约束和原逻辑复用关系：原 `run` 函数 4 条断言、cold 连续读回块 31 条断言、post 连续尾部 38 条断言全部保留；cold 块 34 条顶层语句、post 块 77 条顶层语句。唯一 AST 修改是 `args.build / "bootstrap"` 显式换成传入的 `bootstrap` 路径；逆变换与原 AST 完全一致。完整原文件的 SHA256 和 Git blob 均先校验，再加载。12 项轻负控通过，包括任意追加换行、删除 60 阶段断言、软/硬链接、错误 bootstrap 表达式及 `python -O` 拒绝。**没有启动任何原生构建或资格任务，也没有据此声称 native PASS。**

## 可交付文件与命令

同一个 observer 目录需要以下六件，全部在 1911 文件的 native source 之外：

| 文件 | 字节数 | SHA256 |
|---|---:|---|
| `post_cold_observer.py` | 24419 | `f6bd06ecc8976d9e109629311aadbc26b80e09b880e44a188f63696fc35b5ef2` |
| `fixed-inputs.json` | 3927 | `977f7d059f66be915f7efbab6a5ca845dc201478bed26b896c656387b630c5a6` |
| `original_hia_native_cold_chain.py` | 39020 | `68ede1fa324a3ef427e091fdda35cf907afd8f2be9c3ae670644b8baee4a0d66` |
| `original_hia_native_cold_construct.py` | 13307 | `a989eedf055d4c78997964caed380e4bbad8ff23f95d2a64d2fc151f99246ac8` |
| `post-build-plan.json` | 14362 | `2fa85942161b00f88fe04436b9d3db05662e3086c2f2c3e3ba35a6cd7310b660` |
| `pre-build-plan.json` | 76115 | `b554ba4dc70a7b3a7b4062dea4f285a61a7fcddf3fb5da190e1324a727a7c3ca` |

最后四件是固定 7d 的原文件，分别取自 `tools/hia_native_cold_chain.py`、`tools/hia_native_cold_construct.py`、`examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json`、`examples/hia_bootstrap/cold_build_plans/build-plan.json`，没有编辑。原前后 build-plan JSON 都属于独立 development observer 输入；不能为了方便放进 native source authority。

另需现有完整 Git manifest：`git-tree-7dffa867.json`，1325499 字节，SHA256 `45d1b46857ec83304c45341de6f37ab1c983b6bc077ddb90577d5a40104101f7`，9501 blob。ROG/desktop 上可以改名，但必须保持原字节。

先执行纯静态检查：

```sh
python3 -B /ABS/observer/post_cold_observer.py \
  --git-manifest /ABS/backend-git-tree-7dffa867.json \
  --check-reuse-only
```

在已有实际 cold 退出之后，先只做完整 cold admission：

```sh
python3 -B /ABS/observer/post_cold_observer.py \
  --git-manifest /ABS/backend-git-tree-7dffa867.json \
  --native-source /ABS/native-source \
  --bootstrap /ABS/bootstrap \
  --toolchain /ABS/toolchain \
  --cold /ABS/cold \
  --cold-stdout /ABS/observations/cold/stdout.bin \
  --cold-stderr /ABS/observations/cold/stderr.bin \
  --cold-trace /ABS/observations/cold/execution.trace \
  --cold-execution-record /ABS/observations/cold/execution-record.json \
  --output /ABS/observations/NEW_cold_admission \
  --stop-after-cold-admission
```

去掉 `--stop-after-cold-admission` 并使用另一个全新 output，就会在再次完整读取原 cold 之后执行原生 tail。已经成功 admission 的目录不应被覆盖或重用。每次调用都会生成独立 `qualification.json`；cold 全部通过后先 fsync 并创建 `cold-admission.json`，后续 post/release/install/rebuild 失败不会覆盖这个成功检查点。输入的 cold 不会被重新执行或自动重试。

`--bootstrap` 目录必须精确包含固定 7d 的八件：`hia-cold-build` 与七个 seed/projector/backend/filter/qualification-driver/subprocess/process-owner；每件 mode 0500、当前 UID、普通单链接文件、字节/ SHA256/Git blob 与固定清单一致。native source 必须是精确 1911 文件集合，所有文件 mode 0400，逐 SHA256 和 Git blob 核对，并拒绝任何额外 Python/ELF 等输入。原生源码目录与 observer、全 Git manifest、执行记录必须分开。

## cold 执行记录接口

记录必须由实际启动 cold 的观察器在真实终态后写入，至少具有这些字段。这里只描述格式，不提供伪造记录的生成器。

| 字段 | 必须符合的值或来源 |
|---|---|
| `schema` | `hepta.audit.native-entry-execution.v1` |
| `source_head` / `source_tree` | 本文固定的 7d commit/tree |
| `label` | `full-cold` |
| `argv` | `[TOOLCHAIN/hia-cold, --source, SOURCE, --output, COLD, --toolchain, TOOLCHAIN, --bundle, TOOLCHAIN/cold-bundle.hiadat]`，绝对路径、原顺序 |
| `trace_argv` | `[/usr/bin/strace, -D, -f, --seccomp-bpf, -e, trace=execve,execveat, -o, TRACE, --, ...argv]` |
| `returncode` | 实际整数 0 |
| `observed_entry_process_terminal` | 实际已观察到终态 `true` |
| `observer_timeout_seconds` / `observer_cleanup_seconds` | 整数 360 / 3 |
| `observer_timeout` | `false`，不得把被杀后的文件当成功结果 |
| `elapsed_ns` | 实际单调时钟测得正整数 |
| `stdout` / `stderr` / `trace` | 每项精确 `{path, bytes, sha256}`，对应实际持久文件 |

脚本会重新完整读取文件、检查执行记录绑定和 trace，并将实际 stdout 与 `COLD/final-cold.json` 比较。原 trace 验收保持不变：只有唯一的外部 `execve` 是预期入口，所有 `execveat` 使用 `AT_EMPTY_PATH`（允许 strace 的 unfinished 表示）。原 native 调用环境是 `PATH=""`, `LANG=C`, `LC_ALL=C`, `TZ=UTC`；启动观察器应原样使用并记录。

## 真实入口与依赖顺序

### 1. 七阶段 construction 与 60 阶段 cold

```text
hia-cold-build --source SOURCE --bootstrap BOOTSTRAP --output NEW_TOOLCHAIN
TOOLCHAIN/hia-cold --source SOURCE --output NEW_COLD --toolchain TOOLCHAIN --bundle TOOLCHAIN/cold-bundle.hiadat
```

成功 exit 或 final-cold 状态文本单独不足。完整 admission 必须同时核对 14 checks、19 families、normative scheduler、全部 60 phase catalog 元数据和节点数、每个真实 archive/journal 的完整 SHA256、B0/B1/B2/B3 与 M1/M2/M3 的固定点关系、1107 字节 native observer、180/3 的 native 时间界限以及完整源身份。新脚本逐字保留原 cold readback 执行这些检查，不过滤 phase。

### 2. post-cold source bootstrap

```text
TOOLCHAIN/hia-source-bootstrap --source SOURCE --cold COLD --bootstrap BOOTSTRAP --output NEW_POST
```

实际依赖为 `COLD/qualification/base/B3.flat`、原 `final-cold.json`、固定 source 及 bootstrap。原生入口在执行 B3 前重新 admission。观察器必须检查 HIASBOK1 receipt、source/tool manifests、9 个 collection profile publications、HIASBIN1/HIAADC01 输入绑定、owner receipt 的完整预算/清理状态、唯一 post stage 的 journal/receipt，以及 source-bootstrap 入口字节相等。

### 3. 普通 release、安装与安装后全源码重建

```text
POST/hia-release-build --output NEW_RELEASE --compiler COLD/qualification/base/B3.flat --cold-report COLD/final-cold.json --source SOURCE --timeout-seconds 1800
POST/hia-release-set install NEW_DEPOT PACKAGE_SHA256 < NEW_RELEASE/store.hiapack
NEW_DEPOT/PACKAGE_SHA256/hia-release-set verify NEW_DEPOT PACKAGE_SHA256 < NEW_RELEASE/store.hiapack
NEW_DEPOT/PACKAGE_SHA256/hia-release-build --output NEW_REBUILD --compiler COLD/qualification/base/B3.flat --cold-report COLD/final-cold.json --source SOURCE --timeout-seconds 1800
```

固定 7d 的 release profile 是 `collection`，外层为 `HIASET01`，因此使用 `hia-release-set`。真实 install/verify 的 JSON receipt 要与完整 collection parser 的结果逐项相等；已安装目录须 mode 0500、当前 UID、精确成员集合，每件字节和模式逐一比较。`agent-identity-manifest.json` 必须绑定实际 helper image、原源码和实际 B3。随后由安装后的 `hia-release-build` 重新全源码构造，完整 package 字节和 finalize receipt 必须一致。原源码/工具/冷报告在各边界重新检查。

### 4. wheel 与真实 public default hook 另行验收

`tools/hia_native_cold_chain.py` **没有已有 cold 的恢复入口**；其 `--cold-storage` 只指定新一次 cold 的保存目录。不能把已有 cold 路径传给它并声称恢复成功。

真正支持 supplied-cold 的入口是已提交且 source-bound 的 `native/frontend/linux-x86_64/bin/hia-native-distribution`：

```text
hia-native-distribution --source SOURCE --bootstrap BOOTSTRAP --frontend FRONTEND --output NEW_OUTPUT --cold COLD
```

`tools/build_hia_native_distribution.py::build(output, compiler, cold_report)` 会从实际 `.../qualification/base/B3.flat` 推导 cold 目录，比较 physical cold report，再调用原生协调器。该 public adapter 要求干净 Git 源树、已提交的 frontend/bootstrap manifests 和其绑定产品；不能把这次精确 1911 native-only 副本冒充完整 public package 源树，也不能编辑旧 publication metadata 让它声称绑定新产物。

真正的默认 build-hook 验收是：

```text
python -B tools/qualify_hia_native_default_distribution.py --source FULL_SOURCE --output NEW_DEFAULT --build-default [--reuse-cold-for-false]
```

它要实际分别构建省略配置与显式 `hia.reference-wheel=false` 的 wheel，再 pip 安装、全成员/RECORD/模式回读和七项 CLI 等价检查。`--reuse-cold-for-false` 只允许第二次调用使用第一次真实 cold，其他 native 阶段仍重新运行。这个 default gate 不接受 supplied artifact 替代 public build。独立 `--wheel` readback 模式只能证明现有 wheel 读回，不能证明 public default 已执行。

### 5. 整体 Worker 安装另行验收

使用已安装产品中的真实入口：

```text
INSTALLED/hia-worker-install --output NEW_WORKER --compiler B3 --cold-report COLD_JSON --package STORE_PACKAGE --package-sha256 HEX --source SOURCE [--timeout-seconds SECONDS] [--artifact-root PATH ...] [--runtime-config PATH]
```

它依赖相邻的 worker-install-owner、subprocess、source-build、source-capture，以及实际同源 collection/B3/cold。owner 还会完整 cold admission、重建和比较 Store、安装 Store、构造 Worker、安装控制器并绑定实际 runtime config。CLI/owner 的局部 fixture qualifier 不能替代真实安装业务。原 CLI 默认 3600 秒；任意扩大它不构成原预算的通过证据。

### 6. 实际安装后的十一工具 MCP 回环

```text
python -B tools/hia_agent_native_qualification.py --campaign-id NEW_ID --mcp-command-json 'ACTUAL_INSTALLED_ARGV_JSON' --cwd ACTUAL_INSTALLED_WORKDIR --output NEW_REPORT.json
```

argv 必须先从实际安装的配置/manifest 和 endpoint 启动约定核实，不能在文档里编造。**不能省略 `--mcp-command-json`**：省略会走 Python `HIAAgentService` 进程内领域测试，范围完全不同。客户端、transport、catalog、jsonschema 属于外部验收依赖，不属于 1911 native source。

该 campaign 在真正 stdio MCP 上调用全部 11 tools，包括完整 scalar-u8 枚举等价、实际 workload、artifact bytes 下降、adoption、陈旧 adoption 拒绝与 rollback。每次 intent 在 dispatch 前 fsync；对未知终态的操作应保留原 request key/body/store，不能产生新 key 来掩盖未知任务。transport 每个有界操作默认 180 秒；关闭有自己的 10 秒等待阶段。脚本通过仍不意味着新模型已学会 HIA、NDU 整体收益已测得、当前 ChatGPT 已发现这些工具，或正式 endpoint/网关已验收。

## 保留的原预算

| 阶段 | native / 原阶段预算 | 外部观察等待 |
|---|---:|---:|
| preseed / frontend 单次 native 构造 | 30 s | 原调用 30 s |
| development preparation module | 120 s | 原调用 120 s |
| preparation contract producer | 30 s | 原调用 30 s |
| 七阶段 construction | 180 s + cleanup 3 s | 360 s，超时后原 3 s cleanup |
| source export mode 0 / mode 1 | 每个 60 s | 每个原调用 60 s |
| 60-phase cold | 180 s + cleanup 3 s | 360 s，超时后原 3 s cleanup |
| post source-bootstrap | 180 s + cleanup 3 s | 360 s，超时后原 3 s cleanup |
| ordinary release | 明确传入 1800 s | 1830 s，超时后原 3 s cleanup |
| collection install / verify | 保持原 operation 合约 | 各 360 s，超时后原 3 s cleanup |
| installed source rebuild | 明确传入 1800 s | 1830 s，超时后原 3 s cleanup |
| native wheel | 3600 s | 3600 s 原阶段界限 |
| installed Worker CLI | 默认 3600 s | 由真实入口及业务观察器分别记录 |
| MCP transport operation | 默认 180 s | 原 transport deadline |

原 native-distribution 外部总等待按八段预算求和，加每段 3 秒和一次 30 秒 transport：fresh full 9114 秒；复用原 cold 8751 秒；cold-only 756 秒。这些总等待不扩大内部 180/3 或 1800 秒的原 native 截止时间。

collection 完整上限为 1073872896 字节；manifest 131072；每 volume 268435456；最多四 volumes、384 members。`hia-subprocess-set` 的虚拟地址空间原界限是 2 GiB。观察器不得额外加较小大小界限来剪掉实际内容，也不能为通过而扩大这些原边界。

## 远端运行依赖

独立 continuation 只需要 Python 3 标准库、Linux x86-64 的真实原生输入和 `/usr/bin/strace`。`strace -D -f --seccomp-bpf -e trace=execve,execveat` 必须真正可用；缺失时不得删掉 trace 断言。来源追溯使用已有完整 Git manifest，无需为 native-only 副本伪造 Git 工作树。

文件系统须能执行 native ELF，支持原工程使用的 memfd/seals、`execveat(AT_EMPTY_PATH)`、进程所有权/清理机制。新的输出目录为私有 0700，输入必须实际存在、无父路径软链接、当前 UID、普通单链接文件，源文件 0400，native executable 0500。归档/journal 使用原完整流式哈希，不取前缀或样本。

如果要走原 development prepare/完整默认 wheel/MCP 验收，还需各自完整源码和依赖：Git、GNU as/objcopy、正常 tracing 能力；package/default 需要 pip、setuptools/wheel 等实际安装支持；MCP 客户端需要 jsonschema。z3 不是本独立 observer 的依赖。没有运行这些额外路径的实际报告时，应继续保留缺失状态。

## 本地证据

- Bundle manifest：`audit-results/backend/post-cold-observer-bundle-manifest.json`。
- 静态复用和 12 项负控的命令、exit、elapsed、stdout/stderr SHA：`audit-results/backend/post-cold-observer-verification/VERIFICATION.json`。
- 负控源码：`audit-results/backend/test_post_cold_observer_inputs.py`。
- 本次准备没有执行 native 任务；后续真实结果必须以远端新运行目录及实际 source identity 独立记录。

## 固定源码参照

- [原 cold/tail observer](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/hia_native_cold_chain.py)
- [原 constructor observer](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/hia_native_cold_construct.py)
- [native distribution adapter 与预算](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/build_hia_native_distribution.py)
- [真实 public default gate](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/qualify_hia_native_default_distribution.py)
- [Worker CLI authoring 与入口参数](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/generate_hia_worker_install_entry.py)
- [十一工具实际 MCP campaign](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/hia_agent_native_qualification.py)
- [原 MCP transport 和 operation deadline](https://github.com/TrillionniumFoundation/Hepta/blob/7dffa867f8fa6cea68ecc1eafb373196850c0468/tools/hia_agent_native_transport.py)
