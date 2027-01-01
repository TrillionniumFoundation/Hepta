# ARM64 supplied-object CLI 与 Agent adapter：837f4285 双宿主资格

本目录记录独立修复提交 `837f428583b8c2c781385220b2e18531b9cfc2ed`（tree `a776963e320ae41b522c78125d241a101bed17a2`，唯一 parent `e857745f58af1d253158047b5130b1995ccaef57`）的约定本机资格。它是候选分支的资格记录，不是主线整仓或所有目标设备的资格。

## 修复与结果

CLI 和 Agent adapter 原来都向受限的平台 capture 显式传递环境字典，Darwin 会按原有规则拒绝。修复让两个入口原样继承环境，并在 Darwin/Windows 的 owner 身份中精确加入本次实际平台 helper。Linux 原有三个 owner 角色、严格字典比较、显式 helper 冲突拒绝、installed `_data` 与 `import_locations` 保持原语义。

| 宿主与原门 | 新源实际结果 |
| --- | --- |
| Linux x86_64：原 CLI 套件 | 21 tests，0 fail/error/skip，10.383 s wall |
| Linux x86_64：原 Agent adapter 套件 | 12 tests，0 fail/error/skip，16.742 s wall |
| Darwin arm64：原 focused 控制 | 6 tests，0 fail/error/skip，0.660 s |
| Darwin arm64：实际公开 CLI | Mach-O 与 Android ELF 各 1 次，原 15000 ms 内完成；每次 1 SAT + 4 UNSAT，leader/reaping/cleanup 全部满足 |
| Darwin arm64：原 Agent adapter 套件 | 12 tests，0 fail/error/skip，7.685 s wall |

6 个 Mac focused tests 是原 21 项套件的子集，不能把跨宿主重复执行加成独立功能数量。两个真实 CLI 命令与其 6 个 focused tests 分别记录。Agent adapter 的实际正例、持久完成重放及原证据篡改控制独立于 CLI 结果。

实际 Darwin helper 是 `hepta/darwin_capture.py`，7394 bytes，SHA256 `e7d081c40a9f85c7b77e7d46ed16177e82a05c424f15507f968238b0e250699c`。两个宿主的 adapter 各保留 4 个被接受的原始 proof owner，以及 3 个 unknown 控制证据；索引明确区分。Mac 控制拒绝未知 owner、缺失 helper、错误 helper 名和错误 helper 哈希。

## 源码与清单口径

全部资格绑定同一 3231 个 tracked files，前后字节相同且 Git clean。正常 `generate_hia_selfhost_contract.py` 与 `--check` 都返回 0，source authority 清单包含 1033 项。

`SOURCE_SHA256.json` 是完整 path→SHA256 map，419069 bytes，SHA256 `d2be0b3bc27498e190f2c9faebb822e429842440ed1e93e92fa1ba56dc1ecad6`。早先 `defea643…` 是含 head/tree/clean/tracked_files/files 包装的 JSON；它包含同一个 map，不能把两个序列化层次的文件哈希直接比较。公开 map 与元数据可精确重建该 wrapper；本轮已验证重建哈希一致。详情见 `SOURCE_BINDING.json`。

## 可复核材料

- `PUBLIC_SUMMARY.json`：资格范围、宿主、各门结果和未取得的资格。
- `QUALIFICATION_JOBS.json`：原业务作业的成功终态；没有重放这些已通过门。
- `LINUX_GATES.public.json`、`MAC_CLI.public.json`、`MAC_ADAPTER.public.json`：保留格式、仅遮去固定私有路径前缀的原报告。原报告完整 SHA 在 source binding 中。
- 四份原 unittest logs：保留原 count、运行时间与 0 skip。
- `RETENTION_INDEX.json`：原 proof owner、5 个 SMT 查询的原字节哈希、helper 与原预算/回收属性。
- 两份 `*-retained.json.gz.base64`：共 690 个公开成员，包括上述 proof-evidence 及其 raw artifacts、CLI 保留文件和各自完整逐文件索引。重复的发现资源、SQLite store 等不在这个公开选择集中。
- `PREPARATION_FAILURES.public.json`：外部汇总 KeyError、不可用依赖版本、依赖准备超时、只读探针超时，以及 ROG 默认 /tmp staging 的 errno 122 原失败。后续只在私有环境/独占 ext4 TMPDIR 修复准备条件；没有修改 quota/mount/系统或旧 venv。
- `PRIVATE_DEPENDENCIES.public.json` 与 lock：Mac adapter 私有环境的离线 wheel 身份、pip check 和旧 Z3 36 个文件前后完全一致的记录。

### 检查或还原公开归档

在本目录运行：

```sh
python3 restore_retained.py linux
python3 restore_retained.py mac
python3 restore_retained.py linux --output recovered-linux
python3 restore_retained.py mac --output recovered-mac
```

不加 `--output` 时只核对压缩层、完整 JSON、每个公开文件、owner/source pin、原预算/回收和原 SMT 字节哈希。该工具不调用 solver、编译器或目标代码。加 `--output` 要求不存在的新目录。

UTF-8 回执仅按索引所述替换固定私有路径前缀，索引同时保留原始与公开 SHA；因此公开脱敏回执不能冒充原回执的逐字节副本。SMT 查询保持原字节，对象使用 hex 保存原字节。完整未脱敏原件仍保留在本轮私有证据目录。

## 明确边界

本组结果没有执行 ARM 目标指令，没有证明 linked/live image，也没有取得 Windows 执行资格、性能优势或绝对安全性。模型和 Z3 仍属于信任基础。

本次公共记录发布时，新 837f 的独立 cold 尚未运行，官方 Core/native/formal 仍排队；不能继承 e857、ac8 或此前 B11 的 cold/native 资格。随后取得的新资格须另附精确记录，不回写此历史状态。

原 e857 的源码、分支关系和七项官方门记录见独立审计提交 `2ff6e331929f9c2ed7350924402d05f1124b16bb` 的 `docs/audit/evidence/arm-native-e857745f/`。
