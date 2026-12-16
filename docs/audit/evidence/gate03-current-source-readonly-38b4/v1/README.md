# Gate03 原 rc65 与当前源码：只读复核

当前源码固定为 `15cb0b810d486a7ce7db404d99159450d35dec4a` / tree `3a109c931f52cb750da3502a33966f048e1415f9`。本次仅进行原件、字节与 AST 读取：0 项目 import、0 policy test、0 native/安装执行、0 夹具、0 workflow。此前正常 package author/check/8 方法的 PASS 保持其原 subject。

## 结论

原 Gate03 仍为 FAIL。父 PID 1 修正已经完整存在于当前共同源码；没有理由再次修改该条件。未闭合部分是修正进入实际同源发布映像的产品资格，以及普通安装后的完整自有输入接线。当前普通冷链的 installed-source-rebuild 仍传入原工作目录中的 compiler、cold report 和 native_source。

## 原失败事实

原 run `49507872047` / job `152414640760` 的产品来源为 `81635e24f56c18120f7430bece161452324a6718`。原安装持有 1889 源码、6 控制输入、373 包成员；335966164 B 包的 SHA-256 为 `9b3ed9936cbbb4dc35b7cc92c2fb6e32cd7c857ed4d2530006e9b33a8c3da6ba`。

安装、验证返回 0；隔离中的 native source exporter 返回 0 和完整 128 B HIASXR01。实际 hia-release-build 随后返回 65，stdout/stderr 都为空。原 owner 记录实际子进程被回收为 65；外层返回 1，无 timeout，cleanup/ECHILD 成立，完整安装输入前后相同。没有 successful rebuild child report，也没有真实 rebuilt package。

| 原件 | 完整 Git blob |
| --- | --- |
| native rebuild argv/result，2714 B | `64ff6df3fd125fdbec41189c0157b642696278fb` |
| 完整官方日志，39465 B | `cc9f1058f8e211f6a0993bf2f503962e09971e3a` |
| 原 63 文件保管包，449888 B | `cdf5d7298f05ae9eaa88997bf3b7a0917e8303a7` |
| 既存 PID facts stdout，24 B | `c504b2d0008c125937642e2ebbbc82800014c681` |

本次完整读取 63 成员，逐项核 62 条 custody 声明，并将 57 份 raw 原件对照原完整 ZIP 的读回索引。没有重新下载或重解 172 MB 产品 ZIP。原 reader 状态仍为 DATA_READBACK_PASS_ORIGINAL_PRODUCT_FAIL。

实际失败入口：330573 B / Git `14ee5578df54eb2bb7229e978e64a68b0eeb9a07` / SHA-256 `5a66a3747e2188314ac8ac75a8098cd7d052402014bd9de7273ba4f3aeb622ff`。旧 B3 为 646696 B / SHA-256 `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`，不能和新完整 Core 对照的 650214 B B3 混为同一来源。

## 确定源码缺陷与运行观测边界

旧 entry_start phase 2 对 syscall110/getppid 返回值执行 r<2 检查并退出 65。既存同隔离前缀的 facts run `49515441001` 原始 24 B 已解码为 PID=2、PPID=1；该值必然被旧 policy 拒绝。

旧失败本身没有隔离内 getppid 原返回值或 policy phase trace，65 又被多个拒绝分支共用。因此确定事实是旧源码拒绝合法可见父 PID1，同前缀实测支持此诊断；不能把共享退出码说成已经直接记录了唯一运行分支。

实际 argv 共 11 项，原五个 flag 与 1800 秒值均在。未变化的机械汇编以 argv 构造 HIAARG01；默认 DEVNULL 不代表缺失一个应有的 stdin 请求。该参数事实不等于后续所有准入已经通过。

## 已存在于当前源码的修复

完整 author 仅在偏移 8117 将2改1；完整 HIA 仅在偏移42989作同样变化。两份全文逆变换均精确恢复原 Git blob，当前文件也等于早前9e430b候选：

| 当前文件 | 完整 Git blob |
| --- | --- |
| tools/generate_hia_release_build_entry.py | `dc958e401262a30bd254c3624efdf2a82f473c25` |
| examples/hia_bootstrap/release_build_entry.hepta | `8234ab53046ec175ff5a500dd4c0aca5b8cda86a` |
| tests/test_hia_release_build_entry_parent.py | `a2ddf0d02e5afb50bfa3d926105d589a89edbf24` |
| docs/HIA_RELEASE_BUILD_ENTRY.md | `e2b7a48e4237d3cc414c85cd726259d4f3049c16` |

正 PID/signed PID 上界、PDEATHSIG(SIGTERM)、设置后第二次父 PID 相等、独立自身PID>=2、子owner exact-parent、原 deadline 均保留。保存父 PID 槽仅用于保存/比较，不作 kill/wait 目标。既存七控保留，本次没有重跑。

当前 authority、support 的该 entry pin 及 post plan 均记录修复后 HIA。正常作者 `generate_hia_cold_source_bootstrap.py` / `f3cc584626f73b17f32d0c85fb3140644323c0d5` 通过 TargetCompiler.flat 读取当前源、实际 B3 编译，再经 packer/binder 绑定四个实际 helper pins 后发布 hia-release-build。此来源代码存在，不替代同源 cold/post/release 原成功证据。

## 尚未由新代码闭合的最小接点

1. 当前 `tools/hia_native_cold_chain.py` / `2a173b1f21d6c168be659f4da62b59d543ada94e` 的 installed-source-rebuild 执行安装内入口，但 compiler 指向 cold/qualification/base/B3.flat，cold-report 指向 cold/final-cold.json，source 指向 exported native_only_copy。现有 installed_whole_source_rebuild_passed 表示该既有资格，不能单独证明原工作目录不可用时仍能重建。

2. 旧独立 `tools/hia_installed_native_inputs.py` / `c789ab3204db189006390d156ed1cf2afeb5077c` 已实现完整 owned source-map/source/B3/cold/exporter/producer receipts 和外部独立 manifest pin，历史上实际 install/export 也已通过；但它明确是 development transport、opt-in、production_activated=false，且该模块及 smoke 文件不在当前15cb产品树。审计分支上的实现不能算当前默认交付接入。

3. 最小后继应在普通生产路径明确接入 owned-input 准备/验证：仅消费真正成功且同源的 cold/post/release/construction，把实际完整源、compiler/cold/exporter与新安装清单绑定。保留原普通路径资格；独立记录 owned-input 结果。不能只改 argv、替旧 ELF pin 或用旧1889 receipt授权新1917 authority。

4. 当前1917 authority与存量1913 support.files的全域正常生成仍属于共同来源后续工作；父PID条目已正确。继续正规生成，不能手改生成support。原384成员、512MiB外层、1830+3/inner1800不在本次改变。

三份新 raw-flat 和 Worker subject/ledger 是另外的接点；Core编译成功不会自动完成上述安装输入归属。Runtime后继的实际接线另存原件。

## 本次可复核输出

READONLY_RESULT.json 全量记录14份当前源和11份公共原件的 SHA/Git/mode/物理前后身份，原 argv、PID bytes、旧映像及控制输入、精确单字节逆关系、正常调用 AST/变量绑定。所有源与原件前后相同。

原 Gate03 FAIL 和旧 UNKNOWN 材料化均未改变；本次没有生成新产品、触发产品运行或重建已拒绝夹具。
