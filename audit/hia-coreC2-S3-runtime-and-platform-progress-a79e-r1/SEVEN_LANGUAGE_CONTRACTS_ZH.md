# C2 七项语言契约静态核对

## 固定范围

本审查固定 Core `a323ea9b3d5ecbb4aa904b5a147e1d6c1f20b239`，tree `c245ccb8249ba4fb4f6fc49593af4b07e55dac29`，7303 文件 / 296144282 字节。所列生产和测试源码均从该树 rows 指定的 Git blob 读取并重算长度、SHA256、Git blob。此次为静态审查，未运行 Python、测试、编译器或 Mac 产品；测试名表示现有控制锚点，不表示本次通过。

## 1. 注册表同源

已实现。hepta/hia_language_registry.py:language_registry（254起）组合实际 schema_registry、opcode_catalog、assembly_language_profile、build_profiles、module_build_profile_registry、source-map、module/package、optimization 与 migration_declaration。mcp_schema_projection 直接取 hia_agent_contract.catalog，而不是维护另一份工具 schema。模块声明会核实际 producer 格式、目标和数量上限，发现漂移拒绝。

SDK 可直接读该注册表；hepta/cli.py:agent_capabilities（18）原样放入 language_registry；hia_agent_service.py 初始化（833–835）把同一结果存为 discovery artifact。tools/generate_hia_language_registry.py:outputs（52）由同一模型生成 registry JSON、Markdown、MCP schema projection，以及 CURRENT 的有限 compiler-capacity 区段；--check（60）逐完整输出比较。

现有锚点：
- tests/test_hia_language_registry.py:LanguageRegistryTests.test_mcp_projection_preserves_all_application_contracts（214）
- test_assembly_catalog_drift_refuses_discovery（223）
- test_generated_projection_and_current_capacity_are_fresh（383）
- test_actual_agent_describe_contains_exact_registry_bytes（417）
- RouteGrammarDiscoveryTests.test_both_discovered_routes_admit_the_same_explicit_core（648）

具体新发现：ordinary_execution_modes（247）实际返回完整 [Mac, Linux-owned]；tests/test_hia_macos_scalar_agent.py:113 原方法仍在117–119断言三个入口仅 [Mac]，是确定的夹具漂移。已准备单span候选，完整列表互等且包含原 Mac cap；生产列表不裁剪。此修复尚未执行。

## 2. Canonical Core

已实现为按显式 schema 保持的统一语义入口，不是把所有版本自动改成某个最新 header。hia_program.py:verify_program（1045）对手工构造的 VerifiedProgram 也重读 canonical_bytes；structured_bytes 必须重新展开并与完整 Core 相等。primitive 路径检查每个函数和 CFG 边；composite 由原 elaborate_program 展开后再完整验证。hia_schema.py 明确 composite.v1→Core v6、v2/v3→v7、v4→v8，primitive v1–v9 保持各自版本。

hia_agent_assembly.py:assemble_program（641）→_admit_assembly_document（660）→verify_program；render_assembly（722）重新验证并强制 assemble(rendered).canonical_bytes 与原 Core 全字节相同。canonicalize_assembly（762）同样检查完整字节，不只比较摘要。hepta/cli.py:_admit_program_input、SDK verify_core（hia_core_api.py:5）和 Agent _hia_candidate（1933）使用这些相同入口。hia_routes.py:admit_route（147）拒绝 context override。

现有锚点：
- AssemblyV2Tests.test_expansion_preserves_exact_core_and_wrapping_behavior（test_hia_assembly_v2.py:35）
- test_cli_import_format_and_check_share_the_exact_core（75）
- AssemblyV2AgentTests.test_import_has_exact_core_and_complete_readable_source_map（114）
- RouteGrammarDiscoveryTests.test_both_discovered_routes_admit_the_same_explicit_core（648）

边界：canonical 相同是同一显式版本和同一次确定展开后的完整字节关系。显式跨版本迁移本来有不同 schema/Core identity，必须使用第7项独立关系，不能承诺跨版本 hash 相同。每个 producer 仍有自己的明确版本/类型/target 接受域，注册表不会扩大它。

## 3. Source map

已实现普通 hosted 完整 source graph，并具有少数显式原生上下文适配。hia_complete_source_map.py:verify_source_with_map（831）只接收原始 immutable UTF-8 bytes，使用实际 JSON/assembly parser token 与实际 composite elaborator origin 建图；返回时保 source/core 两个 identity、字节偏移/Unicode列、所有值定义使用、边参数、借用来源、call/return、synthetic expansion 关系。validate_complete_source_map（928）重新从原输入与准入重建完整 map，再作 canonical wire 全比，不能凭 sidecar取得准入。

SDK hia_core_api.verify_source_with_map（55）/validate_complete_source_map（90）、hosted CLI _source_map_main（cli.py:404）和普通 Agent import（hia_agent_service.py:1979起）共用这条路径。模块路径 hia_module_source_map.link_module_workspace_with_map（236）及 hia_core_api.link_module_workspace_with_complete_map（73）绑定原一次 native graph；map请求不会再解析名称第二次。hia_context_source_map.py:context_source_map_profile（25）额外提供同 VerifiedProgram＋live v4 arena，以及实际 Mac selection下 primitive JSON metadata。

现有锚点：
- CompleteSourceMapTests.test_all_primitive_versions_keep_exact_core_and_complete_identities（103）
- test_nested_borrows_end_and_drop_keep_related_definition_positions（147）
- test_map_mutation_cannot_modify_core_and_forged_graph_is_rebuilt（297）
- CompleteSourceMapSelectionTests.test_sdk_and_cli_use_the_same_live_profile_and_exact_map（564）
- AgentCompleteSourceMapTests.test_ordinary_import_pages_match_the_same_sdk_graph_and_replay（692）
- ContextCompleteSourceMapTests.test_live_v4_same_bytes_foreign_verified_object_refuses（298）
- test_module_complete_metadata_refuses_interface_boolean_integer_alias（411）

尚未闭合域是明确拒绝/不可用：通用native/closed或v3 intake、无origin协议的selected composite owner；Mac显式context只primitive JSON，mcp_entry=None；模块package JSON诊断仍只结构路径无文本span。object/machine source maps另有限x86 ELF ET_REL指令范围，不提供已加载地址。metadata失败不应伪造完整map或提供执行资格。

## 4. Module 与包

已实现。hia_module_interface.py:_link_module_workspace_with_projection（406）先验证target、typed closed wrapper，再经 _link_adapted_workspace（430）的一次原native graph与完整Core准入；_resolved_interfaces（323）按实际resolved函数核params/results/effects/return_loans和private ABI。interface推导适配（358）明确只是当前provider的描述，不伪称独立consumer需求已证明。

SDK link_module_workspace/build_module_workspace由hia_core_api（673/685）公开。hia_module_package.py:create_module_package_lock（293）、link_locked_module_package（310）、build_locked_module_package（328）保持本地显式依赖、精确原文件、目录/符号链接/硬链限制、锁定Core及每次重新准入，专用CLI是python -m hepta.hia_module_package。

自举对象续接已经有真实生产代码：ModuleSelfhostProducer（hia_module_selfhost_producer.py:86）需要五个显式选择字段，两套manifest SHA；_admit_until（215）使用一次真实graph/接口/whole Core，build_workspace（250）在编译前重新准入并比较完整canonical Core、interfaces、binding wire，再调用原 _build_linked_module_selfhost（module_interface.py:649）。Agent create/verify/emit入口、fresh admission及durable replay也已接入，不是只有schema声明。

现有锚点：
- NativeModuleInterfaceTests.test_contracts_use_one_actual_native_graph_invocation（352）
- test_matching_interface_records_do_not_bypass_actual_call_type_or_effect_checks（398）
- test_returned_loan_positions_bind_real_provider_bodies_in_v8_and_v9（416）
- NativeModulePackageTests.test_lock_is_reproducible_after_relocation_and_all_explicit_source_formats_work（126）
- ModuleSelfhostContinuationSourceTests.test_one_graph_passes_entire_checked_object_and_absolute_deadline（184）
- ModuleSelfhostProducerSourceTests.test_emit_rechecks_all_canonical_bytes_interfaces_and_operator_selection（286）
- ModuleSelfhostAgentSourceTests.test_retained_selection_boolean_type_drift_is_refused_before_fresh_graph（493）
- ModuleSelfhostAgentNativeTests.test_whole_cross_module_object_and_durable_replay_preserve_canonical_core（121）
- test_v8_v9_internal_returned_loans_retain_origins_and_release_owners（169）

仍需区分能力与资格：typed MCP旧route是v8 scalar executable；新module-selfhost是v8/v9 Linux x86 object-only、无slot/evaluate/adopt/执行/后端证明，公开module_selfhost_mcp_profile仍MCP_available=false、Rust_MCP_transport_qualified=false。该false不能误读成没有代码，也不能提前改true。package本身不是MCP import格式；ordinary hia build的module-selfhost前端、nominal type linking及全平台交付仍未承诺。

## 5. 便利语法

已实现有限且明确的 hia-asm.v2，旧v1语法不放宽。hia_agent_assembly.py:assembly_language_profile（53）和 _parse_assembly_document（299）列出四类：字符串外#注释、entry block(*)复制显式形式参数、带类型const literal、带类型call callee(arguments)。parser展开后仍走原 whole-Core checker；canonical renderer固定输出v1，并逐字验证同Core。return_loans依然显式formal/null，effects、integer overflow/cast mode、ownership/release都由原语法和操作明确承担。

现有锚点：
- AssemblyV2Tests.test_v1_and_required_semantic_fields_remain_explicit（56）
- test_comments_do_not_consume_quoted_attribute_content_or_allow_controls（67）
- test_direct_machine_execution_consumes_canonicalized_v2_core（98）
- CompleteSourceMapAssemblyTests.test_typed_const_and_call_keep_actual_literal_callee_and_generated_fields（405）

边界：这不是自动类型/效果/清理推断，也不允许把v2便利写法提交为v1、对未知header回退或为不支持的后端制造支持。若后续要增加便利语法，需要扩实际parser、明确展开、原Core全字节等价与来源映射；现有四类不缺实现。

## 6. Machine plan

x86路径已实接SDK/CLI/MCP：hia_machine_plan.py的v1–v5是独立plan，_reference_validate_plan（140）冻结bounded plain JSON并核exact字段、core_sha256、layout、scratch、encoding和显式value_registers。_reference_register_assignment_witness（68）核闭block inclusive lifetimes、所有edge源先暂存；v4叶寄存器有完整opcode白名单，v5另有compact_frame_witness。选择不会修改portable Core或触发自动优化搜索。

hia_core_api.build_core（457）明确backend/target路由；Agent _subject（2241）用同plan validator，_hia_emit（2790）要求exact subject-bound lowering_refinement receipt再编译。原selfhost、hosted ARM scalar路由继续拒plan。

AArch64布局已经真实消费：hia_machine_plan_aarch64.py:validate_plan（39）核独立schema/target/Core、完整function/block排列和4/16/32/64 alignment；hia_program_aarch64_direct.emit_program_aarch64_direct（759）重验证Core，将plan交_Emitter并从实际text/object生成layout。build_profiles（core_api.py:190）和hosted CLI --machine-plan已公开它。

现有锚点：
- MachinePlanValidationTests.test_default_plan_is_byte_identical_and_plan_changes_are_sealed（65）
- MachinePlanExecutionTests.test_independent_scratch_selection_and_layout_observations（106）
- PublicMachinePlanBuildTests.test_both_public_builders_publish_the_planned_object_and_identity（83）
- test_changed_plan_between_emission_and_publication_is_rejected（148）
- AArch64MachinePlanTests.test_default_none_preserves_every_original_9078_object_and_text_byte（545）
- test_layout_binds_actual_object_functions_blocks_padding_and_frames（564）
- AArch64HostedMachinePlanCliTests.test_explicit_cli_plan_binds_the_actual_sdk_object_plan_and_layout（834）

实际剩余缺口：C2 AArch64仍layout-only、register_assignment=false；registry arm_register_plans_supported=false准确。此前独立ARM register consumer/70控成果不在C2，中央显式profile的CLI/SDK/MCP选择、实际后端再准入和更新后的registry/生成文档仍需独立合流/新资格。不可通过把x86 schema改target或只开flag补齐。物理后端refinement/平台运行证据必须独立于Core与plan检查。

## 7. 显式 migration

已实现共享dispatch与两个有限行为关系。hia_core_upgrade.py:_migration_implementations（817）是唯一adapter/target闭表，select_migration（962）在输入/副作用前拒未知pair。migrate_program（1016）冻结原wire，执行原adapter，独立检查source/target，保原input identity及adapter receipt，再由verify_migration_behavior检查有限关系。SDK migrate_core（hia_core_api.py:25）、CLI _migration_main（322）与Agent change.kind=migrate（service.py:1951）共用它。

现有adapter包括升级v6/v7、明确legacy nominal-v2 importer、显式v8→v9。旧有限scalar关系和现代 hia.migration.resource-cfg.v8-to-v9.v1 分开：现代关系保CFG/terminator、effect/returned-loan接口、ordered resource/call barrier、首trap与资源状态耦合；支持域之外或solver不确定保持unknown，不从目标准入推等价。整个迁移本来不保持跨schema同hash。

现有锚点：
- UpgradeTests.test_v2_collision_is_rejected_even_for_accepted_local_v2_bytes（103）
- MigrationBehaviorRelationTests.test_first_trap_order_is_not_discarded（241）
- test_solver_absence_wrong_version_and_unknown_do_not_grant_equivalence（320）
- ModernMigrationBehaviorTests.test_real_owned_bytes_and_complete_resource_ledger_agree（662）
- test_first_trap_order_and_resource_trap_ordinal_are_preserved（739）
- test_changed_returned_formal_origin_is_rejected_before_solver（771）
- ModernMigrationEntryTests.test_sdk_cli_and_exact_primitive_map_bind_the_same_versions（975）
- test_mcp_preserves_request_identity_and_never_adopts_source_equivalence（993）

明确未覆盖：未列版本pair、v9 downgrade/资源重写/新增v9 word-memory语义、nominal expansion完整行为关系和原span、termination/cost/generalbackend。native CLI和selected native/producer Worker migration明确不支持且无hosted回退。ordinary MCP返回迁移candidate不自动adopt，也不把source→target行为关系冒作当前context→candidate关系。

## 当前应推进的具体事项

1. 已确认并提交Mac registry fixture单span；统一下一Core候选，原18/65自然门在新真实pair执行，不在已知错误C2上盲跑。
2. C2七项大部分已有生产实现，不能把待验证平台/安装链与语言入口本身混为缺失；也不能把静态源码/已有测试名升级成这次通过。
3. ARM寄存器计划的中央profile路由是明确产品缺口；现有A64布局路径无需重写或破坏旧schema。
4. module-selfhost新operator路由仍需该最终tuple的Runtime/Worker/安装链资格，旧false标记和object-only拒绝边界继续保留。
5. source-map和migration的未支持上下文由当前实现明确拒绝。扩大它们属于单独profile工作，不应隐式fallback或用标注替代执行。

Mac65和其它产品预算/源树保持不变。新R2或后继C3未用待定身份启动任何门。
