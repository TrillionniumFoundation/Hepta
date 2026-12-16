# 1919 同源普通构造与导出：待实际 fresh 原件绑定

## 当前来源与唯一前置

最终 package 来源为 `352d4edc034859c31fc18eb33c47b36e7d79ee65`，树 `6af70ab8737fd0326fb34ca4b0a5728c84902939`，11,465 文件、727,659,582 字节。该来源只新增正常 package 的三个真实产物；其正常生成与 8 个全源控制原件由独立 package 证据保管。

本来源自己的 fresh61 + normal11 已唯一启动：runner `e0897541ffd0c249ca58eb639d6e10d36ef39561`，run `49846639333`、job `153594356112`、attempt 1。此稿编写时尚未取得其终态原件，因此所有构造输入结果、根 locator 和压包身份槽均未绑定。未创建构造分支，未运行此观察器或产品。

## 实际消费者与保留边界

普通构造继续调用固定的 `tools.hia_native_cold_construct`，随后调用 `tools.hia_native_cold_export`。三个实际 downstream driver 与已公开的最终来源逐字相同。完整 build-plan 保留原 7 阶段、5,049 节点、77 个 publication、53 个 flags=1 安装资产。没有将实验 audit-build 转成正常 COMPONENT_PRODUCTION，也没有执行链接输出。

原 2,353 字节执行块只更新两处 authority 计数 1914→1919。17 个旧函数逐字不变；原异常、finally 与退出尾段完整 2,544 字节不变。直接前驱执行块摘要已改为本稿实际逆回的 `3b47f1d` 块，祖先来源全文仍保留。

预算保持：construct 外层 480 秒、原内部 native 180 秒与 cleanup 3 秒、原内部 observer 360 秒、packer 30 秒；export 外层 180 秒、两个 mode 各 60 秒。工作流仍为原 Ubuntu/CPython/依赖/strace，job 30 分钟、调用 step 15 分钟。失败时 always 上传完整目录和隐藏文件。

## 原件准入

只有当前 fresh 任务自身 PASS、same HEAD、两份 changed lists 为空、完整 before/after 字节树相同、61 次实际调用及 11 次正常调用的原 streams/回执全部读回后，才填写输入槽。

原 artifact 的全部成员、CRC、SHA、Git identity 与清单均须完整核对。旧 7 根仅作为公开历史 bootstrap 输入；新 owner/driver 的完整实际派生和 helper_source_head 必须来自当前 fresh 执行。保留 12 个 locator 的完整可逆重定位，所有非路径字段保持原字节关系。压包分片数量按实际尺寸绑定。

新增原件数据 reader 同时检查原 fresh 完整物理前后图与 normal 完整物理图。三处已确认幂等 writer 只允许原定义的 mtime/ctime 变化，inode、mode、size、nlink、完整内容和固定 writer 身份不变；未放宽其它来源。它不将原机器 inode 当成本次机器身份。独立 6 项数据控制只验证该 reader 对真实旧 normal 原件及五类数据扰动的判断，不构成 fresh 资格。

本次 construct checkout 另外在原同一次文件读取中捕获全部物理身份，最终经原 finally 逐项比对；本阶段不允许 writer 例外或其它来源变化。

## 仍然开放

本稿没有全冷、安装、Worker 部署或新 compiler 资格。没有重跑此前任务，没有执行此前被拒绝的 installed fixture。构造与导出即使成功，也只形成当前来源的构造/导出证据；冷链和后续消费者保持各自完整准入。
