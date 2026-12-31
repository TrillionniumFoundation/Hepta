# Core 作者闭集修复与原始资格产物

## 已发布的修复

Core 新提交为 `a323ea9b3d5ecbb4aa904b5a147e1d6c1f20b239`，树 `c245ccb8249ba4fb4f6fc49593af4b07e55dac29`，唯一父提交为 `a84635314c9b3514eb50dab9bb1456e569083fcc`。完整 7,303 个文件、296,144,282 字节已独立重算。

原 source 作业 53018607847 / 164165931877 实际执行 1,940 项测试，4 FAIL、5 ERROR。共同原因是刷新器的作者闭集漏掉 CI 已有的 core_admission_result。原 896,096 字节日志完整保留。

修复增加唯一作者和完整非空生成物的重放约束，保留原作者顺序和所有拒绝检查，新增四项自然控制。三份手写文件之外，官方 SUPPORT writer 只改变这三份输入的摘要。实际严格 CPython 3.14.10 下，官方诊断 writer 输出与原 C 逐字节相同、SUPPORT writer/check 通过，原 54 项加新增 4 项共 58 项通过（测试日志 3.781 秒，含准备/归档全过程 17.156 秒）。两原进程预算均为 180 秒加 3 秒清理；此数值不移作完整 source 门的预算。

本目录保存候选的完整 28 份小原件、原运行器及输入、实际原 Git commit 字节、完整源文件清单和根审查。完整 1,944 项 source 门及新组合的冷启动、formal、安装、Worker 和消费者资格继续按实际新提交执行；58 项通过不代替这些检查。

## 原 C 的 formal 与模块 MCP

原 C 为 `a84635314c9b3514eb50dab9bb1456e569083fcc`。GitHub formal 53018607908 的六个原作业，以及模块 MCP 53018607891 均实际成功。7 个原 ZIP 合计 227,009,534 字节、13,992 个成员已完整读取；ZIP 摘要与每个成员的 CRC 和 SHA256 均核对。formal 报告的源摘要逐项对照原 C 清单，原 60 秒 kernel/完整 case 预算保留。

`ARTIFACT_INDEX.json` 列出全部原 artifact 身份、完整 member 清单和 report 原文记录。*.json.gz.base64 是无损压缩记录，包含清单及所选 report.json 的精确原文字节，不冒充整个 ZIP 的持久副本。完整 formal scope 和未证明项仍在原 report 内；这些结果仍属于原 C。

原 cross-host CI 的 Runtime 固定版本是 `39a230c0a6db3e6beb67bfb8ac4a153d3ba7a1d5`，24 项实际通过的日志保留，不计作新 Core/Runtime 配对资格。

## 其他执行线

Android SDK34 的明确 XML-tree 格式适配保留原完整 manifest 语义检查，原 36 项加新增 16 项共 52 项实际通过。旧尝试生成 A APK 后在格式解析处失败、B 未执行的原记录保留；后继两 APK 构建与设备执行另行观察，当前不据此宣称 Android 安装恢复已闭合。

Mac 新私有依赖前件实际通过：Python 3.14.3 对应原 macOS 工作流 3.14 范围，四个固定包均匹配。新 65 项产品控制等待同一新 Runtime 身份；依赖准备不替代产品控制。

Runtime 正由真实已发布 R0aa 基础投影新 C2 身份，运行原全部官方 writers 及 119 + 195 项控制。新 R2 发布及完整安装/Worker/恢复仍需独立实际结果。
