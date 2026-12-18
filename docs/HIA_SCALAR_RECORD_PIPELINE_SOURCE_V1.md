# 显式 scalar-record 原生 lowering 与 primitive object 流水线 v1

本组件给 source export 增加一个明确选择的入口：
`hepta.hia_core_api.build_scalar_record_pipeline_object`。它把调用者的原始
structured Core 字节交给同源的 HIA nominal owners，再把返回的 primitive-v8
Core 接到既有完整 workspace pipeline。它不改变 `build_core`、现有五个 build
profiles、原 primitive-only API、CLI、Agent/MCP、installed worker 或默认 backend。

本文说明代码合同和待验证的验收入口。作者稿、静态审阅、Source mock 控制均不等于
实际 native 通过；必须在具体 revision 正式生成 SUPPORT 后，用该 revision 的真实
cold qualification、编译器及本组件的 Native 测试完成验收。不得转用祖先结果。

## 最小输入范围

入口仅接受原始 JSON bytes、UTF-8 str 或普通 dict；dict 使用既有有界 JSON 编码器。
不接受 `VerifiedProgram` 或预先 lower 的 primitive 值冒充 structured 输入。
bytes 输入的空格、换行与完整原文原样进入子进程，并单独保留 canonical structured hash。

| 项目 | 当前显式边界 |
| --- | --- |
| schema | composite v4；已有 lowering 对应 primitive v8 |
| declarations | 1–16 个非泛型 record，每个 1–16 个直接 scalar 字段 |
| 字段 | bool 与既有整数 scalar；无 unit、嵌套、递归、资源、借用、task、enum |
| 函数 | 1–16 个；bool/整数 scalar 参数，至多一个 bool/整数 scalar 返回值；无 effects |
| 控制流 | 每函数一个 straight-line block，至多 128 条操作，ret 终结 |
| 操作 | record.make / record.unpack / record.get；const 与 int.add.wrap / int.sub.wrap / int.mul.wrap |
| 名称 | 原有限 ASCII 名称规则，禁止内部 `__hia_` 名称 |
| ABI/产物 | Linux x86-64，ELF relocatable object；不链接、不加载或执行返回 object |

形状门只限定选择的语言范围和大小，不做 nominal type resolution、slot allocation 或
record lowering。字段存在性、重复字段、实际类型、SSA、arity 等仍由原生 owner 和
原 primitive admission 拒绝。未选择的语言特性明确失败，不自动降级到 hosted lowering。
所有输入函数都必须保留；所有 scalar 接口的 exports、参数与返回类型逐项核对。

## 固定现有实现，不新增 lowering kernel

一次 fresh Python child 固定选择五组原实现、全部十一份镜像：

| owner | 镜像与职责 |
| --- | --- |
| composite types | 原类型状态、nominal field/type admission，一份 |
| task helpers | 原 function owner 的必需依赖，一份；本 profile 不开放 task |
| composite constructor | owner + render，两份；原 structured document 进入原 constructor |
| composite functions | admit / records / advanced / terms / render，五份 |
| composite outer | owner + render，两份；保留完整函数与 exports 集合 |

child 只接收父进程冻结的原始输入、operator manifest 路径、独立 SHA256 和同一绝对
deadline。它使用 `-I -S -B`，没有继承的 `HEPTA_HIA_*` selector；核完整 graph 后才
在该 child 内设置五个固定 selector。原 `verify_program(raw)` 接收原 structured
bytes，并沿已有 constructor/type/function/outer 原生阶段运行。最后仍独立验收返回
primitive Core；父进程也独立重验 primitive、完整接口及原始输入绑定。

固定 profile guard 拒绝已知 hosted nominal lowering 方法的调用。结果中的 transport
counts 是 Python 对原 native transport 方法的观测，不是每条机器指令的计数，也不是
编译器正确性定理。完整原始 stdout/stderr、真实 return code 和失败截取状态才是执行
证据；不能只凭一个正计数或 `status` 字段授予资格。

## Operator 输入与 source 身份

`tools/package_hia_scalar_record_pipeline.py` 是数据打包器。它不编译或执行镜像，只读取
已有 five-owner manifests、原 compiler/cold report 与 primitive pipeline build.json。
所有原 builders 与其 matching-source cold gate 保持。打包器必须核十一镜像、各源 hash、
同一 compiler、原 cold report 完整成功条件、同一完整 source authority、pipeline image。

operator manifest 是有界、精确成员集：每个实际依赖记录 canonical path、kind、bytes、
SHA256；拒绝未登记依赖、额外行、交叉 compiler/source、缺 owner 与路径混淆。caller 必须
另传 `manifest_sha256`，而不是从刚读到的 manifest 自我声明 SHA。实际加载的产品模块
origin/hash、实际 child 源、source_root 与 authority 必须接合；caller 字符串不是源身份。
外部 Python 解释器通过同 FD 完整读取和前后 stat 记录，明确只是 trusted external tool
observation，不称为已封印的可执行物。CPython、stdlib、OS 和原 native loader 仍属 TCB。

这些身份记录约束一个 operator 选择，不是正确性证明或对不可信本机操作者的安全沙箱。
原 cold report 仍是本地构建合同数据；没有新密码学签名或远端可信认证。

## 一次调用的预算与发布

public function 在 lazy import producer 之前取起始时间。默认 20 秒，可显式缩短，必须
有限且大于零；不能通过 child 或 primitive wrapper 重启、延长原 deadline。
输入为至多 64 KiB，primitive 输出至多 128 KiB；child stdout 512 KiB、stderr 64 KiB；
operator manifest 1 MiB、内部完整 context 2 MiB。原 pipeline 的 8 MiB 输入、4,198,400 B
镜像和 object/capture 限额不变。新 child 的地址空间至多 1 GiB，且不得提高继承的限制。

原 clang_capture 增加可选私有 absolute deadline；默认调用行为不变。准备、native child、
父重验、primitive pipeline、对象 symbols/imports/exports 检查、两文件发布与末端清理都
受同一 owner deadline 的接受条件约束。OS 调度/文件读取和失败清理可能越过检查时刻；
这不是跨进程硬实时保证。未改变原 process/group cleanup 或声称已回收任意逃逸后代。

成功目录仍只有 `core.o` 与 `workspace.receipt.json`。receipt 包含原 structured 字节、
canonical/hash、primitive 原文、operator 与实际 loaded-source pins、两阶段 capture 与
object hash。现有两文件发布/失败撤回逻辑保留；新增 component/source/tool 复核在发布
前和发布后均执行。不把两文件可见性说成原子事务，也不新增崩溃恢复或同 UID 对抗保证。

失败保留真实首因、原 input 和已有完整/部分流；原 timeout/output-limit 不因后续读回或
清理错误被改写。读回失败只作为附加诊断。没有自动 retry 或 hosted fallback。

## 必需的实际验收

Source class 与 Native class 分别在原 hia-core.yml 的独立 Python 进程中选择，避免已知
namespace loaded-origin profile 混用。原测试 selector、断言和 budgets 不变。

* 七个 Source 方法中的正向集成使用真实完整 source authority、图与文件保管、原 Core
  admission、framing、ELF symbols 与发布逻辑；该正向路径只把 native child 与 pipeline
  两个执行边界替换为 recording mocks。期限与首因等独立失败控制另对时钟、导入、入口
  调度、准备调用和解释器身份观察注入指定故障，并用禁止调用的 Popen 观察确认提前拒绝。
  这些 Source 测试不编译、运行镜像或证明 native 语义。
* 单个 Native 方法要求正式 matching-source cold，无 development/bootstrap fallback；
  用原 builders 获得十一份实际镜像和四阶段 pipeline。正例包含 record.make/get/unpack，
  原 structured bytes 进入 native child，结果再编译成实际 object。返回 primitive 的八个
  u32 wrap 输入由独立 VM oracle 核验；这与 object 机器执行是两个不同范围。
* 同一 Native 方法另作一次同预算语义负例：合法形状的 record.get 引用不存在字段，必须
  经实际 native owner 返回精确 `E_HIA_TYPE` / `unknown nominal field`，不得创建 object。
  这不是通过 mock 或预先 hosted lowering 得到的拒绝。
* always artifact 保留完整 cold/nested/compiler、十一镜像与 manifests、完整原输入、
  primitive、正负 capture、object、receipt、结果与部分失败。较早 builder 失败也先有
  STARTED/FAILURE 记录，不伪造未到达的后续阶段。

全部新 sources 必须进入原 `SOURCE_FILES`/动态 hepta 包 authority，并由原官方 generator
更新 SUPPORT；作者不手改 derived SHA。Native 资格只属于实际跑完并保全原件的 revision。
本组件尚不提供全 Core 语言、任意 nominal、最终机器码精化、全部平台、Agent/MCP 或
installed-worker 的完成证明，也不提出普遍性能优势。
