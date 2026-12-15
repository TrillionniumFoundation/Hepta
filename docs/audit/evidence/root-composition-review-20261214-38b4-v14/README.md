# 当前公共 proof 构造与正常产物推进

观察：2026-12-15T02:31:08Z（America/New_York 当地为 2026-12-14 晚间）。主线回读仍为 Hepta 167e21a8、Runtime 70ff5927；下表的新结果均绑定各自来源。完整产品仍 OPEN。

| 工作 | 实际结果 | 未闭合工作 |
| --- | --- | --- |
| 当前公共 proof 构造 | 71c50 实际 110 次原生调用通过；两次独立构造分别 66.534、65.704 秒，四种产物逐字节相同；12 项来源控制零 skip | 原 95,072,138 字节包的完整运输读回，当前消费者和普通发布 |
| 当前 proof 修复 | 精确承认 core_admission、json_canonical、selfhost 三个实际模块变化；其余 34 模块保持旧比较；scalar/call 改为完整当前机器映像比较 | 不转移旧 proof 语义资格；未取消旧来源检查 |
| 原失败及诊断 | 首次构造保留原 46 calls/39.823 秒失败；完整原 ZIP、197 成员、全部 CAS、37 模块和前后全源由纯数据读取器核对 | 第二次成功的运输读回正在衔接 |
| 后端 exports 正常生成 | 85fe 修复三条正常 exports 生成路径，19 来源控制 PASS；原 11 次 prepare 实际 PASS、63.930 秒，生成 11 个更新文件 | 冻结真实生成树，再进入完整 cold；旧 1,834/2,638 不符原件保留 |
| Extended | 实际 164 作者产物冻结为 d9b90；合入 257 后 25 测试＋2 hosted 调用 PASS；11,228 文件/704,472,110 字节完整树独立复核 | 完整 native/Worker 资格不转移；原件运输继续 |
| Extended 注册 | 44b9 只增加一个 531 字节 registry，原 11,228 项全部不变；指向实际冻结源和 contract/manifest | 未激活生产路径 |
| 构造器消费者来源 | 实际诊断证实当前 NDU package 正常作者 PASS；旧 v99 和 ordinary ConstructorInputs 均拒绝当前端点 | 补齐显式当前来源关系与 proof 消费者，不把旧 1,889 文件声明当作当前 1,913 文件资格 |
| 安装后独立重建 | 原 capsule 整体已核；实际 job 1c21e 正在原 1,830＋3 秒内层预算运行；31/61 公开运输片已核 | 等待该原调用终态；不并发重跑等价门 |
| 已过来源门 | dd537 的 65＋7、discovery 6、v7 8、NDU 14、cold observer 23 均保留原 PASS | 原生完整产品门仍需真实产物 |
| ordinary / Runtime | ordinary 原 1,830 秒 TIMEOUT；Runtime 70ff 完整 Rust PASS，native 原 180 秒 TIMEOUT | 保留失败，按原记录定位，不增大上限掩盖 |
| 平台与总体 | 原 Android 11 程序/868 调用、22 文本和 22 r-xp 映射证据保留 | 全 ABI、手机 App、GPU/NPU、Windows/iOS、统一交付与完整安全证明仍 OPEN |

[当前机器记录](evidence/root-composition-review-20261214-38b4-v14/PROGRESS.json)、[原件与来源索引](evidence/root-composition-review-20261214-38b4-v14/README.md)。本轮代码与原调用：[proof 修复](https://github.com/TrillionniumFoundation/Hepta/commit/71c50a952343a709ffb2aab74631488ebd627a77)、[proof 实际成功](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49445199045)、[exports 修复](https://github.com/TrillionniumFoundation/Hepta/commit/85fe0d59c54c3813f9c774af07c046c852bded25)、[正常 prepare](https://github.com/TrillionniumFoundation/Hepta/actions/runs/49443557641)、[Extended 实源](https://github.com/TrillionniumFoundation/Hepta/commit/d9b90e3c8870e49444d51fbb0b45127ff14a345e)、[显式 registry](https://github.com/TrillionniumFoundation/Hepta/commit/44b9c2a5f26d838431f2839acef9167596cd2fd7)。

原 FAIL、UNKNOWN、SKIP 和未执行阶段保留。未创建每小时任务，未宣称完整目标闭合或已经连续运行 40 小时。源码库存数量不表示重写完成百分比。当前外部执行环境的任务依据原身份继续，已通过的原生阶段没有为运输而重跑。


## 原件边界

终端 JSON 行保持官方日志中的原文字节；它们不是重新生成的原 RESULT 文件。首次 proof 失败的四个 original 数据对象则从日志中的完整 base64 解码，逐一验证长度、SHA-256 和 Git blob。成功构造的完整 95 MB ZIP 另行纯数据读回，不把摘要当作已完成的全包校验。后端 normal prepare 仍仅有官方成功摘要，完整原报告由子任务运输；本记录不提前声称已读回。

所有历史大整数在主审计 JSON 中逐字保留。更新只记录当前实际进展，未合并 main、未激活生产路径、未转移历史资格。
