# 直接汇编 v5 的显式借用入口对齐

本目录是一份未并入实仓的补丁及其静态复验。目标为 Hepta `1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636`。默认布局的无缝分区要求保持原样。增加的 `hia.aligned-single-borrow.elf.v1` 布局只在调用者显式请求、确有非空规范填充且通过全部证明时生效。

上次 BORROW 的 32 字节对齐负控在原有检查器和补丁后的默认入口仍遭拒绝。补丁后的新入口对**同一对象、同一链接映像**通过验证。私有函数占 [0,122)，填充占 [122,128)，公开入口占 [128,303)。没有剥掉或重写任何填充字节。

| 对象 | SHA-256 |
|---|---|
| BORROW 32 字节对齐 ET_REL | `85f99059aa0f203dcf8db9227146ef86bd242b45d7b6e90b662caec984aa751d` |
| 对应 ET_DYN | `76f960697c5bcc70178ff379bffaff058062eb074daf09a1b5fcfd590dc6b3c2` |
| 补丁 alignment.patch | `e29bb22c9f07c04fa3f6b53addf77a5e2560555dc076c7ebacd93ae12f45a948` |
| 复验 evidence.json | `ccdb59e7e6aec6b2d3699460c85f7f36034d6e8bfa4065f7d1179cb7dd4c2e05` |

## 重放

从本目录执行。CHECKOUT 指向上述干净完整检出，SOLVER 指向含 z3 包的目录，PRIOR 指向上次的 v5-borrow-proof 证据包。默认会使用同级的 v5-borrow-proof。试验使用 Python 3.12.16、GNU binutils 2.44 和 z3-solver 4.15.4。需 Git、/usr/bin/ld、/usr/bin/objdump 以及可供临时副本使用的本目录写权限。请清空 HIA_ 与 HEPTA_ 环境选择器。

```bash
set -euo pipefail
git -C "$CHECKOUT" apply --check --whitespace=error "$PWD/alignment.patch"
python3 -I -B -S replay.py --checkout "$CHECKOUT" --solver-dir "$SOLVER" --prior "$PRIOR" | cmp - evidence.json
```

第一条只检查能否应用。第二条在进入和结束时检查原提交、树、全部 4611 个文件的身份和干净状态。程序将 Hepta 包和所需 ABI 文件复制到临时目录，只在该副本应用补丁。GIT_CEILING_DIRECTORIES 隔离外层仓库。另复制并校对上一包的四个独立检查脚本和五份 HIA 源。原仓库和上一包均保持只读。只运行静态测试与求解器，生成文件不装载、不执行。

补丁新增单测文件，可独立阅读。若只在另一个隔离副本应用补丁并运行这份单测，所需源码均来自相应的 Hepta 提交，不依赖上一证据包。新调用方式如下。

```python
from hepta.hia_safe_core import ALIGNED_BORROW_LAYOUT, validate_safe_core_artifact

report = validate_safe_core_artifact(
    program, object_bytes, final_bytes,
    profile_version=3, foreign_buffer_exports=(("length", 1024),),
    artifact_layout=ALIGNED_BORROW_LAYOUT,
)
```

## 检查链

- hepta/hia_safe_core.py 只允许显式布局下的 v2、v3 单借用，保持原有 Core 约束和五项 SMT 义务。新结果使用独立 profile 名称和 subject 布局标记。缺失填充元数据时拒绝。无变更的默认生产者、默认校验、工具、服务、执行权限未接入该入口。
- hepta/hia_safe_core_elf.py 要求私有隐藏函数从 0 开始，公开函数止于正文末尾。两份 .text 的 sh_addralign 必须相同且为 16 或 32。节文件偏移、链接地址和入口均满足对齐。间隙长度必须严格等于私有函数长度的相反数对对齐值取模，且大于零。两份输入的每个填充字节都必须是 0x90。私有函数末尾必须是可绑定的 abort 调用及 UD2。原有完整重定位、动态绑定和装载区检测仍然生效。
- hepta/hia_safe_core_x64.py 对含填充的完整 .text 解码并计入指令预算。逐个要求单字节 NOP，校验私有末尾的 abort 调用和 UD2、公开函数的唯一局部调用及最终 RET。所有跳转含死分支都只能指向当前函数中的指令。借用原来精确跟踪调用帧的逻辑，私有 RET 必须返回公开调用点的下一条，公开 RET 必须返回原调用者。动态检查额外拒绝 PC 进入间隙。证明完成后才发布“不可达填充已检查”的声明。
- replay.py 再用上次的独立 ELF 解析和 GNU 反汇编逐字节检查真实链接结果。先在完整指令集合检查边界、全部跳转、调用、续址、顺序落入和每个 NOP。只在确认隔离后，将无可达边的 NOP 从用于路径展开的索引中排除，保留其余指令的原始地址、跳转位移和返回点。原始五份手写规格和独立 SMT 验证器保持逐字节一致。

## 实测范围

| 试件 | 16 字节对齐填充 | 32 字节对齐填充 |
|---|---:|---:|
| length | 6 | 6 |
| read_byte | 3 | 19 |
| lookup | 9 | 9 |
| update_byte | 10 | 10 |
| word_access | 13 | 13 |

共 10 对新对象和映像，5104 个 .text 字节，含 98 个填充字节和总计 1036 条指令。补丁后的 Safe Core 路径获得 10 项 sat 非空域和 40 项 unsat 违规排除。独立模型展开 86 条结构路径，获得 108 项 unsat 和 96 项预期 sat 见证与负控。两条证明路径共享 Z3。此前 10 对无填充对象仍通过默认路径，每对的五项查询摘要、指令和路径计数、映像绑定与原记录相同。校验器源码身份已更新。

32 项静态测试均通过，含 5 项新增测试和 27 项原有回归。新测试遍历 2080 种长度和间隔组合，并检查输入两侧字节不一致、对齐不匹配、缺失声明、错误长度、死分支指向间隙及缺失终止指令等情况。错误长度 1023 对真实长度上限 1024 的对象得到语义反证。无填充对象必须用默认布局，有填充对象在默认布局下仍失败。

覆盖止于 Linux x86-64 SysV、显式单借用、一个私有函数和一个封装函数。64 字节对齐没有纳入。既有装载契约要求 32 字节 PLT 之后紧接 .text，不能用本补丁批准额外 RX 间隙。输入指针的存活性、调用者有效分配与栈隔离、可用 16 KiB 栈、正确装载和不返回的 libc abort 仍为假设。检查器、指令语义、GNU 解码和 Z3 仍属信任基础。未授予运行权限，未启动服务，也未刷新生产证明清单。
