from pathlib import Path
import json

P=Path(__file__).resolve().parent
BASE=P.parent
report=P/'HEPTA_ARCHITECTURE_AUDIT_38B4_ZH.md'
s=report.read_text()
assert '## 当前冻结来源与本轮实际结果' not in s
start=s.index('已经完成正常包生成的上一份组合来源是')
end=s.index('完整目录中的',start)
history=s[start:end]
s=s[:start]+s[end:]
start=s.index('原先待接的四项原生输入')
end=s.index('### 本轮已经落地的修改',start)
history+=s[start:end]
s=s[:start]+s[end:]
intro='''## 当前冻结来源与本轮实际结果

| 用户关心的命题 | 当前证据支持的结论 |
| --- | --- |
| 独立智能化汇编语言 | 有独立 Core、类型／effect／资源语义及直接生成路径；更精确地说是面向 Agent 的有类型抽象汇编 |
| 自己编译完整后端 core | 有有限自举与多对象基础；整套一般借用、循环、递归和多结果模块闭环仍未完成 |
| Agent 经 MCP 使用 | 已有 11 工具协议与 Runtime 集成；第 12 个 slot 观察工具正在落实，新观察身份须贯穿持久幂等层 |
| 完全由 Agent 决定优化 | 可以把候选与盈利性选择移到 Agent；确定性的语义降级、编码、ABI 与重定位仍由工具正确执行 |
| NDU 优化宏观行为 | 可用于搜索、测量、调度和停止决策；当前没有超过强普通基线的端到端收益证据 |
| 形式化绝对安全 | 已有不同有限域的形式化与最终机器码检查；没有无条件、全语言、全环境的绝对保证 |
| 全面超过 Rust/C++ 性能 | 未成立；有局部收益、相近结果与退化，需同任务完整成本比较 |
| 一套源码覆盖所有 LAN 设备 | 共同子集可分别生成目标产物；完整产品与全部手机能力尚未覆盖 |

最新正常包已冻结为 **27cf72205df9af0c740f13c1f54acc078ee2b0df**，树 **21d6514982d9a055a45e321b7de81a98d41835b2**，共 **11,344 文件、722,051,693 字节**。真实正常 package run **49653875265** 的生成、原检查、8 项控制全部通过；三阶段约 14.803、12.246、17.758 秒，外层 52.746 秒。完整原 ZIP 30 个成员、32,548,549 展开字节、340 份旧端点和两个 Git Merkle 树均已核对；原生合同的 1,912 项输入摘要全部与这份来源一致。[50]

这份来源自己的 source53 原 run **49661615011**、job **152961452148**、attempt 1 已得到 **53 通过、零跳过、rc 0、未超时**；测试 owner 68.411 秒，外层 73.978 秒。完整 12 个原成员、全部来源物理映射、runner、raw commit 与日志对应已核读，待更新原生输入清单为空。仍须接续同来源的 61 次预种、11 项正常准备与 construct/cold/install 原链；前一来源的成功不迁移到这里。[51]

源码投影的跨模块签名补全为 **fd716859**：仅在真实参数类型之前加入原序的参数名序列，修复两个同类型借用参数的 returned-loan 归属表达。新增真实控制实际通过，原 10 项方法保持不变且未重复运行；源码和独立同行审查均已公开。[52]

归档候选已完成真实 HIA→Core→投影→机器码生成，两份程序共 6 次原生构建调用全部通过。两份 native Core 与完整 portable Core 的原字节一致；候选机器码却增长 3,317 字节、约 2.39%，所以没有登记为性能改进。目标归档代码尚未执行，候选也没有混入上述冻结来源。[53]

'''
marker='### 本轮已经落地的修改'
s=s.replace(marker,intro+marker,1)
old='1c4823 是最后实际执行了上述 source53 和 61/11 的组合来源；1c2a56cd 保留它真实生成的合同。它们尚未作为完整原生交付合并至 Hepta 主分支。'
new='1c4823 是已有 source53 与 61/11 原件的前一来源；1c2a56cd 保留其真实合同，27cf7220 是其后正常生成并通过自身 source53 的完整来源。它们尚未作为完整原生交付合并至 Hepta 主分支。'
assert s.count(old)==1;s=s.replace(old,new)
needle='公开消费者从完整原字节重建关系，拒绝把公开 `VerifiedProgram` 或 `admitted: true` 当作权限。旧 v8 两条 profile 对当前 v9 输入仍实际拒绝。[47]'
addition=' 后续独立审查发现通用 import signature 缺少 returned-loan 所引用的形式参数名；完整 body/pin 与重生检查仍在，实际 f15/f37 不含该情形。后继 fd716859 仅增加 70 字节参数名序列，并加入真实双 readbuf、返回第二个参数的控制，实际 1 项通过／零跳过，57 文件物理前后相同；不扩大成原生对象 ABI 或 whole-Core 自举资格。[52]'
assert s.count(needle)==1;s=s.replace(needle,needle+addition)
s=s.replace('最高 SSA 从 1,419 增至 1,458','SSA 槽位需求从 1,419 增至 1,458')
needle='这是源码生成和准入，没有运行完整作者入口、native codegen、VM 或目标机器码，也不是性能计时。[49]'
replacement='该首次观察是源码生成和准入。[49] 后续使用实际原件中的 HIA seed assembly、projector 与 cold bulk-word backend，旧／新各 3 次调用全部成功；两份完整 native Core 字节分别与已有 canonical Core 精确相同。旧 flat 机器码为 138,523 字节，新为 141,840 字节，增加 2.39%；6 次构建外层共 3.348 秒。没有执行产出的归档代码，也没有运行安装入口，不能将构建时间当成运行性能。[53]'
assert s.count(needle)==1;s=s.replace(needle,replacement)
start=s.index('本地执行接口已恢复，但先前工作区没有随之恢复；')
end=s.index('\n\n---',start)
s=s[:start]+'当前实际完成的是前置子门：正常包、同源 source53、前一来源的原生准备、完整 Core 投影及新归档候选的实际机器码生成。下一步继续同源 61/11→construct/export→完整 cold/post/install 原链，并完成第十二项工具和预算跨模块 profile 的实际代码与控制。原整链的 180 秒超时与已安装 rebuild rc65 都仍待各自原件闭合；九项总出口保持原标准，不能把局部通过相加为全闭环。'+s[end:]
marker='## 依据与边界说明'
s=s.replace(marker,'## 前期失败与来源链原件\n\n以下保留前期实际状态及其修复因果；本节的“当前／下一次”均属于相应历史观察，最新状态以上方冻结来源段为准。\n\n'+history+marker,1)
s+='''[50]: https://github.com/TrillionniumFoundation/Hepta/blob/41c2c1c2e9a89eafcd96dc1ba512b691b64d2942/docs/audit/evidence/normal-after-native-prepare-38b4/v1/README.md
[51]: https://github.com/TrillionniumFoundation/Hepta/blob/1db154160c64e5050afbff53d081eb55c2e5bfde/docs/audit/evidence/native-archive-lz-branches-38b4/after-native-prepare-source53-original-v1/LOCAL_READBACK.json
[52]: https://github.com/TrillionniumFoundation/Hepta/blob/63397b02577b133b8264a1e2361f8c64e6df1f7e/docs/audit/evidence/selected-core-named-ssa-38b4/current-package-source-v1/current-admitted-projection-002/ORIGINAL_READBACK.json
[53]: evidence/archive-get-candidate-38b4/v1/native-emission/README.md
'''
(P/'REPORT_V7.md').write_bytes(report.read_bytes())
report.write_text(s)
r=json.loads((P/'ROOT_REVIEW.json').read_bytes())
(P/'ROOT_REVIEW_V7.json').write_text(json.dumps(r,indent=2)+'\n')
r['schema']='hepta.architecture.audit.root-review.v8'
r['prior_report_commit']='9375d9695f334aaba28aea0cfa3ac048ae890d0d'
r['previous_actual_source_v7']=r['source']
r['source']={'commit':'27cf72205df9af0c740f13c1f54acc078ee2b0df','tree':'21d6514982d9a055a45e321b7de81a98d41835b2','files':11344,'bytes':722051693,'normal_package_passed':True,'source53_passed':True,'whole_cold_qualified':False}
r['previous_source53']=r['source53']
r['source53']=json.loads((BASE/'after-prepare-source53-root-peer-001/ROOT_ORIGINAL_READBACK.json').read_bytes())
r['normal_61_11']['source']='1c4823c96d1223ced35020124fc4467e92bdf9c5'
r['normal_61_11']['qualification_transferred_to_new_source']=False
r['next_normal_package'].update(last_observed='completed success',qualified=True,qualification_scope='normal package generation, check and eight controls only',actual_root_readback=json.loads((BASE/'normal-after-prepare-original-001/ROOT_READBACK.json').read_bytes()))
r['current_compiler_projection']['return_origin_correction']={'source':'fd71685980c32c253ac04d48f9947554c4373f3a','helper_added_bytes':70,'focused_tests':1,'skips':0,'outer_ns':215435710,'old10_reexecuted':False,'peer':'cc41ca8758f93a108eea83a1f4d1975967c03438','evidence_commit':'63397b02577b133b8264a1e2361f8c64e6df1f7e','whole_native_qualified':False}
r['archive_get_candidate']['actual_native_emission']=json.loads((BASE/'archive-get-candidate-001/native-emission-001/ROOT_DATA_READBACK.json').read_bytes())
r['archive_get_candidate']['native_compiler_executed']=True
r['archive_get_candidate']['output_archive_code_executed']=False
r['archive_get_candidate']['budget_scope']='Standard-entry source-model margin; arbitrary depleted-budget equivalence is not claimed. Actual seed compiler emission passed, output archive code was not run.'
r['all_blockers_closed']=False
(P/'ROOT_REVIEW.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'report_bytes':len(report.read_bytes()),'review_bytes':len((P/'ROOT_REVIEW.json').read_bytes())}))
