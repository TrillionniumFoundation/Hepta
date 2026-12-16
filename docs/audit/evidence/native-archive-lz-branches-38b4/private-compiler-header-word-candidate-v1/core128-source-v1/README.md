# 独立 128 函数 private-header Core 源契约

本目录是隔离候选及其完整原件，未改原 127 函数默认选择，也未加入当前 1918 原生来源目录。旧契约来源为 4a53fcfef34719ba55cb6491a5e1b84117e1d40f。完整 portable admission 的既存依赖来自已逐项固定的 1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0，输入清单分别注明来源；这不是宣称对整个 4a53 仓库执行了新门。

## 已发生的结果

独立纯数据 DFS / 容量分析成功。新源契约对原、候选 HIA 分别完整准入，生成完整 projection 和两个 typed BP 请求。四个真实 BP 请求与独立纯数据重建逐字相同；旧、新两个正向控制和六个来源/投影/接口拒绝控制共 8 项通过，15.872498733 秒，0 个新增原生产品调用。候选 Core 仍为 128 函数 / 1527 blocks / 8187 ordinary operations；原整体 128 / 1536 / 8192 容量不变。

| 来源和模块 | 定义 | 实际 imports | 定义加 imports | blocks | 普通 ops | 源码推导外部 relocation sites |
|---|---:|---:|---:|---:|---:|---:|
| 原127 前端 | 63 | 54 | 117 | 920 | 4584 | 1117 |
| 原127 helpers | 64 | 0 | 64 | 606 | 3599 | 0 |
| 新128 前端 | 64 | 53 | 117 | 925 | 4620 | 1116 |
| 新128 helpers | 64 | 0 | 64 | 602 | 3567 | 0 |

两域仍只有前端到 helpers 的导入。按同一 DFS 闭包规则，helpers 加入 f127、移出 f51；f51 转至前端。f45 唯一自递归、其 helpers 模块名、完整类型/资源顺序、所有 CFG 暂存、固定预算及其扣减方式全部保留。上表的 relocation 数是完整调用点静态统计，不是新 ELF 实测。

## 显式来源与逆关系

新增 hepta/hia_private_header_core_contract.py 及独立 prepare CLI，不改原文件。候选 source 和 predecessor source 两者都必须提交。候选 HIA 477549 B / 4bba48ea35f011df44377232ba46595290298138，原 HIA 477114 B / 939ff2b759465793faab3d48725ef51a84fb9028，均严格核全字节 pin 并完整准入。

把 179 个 f127 调用改回 f39，删除完整固定 f127 函数后，必须逐字恢复原 1189419 B canonical Core。原 f39 及八个动态 names-table 读保持原样。完整资源检查的六个共同函数逐字不变；分区函数只把完整 inventory 的 127 改成 128。普通组件 ABI、符号 namespace、18 字节 public wrapper、RDX 扣减、原容量不变。新 schema 和 source profile 明确独立。frame_formula 的文字把旧 local_slots 明确写为实际 maximum_dense_ssa_index，没有改变代码或数值计算。

## 八字节读取的初始化前置

mask 只说明值的低 32 位相同，不能证明高四字节可读。单独数据检查实际 f0 Core：未初始化前缀只可能走三个早返路径，或到 b8 / operation 5 完成 fill_range(w,0,256,0)。此前唯一的 f36 调用是 put(w,432,1)，该函数不读取 buffer 数据。179 个私有读取最大 offset 为 248，八字节范围恰好仍在已初始化的 [0,256) 内。

f127 逆向调用闭包为 106 个 workspace 函数、1320 条同一 w 传递边，没有 w 重绑。这里的计数只针对新 f127 可达闭包，与含原 f39 names-table 域的更大检查集合不同。后续写入不会将字节重新变成未初始化。

保留外部 ABI 原前提：声明的 workspace 必须是完整有效、可读写且持续存活的 1 MiB 借用区域，不得被外部并发失效。局部初始化完成前的故障、终止不算初始化成功。没有赋予直接外部调用私有 f127 的资格。四次此前真实编译帧的 workspace_fill=0 属于那些观测自身；本条初始化关系不靠借用这项条件。

## 保留的两次数据准备失败

- HEADER_INITIALIZATION_V1_TOOL.json：首稿错误要求所有名字叫 w 的通用 helper 调用都传入 w，因五个通用 put(o,...) 调用而拒绝。v2 只检查实际能到 f127 的完整闭包，保留所有有关传递，原失败不改状态。
- CANDIDATE_BUILDER_V1_TOOL.json：独立异常类改名使静态工具的“原 typed checker 全字节不变”断言失败。已生成的 v1 三文件保留在 candidate/。v2 保留原局部异常类名字，六个共同函数逐字相同。两次均为纯数据准备，未调用任何原生产品。

## 仍需闭合的正常链

| 接点 | 现状 | 必要后继 |
|---|---|---|
| 完整源 / typed 请求 | 本轮实际通过 | 保留独立 128 来源及旧 127 默认 |
| 既有三组件 ABI | 类型和原容量兼容的源分析已完成 | 按真实生产记录绑定现有 frontend / object / linker；不能继承旧输出资格 |
| 普通 phase | 原文件固定 127 flag 和原来源 | 新显式 128 phase，保留原 7 阶段 / 5 调用 / inspect 全文与原预算 |
| 普通 builder | 原入口选原固定 source 和 consumer | 独立选择新 source、predecessor 及新 phase，仍逐件绑定实际生产来源 |
| 最终 compiler selector | 原 manifest / 127 checker | 独立 128 manifest schema 与完整 actual receipt 检查 |
| 新 packets / objects / linked image | 本轮未生成 | 原正常有界组件链实际验证完整尺寸、接口、relocation、链接和产出 |
| 语义 / cold | 此前只有四次普通单体编译观察 | 不转授为新模块执行或完整 cold 资格 |

不扩大预算，不新增故障或 installed-entry 夹具，不重跑已失败 fullcold，不追加性能采样选赢家。当前 default=False。
