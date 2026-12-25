# HIA 原生导入与移动端执行记录

本目录的记录适用于 [原生导入提交](https://github.com/TrillionniumFoundation/Hepta/commit/3e18f5b2f34db97c6b832a1e0f9f8cade4a3549c) 和 [Android 构建输入所用的编译器](https://github.com/TrillionniumFoundation/Hepta/commit/31ee3bf8893e77efc850dc32b4e14b85afbb7fac)。两个版本的三代冷自举所得编译器摘要相同。证据目录没有改变原始语言仓库的枚举范围。

## 从原始输入到机器码

| 检查 | 结果 | 范围 |
|---|---:|---|
| 冷自举 | 11/11，内层 5173/5173 | 独立源码导出，三代编译器相同，保留种子与系统依赖 |
| 原有源文件直接编译 | 353/391 | 沿用每份文件的原入口和配置，比较完整输出 |
| 经 HIA 原生导入新增 | 24 | 18 份 JSON 和 6 份汇编。无需运行 Python 转换，结果与历史对象逐字节一致 |
| 已直接通过的程序交叉复验 | 11 | 同样可走导入器，未重复计数 |
| 新增导入器源码 | 1 | 本身能由 HIA 直接编译，核对了最终入口内嵌的原生映像 |
| 两条路径均未通过 | 14 | 6 份大模块、5 份复合类型、2 份借用接口、1 份旧版超限 |

这次的 392 份中共有 378 份能从原始源文件经上述两种入口之一得到输出。以原 391 份为分母则为 377 份。复合类型程序中有 3 份此前可以依靠宿主降级。该能力仍单列。其余 11 份的限制没有因此消失。本轮回放对照对象字节，未执行这 392 份程序。

## 设备范围

| 路径 | 已观察 | 仍需验证 |
|---|---|---|
| Android 17，API 37，4 KiB | x86-64 虚拟设备，ART 直接从双架构 APK 加载，两个进程各运行两轮 868 向量。每轮读取本进程的 APK 映射，确认签名后偏移 98304 以及私有可读可执行权限 | 物理 ARM64 手机、16 KiB 设备、安装器、Activity、系统升级 |
| Win64 | Linux 上 Wine64 9.0，MinGW 13 构建调用方，原导入库和原 DLL，两个进程各两轮 868 向量，核对 DLL 加载记录 | Microsoft Windows 原生系统 |
| Android ARM64 | 保留先前 AAR 和 APK 中原生库，逐字节验证。两种库均按 16 KiB 对齐 | 未在本轮 ARM64 Android 设备上执行 |

11 个函数共享同一组 868 个向量。多轮运行检查跨进程和复用行为，不增加独立样本量。HIA 生成 x86-64 对象，Android NDK 编译 JNI 适配层并链接。核验覆盖每个 HIA 对象的完整代码段和实际导出位置。设备端检查映射来源及权限，未逐字节读取运行中的内存。测试 APK 无权限、仅供本地测试，用一次性密钥签名。无安装、无服务部署、无生产更新。

## 复验

在 Linux x86-64 上，将 `source` 指向干净的原生导入提交，`old` 指向上述原编译器提交，`work` 指向新的外部工作目录，`e` 指向本目录的绝对路径。按语言仓库 docs/HIA_PRIMITIVE_IMPORT.md 生成 cold.json 和 readers。下列构建命令在 source 下执行。

```bash
set -euo pipefail
cd "$source"
for kind in flat elf; do
  python3 -IB tools/build_hia_agent_stdio.py --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
    --cold-report "$work/cold.json" --output-profile "$kind" --output "$work/$kind"
done
```

将 `flat` 和 `elf` 设为对应命令返回的可执行文件绝对路径。原生回放检查所有输入摘要，并要求所有受测条目按基准产出或拒绝。

```bash
python3 -IB "$e/primitive_replay.py" "$source" "$flat" "$elf" \
  "$work/readers/hia-assembly-to-json" "$work/readers/hia-import-primitive-elf" "$work/replay.json"
cmp "$work/replay.json" "$e/evidence/replay.json"
python3 -IB "$e/prepare_inputs.py" "$old" "$elf" "$work/mobile.zip"
bash "$e/test_windows.sh" "$work/mobile.zip"
bash "$e/build_android.sh" "$sdk" "$work/mobile.zip" "$work/art.zip"
python3 -IB "$e/dual_android.py" "$old" "$work/mobile.zip" "$work/art.zip" "$work/packages"
bash "$e/sign_test.sh" "$sdk" "$work/packages/HIA-ScalarCheck-dual-unsigned.apk" "$work/test.apk"
unzip -p "$work/art.zip" helper.zip > "$work/helper.zip"
bash "$e/run_android.sh" "$work/test.apk" "$work/helper.zip" "$(sha256sum "$work/test.apk" | cut -c1-64)"
python3 -IB "$e/check_evidence.py"
```

Android 构建使用 NDK 28.2.13676358、Build Tools 36.1.0、API 35、JDK 21.0.13.1。运行需要一台已授权的 ADB 测试设备，脚本仅使用临时目录。输入与工具版本固定，新签名会改变 APK 摘要。签名前的包和库可以逐字节复建。最后一个命令只检查保存的记录和产物一致性。
