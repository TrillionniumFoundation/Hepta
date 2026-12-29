# 用一份 HIA 源生成八个目标的开发包

本地 stdio MCP 接受一个公开的纯函数 combine，返回包含所选目标文件的 ZIP。输入为 Core v8 的规范 v1 或紧凑 v2 汇编，2 至 6 个 u8 形参和一个 u8 返回值，单块从左到右回绕加减。每个形参按位置用一次。更换形参名、模块名或块名不改变运算顺序。[sum](../hia_assembler_android/sum.hepta) 和 [mix](mix.hepta) 是可运行的输入。

另有 [u32 和 u64 的 MCP 服务](TYPED_MCP.md)、[机器码证明](TYPED_PROOF.md)、[交叉链接](TYPED_LINKAGE.md)和[性能对照](TYPED_TIMING.md)。本页命令继续使用原来的 u8 接口。

## 接入

使用可信 Linux x86-64 开发环境，Python 3.12、仓库依赖、MCP Python SDK 1.29.0 和 Z3 4.15.4。X 是[可携工具包](../hia_compact/kit/README.md)中的 seed-x 或[借用编译器](../../examples/hia_selfhost_capacity/borrowed/README.md)，SHA-256 为 `a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb`。MCP 主机使用如下命令启动服务。

```sh
D="$PWD/experiments/hia_portable_agent"
python3 -IB "$D/stdio_agent.py" --assembler "$X"
```

1. 用空对象调用 hia_portable_targets，获取目标、ABI 和示例。
2. 把完整 HIA 文本作为 source 调用 hia_portable_inspect，取得源和 Core 的摘要以及 proposed_build。复核参数顺序和每个加减符号。按需缩小目标集合。
3. 把审定的请求交给 hia_portable_build。服务重新核对绑定，通过后返回 bundle_base64。调用参数不能指定命令、机器码、输出路径或远程地址。
4. 客户端对解码后的 ZIP 和其中 manifest.json 的原始字节分别求 SHA-256。向原始构建请求追加 bundle_sha256、manifest_sha256 后调用 hia_portable_check。服务重新生成包，客户端还需核对下载字节。

| 目标 | ABI | 内容 |
|---|---|---|
| x86_64-unknown-linux-gnu | sysv-gnu | ELF 对象 |
| aarch64-unknown-linux-gnu | aapcs64-gnu | ELF 对象 |
| aarch64-linux-android | arm64-v8a | JNI 共享库和 Java 声明 |
| arm64-apple-macos13 | darwin-arm64 | macOS 静态库 |
| arm64-apple-ios16.0 | darwin-arm64 | iOS 设备静态库 |
| arm64-apple-ios16.0-simulator | darwin-arm64 | iOS 模拟器静态库 |
| x86_64-pc-windows-msvc | msvc-x64 | COFF 静态库 |
| aarch64-pc-windows-msvc | msvc-arm64 | COFF 静态库 |

[后端](portable.py)启动时从七份受检 HIA 源重建发射器与链接器。Python 负责前端和依赖分析。每次构建先将原始 HIA 字节交给自举汇编器生成普通 x86 对象，独立验证最终 ELF。随后核对 Agent 指定的折叠计划和源程序实际 Core 的参数顺序与依赖。目标绑定实际 core_sha256，另记参考 reference_core_sha256。各目标逐字节匹配已有参考产物并针对真实 Core 复核。Apple 和 Windows 当前检查对象、归档和函数，最终 C 链接结果引用此前的试验，没有在服务中重新链接。服务不能安装、执行客户端代码或改变线上状态。

## 客户端重放

```sh
set -eu
D="$PWD/experiments/hia_portable_agent"
OUT=$(mktemp -d)
python3 -IB "$D/client.py" --assembler "$X" --list
python3 -IB "$D/client.py" --assembler "$X" --source "$D/mix.hepta" --inspect
python3 -IB "$D/client.py" --assembler "$X" --source "$D/mix.hepta" --plan 'a+b-c+d-e+f' --all --output "$OUT/mix.zip"
python3 -IB "$D/client.py" --assembler "$X" --source "$D/mix.hepta" --plan 'a+b-c+d-e+f' --all --verify "$OUT/mix.zip"
S=experiments/hia_assembler_android/sum.hepta
python3 -IB "$D/client.py" --assembler "$X" --source "$S" --plan a+b --all --output "$OUT/sum.zip"
python3 -IB "$D/client.py" --assembler "$X" --source "$S" --plan a+b --target aarch64-linux-android --target arm64-apple-ios16.0 --output "$OUT/mobile.zip"
sha256sum "$OUT/mix.zip" "$OUT/sum.zip"
python3 -IB "$D/trial_agent.py" "$X" "$OUT/observation.json"
```

[客户端测试](trial_agent.py)原运行的两个独立进程各完成 370 次调用，返回记录一致。每进程有 1 次发现、130 次源码检查、140 次成功构建、78 次重建核查和 21 次预期拒绝。1,064 个目标返回包含重复构建。工作区掉线前，已独立复建以下两个压缩包。首次会话详表未取回。随后在第二台 Linux 主机从固定源码重新跑完两次会话共 740 次调用。[复跑详表](observation.json)为 99,759 字节，SHA-256 为 `2ab3c47a94474cb2d86cb024a00f9f9e166d02c916d0468df8369e23e0dfbc56`。两个进程的记录一致，文件中保存其中一份调用序列。复核脚本会新建报告，拒绝覆盖。

| 样例 | 字节 | SHA-256 |
|---|---:|---|
| mix | 22,584 | `6609b221074c202378d3f38e9a7390f4851881e3e3108fa8c266c42a797bbf5d` |
| sum | 21,509 | `19c65c39d3a0a85172191e431880c7b20bc2cbdea8a45bd580e55f7c019b5da0` |

以上结果覆盖指定函数子集与目标文件格式。未完成 Android 应用内加载、iOS 或 Windows 真机验证。没有局域网分发和自动部署。这些开发包未签名。
