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
HIA_AGENT_ACTIONS = ("capabilities", "catalog", "import-assembly", "render-assembly", "check-assembly", "verify", "inspect", "normalize", "build", "patch", "impact", "edit-query", "edit-apply", "edit-batch-query", "edit-batch-apply")

def agent_capabilities():
    """Describe the Core-only hosted entry, not whole native closure."""
    return {
        "schema": "hepta.hia.agent-entry.v1",
        "entry": "hia", "audience": "ai-agent", "language_core": "HIA",
        "actions": list(HIA_AGENT_ACTIONS),
        "high_level_hepta": "removed",
        "high_level_source_required": False,
        "inputs": ["standalone-hia-json", "explicit-hia-assembly"],
        "build": {"backend": "auto", "kind": "object",
                  "target": "x86_64-unknown-linux-gnu", "fallback": False,
                  "available_backends": ["auto", "native", "selfhost"],
                  "available_kinds": ["object", "shared"],
                  "auto_object": "ordinary direct native object; no final-image validation claim",
                  "auto_shared": {"selection": "admitted scalar, SIMD or checked Safe Core",
                                  "final_image_validation_required": True,
                                  "default_target_isa": "native",
                                  "available_target_isas": ["native", "sse2", "avx2", "avx512"],
                                  "simd_abi": "direct synchronous borrowed pointer/length with u64 result",
                                  "outside_profile": "reject before publication"},
                  "native_shared": "ordinary linked native ABI; no final-image validation claim",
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
    from .hia_cli_discovery_selection import DiscoveryJsonBytes
    if type(value) is DiscoveryJsonBytes:
        print(value.payload.decode("utf-8")[:-1])
        return
    print(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True))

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

def _reference_hia_main(argv=None, *, package_discovery=False):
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
            command.add_argument("--backend", choices=["auto", "native", "selfhost"], default="auto")
            command.add_argument("--kind", choices=["object", "shared"], default="object")
            command.add_argument("--target", choices=["x86_64-unknown-linux-gnu"], default="x86_64-unknown-linux-gnu")
            command.add_argument("--selfhost-manifest", help="Operator-selected native compiler manifest")
            command.add_argument("--selfhost-manifest-sha256", help="Exact operator pin for that manifest")
            command.add_argument("--target-isa", choices=["native", "sse2", "avx2", "avx512"],
                                 help="ISA for verified shared builds (default: native)")
            command.add_argument("--simd-unroll", choices=["1", "4"],
                                 help="Explicit SSE2 unroll; requires --simd-tail byte")
            command.add_argument("--simd-tail", choices=["byte"],
                                 help="Explicit byte tail; requires --simd-unroll")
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
    args = parser.parse_args(argv)
    if args.hia_action == "build":
        selected = (args.selfhost_manifest, args.selfhost_manifest_sha256)
        if args.backend == "selfhost" and not all(selected):
            parser.error("--backend selfhost requires --selfhost-manifest and --selfhost-manifest-sha256")
        if args.backend != "selfhost" and any(value is not None for value in selected):
            parser.error("selfhost compiler options require --backend selfhost")
        if args.backend == "selfhost" and args.kind != "object":
            parser.error("--backend selfhost requires --kind object")
        if args.backend == "auto" and args.kind == "shared":
            if args.target_isa is None:
                args.target_isa = "native"
        elif args.target_isa is not None:
            parser.error("--target-isa requires --backend auto --kind shared")
        if args.simd_unroll is not None or args.simd_tail is not None:
            if (args.simd_unroll is None or args.simd_tail is None
                    or args.backend != "auto" or args.kind != "shared" or args.target_isa != "sse2"):
                parser.error("--simd-unroll and --simd-tail require each other and --backend auto --kind shared --target-isa sse2")
    try:
        if args.hia_action=="capabilities":
            from .hia_cli_discovery_selection import selected_json
            selected = selected_json(1, package_default=package_discovery)
            output_json(agent_capabilities() if selected is None else selected)
            return 0
        from .hia_program import verify_program
        from .hia_program_tools import read_bounded, decode_json, inspect_program, apply_program_patch, publish_program
        if args.hia_action == 'catalog':
            from .hia_opcodes import opcode_catalog
            from .hia_cli_discovery_selection import selected_json
            selected = selected_json(2, args.schema, package_default=package_discovery)
            output_json(opcode_catalog(args.schema) if selected is None else selected)
            return 0
        if args.hia_action in {'import-assembly', 'render-assembly', 'check-assembly'}:
            from .hia_agent_assembly import assemble_program, render_assembly, diagnose_assembly
            raw = read_bounded(args.input)
            if args.hia_action == 'check-assembly':
                result = diagnose_assembly(raw)
                output_json(result)
                return 0 if result['accepted'] else 1
            if args.hia_action == 'import-assembly':
                program = assemble_program(raw)
                output_json(publish_program(program, args.output) if args.output else program.as_dict())
                return 0
            program = verify_program(raw)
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
        if args.hia_action == 'build' and args.backend == 'selfhost':
            from .hia_program_selfhost import _verify_selfhost_input
            program, _nominal_schema = _verify_selfhost_input(read_bounded(args.input))
        else:
            program = verify_program(read_bounded(args.input))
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
            if args.backend == 'selfhost':
                from .hia_program_selfhost import build_program_selfhost
                result = build_program_selfhost(program, args.output,
                    manifest=args.selfhost_manifest, manifest_sha256=args.selfhost_manifest_sha256,
                    kind=args.kind, target=args.target)
            elif args.backend == 'auto' and args.kind == 'shared':
                from .hia_verified_kernel import build_verified_kernel
                options = {"strategy": "auto"}
                if args.simd_unroll is not None:
                    options = {"strategy": "simd", "simd_unroll": int(args.simd_unroll),
                               "simd_copy_tail": "byte", "simd_reduce_tail": "byte"}
                result = build_verified_kernel(program, args.output,
                                               simd_isa=args.target_isa, **options)
            else:
                from .hia_program_native import build_program_machine
                result = build_program_machine(program, args.output, kind=args.kind, linker='cc')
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
        output_json({"ok":False,"status":"error","diagnostics":[{"code":"E_DRIVER","message":str(error),"phase":"driver"}]})
        return 2

def hia_main(argv=None):
    selected = os.environ.get("HEPTA_HIA_CLI_MANIFEST")
    if selected is not None:
        from .hia_cli_native import installed_cli
        return installed_cli(selected).run(argv, sys.modules[__name__])
    from .hia_default_native import default_cli
    owner = default_cli()
    if owner is not None:
        return owner.run(argv, sys.modules[__name__])
    return _reference_hia_main(argv, package_discovery=True)

main = hia_main
