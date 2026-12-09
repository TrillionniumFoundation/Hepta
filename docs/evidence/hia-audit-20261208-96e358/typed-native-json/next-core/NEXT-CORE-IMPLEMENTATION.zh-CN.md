# 原生 typed JSON 到完整 Core 自举：下一步三项工程依赖

范围：实际 F4 基底加已冻结 18 个开发文件。原 77、后继 159 和这次单程序机器码组件是三个独立实证范围。这份说明仅复读固定源码，不新增产品执行，也不把下列建议写成已经实现。

本轮已经补上了最初缺失的非泛型、非递归、标量字段 record 跨模块绑定，并将原始 JSON、HIA facts、HIA 类型与函数 policy、HIA materializer、完整 nominal 检查、entry-only exports、primitive admission、原生前端、B3 机器码生成、原生共享链接和实际调用串起来。单个 `scalar_record_alias` 的 `main(42)` 实际返回 42。下一步不能再笼统描述为“缺少模块图”或“只有 Python 类型解析”；这两点已超出当前事实。

## 1. 将声明与实例引用从单层 record 扩展为名义类型图

**目前缺的是类型语义，首先可实现非泛型、无环的嵌套 record。** `tools/generate_hia_typed_workspace_json.py::capture_type` 仅允许 `name/params/kind/fields`，要求 `params=[]`；`capture_reference` 只捕获字符串引用。`tools/generate_hia_typed_workspace.py::declarations` 仅接纳 record，`references` 明确拒绝字段引用的 identity >= 4096；`signatures` 以字段个数作为 record 宽度。因此即便只用两个声明、一个函数、两个字段，合法的“record 字段引用另一个 record”也会被拒绝，扩大 128/1536/8192 等上限无济于事。

第一小片应新增明确版本的字段依赖及布局计算：在 HIA 中解析每个字段的声明来源、检查完整声明图无按值环、计算递归展开后的槽宽，同时一直保留 origin identity。materializer 必须只改实际 typeref occurrence，不能按字符串或最终布局合并不同声明。公开类型或导出签名经过嵌套字段暴露的来源类型，需要预先确定可见性规则；建议延续目前拒绝私有类型泄露的合同，并对未使用的公开声明照样检查。

现有参考规范入口是 `hepta/hia_program_composite.py::_Types._reference`、`_Types.resolve` 和 `_Types` 的按值环检查。它们可提供独立预期，不能成为运行时 Python resolver。随后再分别纳入 enum 的判别标签/字段、有限泛型实例的参数身份；这三种语义不宜用一个“接受任意 kind”补丁混在一起。当前 materializer 固定输出 `hepta.hia.composite.v1`，因此 profile 升级也必须显式，不能悄悄改变现有 v2。

最小验收包括：跨三模块嵌套别名正例；同布局不同内层 origin 拒绝；空 record 与 unit 字段的宽度区别；未使用声明中的未知字段类型、按值环及私有类型泄露拒绝；展开后 16 参数槽/6 返回槽原边界；最后保留一条实际机器码调用。原 68 例及 v1 拒绝域继续完整运行，不更改旧 bounds。

## 2. 在跨模块边界保留资源、借用和效果合同

**当前 scalar/record policy 尚未承载已有 Core 的资源语义。** `generate_hia_typed_workspace.py::scalar` 只给 12 个标量类型分配 primitive identity；`readbuf/mutbuf/buffer/chain` 只被列为保留名字，不能伪装成本地 nominal 声明，也没有被接纳为合法内部签名。新 materializer 仍固定 composite v1。因此这条开发入口不能因为经过已有 primitive admission，便宣称覆盖任意资源签名、returned loans、partial records 或任务状态。

下一可控小片是内部模块函数之间的借用参数/返回来源传递，公共入口仍保持原 scalar ABI。需在 HIA 类型事实中区分标量、资源及名义身份，保持参数来源和权限；如果启用 returned-loan 合同，应明确转到原有支持它的 composite profile。字段路径与原参数名必须在重命名后仍绑定同一声明，不能把借用降成普通 u64，也不能由宿主补一个 slot 编号来跳过验证。

参考入口 `hepta/hia_program_composite.py::_Elaborator.loan_origins` 已要求返回来源是真实 incoming loan-only 参数，核对字段路径与 mutability；`flat_parameters` 保留 external/ownership 信息，primitive Core 再核 ancestry、CFG join 和每个 call。下一片应接这些已有合同对应的原生 owner，不重新发明较弱规则。现有公开标量结果至多一个的限制继续保持。

最小验收为一个跨模块只读借用正例及明确非法集：mut→read 与 read→mut 的方向区别、别名后来源不匹配、函数返回新造借用、借用持有期间 drop/move、CFG 合流的祖先不一致、未使用函数中坏合同、未消费 owner，以及 entry 公开资源参数仍拒绝。全部应在擦除前和最终 Core admission 各自经过对应原生阶段。54 个 opcode 名字的库存不等于这些签名与状态组合已经覆盖。

## 3. 把已经跑通的多 owner 开发链接入可冷重建的原生交付入口

**本次真正的剩余工程边界是原生阶段的组合、作者闭包和交付准入。** `hepta/hia_typed_workspace_json_native.py::link_typed_json` 仍由 Python 分配私有缓冲、调用六个原生图像和一个独立 nominal executable，并生成/检查元数据；它没有宿主 JSON 类型解析器，但也不是一个复制后即可独立运行的单 ELF。`tools/generate_hia_core_workspace_pipeline.py` 的既有 packer 只编排 v1 workspace/admission/frontend/compiler 四阶段，不能直接替换为 typed 链，尤其不能跳过 nominal-before-erasure 或 entry-only projection。

最短接线应先为 typed 链建立完整阶段清单与来源绑定，复用既有原生 packer 的错误协议、独立 arena 与原容量，明确处理 nominal 可执行程序的输入/输出契约，再接前端/编译/链接。当前各阶段均在原函数/块/指令上限以内，不代表可以把所有代码合并到已接近容量上限的 B3 中；应保留显式阶段边界，不提高旧上限。一个新的 HIA 编排/transport owner 比增加 Python payload 处理更符合当前目标。

同一新来源必须实际重建所有新图像、生成其 manifests 和安装资源，再在真正的冷构建输入与正式入口上验证。现在复用的 B3 与 nominal 是开发依赖；旧 cold 的哈希相同、159 全通过或此次 `main(42)` 成功，都不能代替这个新来源闭包。Python 作者仍使用现有 `ast`/`Builder`/`render_assembly` 生成 checked-in HIA，因此“整个作者/编译工具链已摆脱宿主实现”也尚未成立。

最小验收应包含：固定阶段遗漏/调换、旧 source-image 配对、nominal 拒绝不得被后级接受、entry 筛选不得扩大权限、每阶段空间/错误码传播、复制到无包默认值的私有目录仍能用明确绑定入口运行、同源冷重建并比较产物，以及原 159 加本次功能正例。新阶段的证明需单独说明；旧 7 模型/114 theorem 没有自动证明类型图组合、资源跨模块映射或新编排实现。

## 范围结论

建议按 1 的无环嵌套 record 小片 → 2 的内部借用合同小片 → 3 的正式组合与同源冷重建推进。它们是最短的明确依赖切片，不是声称完成三步便已覆盖整个 Core、FFI、并发、任意对象链接或所有目标平台。每一步都应有自己的完整输入、原预算及独立正负控，保留所有旧拒绝和失败证据。
