# 完整包来源后继 561de993：证据范围

19:08:08 UTC 实际发布的源码提交是 `561de993e1355ba6c104da7d10b0dd5ff6cd3b2d`，直接 parent 是 `457ee5a698558c54891f8e1d9b4ff59f75e41f74`，树为 `1dcb327f5d5f586dceaab795b71502dba7560672`。13 份源码变动包括7修改、6新增；9580个父条目不变，全部9593个文件共610745191字节。发布不包含本目录证据，因此后续证据归档不会改变被验收的生产源码 HEAD。

## 三个不同的执行身份

| 记录 | 真实来源与结果 | 不代表什么 |
|---|---|---|
| final03 原始源码门 | 真实457检出＋固定13输入；当前11、完整历史27、新A64契约9全部通过；随后冻结本地eb83，树与561相同 | 不是在已发布561 HEAD上执行的原生或安装门 |
| 561 新作业源码前置 | 外层原driver记录实际561检出、9593输入验证；新跑38＋9通过，再跑原12＋10＋11来源前置通过 | 不是自动继承final03，也不是A64执行或匹配107证明门 |
| 561 新作业cold | 原60phase、14check、19族original/modified通过；nested95.327909689秒、cleanup0.020208466秒，原180＋3秒限制不变 | 外层196.278760657秒包含独立source admission；安装仍在进行，不能把整个外层说成180秒内完成 |

[真实发布回执](PUBLICATION.json)保留当时 `actual_published_head_tests=pending` 和cold/install false，这些历史值没有用后续结果覆写。新执行由[实际561外层快照](../current-native561/DRIVER_RUNNING_SNAPSHOT.json)、[新cold原件](../current-native561/COLD.json)、[根对完整cold JSON的复核](../current-native561/ROOT_COLD_REPORT_REVIEW.json)单独记录。该根复核读取了完整JSON的阶段、计数、摘要和布尔结果，并逐一匹配1911来源摘要与完整9593当前清单；该次没有再次读取每个phase archive body。

## 固定历史域和当前域

原3735条显式MANIFEST include全部保留，增加12条。原5477文件的完整历史fixture保留；当前物理捕获为5489文件。独审重建七处完整来源关系及trace的第八处关系，逐字核对完整端点、原27方法正文和所有历史pin。原1911原生授权、1910产品身份名字、476构造源、408/495 wheel资源域均保持。

完整9593文件清单保存在 [ALL_SOURCE_FILES.json.gz](ALL_SOURCE_FILES.json.gz)，解压后与原2328960字节、SHA256 `bed5df291019adbf416b81d0de7d08d6199958ce2b959d3289e0386ee694deb1` 完全相同。完整final03 qualifier报告位于 [final03/qualifier-report.json.gz](final03/qualifier-report.json.gz)；其私有路径经过公开投影，原摘要与公开摘要分别登记在 [投影清单](../CHECKPOINT_PACKAGE561_EVIDENCE_PROJECTION.json)，不把公开投影摘要冒充原件摘要。

[自动来源域审计](automatic-domains/REVIEW.json)使用24494字节版本，包含[setuptools规则来源](automatic-domains/RULE_SOURCES.json)；旧24259字节版本缺少provenance键，二者不称为单纯路径投影。固定setuptools78.1.1模型选择5763个Git输入，固定stage为5477，差集包含289个自动测试输入及三个只在stage中的文件。这是静态规则模型，没有执行setup、构建sdist或导入生产源码。一个被显式MANIFEST漏登记的测试会由默认glob自动收录，故不声称六项都已观测为最终归档缺失。

## 原失败和unknown保留

原真实457上的27方法是26PASS/1FAIL；已有正文和日志保留在 [包前置记录](../package-preflight457/ORIGINAL27_REPORT.json)。final01的fixture不全、final02在继承umask0077下的mode负控失败、author05未知启动及其future fence均保留；[执行身份](final03/execution-identities.json)记录准确终态或unknown，81份完整私有原件的[清单](PRIVATE_PRESERVATION_MANIFEST.json)另存。该清单的发布不声称本次报告编写已完整读回全部81个archive body。

final03选择新子进程umask0022，未改原测试。其独立文件重现实验显示0077下创建0600后chmod0600没有变化，0022下创建0644后chmod0600有变化；已删除的失败测试临时文件没有被追溯stat，也不据新实验改写旧失败结果。根首次完整源码审查后的日志ID解析失败也[单列保留](ROOT_INITIAL_LOG_ID_PARSER_FAILURE.json)，随后修正解析器读取同一批原日志；没有重跑或重写原测试结果。

## 仍然开放的资格

实际561整安装、独立匹配107证明门、R22独立69组件授权、已安装Worker/MCP/fresh Agent闭环及跨平台交付都需各自原验收。cold通过不关闭这些门；普通stage29发行也不会为development-only的UNPACK transaction `.S`授权。GitHub runtime413顶层Rust CI的成功同样不授予独立25f32/2cf的Python来源门、原300秒archive gate或原生产品资格。
