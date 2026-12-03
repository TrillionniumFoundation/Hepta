"""Read complete fixed Core, inspection and original regeneration evidence; no tests rerun."""
import hashlib,io,json,os,pathlib,signal,stat,subprocess,time,urllib.error,urllib.parse,urllib.request,zipfile
REPO="TrillionniumFoundation/Hepta"
CONFIG=json.loads("{\"core_selectors\":[\"tests.test_hia_core_only\",\"tests.test_hia_core_source_domains\",\"tests.test_hia_artifact_inventory_source_history\",\"tests.test_hia_delivery_source9_history\",\"tests.test_hia_retained_control_reader_successor\",\"tests.test_hia_release_contract\",\"tests.test_hia_source_release_cold_admit_authority\",\"tests.test_hia_native_release_dependencies\",\"tests.test_hia_native_value_profiles\",\"tests.test_hia_native_future_profiles\",\"tests.test_hia_release_owner\",\"tests.test_hia_cli_native.CliSourceTests\",\"tests.test_hia_json_wire_native.WireSourceTests\",\"tests.test_hia_complete_output_observation\",\"tests.test_hia_agent_identity_source_binding\",\"tests.test_hia_source_suffix\",\"tests.test_hia_empty_native_selectors\",\"tests.test_hia_fixed_word_access\",\"tests.test_hia_original_select_fragments.SourceSuffixConsumerTests\",\"tests.test_hia_evidence_archive\",\"tests.test_hia_retained_evidence\",\"tests.test_hia_core_workspace_facts_native.CoreWorkspaceFactsSourceTests\",\"tests.test_hia_core_workspace_materialize_native.CoreWorkspaceMaterializerSourceTests\",\"tests.test_hia_core_string_accounting\",\"tests.test_hia_structure_traversal\",\"tests.test_hia_capability_renaming_native.CapabilityRenamingSourceTests\",\"tests.test_hia_core_module_graph_native.CoreModuleGraphSourceTests\",\"tests.test_hia_source_head_identity\",\"tests.test_hia_qualification_status\",\"tests.test_hia_integrated_workflow\",\"tests.test_hia_core_workspace_json_native.CoreWorkspaceJsonSourceTests\",\"tests.test_hia_core_workspace_json_cli.CoreWorkspaceJsonCliSourceTests\",\"tests.test_hia_core_workspace_pipeline.CoreWorkspacePipelineSourceTests\",\"tests.test_hia_agent_identity_native.AgentIdentitySourceTests\",\"tests.test_hia_scalar_reference_native.ScalarReferenceSourceTests\",\"tests.test_hia_cnf_native.CnfSourceTests\",\"tests.test_hia_direct_call.DirectCallSourceTests\",\"tests.test_hia_agent_slice_native.AgentSliceSourceTests\",\"tests.test_hia_agent_read_page_native.AgentReadPageSourceTests\",\"tests.test_hia_agent_schema_native.AgentSchemaSourceTests\",\"tests.test_hia_agent_installed_resources.AgentInstalledResourceSourceTests\",\"tests.test_hia_sqlite_snapshot_native\",\"tests.test_hia_agent_stdio.AgentStdioSourceTests\",\"tests.test_hia_mcp_request_native.McpRequestSourceTests\",\"tests.test_hia_mcp_reply_native.McpReplySourceTests\",\"tests.test_hia_mcp_terminal_native.McpTerminalSourceTests\",\"tests.test_hia_mcp_negotiation_native.McpNegotiationSourceTests\",\"tests.test_hia_mcp_connection_native.McpConnectionSourceTests\",\"tests.test_hia_mcp_catalog_native.McpCatalogSourceTests\",\"tests.test_hia_mcp_uri_native.McpUriSourceTests\",\"tests.test_hia_agent_snapshot_native.AgentSnapshotSourceTests\",\"tests.test_hia_agent_snapshot_json_native.AgentSnapshotJsonSourceTests\",\"tests.test_hia_agent_entry\",\"tests.test_hia_elf_linker.ElfLinkerSourceTests\",\"tests.test_hia_core_json_cli.CoreJsonCliSourceTests\",\"tests.test_hia_program_selfhost.SelfhostBuildSourceTests\",\"tests.test_hia_selfhost_word_io.WordIOSourceTests\",\"tests.test_hia_selfhost_emitter_words.EmitterSourceTests\",\"tests.test_hia_sha256_stream_native.Sha256StreamSourceTests\",\"tests.test_hia_sha256_stream_transition_equivalence.Sha256StreamTransitionSourceTests\",\"tests.test_hia_sha256_native.Sha256HiaSourceTests\",\"tests.test_hia_json_preflight\",\"tests.test_hia_json_preflight_native.JsonPreflightHiaSourceTests\",\"tests.test_hia_json_decode_native.JsonDecodeHiaSourceTests\",\"tests.test_hia_json_canonical_native.JsonCanonicalHiaSourceTests\",\"tests.test_hia_selfhost_exports.ExportSourceTests\",\"tests.test_hia_core_json_frontend_native.CoreJsonFrontendHiaSourceTests\",\"tests.test_hia_selfhost.SelfhostSourceTests\",\"tests.test_hia_selfhost_linked_observer.LinkedObserverSourceTests\",\"tests.test_hia_linked_observer_build_custody\",\"tests.test_hia_native_mapping_native.NativeMappingSourceTests\",\"tests.test_hia_publication_measurement_native.PublicationMeasurementSourceTests\",\"tests.test_hia_scalar_profile_native.ScalarProfileSourceTests\",\"tests.test_hia_generation_retention_native.GenerationRetentionSourceTests\",\"tests.test_hia_bounded_memory_native.BoundedMemorySourceTests\",\"tests.test_hia_full_cost_native.FullCostSourceTests\",\"tests.test_hia_default_native_release.DefaultReleaseSourceTests\",\"tests.test_hia_store_lifecycle_native.StoreLifecycleSourceTests\",\"tests.test_hia_service_context_native.ServiceContextSourceTests\",\"tests.test_hia_cost_ledger_native.CostLedgerSourceTests\",\"tests.test_hia_evaluation_native.EvaluationSourceTests.test_independent_VM_precedes_native_mapping_and_matches_original_effects\",\"tests.test_hia_evaluation_native.EvaluationSourceTests.test_unselected_route_is_lazy_and_unqualified_build_refuses\",\"tests.test_hia_evaluation_capture.CaptureSourceTests\",\"tests.test_hia_native_build_admission_native.NativeBuildAdmissionSourceTests.test_independent_VM_precedes_mapping_and_matches_original_effects\",\"tests.test_hia_native_build_admission_native.NativeBuildAdmissionSourceTests.test_unselected_four_routes_are_lazy_and_unqualified_build_refuses\",\"tests.test_hia_native_build_dispatch.NativeBuildDispatchSourceTests\",\"tests.test_hia_emission_native.EmissionSourceTests\",\"tests.test_hia_store_artifact_profile_native.StoreArtifactProfileSourceTests\",\"tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests.test_96_frozen_original_bridge_observations_and_reentrant_paths_match\",\"tests.test_hia_artifact_delivery.ArtifactDeliverySourceTests.test_private_capability_and_complete_ack_are_explicit_and_strict\",\"tests.test_hia_store_transaction_native.StoreTransactionSourceTests\",\"tests.test_hia_native_delivery.NativeDeliverySourceTests.test_shared_tracking_is_part_of_each_component_build_input\",\"tests.test_hia_native_delivery_lock\",\"tests.test_hia_delivery_integration\",\"tests.test_hia_static_budget_native.StaticBudgetSourceTests\",\"tests.test_hia_patch_impact_native.PatchImpactSourceTests\",\"tests.test_hia_cli_discovery_json.CliDiscoveryJsonSourceTests\",\"tests.test_hia_cli_discovery_selection.CliDiscoverySelectionSourceTests\",\"tests.test_hia_selfhost_call_graph_efficiency.CallGraphSourceTests\",\"tests.test_hia_selfhost_contract.SelfhostContractTests\",\"tests.test_hia_selfhost_cli\",\"tests.test_hia_selfhost_names\",\"tests.test_hia_reference_fixture_efficiency\",\"tests.test_hia_observer_stream_retention.ObserverStreamRetentionSourceTests\",\"tests.test_hia_caller_diagnostics_admission\",\"tests.test_hia_evaluation_caller_admission.EvaluationCallerAdmissionSourceTests.test_changed_source_missing_dependency_and_refreshed_authority_are_refused\",\"tests.test_hia_evaluation_caller_admission.EvaluationCallerAdmissionSourceTests.test_every_captured_input_is_reread_and_no_previous_admission_is_cached\",\"tests.test_hia_service_bootstrap_caller_admission.ServiceBootstrapCallerAdmissionTests\",\"tests.test_hia_service_bootstrap_caller_readback.ServiceBootstrapCallerReadbackTests\",\"tests.test_hia_journal_installed_preparation.JournalInstalledPreparationSourceTests\",\"tests.test_hia_journal_caller_preparation.JournalCallerPreparationSourceTests\",\"tests.test_hia_service_context_caller_admission.ServiceContextCallerAdmissionSourceTests\",\"tests.test_hia_service_artifact_worker_terminal\",\"tests.test_hia_cost_artifact_caller_admission.CostArtifactCallerAdmissionSourceTests\",\"tests.test_hia_slot_worker_terminal.SlotWorkerTerminalSourceTests\",\"tests.test_hia_selfhost_reference_program\",\"tests.test_hia_selfhost_returned_loans\",\"tests.test_hia_selfhost_multi_results.SelfhostMultiResultSourceTests\",\"tests.test_hia_selfhost_keywords.SelfhostKeywordTests\",\"tests.test_hia_selfhost_signed.SelfhostSignedTests\",\"tests.test_hia_selfhost_traps.SelfhostExplicitTrapTests\",\"tests.test_hia_selfhost_language_coverage.SelfhostLanguageSourceTests\",\"tests.test_hia_agent_data_json_native.AgentDataJsonSourceTests\",\"tests.test_hia_agent_binary64_native.AgentBinary64SourceTests\",\"tests.test_hia_instruction_policy_native.InstructionPolicySourceTests\",\"tests.test_hia_program_shape_native.ProgramShapeSourceTests\",\"tests.test_hia_function_shape_native.FunctionShapeSourceTests\",\"tests.test_hia_artifact_publication_native.ArtifactPublicationPolicyTests\",\"tests.test_hia_artifact_publication_route.PublicationRouteSourceTests\",\"tests.test_hia_core_admission_native.CoreAdmissionSourceTests\",\"tests.test_hia_core_admission_cli.CoreAdmissionCliSourceTests\",\"tests.test_hia_core_patch_native.CorePatchSourceTests\",\"tests.test_hia_core_patch_cli.CorePatchCliSourceTests\",\"tests.test_hia_core_patch_result_cli.CorePatchResultCliSourceTests\",\"tests.test_hia_core_patch_result_cli.CorePatchResultCliAdapterTests\",\"tests.test_hia_composite_types_native.CompositeTypesSourceTests\",\"tests.test_hia_composite_types_native.CompositeTypesAdapterTests\",\"tests.test_hia_composite_origins_native.CompositeOriginsAdapterTests\",\"tests.test_hia_composite_signatures_native.CompositeSignaturesAdapterTests\",\"tests.test_hia_task_helpers_native.TaskHelpersSourceTests\",\"tests.test_hia_task_helpers_native.TaskHelpersAdapterTests\",\"tests.test_hia_composite_native_composition.SourceTests\",\"tests.test_hia_composite_functions_native.FunctionSourceTests\",\"tests.test_hia_composite_function_tokens.TokenCodecTests\",\"tests.test_hia_composite_function_protocol_audit.FunctionTokenProtocolAuditTests\",\"tests.test_hia_composite_constructor_source.ConstructorSourceTests\",\"tests.test_hia_composite_constructor_native.ConstructorFrameTests\",\"tests.test_hia_composite_outer_source.OuterSourceTests\",\"tests.test_hia_composite_outer_native.OuterFrameTests\",\"tests.test_hia_native_builder_source_binding\",\"tests.test_hia_standalone_builder_source_binding\",\"tests.test_hia_compile_stage_custody\",\"tests.test_hia_sqlite_build_inputs\",\"tests.test_hia_native_cold_ci_regressions\",\"tests.test_hia_native_sdist_modes\",\"tests.test_hia_verified_record_reference\",\"tests.test_hia_slot_terminal_source_fixture\",\"tests.test_hia_unittest_gate\",\"tests.test_hia_verified_increment_gate\",\"tests.test_hia_increment_source_admission\",\"tests.test_hia_recursive_chain\",\"tests.test_hia_sha256_builder_source_binding\",\"tests.test_hia_source_build_entrypoint\",\"tests.test_hia_agent_binary64_format_native.AgentBinary64FormatSourceTests\",\"tests.test_hia_agent_artifact_store_native.AgentArtifactStorePolicyTests\",\"tests.test_hia_worker_request_native.WorkerRequestSourceTests\",\"tests.test_hia_worker_native_helpers.WorkerHelperSourceTests\",\"tests.test_hia_core_lowering_native.CoreLoweringSourceTests\",\"tests.test_hia_core_emitter_native.CoreEmitterSourceTests\",\"tests.test_hia_byte_wrapper_native.ByteWrapperSourceTests\",\"tests.test_hia_machine_object_native.MachineObjectSourceTests\",\"tests.test_hia_execution_observation_native.ExecutionObservationSourceTests\",\"tests.test_hia_continuation_native.ContinuationSourceTests\",\"tests.test_hia_worker_scheduling_bundle.WorkerSchedulingSourceTests\",\"tests.test_hia_installed_fixture_resources\",\"tests.test_hia_machine_plan_native.MachinePlanSourceTests\",\"tests.test_hia_machine_encoding_native.MachineEncodingSourceTests\",\"tests.test_hia_machine_state_native.MachineStateSourceTests\",\"tests.test_hia_machine_instructions_native.MachineInstructionsSourceTests\",\"tests.test_hia_worker_report_native.WorkerReportSourceTests\",\"tests.test_hia_worker_report_custody.WorkerReportCustodySourceTests\",\"tests.test_hia_release_install.ReleaseInstallerSourceTests\",\"tests.test_hia_release_selection.ReleaseSelectionSourceTests\",\"tests.test_hia_release_selection_review.ReleaseSelectionReviewPolicyTests\",\"tests.test_hia_retirement_state_native.RetirementStateSourceTests\",\"tests.test_hia_source_build.SourceBuilderSourceTests\",\"tests.test_hia_nominal_json_native.NominalJSONSourceTests\",\"tests.test_hia_agent_journal_native.JournalSourceTests\",\"tests.test_hia_agent_journal_extensions.JournalExtensionSourceTests\",\"tests.test_hia_execution_budget_native.ExecutionBudgetSourceTests\",\"tests.test_hia_candidate_budget_native.CandidateBudgetSourceTests\",\"tests.test_hia_slot_ledger_native.SlotLedgerSourceTests\",\"tests.test_hia_service_artifact_native.ServiceArtifactSourceTests\",\"tests.test_hia_service_artifact_local_release\",\"tests.test_hia_service_artifact_preparation\",\"tests.test_hia_service_read_native.ServiceReadSourceTests\",\"tests.test_hia_context_protocol\"],\"inspect_selectors\":[\"tests.test_hia_service_inspection_native.ServiceInspectionSourceTests\"],\"small_original_pins\":{\"custody/preflight-report.json\":{\"bytes\":13569,\"sha256\":\"99bee22f8e905ff1a21611858841f690d78eb7e49a41c4ef9cc2db531c3791ff\"},\"core/original-reference.command.json\":{\"bytes\":260903,\"sha256\":\"999659c3c0397383574a74c83dd3b26d71ba65851adda71295d90c9455b2e92f\"},\"core/original-reference.stderr\":{\"bytes\":190903,\"sha256\":\"4d5c8417cba1d0abba0cdd3965ae46dc51a558141c41009d2bcfe5bc669b6d1f\"},\"core/original-reference.stdout\":{\"bytes\":194,\"sha256\":\"5037abc1d8085a2e58d28de12c92b50d8c609a6c0533b2d34b14ac7f43403ad2\"},\"core/original-reference.suite.json\":{\"bytes\":259756,\"sha256\":\"224c327fa9a8b26d25cdbb4f22ac37b612613bda5d23853893c0e0a2baefaebc\"},\"core/physical-current-proof.command.json\":{\"bytes\":8067,\"sha256\":\"734478bb5942b1de58a27e42d4b2499c646b7249832cc2a18b4072a1fd789fb6\"},\"core/physical-current-proof.stderr\":{\"bytes\":4928,\"sha256\":\"9ea811615d61f01650bd1b073794ab930b926aa6d8e3ff3f83cb9c6e1f6ae671\"},\"core/physical-current-proof.stdout\":{\"bytes\":193,\"sha256\":\"7495eb2d0ef3d5863a9e77f57dd20a8beba9d0a2a5e5a208b3b80ffec5aac442\"},\"core/physical-current-proof.suite.json\":{\"bytes\":7077,\"sha256\":\"8d9534f0220e2470edc9efe32b7e91de94a92500107b54cab7032691af1c3612\"},\"core/report.json\":{\"bytes\":296888,\"sha256\":\"8e71eb26ea2a54396a03b14a340e8268900f138a48864e22d18b858ca990a1e9\"},\"inspect/original-reference.command.json\":{\"bytes\":2791,\"sha256\":\"2aaa6bedd7abdfe24dc837a97d1f8315f987099cccc5344dcc5d1d4b8e551f85\"},\"inspect/original-reference.stderr\":{\"bytes\":672,\"sha256\":\"ac3c7707c19e3d2d3e0e168ea6ca71a575b021e6195cadf311f7cd59189e0b7a\"},\"inspect/original-reference.stdout\":{\"bytes\":191,\"sha256\":\"d61133c5fa0d035bc58d949bb7bc5245d7c993ca1c238a10360d74b30082c8e8\"},\"inspect/original-reference.suite.json\":{\"bytes\":1699,\"sha256\":\"50f851dd027e6ccf913eb8e999df7fbdaaad23c48645045ba604846414dd0df7\"},\"inspect/physical-current-proof.command.json\":{\"bytes\":8073,\"sha256\":\"e69e4b43d79fe3f5a45e9ea3a2cccd3082a348614342e88ce0cd1cb7ef95b1ab\"},\"inspect/physical-current-proof.stderr\":{\"bytes\":4928,\"sha256\":\"cd3ae7dc25399e32d58becaf80da91ec0e0f60f97347b7dc3d2e4625396c8929\"},\"inspect/physical-current-proof.stdout\":{\"bytes\":193,\"sha256\":\"b26b40737adf9d99bcaa9ac0b1bad1ea4727f80243e2a06e77265577a63c616b\"},\"inspect/physical-current-proof.suite.json\":{\"bytes\":7077,\"sha256\":\"a40dffeb3662d222d6626d1abe92e2a6820b28c66a467a8da91f7e2489f1de22\"},\"inspect/report.json\":{\"bytes\":16940,\"sha256\":\"be482da822c1377bbf7977f86a6c71bfc4ea2391ad2e90fc541c0dd52568efb2\"}},\"source_files\":8595,\"source_bytes\":563111986,\"source\":\"a4eb9d0bc65216a7c8639d6092fb718048b499c0\",\"tree\":\"149d99ce4d466cf1de7577970edeaea60f30ec48\",\"artifacts\":[{\"kind\":\"core\",\"id\":15731704618,\"name\":\"combined-original-core-inspect-v1\",\"bytes\":15949554,\"sha256\":\"d9c161b616cdd9cd2a9ef609757e4041589c393802cf9a617968304a3dd5c48f\",\"run\":47116747138,\"head\":\"48f1d537754358c408e824a35e5d66a16735688b\"},{\"kind\":\"prerequisites\",\"id\":15734865858,\"name\":\"combined-original-source-prerequisites\",\"bytes\":2912498,\"sha256\":\"7d0d4f6b2b5e97383af24e5a9a05d8dccbecaf0a215885a48f46a55fe4ba4818\",\"run\":47127426480,\"head\":\"5e2f0796eff9b39aa7680d1c823d4a7dda9f38f1\"}]}")
CORE_COMPLETE={"bytes":585079,"sha256":"dcd85bf032ac3f55da4ad22fbc7ab2e21949bcdfbd711fe5f83ca1730fd2cc84"}
CORE_BODY={"bytes":13598,"sha256":"8a85bf4969ac35df225dc95bde9d5807e8b0105fa0db85f483f91ec559d393d6"}
PHYSICAL={"bytes":3304538,"sha256":"106f1a37874c0ae816d3d71b121137150c3577b4a6d42b5dd2f4c2a29129bff8"}
REVIEWED={"core":{"bytes":2840408,"sha256":"e634a754782e1eab74b7a625036129abd04ab8a07f130bc1ef829f05518084a7"},
          "inspect":{"bytes":2840408,"sha256":"67b55d131f4b0ca751ba07a5417032e30e1dafb49bfbd966755ba622c248d9c1"}}
PRIOR={"tests/test_hia_agent_native_proof_contract.py":{"bytes":24953,"sha256":"cb958dfdac9ae83b421a55c34109247dbda64af85171525969da55ad3a6d1f03"},
       "tools/qualify_hia_service_bootstrap_callers.py":{"bytes":27399,"sha256":"7efa777ad565bc9c61b84fcc9d3e4ed93880497bf3a4fe1bb790fd34fec99767"},
       "tools/read_hia_service_bootstrap.py":{"bytes":132905,"sha256":"67f3a2eb75b5aab3af7b19cc532cb64bdffa08070e0911de7861773b52e8fc17"}}
def need(ok,message):
    if not ok:raise ValueError(message)
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
def check():need(time.monotonic()<deadline,"complete two-artifact readback deadline")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):return None
def api(path,redirect=False):
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("invalid credential")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-source-failure-readback"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            if redirect or response.status!=200:raise ValueError("unexpected API response")
            raw=response.read(1048577)
            if len(raw)>1048576:raise ValueError("metadata cap exceeded")
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            url=error.headers["Location"];p=urllib.parse.urlsplit(url);host=p.hostname or ""
            if not(p.scheme=="https" and p.username is None and p.password is None and p.port in (None,443) and not p.fragment):raise ValueError("invalid signed URL")
            if not(host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com")) or host=="objects.githubusercontent.com"):raise ValueError("unexpected official storage")
            return url
        raise RuntimeError("GitHub API status "+str(error.code)) from None

def alarm(signum,frame):raise TimeoutError("original artifact readback exceeded 300 seconds")
started=time.monotonic();deadline=started+300;signal.signal(signal.SIGALRM,alarm);signal.alarm(300)
out=pathlib.Path(os.environ["RUNNER_TEMP"])/"combined-core-prerequisite-readback";out.mkdir(mode=0o700)
report={"schema":"hepta.combined-core-prerequisites-complete-readback.v1","status":"HOLD","source":CONFIG["source"],
        "source_tree":CONFIG["tree"],"product_or_tests_rerun":False,"whole_native_qualified":False,"installation_qualified":False,
        "original_failures_reclassified":False,"budget_seconds":300,"artifacts":[]}
try:
    product=pathlib.Path(os.environ["GITHUB_WORKSPACE"])/"source"
    def git(*args):return subprocess.check_output(["git","-C",str(product),*args],timeout=min(30,max(.001,deadline-time.monotonic())))
    need(git("rev-parse","HEAD").decode().strip()==CONFIG["source"] and git("rev-parse","HEAD^{tree}").decode().strip()==CONFIG["tree"],"independent complete Git source")
    authority={}
    for entry in git("ls-tree","-rz","--full-tree","HEAD").split(b"\0"):
        if not entry:continue
        metadata,name=entry.split(b"\t",1);mode,kind,blob=metadata.decode().split();name=name.decode()
        need(kind=="blob" and mode in ("100644","100755") and name not in authority,"ordinary unique source files")
        authority[name]={"git_blob":blob,"mode":mode}
    need(len(authority)==8595,"complete exact source path count")
    for art in CONFIG["artifacts"]:
        check();meta=api("actions/artifacts/"+str(art["id"]))
        need((meta["id"],meta["name"],meta["size_in_bytes"],meta["digest"],meta["expired"])==
             (art["id"],art["name"],art["bytes"],"sha256:"+art["sha256"],False),"fixed official artifact")
        need((meta["workflow_run"]["id"],meta["workflow_run"]["head_sha"])==(art["run"],art["head"]),"original run and observer")
        run=api("actions/runs/"+str(art["run"]))
        need(run["head_sha"]==art["head"] and run["status"]=="completed" and run["conclusion"]=="success","actual original terminal")
        url=api("actions/artifacts/"+str(art["id"])+"/zip",True)
        with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(art["bytes"]+1)
        need(pin(raw)=={k:art[k] for k in ("bytes","sha256")},"whole original ZIP")
        packet={"kind":art["kind"],"official":meta,"whole_zip":pin(raw),"members":{}}
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names=archive.namelist();need(len(names)==len(set(names)),"unique whole archive members")
            for item in archive.infolist():
                check();need(not item.filename.startswith("/") and ".." not in pathlib.PurePosixPath(item.filename).parts
                            and not item.is_dir(),"ordinary evidence member")
                content=archive.read(item);need(len(content)==item.file_size,"whole member CRC and length")
                packet["members"][item.filename]={**pin(content),"crc32":format(item.CRC,"08x"),"zip_mode":item.external_attr>>16}
            def unique(suffix):
                found=[n for n in names if n==suffix or n.endswith("/"+suffix)]
                need(len(found)==1,"unique original evidence path "+suffix);return found[0]
            def read(suffix,wanted=None):
                name=unique(suffix);check();raw=archive.read(name)
                if wanted is not None:need(pin(raw)=={k:wanted[k] for k in ("bytes","sha256")},"complete original pin "+suffix)
                return raw
            def value(suffix,wanted=None):return json.loads(read(suffix,wanted))
            if art["kind"]=="core":
                roots={"core":"hia-core-reference-source/","inspect":"hia-inspection-reference-source/","custody":"hia-core-combined-full-v1/"}
                complete=value(roots["custody"]+"complete-report.json",CORE_COMPLETE)
                need(complete["status"]=="FULL_ORIGINAL_CORE_AND_INSPECT_WITH_CURRENT_PROOF_PASS" and not complete["errors"]
                     and complete["candidate"]==CONFIG["source"] and complete["tree"]==CONFIG["tree"]
                     and complete["complete_physical_source_unchanged"] and complete["workflow_outcomes"]=={"core":"success","inspect":"success"},"complete actual two gates")
                need(not complete["current_product_execution_qualified"] and not complete["whole_native_stack_qualified"]
                     and not complete["installation_qualified"] and not complete["original_entire_core_workflow_prerequisites_executed"],"original Core receipt scopes unchanged")
                for alias,pin_row in CONFIG["small_original_pins"].items():
                    scope,leaf=alias.split("/",1);read(roots[scope]+leaf,pin_row)
                for scope,rows in complete["raw_files"].items():
                    for row in rows:
                        name_scope,leaf=row["path"].split("/",1);need(name_scope==scope,"original recorded evidence domain")
                        read(roots[scope]+leaf,row)
                physical_raw=read(roots["custody"]+"physical-before.json",PHYSICAL)
                need(read(roots["custody"]+"physical-after.json",PHYSICAL)==physical_raw,"complete physical source before/after")
                physical=json.loads(physical_raw);need(set(physical)==set(authority) and sum(r["bytes"] for r in physical.values())==563111986,"complete physical source size/domain")
                for name,wanted in authority.items():need(all(physical[name][k]==v for k,v in wanted.items()),"independent Git object/mode equality")
                pre=value(roots["custody"]+"preflight-report.json",CONFIG["small_original_pins"]["custody/preflight-report.json"])
                need(pre["original_core_selectors"]==CONFIG["core_selectors"] and len(CONFIG["core_selectors"])==197,"entire original197 selectors")
                gates={}
                for scope,count in (("core",968),("inspect",3)):
                    root=roots[scope];entry=complete["gate_reports"][scope];g=value(root+"report.json",entry["report_pin"])
                    need(g==entry["report"] and entry["full_original_gate_passed"],"entire original gate report")
                    budget=None if scope=="core" else 1800
                    need(g["scope"]==scope and g["scope_budget_seconds"]==budget
                         and g["status"]=="CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
                         and g["complete_source_count"]==8595 and g["complete_source_bytes"]==563111986
                         and g["physical_git"]["head"]==CONFIG["source"] and g["physical_git"]["tree"]==CONFIG["tree"],"original scope/source/budget")
                    need(budget is None or g["elapsed_seconds"]<budget,"original complete inspect budget")
                    for k in ("current_proof_controls_passed","reviewed_reference_controls_passed","physical_source_full_readback_identical","reviewed_source_full_readback_identical"):
                        need(g[k] is True,"complete original obligation "+k)
                    need(not g["reference_tests_are_current_product_qualification"] and not g["current_product_execution_qualified"]
                         and not g["whole_native_stack_qualified"],"no historical/current promotion")
                    need(not any(n==root+"late-outcome.json" or n.endswith("/"+root+"late-outcome.json") for n in names),"no late gate outcome")
                    for phase in ("before","after"):need(read(root+"physical-"+phase+".json",PHYSICAL)==physical_raw,"all six physical captures equal")
                    reviewed_raw=read(root+"reviewed-before.json",REVIEWED[scope])
                    need(read(root+"reviewed-after.json",REVIEWED[scope])==reviewed_raw,"complete private physical source unchanged")
                    reviewed=json.loads(reviewed_raw);need(set(reviewed)==set(physical),"entire private source namespace")
                    selected=PRIOR if scope=="core" else {"tests/test_hia_agent_native_proof_contract.py":PRIOR["tests/test_hia_agent_native_proof_contract.py"]}
                    need(sorted(g["projected_paths"])==sorted(selected),"only exact declared source projections")
                    for name,row in reviewed.items():
                        expected=selected.get(name,physical[name])
                        need(all(row[k]==expected[k] for k in ("bytes","sha256")) and row["mode"]==physical[name]["mode"],"complete private source relation")
                        x=physical[name]["identity"];y=row["identity"]
                        need((x["st_dev"],x["st_ino"])!=(y["st_dev"],y["st_ino"]),"private source reused original inode")
                    need(len(g["commands"])==2,"current proof then original suite")
                    suite_counts=[]
                    for c,expected_count in zip(g["commands"],(24,count)):
                        label=c["label"];need(label in ("physical-current-proof","original-reference"),"expected command")
                        command=value(root+label+".command.json",CONFIG["small_original_pins"][scope+"/"+label+".command.json"])
                        need(command==c and c["passed"] and c["returncode"]==0 and c["error"] is None and not c["timed_out"]
                             and c["cleanup_seconds"]==3 and c["owned_child_reaped"] and c["owned_group_absent"],"actual complete original owned process")
                        suite=value(root+label+".suite.json",CONFIG["small_original_pins"][scope+"/"+label+".suite.json"])
                        need(suite==c["suite"] and suite["passed"] and suite["error"] is None and suite["original_exit_code"]==0
                             and suite["runner_restored"] and suite["runner_not_replaced_by_suite"],"complete actual original suite")
                        need(len(suite["observations"])==1,"exact actual selected suite")
                        observed=suite["observations"][0];ids=observed["actual_test_ids"]
                        need(observed["planned_test_ids"]==ids and len(ids)==expected_count==observed["tests_run"]
                             and observed["complete_anomaly_free"] and observed["original_was_successful"],"all actual original test identities")
                        need(all(type(observed[k]) is int and observed[k]==0 for k in ("errors","failures","skipped","expected_failures","unexpected_successes")),"no original test anomalies")
                        wanted=(["tests.test_hia_agent_native_proof_contract.ProofContractTests"] if label=="physical-current-proof"
                                else CONFIG["core_selectors"] if scope=="core" else CONFIG["inspect_selectors"])
                        need(suite["original_selectors"]==wanted,"full original selector identity")
                        for stream in ("stdout","stderr"):read(root+label+"."+stream,CONFIG["small_original_pins"][scope+"/"+label+"."+stream])
                        suite_counts.append(expected_count)
                    if scope=="core":read(root+"original-core-stdin.py",CORE_BODY)
                    gates[scope]={"counts":suite_counts,"original_selectors":197 if scope=="core" else 1,"elapsed_seconds":g["elapsed_seconds"],
                                  "scope_budget_seconds":budget,"physical_and_private_all_eight_fields_unchanged":True,
                                  "full_original_commands_and_streams_read":True}
                packet["gates"]=gates;packet["source_files"]=8595;packet["source_bytes"]=563111986
            else:
                p="original-prerequisite-product-custody/";e="original-prerequisite-execution-custody/"
                pb=read(p+"source-before.json");need(read(p+"source-after.json")==pb,"physical original product all eight fields")
                product_map=json.loads(pb)
                eb=value(e+"source-before.json");ea=value(e+"source-after.json")
                for capture in (product_map,eb,ea):
                    need(capture["base"]==CONFIG["source"] and capture["candidate_overrides"]=={} and capture["file_count"]==8595
                         and capture["total_bytes"]==563111986 and set(capture["files"])==set(authority),"whole original prerequisite domain")
                    need(sum(r["bytes"] for r in capture["files"].values())==563111986,"whole prerequisite bytes")
                    for name,row in capture["files"].items():
                        need(row["git_blob"]==authority[name]["git_blob"] and row["git_mode"]==authority[name]["mode"],"whole original regenerated Git object/mode")
                changes=[]
                for name in sorted(eb["files"]):
                    old=eb["files"][name];new=ea["files"][name]
                    need({k:v for k,v in old.items() if k!="identity"}=={k:v for k,v in new.items() if k!="identity"},"original regeneration changed source bytes or modes")
                    if old["identity"]!=new["identity"]:changes.append({"path":name,"before":old["identity"],"after":new["identity"]})
                effect_raw=read(e+"original-generator-physical-effects.json",{"bytes":63955,"sha256":"74e0a834d71fcab867d169586f68cad1dcbf43f4c41e21b4d627f017a9121e8f"})
                effects=json.loads(effect_raw)
                need(effects["changes"]==changes and len(changes)==257 and effects["original_git_diff_gate_preserved"]
                     and effects["execution_copy_only"] and effects["all_files_bytes_modes_git_unchanged"],"all exact original generator physical effects")
                packet["original_regeneration"]={"source_files":8595,"source_bytes":563111986,"physical_product_all_eight_fields_unchanged":True,
                    "all_execution_source_bytes_modes_git_equal":True,"generated_file_identity_changes":257,"whole_effects":pin(effect_raw),
                    "original_complete_generation_and_four_following_entries_run_success":True}
        packet["member_count"]=len(packet["members"]);packet["logical_member_bytes"]=sum(r["bytes"] for r in packet["members"].values())
        report["artifacts"].append(packet)
    report.update(status="BOTH_COMPLETE_ORIGINAL_ARTIFACTS_FULLY_VERIFIED",independent_complete_git_source_verified=True,elapsed_seconds=time.monotonic()-started)
    check();body=encoded(report)
    with (out/"readback.json").open("xb") as stream:stream.write(body);stream.flush();os.fsync(stream.fileno())
    check();need((out/"readback.json").read_bytes()==body,"entire original reader result")
    summary={**{k:v for k,v in report.items() if k!="artifacts"},"report":pin(body),
             "artifacts":[{k:v for k,v in p.items() if k!="members"} for p in report["artifacts"]]}
    print("CORE_PREREQUISITE_COMPLETE_READBACK "+json.dumps(summary,sort_keys=True),flush=True);check()
except BaseException as error:
    report.update(status="HOLD",error_type=type(error).__name__,error=str(error),elapsed_seconds=time.monotonic()-started)
    with (out/"failure.json").open("xb") as stream:stream.write(encoded(report));stream.flush();os.fsync(stream.fileno())
    print("CORE_PREREQUISITE_READBACK_HOLD "+json.dumps({"error_type":type(error).__name__,"error":str(error)}),flush=True)
    raise
finally:signal.alarm(0)
