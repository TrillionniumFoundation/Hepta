# 统一 v97 的冷启动与十组实际 MCP 验收

[Hepta 9628db1](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a) 与 [Runtime dab7c2f](https://github.com/TrillionniumFoundation/hepta-runtime/tree/dab7c2f4d615133fbb17995a52e2c8f86f85060f) 使用同一份 12 工具目录。两端重新绑定了语言登记表、自举支持清单、Worker 和后端摘要。两台 Linux x86-64 开发主机均在原始、干净的 Git 树运行。各自产生独立的编译器安装、日志和 Rust 可执行文件。A 使用 release，B 使用 dev。B 的第一次离线构建因缺少 icu_segmenter 2.4.0 退出 101，随后用相同 Cargo.lock 构建成功。两次构建均未替换安装服务。

| 开发配置 | 每台 Worker 检查 | 每台 MCP 调用 | 每台 MCP 检查 | 每台离线 CLI 拒绝 | A 秒 | B 秒 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M0 | 15 | 106 | 19 | 0 | 249.90 | 212.17 |
| M0 Core | 17 | 109 | 23 | 0 | 470.85 | 440.63 |
| M3 | 16 | 106 | 21 | 9 | 304.12 | 288.40 |
| M3 Core | 18 | 109 | 26 | 11 | 393.24 | 386.33 |
| M3 JSON/Core | 19 | 155 | 30 | 13 | 526.03 | 507.92 |

每台冷回放通过 11 项检查，耗时 75.20 和 71.87 秒。每条完整代际链有 19 个阶段、175 次原生调用、3 次代际迁移。安装检查分别在三种 M3 配置下安排一次受控中断，都完成原作业回收且无清单发布。随后在各自的新目录生成清单。全编译器输入有 126 个函数、1,520 个块、8,057 条 Core 操作，规范字节 1,170,912。两份对象在十组中均逐字节摘要一致，分别为 7,496 和 629,272 字节。MCP 没有调用产出对象。

每台主机的两路 M0 与三路 M3 进程通过单调时钟确认共同重叠 230.34 和 59.80 秒。各程序持有自己的测试环境、Rust 进程和三段传输会话，共 300 个受管作业取得成功终态。时间是整组 MCP 观察过程耗时，包含并发时的等待。不能据此估计对象性能。单一常驻进程的并发另见[原始压力测试](../single-runtime)，两组失败单独保留。

## 复核

本目录执行 `python3 -I -B check.py` 即可离线校验公开摘要。提取程序还检查原始对象和回执、身份、拒绝路径、受控中断清理与单个作业终态。公开材料不含测试主机目录、私有凭据或未经处理的作业载荷。

新实验需在自有 Linux 环境准备空的 0700 目录，变量 ROOT 指向该绝对路径，分别将以上两个精确提交检出到 Hepta 和 hepta-runtime 子目录。先运行配对检查与构建。使用 CPython 3.14、Cargo 1.95.0、jsonschema 4.26 及项目声明的原生依赖。A 的构建使用以下命令。B 使用 target 作为 CARGO_TARGET_DIR，改用 cargo build --locked --bin hepta-runtime 和 dev 参数。

```sh
set -eu
python3.14 -I -B "$ROOT/hepta-runtime/scripts/check_hia_source_pair.py" --capacity-v97-m3 \
  --hepta-root "$ROOT/Hepta" --observe-default-worker > "$ROOT/source-pair.log"
(cd "$ROOT/hepta-runtime" && CARGO_TARGET_DIR="$ROOT/target-release" cargo build --locked --release --bins --examples)
python3.14 -I -B replay_installations.py "$ROOT" generation
python3.14 -I -B replay_installations.py "$ROOT" module
```

仅在获准启动临时本地 SSH 夹具的独立开发主机运行下方命令。以新建二进制的准确摘要设置 PIN。两个进程的输出含各资格验证进程启动前和退出后的单调时钟。对照记录时不能复用既有结果名。

```sh
python3.14 -I -B transport.py --cohort m0 --private-local-root "$ROOT" --build release \
  --binary-sha256 "$PIN" --allow-private-local-sshd > "$ROOT/m0-trace" &
first=$!
python3.14 -I -B transport.py --cohort m3 --private-local-root "$ROOT" --build release \
  --binary-sha256 "$PIN" --allow-private-local-sshd > "$ROOT/m3-trace"
wait "$first"
python3.14 -I -B extract_module.py "$ROOT" --build release --transport "$ROOT"/transport-m0-{0,1}
python3.14 -I -B extract.py "$ROOT" --build release --transport "$ROOT"/transport-m3-{0,1,2}
```

记录中的时间、安装摘要和作业标识只能属于原实验。该版本通过的是开发环境中生成对象的路径。生产服务、完整脱离宿主和全程序正确性均未由此证明。
