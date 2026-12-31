# 合成文字数据的记录编码和取回

使用[固定 Runtime 原文](https://github.com/TrillionniumFoundation/hepta-runtime/tree/398ab992e334d2971b754953bdcc699c91c85d6b/hia/native)处理[合成颜色数据](records.json)。只检验内存中的记录格式和数据往返。所有标识都是由测试标签生成的文本，协议里的文件名和工具名不解析、不访问、不调用。没有外部服务、真实记录、任务执行或写入。

## 数据链

1. 275 binary_codec.hepta 先以操作 7 编码三个非空 JSON 正文。UTF-8 长度除以三的余数分别为 1、2、0，覆盖三种 Base64 尾部。字段均使用刚得到的编码字节。
2. 512 request_record_validation.hepta 处理 HRRCQ001，只接受预期次序、标记、位置和长度的三个内存回调。第一步的 HRSTQ001 送往 517 request_storage_json.hepta，检查六个字段描述、时间、计数和整个 HRSTJ001 正文。
3. 后两步将 512 实际产生的 HRCODEC1 分别送回 275，用其现有操作 10 取回字节、操作 2 核对普通 SHA-256 摘要。把检查过的实际回包写入对应工作区并续算。独立判据使用标准 Base64、SHA-256 及 JSON 库。
4. 仅当最终 HRRCV001 包含正确元数据、原始完整非空正文并能重新读取 JSON，才将 512 计为正例。单独核对无正文的 unknown 状态、头部容量不足、工作区少一个字节及帧截断。不为中间交接、275 和 517 或同源历史副本加分。

## 解释记录

[固定 V8 记录](portable.json)两轮一致。每轮 30 次，包括 3 次正例、10 次交接、13 次依赖、1 次控制和 3 次拒绝。预计 VM 每轮 983,206 步，双向各传 86,052,370 字节。解释结果不折算成原生执行。

可选使用 Node.js 20 以上版本复测。H 为包含本目录的受信 Hepta，R 为 Runtime 398ab992e334d2971b754953bdcc699c91c85d6b。补丁写入新目录，只在核对摘要后导入新解释器。三个固定原件的借用仅允许一次受限复制后结束。

~~~bash
set -euo pipefail
umask 077
D="$H/experiments/hia_runtime_storage_codec"
T=$(mktemp -d)
patch --batch --fuzz=0 -o "$T/core8.mjs" "$R/experiments/hia_arm64_portable_inputs/core8.mjs" < "$D/core8.patch"
node "$D/check.mjs" "$R" "$T/core8.mjs"
~~~

## 一次复验五批

在受信 Ubuntu 24.04 x86-64 上使用[冷启动重放](../hia_runtime_linux_replay)留下的 B。T 须在可执行的私有文件系统上，suite 子目录尚不存在。第一条命令只作布局预检，可在冷启动前执行。

~~~bash
D="$H/experiments/hia_runtime_storage_codec"
bash "$D/suite.sh" "$R"
bash "$D/suite.sh" "$R" "$B" "$T/suite"
~~~

[五批入口](suite.sh)顺序运行[分页](../hia_runtime_text_pages)、[行编码](../hia_runtime_row_codec)、[记录回读](../hia_runtime_record_view)、[静态目录](../hia_runtime_catalog_readback)和本批。共 225 次调用每轮，其中 77 次正例，涉及 10 个新增路径。两轮原生与 VM 的实际回执必须一致。保留各子目录的 events-1.jsonl、events-2.jsonl 和 result 即可重查。预期剩余数为 334 → 331 → 329 → 326 → 325 → 324。只有各批通过且留存实际回执才可计入。全部用例仍只涉及合成内存输入。

## 只复验本批

P、C、V、A 分别为前四个增量保留的工作目录。

~~~bash
python3.12 -IB "$D/record_replay.py"
bash "$D/run.sh" "$R" "$B" "$P" "$C" "$V" "$A" "$T/storage"
S="$T/storage"
python3.12 -IB "$D/merge.py" "$R" "$B" "$P" "$C" "$V" "$A" "$S/events-1.jsonl" "$S/events-2.jsonl" "$T/reviewed"
diff -r "$S/result" "$T/reviewed"
~~~

[布局判据](storage.py)单独运行时以独立构造的请求检查每份输入输出和已知初始态，不重建后续工作区。实际重放每轮对三个原件各装配两次，核对 Core、机器码和 ABI，以[受限调用器](../hia_runtime_large_arrays/large.py)逐字节对照 VM 与 Linux 结果。接续回调来自实际工作区，并检查每次接续前后的工作区摘要。单例 VM 300 万步，原生子进程 CPU 5 秒、墙钟 25 秒、地址空间 384 MiB。[合账](merge.py)复核五批历史实测和本批两轮回执，要求六项错误记录对照均被拒绝。没有验证真实记录的来源、持久性或业务操作。
