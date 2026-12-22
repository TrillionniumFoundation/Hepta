# 分区检查器真实资格 v2：stdlib 初始化闭包修正

根在 v1 执行前发现的阻断已从真实 worker venv 对应标准库原字确认：/usr/lib/python3.12/ctypes/__init__.py 第472行的非Windows、非Cygwin分支执行 `pythonapi = PyDLL(None)`。这会触发 v1 在首次 import ctypes 之前安装的 library audit gate。v1 没有执行 SMT，其源码、协议、完整包及所有准备回执保持原样；本目录 prior_review_v1 另保留其关键原字。

## 唯一实质修订

在同一总预算、完成 EVENT_CLAIM 之后且 restrictive hook 安装之前，显式初始化已 pin 的 stdlib ctypes。三个实际来源文件先核字节，import 后核 ctypes、ctypes._endian、_ctypes 的精确模块路径，并要求 pythonapi 的类型/名称是 PyDLL/None。保存独立 STDLIB_CTYPES_INITIALIZATION.json，然后才安装原 hook。后者继续只接受已 pin libz3 的 dlopen；不能再打开 None 或其他动态库，更不加载目标 ELF。

真实检查器调用后再核这三个 stdlib 来源字节没有变化。计数单独记录 stdlib 初始化尝试/完成和 hook 启用后的 solver_library_loads；**不声称观察或统计了 hook 之前的所有 loader 事件**。这并不是针对任意恶意 native library 的沙箱承诺。

预备阶段只有 metadata+source read，ctypes/_ctypes/Z3/Hepta 均未 import。静态 metadata job 1a29bd84beb-d253-7970 已 durable exit 0，模块存在标志前后均 false。原两个 .py 文件通过正式 read_multiple_files 完整读回；来源为：

| 文件 | 字节数 | SHA256 |
|---|---:|---|
| ctypes/__init__.py | 18182 | 0782592567ad71097198a3afe985ac3e2ea0b9b5e75452402c9460c89a86318a |
| ctypes/_endian.py | 2535 | c5d692bdce10dfee242752620061bab684633bc72445a3def484961ef1bdbf3a |
| _ctypes.cpython-312-x86_64-linux-gnu.so | 137968 | 54f3e2b3b871c8fdee6376371779133f03d2d70cb803642dff1fa2ecc536eaec |

另把文案收窄为：旧 proof 只记录 Python 版本，当前实际解释器二进制新 pin；真正逐字对齐旧证据的是 Z3 binding/libz3 与 Core/object/final。没有虚称旧 Python 二进制摘要已经存在。

## 未变的范围

292个 checker package 文件与已审方案逐字相同。safe_core fbe0eaaf…、partition helper 402e96f8… 未改；原五项义务、原ABI、实际双方终点全乘积、独立覆盖/互斥、完整内存比较和共享60000ms无任何改动。真实 SMT 仍未执行，23项既有工程控制未重跑。

CPU75/80、wrapper90wall/H100、AS和MemoryMax1GiB、CPUQuota100%、1affinity/nice15、query文本64MiB写前帽及alloutput68MiB完成后验收的诚实口径均不变。已完成一次目录/元数据准备，实际 systemd cgroup 为 memory.max=1073741824、cpu.max=100000 100000；冻结解释器/libz3文件均regular、nlink=1，HEPTA_HIA_*环境列表为空。其旧 transport-v1 目录只存运输文件，不是执行根；新v2 driver只认独立执行根。

新执行根：/home/qian/.local/state/hepta-research/wsp0b80-checker-partition-real-v2。预备唯一key：wsp0b80-risk-odd-v3-partition-real-reviewed-once-v2。v1只是未运行源码包，旧三个真正UNKNOWN不改变、不重派。

## 最终审阅 pins

- PROTOCOL_FROZEN.json：1633b34c9e5ce10027db5b5878474f9f50100382b13f522ce51a36d856e076fa，6245 B。
- run_partition_qualification_once.py：81647fcbd39d6f799e12760b848fc7aa6a614d11301bda3227901a9797a362b1，21387 B。
- INPUT_MANIFEST.json：33eae421f519db4b1079a455609764dad30b3db76cd74c5b71946d6aa73a837b，53009 B；303项、4610629 B。
- STAGED_SOURCE_AND_INPUTS.zip：8292f69bf6566d148f905cfbf78c9cfc1017ca263e43b60e6e740168356b528a，1361056 B。

实际差分在 V1_TO_V2_run_partition_qualification_once.py.diff 和 V1_TO_V2_PROTOCOL_FROZEN.json.diff。root 审阅后才可执行 PREPARED_LAUNCH；当前只有源码封装、AST及逐字回收，没有 checker/solver 调用。
