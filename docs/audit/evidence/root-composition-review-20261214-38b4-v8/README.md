# 当前构造、Extended、ordinary 与 Runtime 根复核 v8

观察：2026-12-14 13:04:39 EST。此目录只发布已实际观察的结果；[PROGRESS.json](PROGRESS.json) 是机器可读快照。上一版为 [cd88a33c](https://github.com/TrillionniumFoundation/Hepta/commit/cd88a33c98b824407d3d4f1a22b997cb81d9f934)。

## 已完成的本轮工作

- NDU 2e364aa1：13 控制通过，原作业 1a74a 的完整报告、205 条调用记录和新旧契约随附。实际构造 96.184 秒，两轮各 8 产品完整比较；开发构造之外的正常 prepare/cold/安装/Worker 仍 OPEN。
- Extended e352/d613：原 144 作者与 39 项源码门通过。原报告、日志、终态和根对全部 407 原件/34 生成物的核对随附。完整压缩原件为 Git blob 8c1cbbf79b1ae9acdafc02300737f0bbd28c659d 所列 archive，成员索引为 e190ded053cb8b149bf8604881b3b169b555f840；三原生 schema 容量缺口继续修复。
- A17-r2 b456：原 117 项通过、自身 368 调用及 17 检查通过；原始失败、修复差异和成功原件均随附。完整 3,960,845 字节报告已正常封装到333e consumer 的 gzip中，根独立解压核 SHA、全部调用元数据及 consumer 的完整逆变换。原消费者检查全部 CAS，根没有自行重放所有 CAS。
- 333e consumer：只改完整 gzip、manifest 和 consumer 一处 pin，三路径全部在实际 2,209 capture 域之外。freeze 通过，原 18 项在观察时运行。后续普通入口保留六完整函数、15 终态条件和 1,830+3 秒，不将 UNBOUND 模板当已运行源码。
- Runtime：315 主线增量三方无冲突合入并保留 c6 自有路径，实际 argparse 证明两个报告默认路径需要修正。1a3d149d 全树 9,495 文件和五改动文件完整回读，未转移此前源码/Rust 资格，也未宣称新 source-map 全部语义通过。

## 原件与边界

所有本目录 JSON、stderr 与 diff 为原完整文本或明确命名的根复核；[PUBLISHED_FILES.json](PUBLISHED_FILES.json) 列出完整字节数、Git blob 与 SHA-256（不包含自身）。失败从未改写为成功，运行中结果不计 PASS。Git 中历史快照及原输入、预算、物理来源与作业身份均保留。完整原生产品、绝对安全、全平台、普遍性能领先和 NDU 宏观净收益均未闭合。

当前消费者完整证据可在 [333e708e](https://github.com/TrillionniumFoundation/Hepta/tree/333e708e00ff2cdd432be8fd9b21e97ef65d4b3c/docs/hia_current_constructor_prepare_evidence) 获取；Runtime 改动见 [1a3d149d](https://github.com/TrillionniumFoundation/hepta-runtime/commit/1a3d149de416313650800902a39f4115205b09b3)。下一步继续实际正常入口接线、schema 原生容量修复和 ordinary 验收；没有创建按小时续研任务。
