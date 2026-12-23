"""Explicit current Codex 0.144.1 compatibility; the original 49-feature adapter is unchanged.

This is a different, closed compatibility profile, not proof of an empty tool
inventory or complete capability isolation. Importing it never invokes a CLI.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import sys
import time

CONFIG_SCHEMA = "hepta.hia.codex-0.144.1-linux-x86_64-launch.v1"
BINDING_SCHEMA = "hepta.hia.codex-0.144.1-linux-x86_64-binding.v1"
RECEIPT_SCHEMA = "hepta.hia.codex-0.144.1-linux-x86_64-exec.v1"
SOURCE_COMMIT = "44918ea10c0f99151c6710411b4322c2f5c96bea"
CLI_SHA256 = "a96f944d1a596dbfb7fdd84f482be5c50e34b04bb371126840d873e4ebf26902"
HOST_SHA256 = "107cc233a8d90a545ee9647c527c1161068512880f1ee4eda2415eb7d33a700b"
CURRENT_STAGES = {"apply_patch_freeform":"removed","apply_patch_streaming_events":"under development","apps":"stable","apps_mcp_path_override":"removed","artifact":"under development","auth_elicitation":"stable","browser_use":"stable","browser_use_external":"stable","browser_use_full_cdp_access":"stable","chronicle":"under development","code_mode":"under development","code_mode_host":"stable","code_mode_only":"under development","codex_git_commit":"removed","collaboration_modes":"removed","computer_use":"stable","concurrent_reasoning_summaries":"under development","current_time_reminder":"under development","default_mode_request_user_input":"under development","deferred_executor":"under development","elevated_windows_sandbox":"removed","enable_fanout":"under development","enable_mcp_apps":"under development","enable_request_compression":"stable","exec_permission_approvals":"under development","experimental_windows_sandbox":"removed","external_migration":"removed","fast_mode":"stable","goals":"stable","guardian_approval":"stable","hooks":"stable","image_detail_original":"removed","image_generation":"stable","in_app_browser":"stable","item_ids":"under development","js_repl":"removed","js_repl_tools_only":"removed","local_thread_store_compression":"under development","memories":"experimental","mentions_v2":"stable","multi_agent":"stable","multi_agent_mode":"removed","multi_agent_v2":"under development","network_proxy":"experimental","non_prefixed_mcp_tool_names":"under development","personality":"stable","plugin_hooks":"removed","plugin_sharing":"stable","plugins":"stable","prevent_idle_sleep":"experimental","realtime_conversation":"under development","remote_compaction_v2":"stable","remote_control":"removed","remote_models":"removed","remote_plugin":"stable","request_permissions_tool":"under development","request_rule":"removed","resize_all_images":"removed","respect_system_proxy":"under development","responses_websockets":"removed","responses_websockets_v2":"removed","rollout_budget":"under development","runtime_metrics":"under development","search_tool":"removed","secret_auth_storage":"stable","shell_snapshot":"stable","shell_tool":"stable","shell_zsh_fork":"under development","skill_env_var_dependency_prompt":"removed","skill_mcp_dependency_install":"stable","sqlite":"removed","standalone_web_search":"under development","steer":"removed","terminal_resize_reflow":"removed","terminal_visualization_instructions":"under development","token_budget":"under development","tool_call_mcp_elicitation":"stable","tool_search":"removed","tool_search_always_defer_mcp_tools":"removed","tool_suggest":"stable","tui_app_server":"removed","unavailable_dummy_tools":"removed","undo":"removed","unified_exec":"stable","unified_exec_zsh_fork":"under development","use_agent_identity":"under development","use_legacy_landlock":"deprecated","use_linux_sandbox_bwrap":"removed","web_search_cached":"deprecated","web_search_request":"deprecated","workspace_dependencies":"stable","workspace_owner_usage_nudge":"removed"}
SUPPORTED_ORIGINAL_FEATURES = ["apps","plugins","plugin_sharing","remote_plugin","hooks","shell_tool","shell_snapshot","unified_exec","deferred_executor","browser_use","browser_use_external","browser_use_full_cdp_access","computer_use","in_app_browser","image_generation","multi_agent","multi_agent_v2","memories","goals","chronicle","skill_mcp_dependency_install","tool_suggest","workspace_dependencies","enable_mcp_apps","code_mode","code_mode_only","artifact","request_permissions_tool","standalone_web_search","code_mode_host"]
ORIGINAL_49 = ["apps","apps_early_resource_discovery","plugins","plugin_sharing","remote_plugin","plugin_discovery_prefetch","hooks","shell_tool","shell_snapshot","shell_snapshot_v2","unified_exec","unified_exec_tty","incremental_exec_tools","deferred_executor","browser_use","browser_use_external","browser_use_full_cdp_access","browser_annotation_api","computer_use","in_app_browser","in_app_local_automation","image_generation","view_image","multi_agent","multi_agent_v2","multi_agent_v2_dynamic_tools","agent_message_board","agent_message_board_mcp","runtime_agent_instances","memories","external_agent_memory_import","goals","chronicle","skill_mcp_dependency_install","skill_search","tool_suggest","workspace_dependencies","enable_mcp_apps","code_mode","code_mode_only","code_mode_host_grpc","code_mode_tool_search","artifact","request_permissions_tool","executor_capability_discovery","executor_capability_discovery_v2","standalone_web_search","code_mode_host","skip_host_skill_discovery"]
DISABLED_FEATURES = tuple(n for n in SUPPORTED_ORIGINAL_FEATURES if n != "code_mode_host")
ENABLED_DEPENDENCIES = ("code_mode_host",)
RESIDUAL_CAPABILITIES = (
    "view_image remains an available current built-in",
    "apply_patch may remain available from model metadata",
    "Code Mode host remains an available dependency",
    "skills instruction suppression does not attest absence of executor discovery",
    "tool refusal after observation does not prove absence of prior effects",
)
SETTINGS = ('approval_policy="never"', 'mcp_servers={}', 'plugins={}',
    'web_search="disabled"', 'project_doc_max_bytes=0', 'skills.include_instructions=false',
    'orchestrator.skills.enabled=false', 'orchestrator.mcp.enabled=false')

PROFILE = "codex-0.144.1-linux-x86_64-configured-gpt-6.1-sol-xhigh.v1"
MODEL = "gpt-6.1-sol"
EFFORT = "xhigh"
CLI_BYTES = 298520624
HOST_BYTES = 46131096
CONFIG_FIELDS = {
    "schema", "profile", "official_source_commit", "campaign_root", "task_ids",
    "model", "reasoning_effort", "real_cli", "host_dependency_identity",
    "disabled_features", "enabled_dependencies", "registered_startup_warnings",
    "response_schema_sha256", "adapter_module_sha256", "feature_list_sha256",
}
HEX = re.compile(r"^[0-9a-f]{64}$")
NAME = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")


def feature_observation(raw):
    """Recognize the exact registered feature namespace, never infer absence."""
    if type(raw) is not bytes or not 1 <= len(raw) <= 65536:
        raise ValueError("bounded original features-list bytes required")
    rows = {}
    for line in raw.decode("utf-8").splitlines():
        match = re.fullmatch(r"([a-z][a-z0-9_]*)\s+(.*?)\s+(true|false)", line)
        if match is None or match[1] in rows:
            raise ValueError("malformed or duplicate current feature row")
        rows[match[1]] = {"stage": match[2].strip(), "enabled": match[3] == "true"}
    if set(rows) != set(CURRENT_STAGES) or any(
            rows[name]["stage"] != stage for name, stage in CURRENT_STAGES.items()):
        raise ValueError("unknown, missing or differently staged current feature")
    if any(rows[name]["enabled"] for name in DISABLED_FEATURES) or not rows["code_mode_host"]["enabled"]:
        raise ValueError("requested current feature settings were not observed")
    return rows


def validate_config(config):
    if type(config) is not dict or set(config) != CONFIG_FIELDS:
        raise ValueError("closed current compatibility configuration required")
    if (config["schema"] != CONFIG_SCHEMA or config["profile"] != PROFILE
            or config["official_source_commit"] != SOURCE_COMMIT
            or config["model"] != MODEL or config["reasoning_effort"] != EFFORT
            or config["disabled_features"] != list(DISABLED_FEATURES)
            or config["enabled_dependencies"] != list(ENABLED_DEPENDENCIES)
            or config["registered_startup_warnings"] != []):
        raise ValueError("explicit current profile, configured model or restrictions differ")
    root = config["campaign_root"]
    tasks = config["task_ids"]
    if (type(root) is not str or not root.startswith("/") or str(Path(root)) != root
            or ".." in Path(root).parts or type(tasks) is not list
            or not 1 <= len(tasks) <= 64 or any(type(x) is not str for x in tasks)
            or len(set(tasks)) != len(tasks)
            or any(NAME.fullmatch(x) is None for x in tasks)):
        raise ValueError("closed absolute campaign root and task matrix required")
    for key, expected_hash, expected_bytes in (
            ("real_cli", CLI_SHA256, CLI_BYTES), ("host_dependency_identity", HOST_SHA256, HOST_BYTES)):
        value = config[key]
        if (type(value) is not dict or set(value) != {"path", "sha256", "bytes"}
                or type(value["path"]) is not str or not Path(value["path"]).is_absolute()
                or value["sha256"] != expected_hash
                or type(value["bytes"]) is not int or value["bytes"] != expected_bytes):
            raise ValueError("actual registered 0.144.1 executable identity differs")
    cli, host = Path(config["real_cli"]["path"]), Path(config["host_dependency_identity"]["path"])
    if cli.name != "codex" or host != cli.with_name("codex-code-mode-host"):
        raise ValueError("registered co-located native CLI and host required")
    for key in ("response_schema_sha256", "adapter_module_sha256", "feature_list_sha256"):
        if type(config[key]) is not str or HEX.fullmatch(config[key]) is None:
            raise ValueError("complete original identity required")


def restrictions(config):
    validate_config(config)
    argv = ["--ignore-user-config", "--strict-config", "--color", "never"]
    settings = list(SETTINGS) + ['model_provider="openai"']
    settings += ["features." + name + "=false" for name in DISABLED_FEATURES]
    settings += ["features." + name + "=true" for name in ENABLED_DEPENDENCIES]
    for setting in settings:
        argv += ["-c", setting]
    return argv


def adapt(arguments, cwd, config):
    validate_config(config)
    prefix = ["exec", "--json", "--ephemeral", "--sandbox", "read-only",
              "--skip-git-repo-check", "--output-schema"]
    if (type(arguments) is not list or len(arguments) != 17 or arguments[:7] != prefix
            or arguments[8] != "-c" or arguments[10] != "-c"
            or arguments[12:14] != ["-c", "model_reasoning_effort=" + json.dumps(EFFORT)]
            or arguments[14:] != ["-m", MODEL, "-"]):
        raise ValueError("only the exact current configured-provider argv is admitted")
    cwd = Path(cwd)
    root = cwd.parent
    relative = root.relative_to(Path(config["campaign_root"]))
    allowed = {"provider-" + task + "-" + arm + "-" + str(index)
        for task in config["task_ids"] for arm in ("fixed", "greedy", "ordinary", "ndu")
        for index in (1, 2, 3)}
    if len(relative.parts) != 1 or relative.name not in allowed or cwd.name != "cwd":
        raise ValueError("provider path is outside the one registered matrix")
    if arguments[7] != str(root / "response-schema.json"):
        raise ValueError("response schema path differs")
    if arguments[9] != "sqlite_home=" + json.dumps(str(root / "state")):
        raise ValueError("provider state path differs")
    if arguments[11] != "log_dir=" + json.dumps(str(root / "logs")):
        raise ValueError("provider log path differs")
    return [config["real_cli"]["path"]] + arguments[:-1] + restrictions(config) + ["-"], root


def checked_bytes(path, expected_sha256, *, maximum):
    descriptor = os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor,'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
            raise ValueError('registered input is not a bounded regular file')
        digest = hashlib.sha256()
        length = 0
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            length += len(chunk)
            if length > maximum:
                raise ValueError('registered input grew beyond bound')
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    state = lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    if state(before) != state(after) or digest.hexdigest() != expected_sha256:
        raise ValueError('registered input identity drift')
    return before.st_size


def execute(config):
    validate_config(config)
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise ValueError("this current compatibility profile requires same-host Linux x86_64")
    start = time.monotonic_ns()
    cwd = Path.cwd().resolve()
    actual,root = adapt(sys.argv[1:],cwd,config)
    if os.getpgrp() != os.getpid() or os.getsid(0) != os.getpid():
        raise ValueError('adapter must remain in the original owned new process group')
    cli = config['real_cli']
    size = checked_bytes(cli['path'],cli['sha256'],maximum=512*1024*1024)
    if size != cli['bytes']:
        raise ValueError('underlying CLI byte length changed')
    host = config['host_dependency_identity']
    if checked_bytes(host['path'],host['sha256'],maximum=512*1024*1024) != host['bytes']:
        raise ValueError('registered Code Mode host dependency changed')
    checked_bytes(root/'response-schema.json',config['response_schema_sha256'],maximum=65536)
    receipt = {'schema':RECEIPT_SCHEMA,'profile':PROFILE,'official_source_commit':SOURCE_COMMIT,
        'role':'launch adapter, not underlying CLI binary','incoming_argv':sys.argv,
        'actual_exec_argv':actual,'actual_cli':cli,'cwd':str(cwd),
        'adapter_path':str(Path(__file__).resolve()),
        'adapter_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'adapter_module_sha256':config['adapter_module_sha256'],
        'host_dependency_observation':host,
        'host_dependency_scope':'exact existing binary checked before exec; this hash does not attest the CLI resolver or absence of host capabilities',
        'pid_before_exec':os.getpid(),'pgid_before_exec':os.getpgrp(),'sid_before_exec':os.getsid(0),
        'capability_restrictions':restrictions(config),
        'registered_feature_list_sha256':config['feature_list_sha256'],
        'pre_exec_wall_ns':time.monotonic_ns()-start,
        'network_permissions_or_auth_files_modified':False,
        'new_process_group_created_by_adapter':False,
        'complete_capability_isolation_attested':False,
        'known_residual_capabilities':list(RESIDUAL_CAPABILITIES),
        'equivalent_to_original_49_feature_policy':False,
        'effective_config_scope':'registered names and exact requested per-invocation flags; provider actual tool inventory/config requires independent observation',
        'model_identity_scope':'requested selector; no response identity or weights attestation'}
    descriptor = os.open(root/'LAUNCH-ADAPTER.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(descriptor,'w') as stream:
        json.dump(receipt,stream,sort_keys=True,indent=2)
        stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.execv(cli['path'],actual)
