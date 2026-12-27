# 已提交构建器的六目标和七目标复核

以 [Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 的 [portable_weighted.hepta](https://github.com/TrillionniumFoundation/Hepta/blob/3a3ccca949ca6e4bf3a42240af62d63968a984bb/examples/hia_program/portable_weighted.hepta) 为唯一基准输入，直接运行该提交的 [便携构建器](https://github.com/TrillionniumFoundation/Hepta/blob/3a3ccca949ca6e4bf3a42240af62d63968a984bb/tools/build_hia_portable_scalar.py)。无需补丁或第二个构建分支。构建前后分别核验提交、树、干净状态及 4,608 个受跟踪文件的原始内容和执行位，保留汇总指纹。核对使用仓内 `tools/hia_core_source_identity.py` 和本地可信 Git。

**同一程序已能一次生成六个目标文件，另可带第七个 iOS 模拟器对象。** 共有四种不同指令映像，每种用相同的 43 组参数与 Core VM 对照，合计 172 次模拟调用。另以独立模 2⁶⁴ 整数算式复核结果。七目标模式没有增加指令映像，重复构建不累计为新覆盖。

## 真实提交下的矩阵

表内目标文件尺寸和 SHA-256 前缀来自本次七目标 ZIP。“已登记”指当前 `hepta.hia_core_api.build_profiles()`；“构建器”指显式实验路径。全部对象仍需平台链接或封装。

| 目标 | 文件格式 | 字节 | SHA-256 前 16 位 | 入口 | 本次对象检查与模拟 |
| --- | --- | ---: | --- | --- | --- |
| Linux x86-64 | ELF64 | 1056 | `33633e17df5689d8` | 已登记 | SysV，解析两个重定位，独立包装入口模拟 |
| Linux AArch64 | ELF64 | 1144 | `095fb89cdb5e3a2c` | 已登记 | AAPCS64，解析两个重定位，独立包装入口模拟 |
| macOS 13 arm64 | Mach-O | 515 | `ad4280073362ff0c` | 已登记 | 平台 1，单独验证对象，共用指令模拟 |
| Android arm64 | ELF64 | 856 | `c0b48688bec2fa43` | 已登记 | 无导入，单独验证对象，共用指令模拟 |
| iOS 16 arm64 设备 | Mach-O | 515 | `6d1c42db72a308c3` | 构建器 | 平台 2，单独验证对象，共用指令模拟 |
| Windows x64 | COFF | 106 | `788807824f24576b` | 构建器 | Microsoft x64，独立验证对象和寄存器传参模拟 |
| iOS 16 arm64 模拟器 | Mach-O | 515 | `7e35e20fa9de3df7` | 构建器 | 平台 7，单独验证对象，共用指令模拟 |

四份 Apple 或 Android 对象各自通过五项 Z3 检查，含调用前提可满足、私有栈、整数保留寄存器与 SP、正常返回、x0 与 Core 的结果一致。Windows 校验器从实物 COFF 解码，检查 RAX 及 RET 前整数非易失寄存器和 RSP。Linux 两个包装入口本次仅做结构和有限输入检查，均保留 `abort` 导入。将设备与模拟器对调、将 Linux AArch64 对象用于 Android 均被拒绝。静态检查还反驳了将 Windows 加法改为减法的对照，未执行变异对象。

## 历史字节与签名授权

- 当前默认模式和两个显式模式的规范 Core 都是 `e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d`。旧 `3f622ab` 五份对象和新构建逐字节相同。旧 `d3782be` 的 COFF 也与新构建一致。源码身份变化使旧五目标 ZIP 和本次默认 ZIP 的摘要不同。
- `device-delivery` 的历史 v2 签名覆盖六个 HIAREL01 审阅包。用本次原始源码、Core 和六份对象重组旧包后，原 Ed25519 验签全部通过。老包要求 Windows 文件名以 `.o` 结尾，新 ZIP 使用 `.obj`。直接改签名包内的文件名会失败。该历史根没有模拟器目标。
- `device-upgrade` 的两个移动平台各有三个版本。当前构建器重新生成的源码、Core、对象与历史签名包载荷全部相同。当前 Z3 和独立 cvc5 复核均接受等价 v2、拒绝错误算式 v3。历史许可可在固定测试时钟下复现 v1 → v2 → v1。**签名中的源码提交仍是 `9628db1`。** 六份声明若仅改成 `3a3ccca` 均被拒绝。原调度器也拒绝新工具版本。
- 本次没有新签发，两个 ZIP 本身均未签名。旧测试时钟为 2026-12-26 12:00 UTC，过期检查另有拒绝测试。要把新提交纳入实际分发，需要独立批准新工具与证明身份，重新签发带本次提交身份的包和回退许可，显式更新接收端信任配置。没有把旧签名转换成新发布授权。

## 重放

使用完整干净的上述提交。将 `HEPTA` 设为其路径，清除非空的 `HEPTA_*` 和 `HIA_*` 选择器。Linux 主机的 `python3` 需有 z3-solver 4.15.4.0、cvc5 1.3.1、Unicorn 2.1.4、pyelftools 0.32，实测 Python 3.12.16。签名校验器 `SIGNATURE_PYTHON` 指向已安装 cryptography 的可信 Python，可与主进程相同。历史对照依赖相邻 `six-targets` 或 `release-evidence/six-targets`，以及相邻 `device-delivery`、`device-upgrade`、`device-loopback`。不需要旧 Git 检出、私钥、设备或网络。

仅重建六、七目标包时，在 Hepta 根目录执行以下两条命令，输出路径必须是新文件。

```sh
OUT=$(mktemp -d)
python3 -I -B tools/build_hia_portable_scalar.py examples/hia_program/portable_weighted.hepta \
  --windows-x64 --emulate --output "$OUT/six.zip"
python3 -I -B tools/build_hia_portable_scalar.py examples/hia_program/portable_weighted.hepta \
  --windows-x64 --ios-simulator --emulate --output "$OUT/seven.zip"
```

完整核验在本目录运行。脚本使用本目录下自动清理的临时目录，比较保留的两个 ZIP 及全部复核结果。`--tests` 另运行三组共 15 项构建和模拟回归测试。

```sh
python3 -I -B qualify.py --checkout "$HEPTA" --signature-python "$SIGNATURE_PYTHON" --tests | cmp - observed.json
```

这里测的是窄域无副作用 u64 标量叶函数，Windows 约束最多 4 个参数和 3 条运算。模型依赖受信的源码、Python 解释器、独立指令解码器、调用约定及求解器。本次未加载原生代码、安装应用、连接真实设备或做性能比较。
