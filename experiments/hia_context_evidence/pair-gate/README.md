# 从清单摘要相符到核验清单本身

原配对 [Hepta 1f4cca1](https://github.com/TrillionniumFoundation/Hepta/tree/1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636) 和 [Runtime 4f8d507](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4f8d5074cc7b09077d7af773b503c0551101e7d5) 通过了目录、文档及默认工作进程的观察。两台 Linux 的冷重放却在 `validate_contract` 拒绝。前端代码已经存在，但清单中的 2105 个成员漏掉了 `tools/hia_plan_text.py`。只检查这份旧清单本身的摘要无法发现差异。

[Hepta 0785eef](https://github.com/TrillionniumFoundation/Hepta/commit/0785eef9cebb818efdf88cfb31617acaeb839466) 重新生成支持清单，并核对发布清单与工具原文。[Runtime db1cf3d](https://github.com/TrillionniumFoundation/hepta-runtime/commit/db1cf3d4cb3275e2e717a84744e1317fec32dfd9) 在隔离的 Git 字节检查阶段独立列出动态源码目录的成员，核对全部声明成员的内容摘要。源代码检查不导入被检查的 Hepta。单独指定的默认工作进程观察仍会运行该工作进程。目录的 12 个操作和后端身份相同，工作进程身份随清单更新。旧版本和新版本的回执分别保存在 before.json 和 after.json。

将 OLD 和 FIX 设置为以上两版 Hepta 的干净检出。使用下列命令再次核对清单、判定、两次实际观察与 [MCP 对照](../general-stdio) 的一致性。

```sh
set -eo pipefail
python3 -I -B -S check.py "$OLD" "$FIX" | cmp - observed.json
```

在两份相应 Runtime 检出中，用下列命令重新采集。每次都将 HEPTA 设为配对版本。开发入口的 session.py 仅在新版采集为 session.json。其 19 次请求对应的输出与原实验除了 Hepta 版本外逐字节一致。

```sh
python3 -I -B scripts/check_hia_source_pair.py --capacity-v97-m3 --hepta-root "$HEPTA" --observe-default-worker
python3 -I -B experiments/hia_plan_mcp/session.py "$HEPTA"
python3 -I -S -B experiments/hia_plan_mcp/admission.py "$HEPTA"
```

明确区分清单验证、冷重放和 MCP 资格。本机 CPython 3.12 的两次并行测试及单跑都在冷嵌套阶段触及 180 秒上限。换系统 CPython 3.13 再单跑也超时。对应四次观察为 180.536、180.936、180.413、180.788 秒。并行首轮含 35 项，另外三轮含新增回归共 36 项。每轮只有冷重放用例失败。未放宽超时。两台独立 Linux 主机用 CPython 3.14 在原上限内通过了全部 11 项冷重放检查，耗时 78.410、69.766 秒。仅凭这些结果无法判定本机慢的原因。
