# 对同一批 M3 文件追加 Android 内核执行

[原实验](../../../hia_worker_chain_replay/worker_db96470/README.md) 在 ARM64 指令模拟中停在系统调用之前。本轮用 [retain_images.py](../retain_images.py) 包装未改动并固定摘要的 M3 驱动。先完成原有检查，再按 [pairs.json](../../../hia_worker_chain_replay/worker_db96470/pairs.json) 的顺序保存完整 ELF。第二次生成的两组执行行和第一次完全相同，两个报告只在中断及恢复的 native 和 owner 观察记录摘要上有差别。

| Android 目标 | 单个静态 ELF | 不同文件 | 完整轮数 | 实际进程退出 |
| --- | ---: | ---: | ---: | ---: |
| ARM64，API 36，ADB 记录 USB | 256 字节 | 192 | 2 | 384 |
| x86-64，API 37，连接类型未证实 | 4,096 字节 | 192 | 2 | 384 |

各轮含 12 种选择器、两种次序、四组输入及两种预期答案。故意翻转答案的 96 项应返回 64，另 96 项应返回 65。按原顺序逐项检查。通过 ADB 在唯一就绪目标的独立临时目录写入文件，逐文件核验 SHA-256，赋予所有者读取和执行权限，用 Android shell 逐个运行并记录退出码。之后重新核对文件并确认临时目录已移除。[设备记录](devices.json) 省略设备标识。测试没有安装应用，没有证明 x86-64 目标为实体手机，也没有覆盖应用沙箱、商店签名、局域网发现或 iOS。

## 离线核验

```sh
python3 -I -B check.py
python3 -I -B check.py --originals "$PAIRS"
```

第一条从记录重核 768 个退出码和 14 个拒绝用例。第二条还检查 384 份完整 ELF 的逐项及合并摘要。取得 PAIRS 时沿用原重建命令，将 m3_replay.py 改为同目录下的 retain_images.py，参数保持不变。核验器本身不连接或执行设备程序。
