# 归档清单与配置投影的真实原文联测

11 份固定 HIA 原件，95 次调用，13 对跨组件请求和应答。测试按输入语义核对 12 个成功终态，覆盖 7 条新增路径。61 个中间交接、10 个依赖、5 个控制及 7 个坏帧拒绝不计新增。

- 506 读取 502 的清单，经 517 解析 4 个普通条目和完整的 256 条分片坐标。504 再次调用 502 和 517 处理版本为 2 的引用。核对表格所有数值和顺序，随后令前缀 `ab` 选择第 171 号分片并确认坐标、返回和释放次序。64 字节标记是双方同时提供的固定文本，仅用于比较。没有计算、验证或推断真实归档摘要。
- 518 检查两种 UTF-8 长度的目录标签和两组不同坐标，从初始到返回再到释放。以上涉及名称、元数据、读写长度、描述符的应答全在工作缓冲合成，真实目录和文件始终未参与。
- 472、487 的版本 2 和 3 参数契约为 `{}`，615 仅算依赖。后续 HIA 请求及回读的配置数据非空。472 经 489 将含文本、根标签和空主机表的对象投影为明确的空列表和 false 标志。487 经 616 投影两种不同长度、数值和文字的单行记录。只覆盖 472 的空列表分支，未测有实际条目的分支。309 的摘要入口独立读取有字段的类型化配置，验证空主机表的 JSON 格式，再以校验入口检查相应提示。这里没有安装或使用任何实际配置。
- [原始用例](cases.mjs) 的预期结构沿用 [字段](../hia_runtime_fields/samples.py)、[数值投影](../hia_runtime_projections/samples.py) 与[清单格式](../hia_runtime_lexical_metadata/samples.py)。所有系统状态仅是内存字节。无服务、资源访问、设备、网络或外部回调承诺。

## 重放

按[上一组](../hia_runtime_state_links)准备可信 Hepta 检出 H、[Runtime](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b) 检出 R 和目录 B、T、X、Y、S。S 为状态传递的工作目录。W 是新的私有目录。

~~~bash
D="$H/experiments/hia_runtime_archive_profiles"
bash "$D/run.sh" "$R"
bash "$D/run.sh" "$R" "$B" "$T" "$X" "$Y" "$S" "$W"
~~~

首个调用只核对原件、记录、字节和摘要。完整命令使用 Linux x86-64、4 KiB 页、Python 3.12、libseccomp 和 GNU binutils。继承 [large.py](../hia_runtime_large_arrays/large.py) 的原生限制，每例 300 万解释步、5 秒 CPU、25 秒墙钟、384 MiB 地址空间。测试解释器和主机分别重建工作区，最大为 309 的 256 MiB，主机运行另需内存。记录数组以共享片段压缩零区与重复区域，Linux 仍逐字节核对实际回读。每轮 4,551,142 个 VM 步、1,063,484,802 字节含帧头及标记。每轮两次组装、两轮结果一致、六个变更负控及前序清单全部通过才输出 W/result。预计剩余 297 降到 290，含 193 个有可读字节的入口和 97 个其他 ABI。

本地 Python 3.14 及已有同摘要种子、调度器的热启动复验每轮约 17 秒，events.jsonl 共 78,431 字节，SHA-256 为 1528fce9c9bee9616aea7d276af9359980687d6e13bc2e179204606aea1dda91。冷启动和累计复验需上列完整命令。

可选 Node.js 20 以上预检只使用固定测试解释器，P 为空目录。解释器副本只为已审阅的原始入口增加定长稀疏缓冲等能力。此步骤不计入原生。

~~~bash
cp "$R/experiments/hia_arm64_portable_inputs/core8.mjs" "$P/core8.mjs"
(cd "$P" && patch -p1 --fuzz=0 < "$D/core8.patch")
node "$D/check.mjs" "$R" "$P/core8.mjs"
~~~
