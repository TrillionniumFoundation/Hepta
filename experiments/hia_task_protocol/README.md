# 从原始任务协议生成 Core 辅助函数

[helper.hepta](helper.hepta) 是独立 HIA v9 程序。输入 JSON 包含 document、op、serial 三个字段。document 是完整 composite v1 或 v2 文档。op 取 start、poll、cancel、join 或 close。serial 是当前已分配内部名的数量，以无前导零的十进制字符串传入。输出包含更新后的整数 serial 和具有规范键序的 helper 函数。完整文档和请求合计上限 128 KiB。

程序从声明解析任务、状态、枚举、轮询和取消签名及效果。不要求输入宿主对象、扁平描述或既有 Core。状态必须是两字段泛型记录，依次持有 buffer 或 chain 和整数。结果为整数。轮询返回泛型二分枚举 pending 与 ready，每个分支含一个字段，分支顺序影响槽位和判别值。内部名总量上限 8192。独立模式只检验需要的声明和签名，不验证业务函数体、完整声明集合或外部提供的起始编号。不要单独把此输出作为准入结果。

在 Linux x86-64 上，ROOT 为[固定检出](https://github.com/TrillionniumFoundation/Hepta/tree/13127fddfeb53bae9c595f2df8f5b1cc92237fd9)，EXP 为含本目录的 experiments，ALL 为[此前自举的 hia-all](../hia_native_pipeline) 或同字节发码器。使用独立可执行工作目录和受信任工具。

~~~sh
set -euo pipefail
D="$EXP/hia_task_protocol"
W=$(mktemp -d)
"$ALL" < "$D/helper.hepta" > "$W/helper"
chmod 500 "$W/helper"
python3 -IB "$D/check.py" "$ROOT" "$W/helper" | cmp - "$D/report.json"
python3 -IB "$D/generate.py" "$ROOT" "$EXP/hia_composite_native/author.py" | cmp - "$D/helper.hepta"
~~~

最后两步用 Python 作参考对照和可选源码再生成。它们不参与 HIA 程序执行。[实测记录](report.json)覆盖两个原始样本的十个完整辅助函数，逐个核对首用序号和内部图。另有偏移、编号边界、轮询和取消改名、效果变化及枚举翻转，共 60 个接受、54 种不同图与 42 个拒绝。拒绝必须退出非零且无输出。未测试执行任务调度或跨设备迁移。
