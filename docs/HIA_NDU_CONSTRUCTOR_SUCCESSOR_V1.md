# NDU 当前构造器身份后继：完整产物与历史比较域

这次修改闭合发布图中 NDU 组件的构造器身份依赖。它提供当前构造器下真实生成的 NDU 产物、两次完整构造结果、完整图与包清单的可逆来源关系，以及当前源代码控制。它没有将组件构造结果提升为完整发布、冷启动、wheel 安装或 Worker 资格。

## 已确认的原因

公开基线 `6727d9d655e8465c165568669fd1ea4976cdf773` 的完整 tree 是 `28a27036ad34cc40577b51fa37a986d781c162cf`。旧 rank contract 的 89 个源码摘要全部与物理文件匹配，21 个 rank role 的范围也完整。实际失配位于外部 normalizer 的身份：发布图的 opcode 9 与发布摘要仍要求旧构造器 `84619bd1…`，普通构造链生成的当前构造器是 `6d9d48b0…`。

这个差异不能通过只改一个常量解决。原生 proof 嵌入 `HIANRM01` normalizer 记录；context 又包含 `HIANKI01` normalizer、proof 与 threshold 身份记录。因此必须独立生成完整的 normalizer、proof、context，再以实际字节冻结新 contract。engine、threshold 和 21 个 rank role 是否保持不变，也必须由实际构造确认。

旧 contract 保持为完整比较前像：18,186 bytes，SHA256 `d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1`。旧 borrowed-u64、strict-response、compiler successor 关系及其原始证明、测试断言没有被修改。

## 实际构造

[`build_hia_ndu_constructor_successor.py`](../tools/build_hia_ndu_constructor_successor.py) 在干净的公开基线 checkout 上运行，入口和终态均核对相同 HEAD、tree、已读取的物理源码与 clean 状态。输入来自新的普通 seed 构造；旧失败任务中已经不存在的可执行文件没有作为可用输入使用。

| 输入 | 完整大小 | SHA256 |
| --- | ---: | --- |
| compiler B3；B1 = B2 = B3 | 646,696 | `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03` |
| 两代自建一致的 source-builder | 819,827 | `a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb` |

前置 B0 明确保留为 seed-only；原 `compile_stage` 子进程界限为 20 秒。随后 observer 先做独立发现，冻结完整输出 contract，再调用原 `stage_ndu_evaluator` 和 `stage_ndu_rank` 完成两遍全部八个发布成员。normalizer 也有两次真实 `source_constructor` 构造。原生调用前保存 program/input 身份和完整字节；返回与异常路径都保留调用结果记录。

实际执行成功：165 次原生调用全部返回 0，stderr 均为空；两组完整八成员逐字节相等。三个阶段分别用时 33.143039、18.439309、32.611592 秒，总 observer 时间为 84.453951 秒。每阶段原 180 秒、每调用原 120 秒上限保持不变。

| 发布成员 | 完整大小 | SHA256 |
| --- | ---: | --- |
| hia-ndu-evaluator-native-build.json | 5,795 | `9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2` |
| hia-ndu-evaluator.elf | 685,362 | `7dbe3f18f329be0124ba1af55bad4358654262e1b0503a7745b56b9f3b76057e` |
| hia-ndu-normalizer.elf | 6,308,553 | `6d9d48b0e72edd87829c490a852abd8702a551d3c69dd5d78ce67e533dcc0f6b` |
| hia-ndu-public-proof.elf | 10,160,412 | `9900e28bfa88ca13bda219870fa8a19049284c73d8e58b2fb5487fb98e4e0e7a` |
| hia-ndu-rank-build.json | 18,235 | `6666b081cae7e9c6c0fedf9a70c4837e35ed104e0ab83c49105975632419a9db` |
| hia-ndu-rank-context.bin | 323,765 | `6e3e8bb30c09191fa3ea57ba7da100680ea49f0a0e66fc52210b158990d8c730` |
| hia-ndu-rank-engine.bin | 4,585,655 | `aff99ce629598700d0aaf19717cde7e9931e8677c10e93602d694f8202400381` |
| hia-ndu-threshold.hiadat | 10,100,891 | `735f15939ea8fbf91283013a1719773d01018683e1fdb417c3f18ce22f2f1706` |

只有 normalizer、proof、context 三个完整产品改变；完整 contract 随之改变。其他产品和全部 21 roles 保持原身份。192-byte context 记录的实际文件也单独保留；它绑定的是本次生成的三个产品身份。

## 完整消费者与图关系

[`hia_ndu_constructor_successor.py`](../tools/hia_ndu_constructor_successor.py) 和对应 author 固定七份完整来源关系：rank contract、完整 evaluator 发布图、完整 package policy，以及四份 host consumer/generator。每份关系都检查完整前后字节大小、SHA256，并验证逆向后再正向回放。物理读取始终捕获当前文件；旧文件作为明确命名的比较数据返回。

发布图保留 1,211 个节点、8 个发布成员、所有 opcode、handle、参数、顺序和长度。只改变节点 `108, 688, 689, 690, 1201, 1203, 1205, 1209` 的八个 32-byte 身份 payload。完整图从 `43e966f3…` 变为 `61cbc903…`，长度均为 101,684 bytes。opcode 9 仍实际检查 normalizer，发布操作仍保留完整 digest；没有取消校验或移除节点。

安装端 rank reader、release member reader、package reader 与 package author 统一选择实际新 contract。原 `borrowed-u32-v95`、`borrowed-u64-v96`、`strict-response-v97` 选项保持不变；新增 `constructor-identity-v98` 为当前明确选项。完整 native package policy 仍有 99 行、91 个源码输入和 8 个发布成员，未增加 native authority 成员。

供普通 prepare 集成的接口为 `load_profile(root)`、`predecessors(read, allow_previous=...)`、`retained_graph(raw, stage, profile=...)` 与 `bind_graph(raw, stage, profile=...)`。只有 `ndu_evaluator` stage 适用本图关系；其他 stage 返回原始完整输入。旧 borrowed-u64 与 strict 关系在新的构造器逆向之后依次执行。

## 原控制、当前控制和四个历史包断言

完整源 gate 实际运行 **53 个控制，53 个通过**，用时 35.637840 秒，保持原 240 秒外层界限。分母为新当前 11、原 strict 8、原 borrowed-u64 12、原 release-members 9、原 package-sources 13。四个历史方法的子进程执行属于这 53 个控制内部，不能再加到总数里。

三个被接入模块的全部原 class 字节、33 个原方法和次序完整保留；release-members 原 9 个控制也没有修改。strict 8 和 borrowed-u64 的构造器前像比较，在捕获完整物理当前源后使用具名的完整前像数据，再读回核对当前源。新当前 11 个控制独立核验当前 89 源码、21 roles、八产物、99 行 policy、所有消费者和完整图。

第一轮实跑保留为 **49/53 通过、2 failures、2 errors**。其中四个失败属于包的历史范围：后续 setup 和资源演进已经超出了旧包断言的端点。它们没有通过删改断言或伪造 current inventory 修复。

[`hia_ndu_package_historical_controls.py`](../tests/hia_ndu_package_historical_controls.py) 仅选择这四个原方法，保持原 ID、顺序和计数，输出中明确标记历史域。方法体在当前源码与公开 `ddcf229f0851a7671e738956ff3fd97bec8485f1` 上逐字节相同。该历史 tree 为 `608978fa660fb73320847f4d8e491b39a6c6ef0d`，完整 9,524 个文件、607,836,622 bytes。

选择器从固定 Git 对象生成整个历史源数据树，逐文件校验 Git blob、模式、大小和物理读回，再用独立解释器执行原方法。它不以一个伪造的 current-profile 字典替代完整来源，也不把历史结果声明为当前 native 或安装资格。对应的当前 package 控制仍在实际当前源上执行。提前检查的另一公开 `f2b85b9…` 历史快照确有 3 个错误，其原始失败也保留；完整 `ddcf229…` 的四个原方法已经实际全部通过。

执行需要显式准备 `6727d9d…` 与 `ddcf229…` 的完整 Git 对象。测试设置 `GIT_NO_LAZY_FETCH=1`，对象不齐会真实失败，不在测试内部隐式联网补齐，也不跳过原控制。

```sh
python -B -m tools.author_hia_ndu_constructor_successor
python -B -m tools.run_hia_unittest_gate \
  tests.test_hia_ndu_constructor_successor \
  tests.test_hia_ndu_binding_successor \
  tests.test_hia_borrowed_u64_ndu \
  tests.test_hia_ndu_release_members \
  tests.test_hia_ndu_package_sources
```

## 尚待整体集成的资格

这份后继源码没有独立重写 `MANIFEST.in`、`SOURCE_FILES` 或完整 native support contract。三份已有 native authority 成员的字节发生变化：rank contract、package policy、evaluator 发布图。它们需要与 stage20、stage24 的其他后继合流后，由原普通 producer 重新生成完整实际合同；现有旧合同不能据此被宣称为当前匹配。

接下来还需在固定公开源码上集成普通 prepare，运行原 NDU 行为控制和完整发布链，再处理 wheel、安装与 Worker 资格。这里所有 `whole_cold_qualified`、`whole_release_qualified`、`native_dag_qualified`、`wheel_qualified`、`worker_qualified` 均保持 false。NDU 对宏观 agent 行为的实际优化收益也没有由这些构造和来源控制证明。

原始记录和失败前序见 [证据索引](hia_ndu_constructor_successor_evidence/README.md)。
