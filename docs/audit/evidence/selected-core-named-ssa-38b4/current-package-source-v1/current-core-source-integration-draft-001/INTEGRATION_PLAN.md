# 正常 Core 后端集成草案

本稿只读基底为 47e6609d0df60ba7862f833e6908a290274ee57e；组件为 6bd097287051236c7b55ef8d677e8c12521e14f5。Root 正在继续 ae7d17 的正常生成，最终产品必须以其实际 generated head 重新核对本稿前身，不建立 47e 产品提交、不改正在运行的源码。

## 已完成的代码

56 个新增文件保持组件提交原 bytes/mode，共 2,959,516 字节。三文件补丁为 MANIFEST 4,393→4,449、SOURCE_FILES 5,001→5,057、setup 复制三个最终 Core HIA 源码资源。其余94依赖与基底相同；唯一已有依赖差异是工具目录 pin，保留 normal 的12工具 4382716affc14677cbaade9f40c1e743b30d4bd9，不覆盖为旧11工具。全部旧登记/五个函数正文保留，完整逆变换可恢复三个前身。

setup 只影响显式参考 Python wheel。默认 pyproject 走 hia_wheel_backend→build_hia_native_distribution，不能由这三文件补丁声称默认原生发行已接入。新增10个 hepta 模块无 tools import；原 selfhost HIA 已在 SELFHOST_BORROWED_RESOURCES。

## 正常生成关系

新增源改变完整 package input。旧 bound reader/profile/history 必须通过正常作者重新产生：新完整 Git input 使用 PROFILE_PIN=None 的原 reader、删除两个旧 generated 数据；原 generate/--check/8控和完整前后观察保持。这里只登记源码，不伪造三产物或迁移旧 PASS。

## Native 构建图

construct 不发现新 owner，只消费 prepare 的 source-map、after-pins、build-plan。真实 writer 为 generate_hia_cold_toolchain_build；当前7阶段4751节点，imports为32/40/37/11/33/33/32，原每阶段上限64。通过明确生产后继向 native-tools 添加3个 Stage.flat 输出，保留7阶段和旧图。Stage.tool 会另包 ELF filter，不是当前组件需要的 raw flat。三组件 publication 必须是唯一相对路径、0400 data、1MiB单件上限。

三个实际源的原 Stage.profile 选择是 v1/v1/div；前两者既有实际成功生成用的是 bulk-word，不能宣称 v1 已运行。新正常图应正常生成 HIATBS01/HIATBR01 和所有 plan，再核实际 imports/索引/publications。Native 同行已核生产 installed_count/manifest 按 flags=1 动态计算，没有固定48项断言；descriptor按recipe查成员，不禁止额外未引用项。旧7根、特殊root和所有原边界仍保留。

native authority 当前1914项且拒绝.py。56个host增量不能整批加入；最终生产3个HIA源是最小native候选增量。新NDU严格固定当前authority全pin，扩域必须走明确正常source relation/NDU后继，不能改count/SHA常量就借用资格。

## 普通 builder / provider

旧 _TypedWorkspaceOwnerBinding 只收旧role/schema且三个owner要求同一 compiler_sha256。当前Core三个实际producer可用不同seed，必须保留独立 CurrentBudgetedCoreImageSelection 的真实role/source/image/compiler关系，不能混旧缓存或删旧比较。

三个owner是普通六参数 source/output/workspace ABI；最终compiler则为48字节参数槽和16字节结果槽，经唯一wrapper初始化预算。接入时保留这两域和原无预算borrowed对象的区别。

下一实际代码块为可复用普通builder：接三实际manifest，沿已通过的7阶段/5调用，保存完整packet→object→link与prepare_compiler_manifest所需14文件。该消费者核实际builder schema、owner、objects和payload，不接受单凭最终manifest自称成功。不要把当前审计目录当永久产品供应者。默认Agent/MCP和原生wheel的该角色注册仍需这个真实builder的安装来源；源码登记不自动完成它。

## 验证范围

三文件登记只做标准库源/数据校验，没有项目import、generator、VM、native或installed-entry调用。已完成的唯一正常compiler调用使用477114B完整HIA，输出650214B与B3逐字同，53原件在2d05107b46fe9c1fcc0e2786880742cfa403bc57的current-core-compiler-originals-001。该成功不因静态登记重跑，也不转成默认交付或三组件新固定点资格。最新normal源和新实际构造图须保留其各自正常验收。
