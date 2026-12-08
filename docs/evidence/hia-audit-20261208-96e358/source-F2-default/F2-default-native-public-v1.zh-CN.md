# F2 默认原生发行：完整原协议验收通过

## 结论与身份

实际 F2 的默认原生发行门禁已完整通过。两种公开配置分别执行了真正的原生构建、安装、安装校验、安装后重建、wheel 构造、真实 pip 安装和原 7 项 CLI 对照；两次得到的完整 wheel 字节一致。本结果只绑定下列实际提交，不自动转移给后续源码修复或派生发行身份。

| 项目 | 实际值 |
|---|---|
| Hepta 提交 | `4ef0a2d360187b0ff05ed23257e071ff2ee25305` |
| 完整树 | `094e7bd9a8a12a75df110fc4195bd55a16bc3371` |
| 唯一父提交 | `e8be82adc12824b0193fb544a5d74f2df086263f` |
| 原工作流 | `.github/workflows/hia-native-default-install.yml` |
| 执行主机 | `ai395`，Linux x86-64 operator 环境 |
| 实际 Python | 3.12.14，Clang 22.1.3 构建 |
| 原固定依赖 | setuptools 78.1.1、wheel 0.46.3、jsonschema 4.26.0 |
| 原作业总预算 | 21,600 秒；产品接受条件没有借用 supervisor 的额外收束时间 |
| 实际完整耗时 | 5,063.933211892843 秒，约 84 分 24 秒 |
| 权威作业 | `1a256f9861c-e37d-1d8ee`，succeeded / exit 0，完整输出持久化，无超时或截断 |
| 来源域 | 9,324 个文件，600,281,253 字节 |

原四个 `run` 脚本逐字保持，在同一个总预算中实际执行。固定 pip 命令使用已核验的离线 wheel；GitHub checkout、setup-python、upload-artifact 由 operator 私有准备和持久证据交接承担。因此 `github_actions_execution=false`，没有冒充 GitHub run ID。

## 两种配置与冷启动的准确关系

原命令为：

```bash
python -B tools/qualify_hia_native_default_distribution.py \
  --source <exact-F2> --output <new-private-output> \
  --build-default --reuse-cold-for-false
```

省略配置调用和显式 `hia.reference-wheel=false` 调用各执行一次真实原生构建，reference 构建调用数为 0。第一种配置执行了本次独立的新冷启动；第二种配置按原 `--reuse-cold-for-false` 契约重新准入并复用同一次冷启动。两次构建不能记为两次 fresh cold，也没有借用先前 formal 或其他 campaign 的冷启动结果。

新冷报告为 263,543 字节，SHA256 `ec5377656725f023cb329e133a637aec4724c78a1890fd166a798e8dde2a7937`。其完整来源包含 1,911 个原生输入、347,338,825 字节；60 个阶段、19 个资格族各两种编译器变体，以及 14 项原检查均保持原分母并通过。B1、B2、B3 同为 645,560 字节，SHA256 `0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2`。

内层 cold 的原 180 秒和 3 秒 cleanup 没有改变。外层 distribution bootstrap/cold 原为 360 秒，属于另一层预算。后续各模式保持原八阶段声明，其中 cold 阶段作为同次已准入结果不重复执行，实际执行七阶段；ordinary-release / installed-rebuild 各 1,830 秒、wheel 3,600 秒等原限额均保留。

| 验收域 | 省略配置 | 显式 false |
|---|---:|---:|
| 真正的 native builder 调用 | 1 | 1 |
| 新冷启动 | 1 | 0；重新准入同一次 |
| 原生发行成员 | 369 | 369 |
| wheel 归档条目 | 373 | 373 |
| pip 安装后条目 | 376 | 376 |
| 原 CLI 对照 | 7 | 7 |
| 实际 ordinary / installed CLI 调用 | 14 | 14 |

369、373、376 是不同层次的成员计数，不能混为一份测试分母，也不能把 369 个发行成员称为 369 项独立 CLI 测试。总计 14 组 CLI 对照、28 次实际 CLI 调用；help、version、capabilities、catalog、bad-command、check-assembly、import-assembly 的原 stdout、stderr 和执行 trace 均完整读回，ordinary 与 installed 输出逐字相等。bad-command 的预期退出码 2 被保留，其他原用例退出码为 0。

两份 wheel 均为 **316,129,396 字节**，SHA256 **`2bc4075f9803c7f3fe9d207ebb4acb5c54fa7348285a324a1503a1b0c14e38fd`**。安装后重建一致性、全部发行成员校验和 source/input 末端复读均通过。这里实际运行的是原 PEP517 backend 的公开 `build_wheel` 钩子和真实 pip 安装，不扩大为另行测试了 `pip wheel` 前端的构建隔离策略。

## 完整来源与证据复核

源码前后两份完整清单逐字相同，均为 2,755,863 字节，SHA256 `b9405e936659e5ae7817db0fca81c1ea757f8732d8dc456d50be7139e3531470`。独立复核重新计算了完整 Git tree、原始 commit SHA 和唯一父提交，并核对全部 9,324 个 staged path / mode / blob 与清单一致。原私有准备按工作流将普通文件设为 0400、可执行文件设为 0500、目录设为 0700；与原输入的逐项差异正好为这项既定权限变换。

原 raw index 前后字节确实不同；该观察完整保留。接受依据仍是预先规定的完整 staged identity、提交、树和全部源码字节 / 权限一致，没有把 raw index 缓存字节相等临时提升为新的门禁。四个阶段及两次外层收束的六份 owner 结果均实际观察到内核 `ECHILD`，没有残留后代，没有强制清理存活子进程。

完整只读证据包包含 135 份原件，加 1 份清单，共 136 个归档成员。压包 2,292,888 字节，SHA256 `508b606e0a547f71700b89d29e572625391f4d09cf123cea1c81f3825a329fb1`；全部成员的完整字节、SHA256 和 mode 均独立复核。包内保留两种 distribution、两种 pip / CLI gate、最终双配置比较、冷启动报告、两份完整源码清单、原始 commit / index / staged、四个脚本及全部日志和 CLI 原始双流 / trace。316 MB 的实际 wheel 和产品二进制未复制进这个小证据包，其完整字节哈希来自原实际执行协议的读取与校验。

| 关键原件 | 字节数 | SHA256 |
|---|---:|---|
| 外层 RESULT | 17,688 | `12e83ddae5f38fad54ccca3835167eed570749f8540ec04fb59e53973391fcc6` |
| 原最终双配置比较 | 505,826 | `386c9fccb9092dc66a1dd1d182461879ea2c9ed53e135b1dd28d80ea77ec54b0` |
| 省略配置 distribution | 76,870 | `3e048e68a7633f6dbcd01fb818d3245ddc0802242408e3455fb198eb27e45449` |
| false 配置 distribution | 77,080 | `f3f1e51e82b0213b3b18ea61906b0be12532d285d5a028781d51da243d544531` |
| 省略配置 pip / CLI gate | 215,140 | `ef2669cb84f4415293b120bd29447ad8740e0a93d4e5147dd6b1a10e8cb01fba` |
| false 配置 pip / CLI gate | 215,255 | `aad696893b18af2c8a8c36292e83eb465bfea95aa310c4248713594a5f55307e` |

此前固定依赖未齐的准备失败，以及 nested-alternate 的原 stderr，均保留；没有把准备失败回填成成功，也没有据 stderr 文本单独虚构产品失败。独立读核初稿曾错误附加 `execveat=0` 断言，现已按原 capture 协议核实际 trace：28 次入口 execve 与 16 次被记录的 execveat；该读核修正没有重跑或放宽产品门禁，初稿和修正记录均保留。

## 资格边界

本次关闭的是实际 F2 的默认原生构建 / 发行 / 安装有限门禁。它没有赋予通用执行权限，没有证明全部语言语义或绝对安全，没有把 Worker / 业务全栈、Runtime 长 campaign、其他操作系统和手机设备列为通过；也没有证明任何优化能普遍超越 C++ 或 Rust。后继 S4 / F4 的来源、原生派生和集成门禁须绑定其真实身份单独验收。
