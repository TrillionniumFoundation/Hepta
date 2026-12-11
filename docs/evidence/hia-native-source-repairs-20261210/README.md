# Hepta 804a7b3e：生成器修复与 Context 叠加结果

## 当前结论

两个补丁可以干净叠加。组合版本的 Context 功能验证仍为 **HOLD**：服务初始化需要已退休的 `release_stage_worker_compat.hiastd`，两项 consumer/discovery 测试没有进入测试体。纯 authority 源码与生成器一致性测试通过。

本目录是轻量发布子集。完整原始记录另保留在 `hia-ci-804-generator-evidence`。未提交、未 push、未重跑原 CI；未修改旧 pin、contract、guard 或 native 资格。

## 必须分开的验证范围

| 范围 | 实际结果 |
|---|---|
| 原始 `804a7b3e9596085d98e78e2fea4a2865d0267175` | 六个 CI 工作流失败，均为 push attempt 1；原始失败状态保留。 |
| 804 + 两个 errors generator 修复 | 之前 8 项验证通过，0 errors/failures/skips。两个实际 authoring 入口的 9 个输出保持逐字节不变。 |
| 804 + generator 修复 + Context 两文件修复 | `git apply --check` 成功并实际应用。只选择约定的 3 项 Context/discovery 正向测试；实际执行 1 项并通过，另 2 项被同一 `setUpClass` 错误阻断。unittest 计数是 `Ran 1 test; errors=1`，不是 3/3 通过。 |
| native/cold/installed/whole-worker/MCP | 本轮没有执行，也没有授予资格；仍保留原 HOLD。 |

此前通过的 8 项 generator 验证没有重跑。三个 generator 补丁文件的 SHA-256 与该次验证快照相同。原 `generator-source-pins.json` 是 Context 叠加前的快照；当前五文件组合以 `combined-source-pins.json` 为准。

## 组合测试的精确结果

通过：

`DiscoveryDocumentPackTests.test_artifact_authority_source_matches_current_generator`

未进入测试体：

- `DiscoveryBootstrapTests.test_context_consumer_accepts_current_discovery_metadata`
- `DiscoveryBootstrapTests.test_manifest_and_worker_metadata_publish_both_retained_resources`

两者共用的 `DiscoveryBootstrapTests.setUpClass` 在构造 `HIAAgentService`、读取 installation manifest 时失败：

```
FileNotFoundError: examples/hia_bootstrap/release_stage_worker_compat.hiastd
```

该路径确实是已确认的 58 个退休源文件之一。没有为使测试通过而恢复文件、补 pin、跳过检查或改 guard。原 traceback 完整保存在 `combined-context-tests.log` 和 JSON 中。

验证进程清除了继承的 `HEPTA_HIA_*` 选择器，Python audit hook 禁止 subprocess、exec、spawn 和 fork。没有发生被 hook 拒绝的启动尝试，没有运行 native 诊断或历史漏洞复现。

## 补丁与源码身份

基线 commit：`804a7b3e9596085d98e78e2fea4a2865d0267175`

基线 tree：`747c356ab009a7af94f4436071036b020dd9e2d9`

Context diff 的来源基线：`1021fec22af909a20d45a5305176b4bbbbb671ee`

当前 detached worktree：`Hepta-errors-generator-804`

按顺序叠加：

1. `generator-repair.patch`：两个 generator 加一个普通生成一致性测试文件。
2. `context-repair.patch`：authority metadata header 的两个 224→240 常量，以及两个普通正向/一致性测试。

Context 修复后的 authority source SHA-256：

`45ccd776872b0b6bed0bc01de40b2374a69b584d53c6356ad241834f27df73bf`

当前 checkout 只有上述五个文件变化，`git diff --check` 通过。contract、native source authority、native metadata、两个已跟踪 errors 模块都保持原基线字节。

## 六个原始 CI 的首个阻塞

| Run | 工作流 | 首个阻塞 |
|---|---|---|
| [48601456961](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601456961) | Native package source custody | CLI successor 未覆盖已变化的 `cli_control.hepta` 输入。 |
| [48601456932](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601456932) | Core-only | Native job 读取已删除 compatibility recipe；source job 有七个生成物漂移；cold job 的 release contract/source closure 不一致。 |
| [48601456941](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601456941) | Native record components | Source manifest 读取已删除的 companion manifest table。已直接检查 Python 3.12 和 3.14 原日志；另两个 matrix job 只核对了失败步骤元数据。 |
| [48601457005](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601457005) | Verified kernels | 干净 exact HEAD 检查通过，随后 release contract/source closure 比较失败。 |
| [48601456900](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601456900) | Formal and final machine bytes | 原始 artifact 中 cold-build 子进程退出 65，上层 native-distribution 退出 74；不是 timeout 或 trace preflight 失败。具体源行原因仍未唯一确定。 |
| [48601456931](https://github.com/TrillionniumFoundation/Hepta/actions/runs/48601456931) | Complete current caller sources | 旧 audit manifest relation 收到不匹配的完整 endpoint。 |

共享闭包问题：当前 native authority 有 1,878 个路径；retained contract 加自身有 1,934 个路径。58 个退休路径仍留在 contract/部分 hosted consumers，authority 另外新增两个路径。完整差集在 `source-closure-difference.json`。

当前 generator 修复只闭合两个 Python errors 模块的生成漂移。其余五个 agent schema 生成漂移、退休资源消费者、历史来源关系和 native cold 拒绝仍为未闭合项。

## 文件索引

- `manifest.json`：本发布子集的文件长度和 SHA-256，以及验证范围。
- `first-failures.json`：六个原始 run 的 head、attempt、job、首个失败步骤与诊断范围。
- `source-closure-difference.json`：58 个退休路径、旧 pin 和两个新增路径。
- `generator-tests.json` / `generator-tests.log`：叠加前的 8 项通过记录。
- `generator-regeneration.json`：叠加前两个生成入口、9 个不变输出。
- `generator-source-pins.json`：叠加前 generator 修复快照。
- `context-stack-check.json`：干净叠加检查。
- `combined-context-tests.json` / `combined-context-tests.log`：当前实际失败和一项通过。
- `combined-assessment.json`：三项选择、两项初始化阻断、一项通过的明确区分。
- `combined-source-pins.json`：当前五文件候选与未变化的受保护文件。
- 两个 `.patch`：可分别审查的源码修改。
- `original-ci-logs.tar.xz`：9 份原始 decoded UTF-8 job logs、完整原始 run/job metadata、formal 观察记录摘出数据，共 28 个成员。
- `archive-members.json`：压缩归档与每个原始成员的 hash；压缩后已逐成员解码核对。

原始 formal artifact ZIP（220,509 字节，SHA-256 `044ca71cc263eafeace62d2bcea125f0a40f53b83ffe902dfba20b5a0666b2c7`）保留在完整证据目录，不重复放入轻量归档。归档内含它的来源绑定、原生 observer、exec trace 和 bootstrap receipt；这些是只读检查原 CI 的证据，不是本轮 native 执行结果。
