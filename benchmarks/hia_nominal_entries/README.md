# 原生记录和枚举重放

固定 [d8a85d2](https://github.com/TrillionniumFoundation/Hepta/commit/d8a85d26b0231fa1acf13e3e53798c2fcdf53d1f) 的 397 个 Git 跟踪 HIA 输入。验收入口和限制见[源码说明](https://github.com/TrillionniumFoundation/Hepta/blob/d8a85d26b0231fa1acf13e3e53798c2fcdf53d1f/docs/HIA_NOMINAL_IMPORT.md)。

- 上一版本的 395 个文件源摘要、输出大小和字节摘要逐一相符。新增的两个 HIA 前端也按完整源文件汇编。
- 395 个输入无需宿主语义转换，使用九个角色的本机入口。三个复合程序原样交给独立记录或枚举入口。剩余 `cooperative_task`、`composite_v2` 仍用宿主产生原始 Core，再交 W4。
- 两台 Linux x86-64 主机对同一组生产者和清单分别执行重放，得到一致的 inventory.json。6 个对象有动态对照，455 次返回与 51 次预期陷阱吻合。该数字包含两个仍用宿主的程序，也包含独立队列样例。验证对象时宿主负责链接和参考解释。
- 第二台机器的源码冷构建耗时 78.997 秒，11 个外层检查和 5,173 个内层检查全部通过。同版分别通过 96 项和 92 项有重叠的回归测试。第一台机器的 92 项测试有 91 项通过，源码冷重建触及 180 秒限制，独立 Python 3.13 复跑同样超时。没有放宽时间或进程约束。两机重放复用了成功冷构建的清单，不能据此宣称两机冷构建同时通过。
- 9 条 Lean 引理覆盖显式模型中的字段掩码、绑定表和分支处置。未证明整条翻译链、机器执行或全局性能。

在本目录运行 `python3 -IB check.py` 复查已保存身份与结果。独立重建使用 `bash rebuild.sh "$CLEAN_HEPTA" "$ABSOLUTE_PYTHON" "$NEW_PRIVATE_DIRECTORY"`。需要带 GNU 工具和项目测试依赖的 Linux x86-64 环境。保留相邻的 hia_large_buffer 和 hia_replay_v2 目录，以便核对前代清单与参考驱动。
