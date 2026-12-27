# 显式登记后，从六目标或七目标 ZIP 选取待审对象

这是一条本机、只读的调度路径。输入是现有的两份真实 `weighted` ZIP、独立固定的本地审阅策略和显式登记记录。它输出一份选择收据，或仅含目标文件、可选 Apple 调用方和收据的待审 ZIP。没有扫描、网络传输、安装、加载或执行目标文件的步骤。

**实测结果**　10 个模拟配置覆盖 7 个目标。原六目标 ZIP 的 6 种选择和七目标 ZIP 的 7 种选择均逐字节通过。逐个配置单独登记时，两个 ZIP 总计有 19 项可用组合。未提供目标且候选平台不唯一时拒绝。六目标包缺少模拟器时也拒绝。208 项拒绝用例包括 42 种跨目标对象混用、42 种整包错投和 6 种 Apple 调用方互换。不同层次的对照有重叠，不能视作独立缺陷数量。

## 一条命令复验

在本目录运行，使用 POSIX、Python 3.12 标准库和可信的 [Hepta 3a3ccca](https://github.com/TrillionniumFoundation/Hepta/tree/3a3ccca949ca6e4bf3a42240af62d63968a984bb) 检出。将 `HEPTA` 设为该检出的路径。脚本核对用到的四份仓内 Python 文件及构建器指纹，未重新核对完整 Git 树。实测 Python 3.12.16。

保留同级 `platform-contract` 下的 `prelink.py` 和 `fixtures`、`six-linked-summary/observed.json`、`six-qual/weighted-six.zip` 与 `six-qual/weighted-seven.zip`。回归还读取同级 `device-loopback`、`six-linux-link`、`six-android-link`、`six-apple-proof` 和 `six-windows-link` 中各自的 `observed.json`。不重新链接、运行模拟器或签发。

```sh
python3 -I -S -B verify.py --checkout "$HEPTA" | cmp - observed.json
```

## 逐步重放 Android 选择

以下 Bash 示例只复现历史样本。时钟为 2026-12-26 12:00:01 UTC，登记有效期 20 秒。未指定 `--fixture-time` 时按当前系统时钟检查，到期即拒绝。这里的策略指纹供实验使用，生产信任必须由独立渠道核定。

```bash
PIN=e9fa4035e8bc47a979ffd3c2624b80d7703f8bf11a963b578f7311a7993e01d9
args=(--checkout "$HEPTA" --approval-sha256 "$PIN" --revision 1
      --bundle ../six-qual/weighted-seven.zip --registrations registrations.json
      --target aarch64-linux-android --fixture-time 1798286401)
python3 -I -S -B select_review.py "${args[@]}"
set -o pipefail
python3 -I -S -B select_review.py "${args[@]}" --output-zip |
  python3 -I -S -B select_review.py "${args[@]}" --local-slot slot-05 --recheck -
```

两个 Python 进程通过管道传递 3,201 字节。接收方使用本地批准的 ZIP、登记快照、时钟、目标、审阅版本、负载需求和预设接收槽重算。它逐字节比对重建包，不解压来包。把第二条命令里的槽改成 `slot-06` 即得到 `wrong_recipient`。内容或尾部变动得到 `packet_mismatch`。数据核验失败时退出码为 2，标准输出为空，错误 JSON 在标准错误中。

## 审阅策略

- `approval.json` 是本地允许清单，列出目标、对象 SHA-256、已批准的两个完整 ZIP、版本区间、登记槽、页大小、容量和工具身份。`registrations.json` 模拟主动登记，同意范围只允许 `review-only`。不接受设备自行追加目标、工具、私有路径、证明或执行动作。槽名无真实身份含义。
- 登记方声明 CPU、OS、版本类别与数值、ABI、格式、位宽、字节序、可提供的导入和页大小。先推导唯一目标，再核对本地批准的槽、指定目标和工具版本。不同槽按分配后的占用比例排序，同分按槽名。Android 4 KiB 与 16 KiB 两个配置的预计占用起初为 1/8 和 3/8。前者负载上升至预计满载后，改选后者。变更前的待审包无法直接沿用。
- 输入 ZIP 的完整 SHA-256 必须列在本地允许清单和固定链接矩阵中。随后与 `platform-contract/fixtures` 的批准副本逐字节比较，再按原始清单校验源、Core、后端、每个对象的字节数与摘要。Windows 保留原 `.obj` 文件名。接收包严格绑定完整 ZIP 和登记快照，即使两包中对应对象相同也不能替换。
- ELF 和 COFF 复用仓内符号检查，Android 另用独立对象绑定器。Linux AArch64 与 Android 都可能是 ELF64、机器号 183，必须同时匹配 ABI、导入、审核对象与目标身份。Apple 复用 `platform-contract`，将实际 HIA 对象和本地已审调用方一起核对平台号、最低版本、符号与直接调用重定位。包中保留这两份已验字节。
- 本地审阅版号 1 与构建器清单版本 v3、以前的发布版号和回滚序号相互独立。新工具限定为提交 `3a3ccca`。旧 `device-loopback` 的 `9628db1` 工具记录在此被拒绝。两份输入 ZIP 均未新增签名，历史签名没有被扩大解释为当前授权。

| 目标 | 本地版本门槛 | 页大小 KiB | 特别条件 |
| --- | --- | --- | --- |
| Linux x86-64 | 内核主版本 5 | 4 | GNU SysV，提供 abort |
| Linux AArch64 | 内核主版本 5 | 4、16、64 | GNU AAPCS64，提供 abort |
| Android AArch64 | API 21 | 4、16 | arm64-v8a |
| macOS arm64 | 13 | 16 | 平台号 1 |
| iOS arm64 设备 | 16 | 16 | 平台号 2 |
| iOS arm64 模拟器 | 16 | 16 | 平台号 7，仅七目标包 |
| Windows x64 | NT 主版本 10 | 4 | Microsoft x64 |

表内为本次允许清单的范围。Apple 最低系统版本来自对象头，Android API 21 来自独立调用方的目标三元组，Linux 和 Windows 版本门槛是本地实验选择。Android 两种已链接布局记录了 4 KiB 与 16 KiB 下不重叠的段范围。Linux 只核对本地页大小整除原链接样本的段对齐量。Windows 参照 4 KiB 节布局，Apple 采用本地 16 KiB 限制。**可重定位对象本身不能证明系统页、加载器或应用兼容性。** 表内值不能作为所有实际设备的最低要求或兼容承诺。

## 剩余边界

本试验需要收发方各自持有可信本机材料和相同登记快照。策略摘要、工具版本、时钟和声明无法认证真实设备身份、CPU 特性或即时余量。无持久高水位、防重放、排他预留、断连恢复或任务签名。重复核验仍有效且完全一致的包只会返回相同收据。若要进入发布路径，还需独立签发与防降级状态、设备自愿授权及认证、平台打包和真机检验。这里没有改动旧的签名与回退实验。
