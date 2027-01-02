"""Core-only HIA Agent CLI. This hosted bridge still requires Python."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from . import __version__
from .hia_diagnostics import driver_error_document, name_cli_diagnostic
from .hia_core_api import BUILD_BACKENDS, BUILD_TARGETS, BUILD_TARGET_HELP, PINNED_BUILD_BACKENDS, NATIVE_CLI_BUILD_BACKENDS, build_profiles
HIA_AGENT_ACTIONS = ("capabilities", "catalog", "import-assembly", "render-assembly", "check-assembly", "verify", "inspect", "normalize", "build", "patch", "impact", "edit-query", "edit-apply", "edit-batch-query", "edit-batch-apply")

HIA_BUILD_BACKENDS = BUILD_BACKENDS
HIA_BUILD_TARGETS = BUILD_TARGETS

def agent_capabilities():
    """Describe Core routes and installation selection without activating either."""
    from hashlib import sha256
    from .hia_json_preflight_native import _source_resource_path
    from .hia_schema import LATEST_CORE_SCHEMA
    from .hia_language_registry import language_registry
    from .hia_core_upgrade import migration_declaration
    from .hia_optimization import optimization_entrypoints
    migrations = migration_declaration()
    from .hia_complete_source_map import complete_source_map_profile
    source_maps = complete_source_map_profile()
    optimization = optimization_entrypoints()
    registry = language_registry()
    documents = {}
    for name, resource in (("assembly_grammar", "docs/HIA_AGENT_ASSEMBLY.md"),
                           ("core_language", "docs/HIA_PROGRAM.md")):
        path = _source_resource_path(resource)
        raw = path.read_bytes()
        documents[name] = {"resource": resource, "path": str(path),
                           "sha256": sha256(raw).hexdigest(), "byte_length": len(raw)}
    return {
        "schema": "hepta.hia.agent-entry.v1",
        "entry": "hia", "audience": "ai-agent", "language_core": "HIA",
        "actions": list(HIA_AGENT_ACTIONS),
        "hosted_additional_actions": [migrations["entrypoints"]["cli"]["action"], optimization["cli"]["action"],
                                      source_maps["cli"]["action"],
                                      source_maps["explicit_context_maps"]["module_workspace"]["cli"]["action"]],
        "complete_source_maps": source_maps,
        "optimization_entrypoints": optimization,
        "migration": migrations,
        "high_level_hepta": "removed",
        "high_level_source_required": False,
        "inputs": ["standalone-hia-json", "explicit-hia-assembly"],
        "language_registry": registry,
        "cli_installation": registry["cli_installation"],
        "authoring": {"core_schema": LATEST_CORE_SCHEMA,
                      "catalog_command": ["hia", "catalog", "--schema", LATEST_CORE_SCHEMA],
                      "documents": documents},
        "build": {"backend": "native", "kind": "object",
                  "target": BUILD_TARGETS[0], "fallback": False,
                  "target_choices": list(BUILD_TARGETS),
                  "native_cli_emission_targets": [BUILD_TARGETS[0]],
                  "hosted_arm_object_targets": list(BUILD_TARGETS[1:]),
                  "arm_objects_require_no_native_helpers": True,
                  "available_backends": list(HIA_BUILD_BACKENDS),
                  "profiles": build_profiles(),
                  "aarch64_direct": {"target": "aarch64-unknown-linux-gnu",
                                     "kind": "object", "self_hosted": False,
                                     "native_execution_qualified": False},
                  "hosted_arm64_scalar": {"targets": ["arm64-apple-macos13", "aarch64-linux-android"],
                                          "input": "primitive v8; one block/function; u8/u32/u64 wrapping scalars",
                                          "max_parameters": 6, "max_operations": 64,
                                          "kind": "object", "self_hosted": False,
                                          "native_execution_qualified": False,
                                          "mcp_producer_available": True,
                                          "mcp_selection": "administrator --hosted-scalar-object-profile",
                                          "mcp_default_selected": False,
                                          "mcp_evaluate_adopt_supported": False},
                  "selfhost": {"input": "bounded primitive Core v8/v9 with scalar exports",
                               "selection": "explicit compiler manifest and SHA256",
                               "runtime": "Linux x86-64 sealed native executable",
                               "hosted_cli_and_publication": True}},
        "edits": {"snapshot_bound": True, "entire_module_reverified": True,
                  "publication": "new_path_only"},
        "implementation": "python_host_bridge",
        "native_only_delivery_qualified": False,
        "production_activated": False,
    }

def output_json(value):
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))

def _admit_program_input(raw: bytes):
    """Select the declared input grammar once; each parser keeps its checks."""
    from .hia_agent_assembly import probe_assembly_header, assemble_program
    from .hia_core_api import verify_core
    if probe_assembly_header(raw)["assembly_marked"]:
        return assemble_program(raw)
    return verify_core(raw)


def publish_json_view(value, destination):
    """No-replace publication of a checked, non-executable agent JSON view."""
    from .artifact_publication import publish_verified
    target = Path(destination).absolute()
    if target.exists() or target.is_symlink():
        raise ValueError("JSON output must be a new file")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.parent.resolve() != target.parent:
        raise ValueError("JSON output parent must not traverse a symlink")
    payload = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    with tempfile.TemporaryDirectory(prefix=".hepta-json-view-", dir=target.parent) as temporary:
        stage = Path(temporary) / "view.json"
        with stage.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        receipt = publish_verified(stage, target, payload)
    return {"schema": "hepta.hia.json-view-output.v1", "ok": True,
            "output": str(target), "view_schema": value["schema"], "publication": receipt}

def _reference_hia_main(argv=None, *, _native_build_grammar=False):
    # This narrower hosted oracle is used by the original native grammar
    # comparisons. A selected native owner never calls this retained parser.
    if type(_native_build_grammar) is not bool:
        raise TypeError("native build grammar selection must be an explicit bool")
    build_backends = NATIVE_CLI_BUILD_BACKENDS if _native_build_grammar else HIA_BUILD_BACKENDS
    parser = argparse.ArgumentParser(prog="hia", description="HIA Core Agent interface")
    parser.add_argument("--version", action="version", version="hia " + __version__)
    actions = parser.add_subparsers(dest="hia_action", required=True)
    actions.add_parser("capabilities")
    from .hia_schema import LATEST_CORE_SCHEMA, PRIMITIVE_PROFILES
    catalog = actions.add_parser("catalog")
    catalog.add_argument("--schema", choices=tuple(PRIMITIVE_PROFILES), default=LATEST_CORE_SCHEMA)
    for action in HIA_AGENT_ACTIONS:
        if action in {"capabilities", "catalog"}: continue
        command = actions.add_parser(action)
        command.add_argument("input", help="Explicit HIA assembly or standalone Core JSON")
        if action in {"import-assembly", "render-assembly", "normalize", "build", "patch", "edit-query", "edit-apply", "edit-batch-query", "edit-batch-apply"}:
            command.add_argument("--output", "-o", required=action=="build")
        if action=="build":
            command.add_argument("--backend", choices=build_backends, default="native")
            command.add_argument("--kind", choices=["object"], default="object")
            command.add_argument("--target", choices=HIA_BUILD_TARGETS, default=BUILD_TARGETS[0],
                                 help=BUILD_TARGET_HELP)
            command.add_argument("--selfhost-manifest", help="Operator-selected native compiler manifest")
            command.add_argument("--selfhost-manifest-sha256", help="Exact operator pin for that manifest")
            if not _native_build_grammar:
                from .hia_current_module_sources import current_module_profiles
                command.add_argument("--module-profile", default=argparse.SUPPRESS, choices=tuple(
                    row["profile"] for row in current_module_profiles()),
                    help="Explicit current-module composition; hosted CLI only")
            command.add_argument("--machine-plan",
                                 help="Explicit layout-only JSON plan for hosted aarch64-direct")
            command.add_argument("--encoding-manifest", help="HIA x86-64 instruction encoder manifest")
            command.add_argument("--encoding-manifest-sha256", help="Exact SHA256 of the encoder manifest")
        if action in {"patch", "impact"}: command.add_argument("--request", required=True)
        if action=="edit-query":
            command.add_argument("--function", required=True)
            command.add_argument("--block", required=True)
            command.add_argument("--value", required=True)
            command.add_argument("--fields", required=True)
        if action=="edit-batch-query": command.add_argument("--selections", required=True)
        if action in {"edit-apply", "edit-batch-apply"}:
            command.add_argument("--query", required=True)
            command.add_argument("--response", required=True)
    from .hia_optimization import native_optimization_cli_profile
    modern = native_optimization_cli_profile()
    command = actions.add_parser(modern["action"], description=modern["description"])
    _optimization_arguments(command, modern["profiles"])
    args = parser.parse_args(argv)
    if args.hia_action == modern["action"]:
        return _run_hosted_optimization(args)
    if args.hia_action == "build":
        selected = (args.selfhost_manifest, args.selfhost_manifest_sha256)
        if args.backend in PINNED_BUILD_BACKENDS and not all(selected):
            parser.error("--backend " + args.backend + " requires --selfhost-manifest and --selfhost-manifest-sha256")
        if args.backend not in PINNED_BUILD_BACKENDS and any(value is not None for value in selected):
            parser.error("native compiler options require --backend selfhost or complete-pipeline-source-object"
                         if _native_build_grammar else
                         "native compiler options require an explicit pinned build backend")
        if args.machine_plan is not None and args.backend != "aarch64-direct":
            parser.error("--machine-plan requires the explicit hosted --backend aarch64-direct")
        encoding = (args.encoding_manifest, args.encoding_manifest_sha256)
        if any(value is not None for value in encoding):
            if args.backend != "native":
                parser.error("encoding options require --backend native")
            if not all(encoding):
                parser.error("supply both --encoding-manifest and --encoding-manifest-sha256")
    try:
        if args.hia_action == "build":
            from .hia_core_api import _validate_build_selection
            _validate_build_selection(backend=args.backend, kind=args.kind,
                target=args.target, linker="cc" if args.backend == "native" else None,
                manifest=args.selfhost_manifest, manifest_sha256=args.selfhost_manifest_sha256,
                encoding_manifest=args.encoding_manifest, encoding_manifest_sha256=args.encoding_manifest_sha256,
                module_profile=getattr(args, "module_profile", None))
        if args.hia_action=="capabilities":
            output_json(agent_capabilities())
            return 0
        from .hia_program_tools import read_bounded, decode_json, inspect_program, apply_program_patch, publish_program
        if args.hia_action == 'catalog':
            from .hia_opcodes import opcode_catalog
            output_json(opcode_catalog(args.schema))
            return 0
        if args.hia_action in {'import-assembly', 'render-assembly', 'check-assembly'}:
            from .hia_agent_assembly import assemble_program, render_assembly, diagnose_assembly
            raw = read_bounded(args.input)
            if args.hia_action == 'check-assembly':
                result = name_cli_diagnostic(diagnose_assembly(raw), args)
                output_json(result)
                return 0 if result['accepted'] else 1
            if args.hia_action == 'import-assembly':
                program = assemble_program(raw)
                output_json(publish_program(program, args.output) if args.output else program.as_dict())
                return 0
            program = _admit_program_input(raw)
            text = render_assembly(program)
            if args.output:
                from .artifact_publication import publish_verified
                target = Path(args.output).absolute()
                if target.exists() or target.is_symlink():
                    raise ValueError('Assembly output must be a new file')
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.parent.resolve() != target.parent:
                    raise ValueError('Assembly output parent must not traverse a symlink')
                with tempfile.TemporaryDirectory(prefix='.hepta-assembly-', dir=target.parent) as temporary:
                    stage = Path(temporary) / 'program.hepta'
                    payload = text.encode('utf-8')
                    with stage.open('xb') as stream:
                        stream.write(payload)
                        stream.flush()
                        os.fsync(stream.fileno())
                    receipt = publish_verified(stage, target, payload)
                output_json({'schema': 'hepta.hia.assembly-output.v1', 'ok': True, 'output': str(target), 'core_sha256': program.sha256, 'publication': receipt, 'deployment_authority': False})
            else:
                print(text, end='')
            return 0
        from .hia_current_module_sources import CURRENT_MODULE_BUILD_BACKEND
        if args.hia_action == "build" and args.backend == CURRENT_MODULE_BUILD_BACKEND:
            # Keep original JSON bytes through the selected same-call intake.
            # The selected native CLI still rejects this new hosted-only route.
            from .hia_core_api import build_core
            result = build_core(read_bounded(args.input), args.output,
                backend=args.backend, module_profile=getattr(args, "module_profile", None),
                kind=args.kind, target=args.target,
                manifest=args.selfhost_manifest, manifest_sha256=args.selfhost_manifest_sha256)
            output_json(result)
            return 0 if result.get("ok") is True else 1
        program = _admit_program_input(read_bounded(args.input))
        if args.hia_action == 'edit-batch-query':
            from .hia_edit_batch import prepare_batch
            query = prepare_batch(program, decode_json(read_bounded(args.selections)))
            output_json(publish_json_view(query, args.output) if args.output else query)
            return 0
        if args.hia_action == 'edit-batch-apply':
            from .hia_edit_batch import apply_batch, MAX_QUERY_BYTES, MAX_RESPONSE_BYTES
            revised, receipt = apply_batch(program, read_bounded(args.query, limit=MAX_QUERY_BYTES), read_bounded(args.response, limit=MAX_RESPONSE_BYTES))
            if args.output:
                receipt['publication'] = publish_program(revised, args.output)
                receipt['status'] = 'verified_new_snapshot_published'
            else:
                receipt['program'] = revised.as_dict()
            output_json(receipt)
            return 0
        if args.hia_action == 'edit-query':
            from .hia_edit_query import prepare_edit
            query = prepare_edit(program, function=args.function, block=args.block, output=args.value, fields=args.fields.split(','))
            output_json(publish_json_view(query, args.output) if args.output else query)
            return 0
        if args.hia_action == 'edit-apply':
            from .hia_edit_query import apply_edit, MAX_RESPONSE_BYTES
            revised, receipt = apply_edit(program, decode_json(read_bounded(args.query)), read_bounded(args.response, limit=MAX_RESPONSE_BYTES))
            if args.output:
                receipt['publication'] = publish_program(revised, args.output)
                receipt['status'] = 'verified_new_snapshot_published'
            else:
                receipt['program'] = revised.as_dict()
            output_json(receipt)
            return 0
        if args.hia_action == 'normalize':
            output_json(publish_program(program, args.output) if args.output else program.as_dict())
            return 0
        if args.hia_action == 'verify':
            output_json({**program.report(), 'status': 'standalone_core_checked', 'native_executed': False})
            return 0
        if args.hia_action == 'inspect':
            output_json(inspect_program(program))
            return 0
        if args.hia_action == 'build':
            from .hia_core_api import build_core
            options = {}
            if args.machine_plan is not None:
                from .hia_machine_plan_aarch64 import MAX_PLAN_BYTES
                plan = decode_json(read_bounded(args.machine_plan, limit=MAX_PLAN_BYTES))
                if type(plan) is not dict:
                    raise ValueError("--machine-plan requires a JSON object")
                options["machine_plan"] = plan
            result = build_core(program, args.output, backend=args.backend,
                kind=args.kind, target=args.target,
                linker="cc" if args.backend == "native" else None,
                manifest=args.selfhost_manifest, manifest_sha256=args.selfhost_manifest_sha256,
                encoding_manifest=args.encoding_manifest, encoding_manifest_sha256=args.encoding_manifest_sha256,
                **options)
            output_json(result)
            return 0 if result.get('ok') is True else 1
        if args.hia_action == 'impact':
            from .hia_patch_impact import analyze_patch_impact
            _revised, receipt, impact = analyze_patch_impact(program, read_bounded(args.request))
            output_json({'schema': 'hepta.hia.impact-query.v1', 'ok': True, 'status': 'verified_unpublished', 'patch': receipt, 'impact': impact})
            return 0
        if args.hia_action == 'patch':
            revised, receipt = apply_program_patch(program, read_bounded(args.request))
            if args.output:
                receipt['publication'] = publish_program(revised, args.output)
                receipt['status'] = 'verified_new_snapshot_published'
            else:
                receipt['program'] = revised.as_dict()
            output_json(receipt)
            return 0

        raise ValueError("unsupported HIA action")
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
        output_json(driver_error_document(error, args))
        return 2


def _migration_main(argv):
    """The explicitly hosted migration leaves the selected native grammar unchanged."""
    from .hia_core_upgrade import migration_declaration
    declaration = migration_declaration()
    rows = declaration["adapters"]
    parser = argparse.ArgumentParser(
        prog="hia " + declaration["entrypoints"]["cli"]["action"],
        description=declaration["entrypoints"]["cli"]["description"])
    parser.set_defaults(hia_action=declaration["entrypoints"]["cli"]["action"])
    parser.add_argument("input", help="Original standalone JSON bytes; no implicit schema or adapter inference")
    parser.add_argument("--adapter", required=True, choices=[row["adapter"] for row in rows])
    parser.add_argument("--target-core-schema", required=True,
                        choices=sorted({row["target_core_schema"] for row in rows}))
    parser.add_argument("--legacy-profile", choices=sorted({
        profile for row in rows for profile in row["legacy_profiles"] if profile is not None}))
    parser.add_argument("--output", "-o", help="Publish verified canonical Core to a new path only")
    parser.add_argument("--source-map", action="store_true",
                        default=declaration["source_mapping"]["default"],
                        help="Bind exact original and canonical JSON spans for supported primitive adapters")
    args = parser.parse_args(argv)
    try:
        from .hia_core_api import migrate_core
        from .hia_program_tools import read_bounded, publish_program
        revised, receipt = migrate_core(read_bounded(args.input), adapter=args.adapter,
            target_core_schema=args.target_core_schema, legacy_profile=args.legacy_profile,
            source_name=str(args.input), source_map=args.source_map)
        if args.output:
            receipt["publication"] = publish_program(revised, args.output)
        else:
            receipt["program"] = revised.as_dict()
        output_json(receipt)
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
        output_json(driver_error_document(error, args))
        return 2

def _optimization_arguments(parser, profiles):
    from .hia_optimization import native_optimization_cli_profile
    help_text = native_optimization_cli_profile()["argument_help"]
    parser.add_argument("input", help=help_text["input"])
    parser.add_argument("--candidate", required=True, help=help_text["candidate"])
    parser.add_argument("--profile", required=True, choices=profiles)
    parser.add_argument("--policy", help=help_text["policy"])


def _run_hosted_optimization(args):
    def hosted():
        from .hia_native_helpers import _manifest_environment, native_helpers_scope_active
        if _manifest_environment() or native_helpers_scope_active():
            raise ValueError("E_HIA_OPT_HOSTED: optimization verification requires no native helper selection")

    try:
        hosted()
        from .hia_core_api import verify_core_optimization
        from .hia_program_tools import read_bounded, decode_json
        original = read_bounded(args.input)
        hosted()
        candidate = read_bounded(args.candidate)
        hosted()
        policy = decode_json(read_bounded(args.policy)) if args.policy else None
        hosted()
        result = verify_core_optimization(original, candidate, profile=args.profile, policy=policy)
        hosted()
        output_json(result)
        return 0 if result["status"] == "verified" else 1
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
        output_json(driver_error_document(error, args))
        return 2


def _optimization_main(argv):
    """Explicit hosted verification; the selected native CLI never falls back."""
    from .hia_optimization import optimization_entrypoints
    declaration = optimization_entrypoints()
    parser = argparse.ArgumentParser(
        prog="hia " + declaration["cli"]["action"],
        description=declaration["native_cli"]["description"])
    parser.set_defaults(hia_action=declaration["cli"]["action"])
    _optimization_arguments(parser, declaration["profiles"])
    return _run_hosted_optimization(parser.parse_args(argv))


def _source_map_main(argv):
    """Explicit metadata routes preserve the selected native CLI's precedence."""
    from .hia_complete_source_map import complete_source_map_profile, require_hosted_source_map
    declaration = complete_source_map_profile()
    macos = declaration["explicit_context_maps"]["macos_execution_context"]
    parser = argparse.ArgumentParser(
        prog="hia " + declaration["cli"]["action"], description=declaration["cli"]["description"])
    parser.set_defaults(hia_action=declaration["cli"]["action"])
    parser.add_argument("input", help="Original immutable UTF-8 source; format is explicit")
    parser.add_argument("--format", required=True, choices=declaration["source_formats"])
    parser.add_argument("--context", choices=declaration["cli"]["contexts"],
                        default=declaration["cli"]["default_context"],
                        help="Explicit metadata owner; never grants compilation or execution")
    parser.add_argument("--macos-clang", help="Actual compiler path for the explicit Mac metadata scope")
    parser.add_argument("--macos-sdk", help="Actual SDK directory for the explicit Mac metadata scope")
    parser.add_argument("--output", "-o", help="Publish the complete non-executable map to a new path")
    args = parser.parse_args(argv)
    try:
        is_mac = args.context == macos["cli_context"]
        if is_mac:
            if args.format != macos["input_format"]:
                raise ValueError("explicit Mac source-map metadata supports core-json only")
            if not args.macos_clang or not args.macos_sdk:
                raise ValueError("explicit Mac source-map metadata requires --macos-clang and --macos-sdk")
        elif args.macos_clang is not None or args.macos_sdk is not None:
            raise ValueError("Mac source-map options require --context " + macos["cli_context"])
        # Both routes begin unselected. An existing scope is never suspended,
        # inherited or replaced to obtain a reference parser.
        require_hosted_source_map()
        from .hia_program_tools import read_bounded
        if is_mac:
            from .hia_macos_scalar_scope import MODE, macos_scalar_execution_scope
            from .hia_core_api import verify_macos_core_with_complete_map
            with macos_scalar_execution_scope(
                    MODE, clang=args.macos_clang, sdk=args.macos_sdk) as selection:
                raw = read_bounded(args.input)
                _, mapping = verify_macos_core_with_complete_map(raw, source_name=str(args.input))
                selection.check_selection()
        else:
            from .hia_core_api import verify_source_with_map
            raw = read_bounded(args.input)
            require_hosted_source_map()
            _, mapping = verify_source_with_map(raw, source_format=args.format, source_name=str(args.input))
        # Publish only after an explicit scope has closed successfully.
        require_hosted_source_map()
        output_json(publish_json_view(mapping, args.output) if args.output else mapping)
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
        output_json(driver_error_document(error, args))
        return 2


def _module_source_map_main(argv):
    """Project one verified module link without changing producer selection."""
    from .hia_complete_source_map import complete_source_map_profile, require_hosted_source_map
    declaration = complete_source_map_profile()["explicit_context_maps"]["module_workspace"]
    command = declaration["cli"]
    parser = argparse.ArgumentParser(
        prog="hia " + command["action"], description=command["description"])
    parser.set_defaults(hia_action=command["action"])
    parser.add_argument("input", help="Original immutable " + declaration["input_format"])
    parser.add_argument("--graph-manifest", required=True,
                        help="Explicit existing native module graph manifest")
    parser.add_argument("--target", required=True, choices=declaration["targets"],
                        help="Module interface target; no target compilation or execution")
    parser.add_argument("--output", "-o", help="Publish the complete non-executable map to a new path")
    args = parser.parse_args(argv)
    try:
        # Refuse selected producers before reading either the source or manifest.
        # This entry does not suspend a scope or add a position owner to one.
        require_hosted_source_map()
        if not args.graph_manifest:
            raise ValueError("module-source-map requires a nonempty --graph-manifest")
        from .hia_program_tools import read_bounded
        from .hia_core_module_graph_native import installed_module_graph
        from .hia_core_api import link_module_workspace_with_complete_map
        raw = read_bounded(args.input, limit=declaration["max_source_bytes"])
        require_hosted_source_map()
        native = installed_module_graph(args.graph_manifest)
        require_hosted_source_map()
        _, _, mapping = link_module_workspace_with_complete_map(
            raw, native=native, target=args.target, source_name=str(args.input))
        require_hosted_source_map()
        output_json(publish_json_view(mapping, args.output) if args.output else mapping)
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as error:
        output_json(driver_error_document(error, args))
        return 2


def hia_main(argv=None):
    selected = os.environ.get("HEPTA_HIA_CLI_MANIFEST")
    if selected is not None:
        from .hia_cli_native import installed_cli
        return installed_cli(selected).run(argv, sys.modules[__name__])
    from .hia_cli_installation import installed_default_cli
    installed = installed_default_cli()
    if installed is not None:
        return installed.run(argv, sys.modules[__name__])
    arguments = sys.argv[1:] if argv is None else list(argv)
    from .hia_complete_source_map import complete_source_map_profile
    source_maps = complete_source_map_profile()
    if arguments and arguments[0] == source_maps["cli"]["action"]:
        return _source_map_main(arguments[1:])
    if arguments and arguments[0] == source_maps["explicit_context_maps"]["module_workspace"]["cli"]["action"]:
        return _module_source_map_main(arguments[1:])
    from .hia_core_upgrade import migration_declaration
    if arguments and arguments[0] == migration_declaration()["entrypoints"]["cli"]["action"]:
        return _migration_main(arguments[1:])
    from .hia_optimization import optimization_entrypoints
    if arguments and arguments[0] == optimization_entrypoints()["cli"]["action"]:
        return _optimization_main(arguments[1:])
    return _reference_hia_main(arguments)

main = hia_main
