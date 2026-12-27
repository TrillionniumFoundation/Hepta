# 加入排队撤回后重新检查 v97 工具链

固定 [Hepta 9628db1](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a) 和 [hepta-runtime 4334fd2](https://github.com/TrillionniumFoundation/hepta-runtime/tree/4334fd2a23041b5e565cfdca1a8bd82b140b857b)。两台 Linux 主机复用[原安装和 Worker 收据](../unified)，从新提交的干净树构建新的本地 Runtime，重跑源码配对、正式 MCP 和命令行拒绝用例。之前的 526 项 Worker 请求与两次冷构建只作为依据，不能重复计算。本轮增加 1,170 次 MCP 调用、238 项检查、66 次 CLI 拒绝，十份新报告全部通过。

| 配置 | A release 用时，秒 | B dev 用时，秒 | 每台 MCP 调用 | 每台检查 | 每台 CLI 拒绝 |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 256 | 258 | 106 | 19 | 0 |
| M0 Core | 500 | 467 | 109 | 23 | 0 |
| M3 | 320 | 315 | 106 | 21 | 9 |
| M3 Core | 420 | 404 | 109 | 26 | 11 |
| M3 JSON/Core | 565 | 545 | 155 | 30 | 13 |

五个独立驱动在 A、B 上分别共同运行了 255.34、256.94 秒。该数字描述驱动时间区间的交集。每个服务中的并发请求、撤回和中断恢复实测见[单服务实验](../single-runtime)。十例均按预期绑定 7,496 字节和 629,272 字节对象。没有更换已安装服务，没有运行生成的对象。

## 仅核验公开收据

```sh
python3 -I -B check.py
python3 -I -B check_duplicate.py
(cd ../single-runtime && python3 -I -S -B controls_duplicate.py . | cmp - controls_duplicate.json)
```

check_duplicate.py 另外关联单服务的两份同参实验，不把那 40 次只读调用计入上表。所有公开检查均为收据一致性复核。原始协议、主机路径和临时连接配置保留在独立私有目录。

## 从现有私有安装重跑

先按 [unified](../unified) 准备 ROOT 目录。把新 Runtime 提交检出到 ROOT 同级的 cancel-1/hepta-runtime。执行相同配对检查，指向 ROOT/Hepta，将 JSON 写到 cancel-1/source-pair.log。构建 release 时指定 CARGO_TARGET_DIR 为 cancel-1/target-release，dev 时为 cancel-1/target。检查独立的二进制摘要。使用新目录，禁止覆盖已有 q-m0-* 或 q-m3-*。这些命令启动私有回环测试。两组可在同一台主机并行执行。

```sh
python3.14 -I -B transport.py --private-local-root "$ROOT" --build "$BUILD" \
  --cohort m0 --binary-sha256 "$BINARY_SHA256" --allow-private-local-sshd
python3.14 -I -B transport.py --private-local-root "$ROOT" --build "$BUILD" \
  --cohort m3 --binary-sha256 "$BINARY_SHA256" --allow-private-local-sshd
python3.14 -I -B extract_module.py "$ROOT" --build "$BUILD" --transport "$ROOT/q-m0-0" "$ROOT/q-m0-1"
python3.14 -I -B extract.py "$ROOT" --build "$BUILD" --transport "$ROOT/q-m3-0" "$ROOT/q-m3-1" "$ROOT/q-m3-2"
```
