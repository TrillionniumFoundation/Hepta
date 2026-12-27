# 移动端交付包的 AArch64 指令模拟

直接读取冻结的 [HIA-Mobile-Kit.zip](../wsp-mobile-kit/HIA-Mobile-Kit.zip)，不导入 ZIP 内脚本或构建器。assets.py 固定外层 ZIP、AAR、Android 共享库、样例资产及 XCFramework 的完整 SHA-256。三套路径分别核对五个函数的实际正文。外层 ZIP 的 SHA-256 为 9e65875700ce8e817f44ce6dcff8557cc93825e1f561711bbdb5fc609dd40e32。

| 模型入口 | 页大小 | 匹配行数 | 每轮覆盖的不同指令位置 | 正例指令访问次数 |
|---|---:|---:|---:|---:|
| Android 已链接的 JNI 导出 | 4 KiB | 892 | 108 | 26,139 |
| 同一 Android 共享库 | 16 KiB | 892 | 108 | 26,139 |
| iOS arm64 设备静态库成员 | 16 KiB | 892 | 61 | 17,166 |
| iOS arm64 模拟器静态库成员 | 16 KiB | 892 | 61 | 17,166 |

合计 3,568 次正例模拟调用、86,610 次指令访问。四轮复用相同的 892 行，不能当作四套独立样本。质量门 320、时钟 255、FOSD 309，合计 884 个原始 WSP 样例。另有 weighted、merge_bits 各 4 行。每行同时比对 Android 大端资产、C 常量表、单独用整数运算编写的规则、寄存器中实际收到的参数和模型返回。按相同格式编码寄存器中的实参与实际结果后，四轮都复现原始样例资产摘要 7f599516ae10cdc627199b4b3c9558a4eb6c2d3c1f591038c7b721a520fc3330。

## 入口与边界

- Android 从 AAR 内的 libhia_wsp.so 解析程序头、动态 JNI 入口和内部符号。按 ELF 文件和虚拟地址映射，应用 RX 和只读权限，完整数据段按 RELRO 收紧。JNI 的 x0、x1 设为不可解引用的非零占位值，3 至 6 个实参从 x2 起传。逐条核对 47 个桥接指令位置和 61 个 HIA 指令位置，允许路径仅为桥接序言、移动实参、BL、目标正文、桥接恢复与返回。7 个填充字从未作为指令访问。每轮访存仅有 16 字节私有栈帧内的保存和恢复，核对保存的 FP、LR 原值。
- Apple 从 XCFramework 中按平台 2 与 7 分别取 libHIAWSP.a，按 BSD 归档索引查找公开符号。核对 Mach-O 平台、最低系统、正文边界和无重定位。各自直接把五个 __text 放到独立 RX 页，按 C 的 AArch64 标量调用约定传入寄存器。未模拟链接器、dyld 或 Swift 框架。两份平台对应物的正文相同。这里没有执行 Apple SDK 验收期间产生的临时动态库。
- 每次模拟都记录正文入口实参、栈、FP、LR 和返回时的 x0，检查最终 PC、SP、x18、x19 至 x30、q8 至 q15、栈边界和映射内容。除了合法返回，叶函数没有控制流分叉和数据访存。按函数检查每个实际指令位置的访问次数均等于该函数的样本数。覆盖全部指令位置不能推出所有输入均安全。
- 20 次调用方负控只改变实参位置。Android 故意省去两项 JNI 隐式参数，Apple 循环左移参数。每个函数各选一条能区分错误的行。以 weighted 的首行 (7,6,9,2) 为例，正确返回 49，省去 JNI 前缀会返回 18。另有 3 项身份负控，互换两个 iOS 平台或改动 Android 库均在映射前被拒绝。没有让修改后的指令进入模拟器。

## 独立重放

Linux x86-64、CPython 3.12、Unicorn 2.1.4。U 指向已有的 unicorn 包所在的父目录。unicorn-pin.json 固定该安装的 Python 文件和 libunicorn.so.2。模型不要求 Hepta 检出、LLD、Java、Apple SDK 或网络。检查器只接受上述固定字节的开发包。缺省从相邻 wsp-mobile-kit 目录取包，也可以在命令末尾传入同一固定 ZIP 的文件名。

~~~sh
set -eo pipefail
sha256sum -c SHA256SUMS
python3 -I -S -B simulate.py "$U" | cmp - observed.json
python3 -I -S -B simulate.py "$U" ../wsp-mobile-kit/HIA-Mobile-Kit.zip | cmp - observed.json
~~~

两个独立进程输出逐字节一致。报告中 source_index 是按函数分组后从零开始的样例序号。这里实际运行了 Unicorn CPU 模型，未把 HIA 目标映像加载进宿主进程原生执行。未启动 Android、iOS、系统模拟器、手机或用户应用。结果不能替代 ART、真实 JNI 句柄、Apple 系统加载、最终应用签名、硬件、设备性能或局域网验收。
