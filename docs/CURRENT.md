# 当前 HIA 审计与持续实现

本页对应 [V37 架构、机器码、自举与 Agent 接入审计](audit/HIA_ARCHITECTURE_DECISIONS_V37_ZH.md)。**整体仍为 OPEN。** HIA已具有独立语义、直接机器码和限定自举证据；整套宿主退役、完整新f0路径、全语言证明与全部设备交付仍需独立验收。

## 已发布的本轮实现

| 实际提交 | 改动与已验证范围 |
|---|---|
| [06a32ab7](https://github.com/TrillionniumFoundation/Hepta/commit/06a32ab77f6cf7aadc294388b4c81d6b95344d40) | 完整原源码span索引与Agent discovery；原Core检查保留；本地5+6项Source通过，正式Source935与Formal152成功。Native在本版最后观察中仍运行。 |
| [1c2ab84b](https://github.com/TrillionniumFoundation/Hepta/commit/1c2ab84be0e53369f4f09b26d4eaab7f8da43315) | source-bound producer首片：完整候选、四owner和12原件绑定；新policy独立于旧build authority。实际Source7、监督模拟14、两轮共6官方生成命令成功，最终3387文件及1188authority逐项核对。尚未完成service/worker/Runtime新profile选择。 |
| [2b0ca059](https://github.com/TrillionniumFoundation/Hepta/commit/2b0ca0592fd81df886954238c766e711e1415ecb) | 主线29ce关键词生成同步，仅2路径；本地Source22及官方两轮8命令成功。正式后续Source仍失败：容量边界及历史源码固定身份问题，未覆盖或删除失败。 |
| [Runtime b503e211](https://github.com/TrillionniumFoundation/hepta-runtime/commit/b503e211b84365220cc1438ba39a9e7394b54afa) | 原Rust工作流SUCCESS，nextest2779/2734通过，5513次执行、2781唯一名称、2732重叠。独立MCP作业的cold180.2646秒超时失败仍保留。 |
| [Runtime 5526e987](https://github.com/TrillionniumFoundation/hepta-runtime/commit/5526e987d40b3f90dff4a1f3354596fc706b9ee2) | 私有Python复制和环境观察实际完成：9881条目、81件ELF原件；解释器未执行，依赖及运行资格未批准。 |

Root核对了上述自己发布修改的实际commit、parent、完整tree、正文和ref。两个main没有被这些候选分支覆盖。证据见 [V37索引](audit/evidence/v37/index.json)、[producer发布回执](audit/evidence/v37/compiler-owned-producer-publication.json)和[新原CI复核](audit/evidence/v37/ci42-root-review.json)。

## 当前主线与不能移植的资格

最近实际ref观察：Hepta main为 [167e21a8](https://github.com/TrillionniumFoundation/Hepta/commit/167e21a84ee86a46d62b0c9ec600eb25cfb42e14)，Runtime main为 [199cd498](https://github.com/TrillionniumFoundation/hepta-runtime/commit/199cd498309fceed40f11e4ea2844e5e32463a8a)。两者属于并行工作，不能归功于本轮Root，也不能继承旧分支的测试结果。

167e21a8已提交活跃源码8192→8190的纯表达式简化和固定历史fixture分离；正在独立审阅15个路径及原有guard。2b0的原失败保留，不重复制造同样修复。Runtime新source-map范围已经观察，提交自述的原生数量不作为本线程重新验收结论。

既有Hepta16c0原Source934、Formal152与Native66组/1630次/1507唯一ID全部成功；其中cold11、语言1242和keyword5163分别属于不同检查层，不能相加。Runtime81与Hepta96c2的原MCP作业整体SUCCESS：Typed/Resource各40项、67/71实际调用，仍为workspace compile-only。

## 正在推进的具体阻塞

1. 在实际1c2ab84基础上，贯通新profile的service、worker与Runtime调用；保留11公开工具、旧profile、固定f0源及compile-only边界。
2. 复核新main的容量与历史fixture修复，保留活跃编译器和固定历史见证的不同责任。
3. 修订RUNPATH纯字节候选的三个静态问题：沿用原deadline、在类型检查前非阻塞打开、有界目录枚举；再运行已审的Source14。当前仍默认禁用，未执行真实ELF。
4. 完成实际环境依赖与新compiler-owned原生资格。原2/20/180+3预算不变，3MiB仅是新payload合同；完整adapter2秒仍为HOLD。
5. 逐项完成宿主职责替代、实现到ISA的证明、NDU真实净收益和各设备交付。

所有结果绑定其原版本和原方法。旧监督方法的异常wait-relation缺口另行记录；正常完成的Source22不被篡改，新监督方法也不签发逃逸后代不存在的证明。没有设置每小时两项续研任务，也不声称已连续运行40小时或所有blocker已经闭合。

完整论证、性能比较条件、跨平台矩阵与验收顺序见 [V37报告](audit/HIA_ARCHITECTURE_DECISIONS_V37_ZH.md)。历史版本见 [V36固定报告](audit/HIA_ARCHITECTURE_DECISIONS_V36_ZH.md)。
