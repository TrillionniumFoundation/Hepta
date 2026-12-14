"""Pinned one-request worker used by hepta-runtime's existing process owner.

The stdio envelope is not MCP. The Rust adapter owns MCP negotiation, caller
authorization, durable job identity, cancellation and terminal-report checks.
All executable/path/profile options below are administrator configuration.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
import sys
import uuid

from .hia_agent_contract import VERSION, installation_manifest
from .hia_agent_contract_profile import (
    EXTENDED, NATIVE_C703, installed_contract_profile, require_contract_profile,
)
from .hia_agent_store import AgentRejected, canonical_digest, decode_data, keys, wire
from .hia_native_delivery import (
    RequestDeliveryObservation, guard_request_output, note_request_failure,
    release_healthy_request_failures,
)

WORKER_OPTIONS = (
    ("installation-manifest", "store_true"),
    ("state-root", "store"),
    ("artifact-root", "append"),
    ("request-json-stdin", "store_true"),
    ("expected-worker-sha256", "store"),
    ("expected-backend-sha256", "store"),
    ("expected-catalog-sha256", "store"),
    ("native-helpers-manifest", "store"),
    ("expected-native-helpers-sha256", "store"),
    ("native-store-release", "store"),
    ("expected-native-store-sha256", "store"),
    ("expected-native-artifact-sha256", "store"),
    ("expected-native-capture-sha256", "store"),
    ("selfhost-compiler-manifest", "store"),
    ("selfhost-compiler-sha256", "store"),
    ("selfhost-delivery-profile", "store"),
    ("selfhost-execution-profile", "store"),
)

EXTENDED_WORKER_OPTIONS = (
    ("installation-manifest", "store_true"),
    ("state-root", "store"),
    ("artifact-root", "append"),
    ("request-json-stdin", "store_true"),
    ("expected-worker-sha256", "store"),
    ("expected-backend-sha256", "store"),
    ("expected-catalog-sha256", "store"),
    ("native-helpers-manifest", "store"),
    ("expected-native-helpers-sha256", "store"),
    ("selfhost-compiler-manifest", "store"),
    ("selfhost-compiler-sha256", "store"),
    ("selfhost-delivery-profile", "store"),
    ("selfhost-execution-profile", "store"),
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    profile = installed_contract_profile()
    options = WORKER_OPTIONS if profile == NATIVE_C703 else EXTENDED_WORKER_OPTIONS
    for name, action in options:
        defaults = {"default": []} if action == "append" else {}
        parser.add_argument("--" + name, action=action, **defaults)
    if profile == EXTENDED:
        _add_extended_arguments(parser)
    present = sys.argv[1:] if argv is None else list(argv)
    from .hia_native_helpers import native_helpers_scope
    observation = None
    try:
        observation = RequestDeliveryObservation()
        with observation:
            if profile == NATIVE_C703:
                result = _startup(present, parser, native_helpers_scope)
            else:
                result = _start_extended(parser, parser.parse_args(present), native_helpers_scope)
        if observation.origin is not None:
            return _unknown_request_exit(observation, None)
        return result
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
        if observation is not None and observation.origin is not None:
            return _unknown_request_exit(observation, exc)
        # Keep the original ordinary uncorrelated/terminal-rendering boundary.
        sys.stderr.write(str(exc)[:4096] + "\n")
        return 2
    except BaseException as error:
        if observation is not None and observation.origin is not None:
            return _unknown_request_exit(observation, error)
        raise



def _add_extended_arguments(parser):
    from .hia_hosted_scalar_producer import (
        PROFILES, PROOF_PROFILE, NATIVE_OWNER_PROFILE, CORE_NATIVE_OWNER_PROFILE,
        JSON_CORE_NATIVE_OWNER_PROFILE, CORE_NATIVE_OWNER_PROFILES,
        hosted_scalar_producer_scope,
    )
    parser.add_argument("--hosted-scalar-object-profile", choices=PROFILES)
    parser.add_argument("--hosted-scalar-object-proof-profile", choices=(PROOF_PROFILE,))
    parser.add_argument("--hosted-scalar-object-owner-profile",
                        choices=(NATIVE_OWNER_PROFILE, *CORE_NATIVE_OWNER_PROFILES))
    parser.add_argument("--hosted-scalar-object-lowering-manifest")
    parser.add_argument("--hosted-scalar-object-lowering-manifest-sha256")
    parser.add_argument("--hosted-scalar-object-container-manifest")
    parser.add_argument("--hosted-scalar-object-container-manifest-sha256")
    parser.add_argument("--hosted-scalar-object-core-admission-manifest")
    parser.add_argument("--hosted-scalar-object-core-admission-manifest-sha256")
    parser.add_argument("--hosted-scalar-object-json-decode-manifest")
    parser.add_argument("--hosted-scalar-object-json-decode-manifest-sha256")
    parser.add_argument("--hosted-scalar-object-json-canonical-manifest")
    parser.add_argument("--hosted-scalar-object-json-canonical-manifest-sha256")
    parser.add_argument("--hosted-scalar-object-packet-manifest")
    parser.add_argument("--hosted-scalar-object-packet-manifest-sha256")
    from .hia_typed_workspace_producer import (
        PROFILE as TYPED_WORKSPACE_PROFILE, typed_workspace_producer_scope,
    )
    parser.add_argument("--typed-scalar-workspace-profile", choices=(TYPED_WORKSPACE_PROFILE,))
    parser.add_argument("--typed-scalar-workspace-graph-manifest")
    parser.add_argument("--typed-scalar-workspace-graph-manifest-sha256")
    parser.add_argument("--typed-scalar-workspace-object-manifest")
    parser.add_argument("--typed-scalar-workspace-object-manifest-sha256")
    parser.add_argument("--typed-scalar-workspace-linker-manifest")
    parser.add_argument("--typed-scalar-workspace-linker-manifest-sha256")

def _start_extended(parser, args, native_helpers_scope):
    require_contract_profile(EXTENDED)
    from .hia_compiler_producer import compiler_producer_scope
    from .hia_hosted_scalar_producer import (
        NATIVE_OWNER_PROFILE, JSON_CORE_NATIVE_OWNER_PROFILE,
        CORE_NATIVE_OWNER_PROFILES, hosted_scalar_producer_scope,
    )
    from .hia_typed_workspace_producer import typed_workspace_producer_scope
    owner_fields = (args.hosted_scalar_object_owner_profile,
        args.hosted_scalar_object_lowering_manifest, args.hosted_scalar_object_lowering_manifest_sha256,
        args.hosted_scalar_object_container_manifest, args.hosted_scalar_object_container_manifest_sha256)
    core_fields = (args.hosted_scalar_object_core_admission_manifest,
                   args.hosted_scalar_object_core_admission_manifest_sha256)
    json_fields = (args.hosted_scalar_object_json_decode_manifest,
                   args.hosted_scalar_object_json_decode_manifest_sha256,
                   args.hosted_scalar_object_json_canonical_manifest,
                   args.hosted_scalar_object_json_canonical_manifest_sha256)
    packet_fields = (args.hosted_scalar_object_packet_manifest,
                     args.hosted_scalar_object_packet_manifest_sha256)
    typed_fields = (args.typed_scalar_workspace_profile,
        args.typed_scalar_workspace_graph_manifest,
        args.typed_scalar_workspace_graph_manifest_sha256,
        args.typed_scalar_workspace_object_manifest,
        args.typed_scalar_workspace_object_manifest_sha256,
        args.typed_scalar_workspace_linker_manifest,
        args.typed_scalar_workspace_linker_manifest_sha256)
    typed_selected = any(value is not None for value in typed_fields)
    if typed_selected:
        if not all(type(value) is str and value for value in typed_fields):
            raise ValueError("typed workspace selection requires all seven operator fields")
        other_selections = (
            args.native_helpers_manifest, args.expected_native_helpers_sha256,
            args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
            args.selfhost_delivery_profile, args.selfhost_execution_profile,
            args.hosted_scalar_object_profile, args.hosted_scalar_object_proof_profile,
        ) + owner_fields + core_fields + json_fields + packet_fields
        if any(value is not None for value in other_selections):
            raise ValueError("typed workspace selection is exclusive with all other producer and helper selections")
    if args.hosted_scalar_object_owner_profile == JSON_CORE_NATIVE_OWNER_PROFILE:
        if not all(type(value) is str and value for value in json_fields + packet_fields):
            raise ValueError("native Core JSON ARM64 v3 requires all six JSON and packet manifest fields")
    elif any(value is not None for value in json_fields + packet_fields):
        raise ValueError("JSON and packet owner fields require the explicit native Core JSON ARM64 v3 profile")
    if args.hosted_scalar_object_owner_profile in CORE_NATIVE_OWNER_PROFILES:
        if not all(type(value) is str and value for value in core_fields):
            raise ValueError("native Core ARM64 v2 requires both Core admission manifest fields")
    elif any(value is not None for value in core_fields):
        raise ValueError("Core admission manifest fields require the explicit native Core ARM64 v2 profile")
    if any(value is not None for value in owner_fields):
        if not all(type(value) is str and value for value in owner_fields):
            raise ValueError("native ARM64 owner selection requires all five operator fields")
        if args.hosted_scalar_object_profile is None:
            raise ValueError("native ARM64 owner selection requires an explicit ARM object producer")
    if args.hosted_scalar_object_proof_profile is not None and args.hosted_scalar_object_profile is None:
        raise ValueError("hosted scalar object proof requires an explicit hosted scalar object producer")
    if args.hosted_scalar_object_profile is not None and any(value is not None for value in (
            args.native_helpers_manifest, args.expected_native_helpers_sha256,
            args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
            args.selfhost_delivery_profile, args.selfhost_execution_profile)):
        raise ValueError("hosted scalar object selection is exclusive with native helpers and selfhost selections")
    with (native_helpers_scope(args.native_helpers_manifest, args.expected_native_helpers_sha256,
            arm64_object_owner=(owner_fields
                if args.hosted_scalar_object_owner_profile == NATIVE_OWNER_PROFILE else None),
            core_arm64_object_owner=(owner_fields + core_fields + (
                    json_fields + packet_fields
                    if args.hosted_scalar_object_owner_profile == JSON_CORE_NATIVE_OWNER_PROFILE else ())
                if args.hosted_scalar_object_owner_profile in CORE_NATIVE_OWNER_PROFILES else None),
            typed_workspace_owner=(typed_fields if typed_selected else None)),
          compiler_producer_scope(args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
                                  delivery_profile=args.selfhost_delivery_profile,
                                  execution_profile=args.selfhost_execution_profile),
          hosted_scalar_producer_scope(args.hosted_scalar_object_profile,
              proof_profile=args.hosted_scalar_object_proof_profile,
              owner_profile=args.hosted_scalar_object_owner_profile,
              lowering_manifest=args.hosted_scalar_object_lowering_manifest,
              lowering_manifest_sha256=args.hosted_scalar_object_lowering_manifest_sha256,
              container_manifest=args.hosted_scalar_object_container_manifest,
              container_manifest_sha256=args.hosted_scalar_object_container_manifest_sha256,
              core_admission_manifest=args.hosted_scalar_object_core_admission_manifest,
              core_admission_manifest_sha256=args.hosted_scalar_object_core_admission_manifest_sha256,
              json_decode_manifest=args.hosted_scalar_object_json_decode_manifest,
              json_decode_manifest_sha256=args.hosted_scalar_object_json_decode_manifest_sha256,
              json_canonical_manifest=args.hosted_scalar_object_json_canonical_manifest,
              json_canonical_manifest_sha256=args.hosted_scalar_object_json_canonical_manifest_sha256,
              packet_manifest=args.hosted_scalar_object_packet_manifest,
              packet_manifest_sha256=args.hosted_scalar_object_packet_manifest_sha256),
          typed_workspace_producer_scope(args.typed_scalar_workspace_profile,
              graph_manifest=args.typed_scalar_workspace_graph_manifest,
              graph_manifest_sha256=args.typed_scalar_workspace_graph_manifest_sha256,
              object_manifest=args.typed_scalar_workspace_object_manifest,
              object_manifest_sha256=args.typed_scalar_workspace_object_manifest_sha256,
              linker_manifest=args.typed_scalar_workspace_linker_manifest,
              linker_manifest_sha256=args.typed_scalar_workspace_linker_manifest_sha256)):
        return _run(parser, args)

def _startup(present, parser, scope):
    native = _pinned_request_startup(present, parser, scope)
    if native is not None:
        return native
    args = parser.parse_args(present)
    _check_store_options(parser, args)
    with scope(args.native_helpers_manifest, args.expected_native_helpers_sha256) as binding:
        report = _selected_report(binding)
        if report is not None:
            # The host still admits the administrator's bundle pin and
            # CLI errors for noncanonical invocation shapes.
            startup = report.startup_arguments(present, WORKER_OPTIONS)
            if startup is not None:
                if vars(startup) != vars(args):
                    raise ValueError('native worker arguments differ from pinned CLI admission')
                args = startup
        return _start(parser, args, binding)


def _unknown_request_exit(observation, terminal_error):
    """Diagnose real request loss without a normal report or cleanup retry."""
    import traceback
    # Primary and cleanup are independent actual objects. Rendering them does
    # not change their cause, context, traceback, or any retained custody.
    try:
        sys.stderr.write("HIA_WORKER_DELIVERY_UNKNOWN\n")
        primary = observation.primary_error
        cleanup = observation.cleanup_error
        if primary is not None:
            sys.stderr.write("REQUEST_PRIMARY_EXCEPTION\n")
            traceback.print_exception(primary, file=sys.stderr)
        if cleanup is not None:
            sys.stderr.write("REQUEST_CLEANUP_EXCEPTION\n")
            traceback.print_exception(cleanup, file=sys.stderr)
        if (terminal_error is not None and terminal_error is not primary
                and terminal_error is not cleanup):
            sys.stderr.write("REQUEST_TERMINAL_EXCEPTION\n")
            traceback.print_exception(terminal_error, file=sys.stderr)
        if primary is None and cleanup is None and terminal_error is None:
            sys.stderr.write("REQUEST_RETAINED_LOSS\n")
            traceback.print_exception(observation.origin.error, file=sys.stderr)
    except BaseException:
        # The unknown fact already exists. A broken diagnostic stream cannot
        # turn it into success, cause another close, or retry the request.
        try:
            sys.stderr.write("HIA_WORKER_DELIVERY_UNKNOWN diagnostic unavailable\n")
        except BaseException:
            pass
    return 2


def _selected_report(binding):
    if binding is not None:
        path = binding.selections.get('HEPTA_HIA_WORKER_REPORT_MANIFEST')
        if path is not None:
            from .hia_worker_report_native import installed_worker_report
            return installed_worker_report(path)
    return None


def _pinned_request_startup(argv, parser, scope):
    """Admit the explicit capsule before interpreting the provider's argv."""
    if len(argv) < 5 or any(type(value) is not str for value in argv):
        return None
    manifest_flag, manifest, digest_flag, digest, mode = argv[-5:]
    if (manifest_flag, digest_flag, mode) != (
        '--native-helpers-manifest', '--expected-native-helpers-sha256', '--request-json-stdin',
    ) or not canonical_digest(digest):
        return None
    with ExitStack() as custody:
        try:
            binding = custody.enter_context(scope(manifest, digest))
        except (ValueError, OSError, TypeError, OverflowError, RecursionError):
            # Normal argparse diagnostics precede bundle errors for malformed
            # invocations. No worker request or Store is entered on this path.
            return None
        report = _selected_report(binding)
        if report is None:
            return None
        args = report.startup_arguments(argv, WORKER_OPTIONS)
        if args is None:
            return None
        if (args.native_helpers_manifest, args.expected_native_helpers_sha256) != (manifest, digest):
            raise ValueError('native worker arguments differ from admitted capsule')
        _check_store_options(parser, args)
        return _start(parser, args, binding)


def _check_store_options(parser, args):
    configured = (args.native_store_release, args.expected_native_store_sha256,
                  args.expected_native_artifact_sha256, args.expected_native_capture_sha256)
    if any(value is not None for value in configured) and any(value is None for value in configured):
        parser.error("native Store requires the installed release directory and the three executable SHA-256 pins")


def _start(parser, args, binding):
    require_contract_profile(NATIVE_C703)
    if args.selfhost_delivery_profile not in (None, "selfhost-scalar-shared-v1"):
        raise ValueError("selfhost delivery profile is outside the installed native-c703 contract")
    if args.selfhost_execution_profile not in (None, "selfhost-scalar-shared-execution-v1"):
        raise ValueError("selfhost execution profile is outside the installed native-c703 contract")
    args.pinned_native_store = getattr(binding, 'native_store', None)
    args.pinned_native_edit_query = getattr(binding, 'native_edit_query', None)
    args.pinned_native_candidate_import = getattr(binding, 'native_candidate_import', None)
    if args.pinned_native_store is not None and args.native_store_release is not None:
        raise ValueError('native Store must be selected only once')
    from .hia_compiler_producer import compiler_producer_scope
    with compiler_producer_scope(
        args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
        delivery_profile=args.selfhost_delivery_profile,
        execution_profile=args.selfhost_execution_profile,
    ):
        return _run(parser, args)


def _run(parser, args):
    selected = os.environ.get('HEPTA_HIA_WORKER_REPORT_MANIFEST')
    if selected == '':
        raise ValueError('worker report selector must not be empty')
    if selected:
        identities = installation_manifest()
        from .hia_worker_report_native import installed_worker_report
        return installed_worker_report(selected).run(args, parser, identities, sys.modules[__name__])
    return _reference_run(parser, args)


def _reference_run(parser, args):
    identities = installation_manifest()
    if args.installation_manifest:
        if args.request_json_stdin:
            parser.error("manifest read and request execution are distinct modes")
        for field in ("worker", "backend", "catalog"):
            expected = getattr(args, "expected_" + field + "_sha256")
            if expected is not None and expected != identities[field + "_sha256"]:
                raise AgentRejected("E_HIA_WORKER_PIN", "administrator source pin differs before execution", retry_action="stop")
        sys.stdout.buffer.write(guard_request_output(wire(identities) + b"\n"))
        return 0
    if not args.state_root or not args.request_json_stdin:
        parser.error("request execution requires --state-root and --request-json-stdin")
    request = None
    terminal = None
    service_entered = False
    try:
        for field in ("worker", "backend", "catalog"):
            expected = getattr(args, "expected_" + field + "_sha256")
            if expected is not None and expected != identities[field + "_sha256"]:
                raise AgentRejected("E_HIA_WORKER_PIN", "administrator source pin differs before execution", retry_action="stop")
        raw = sys.stdin.buffer.read(8 * 1024 * 1024 + 1)
        selected = os.environ.get('HEPTA_HIA_WORKER_REQUEST_MANIFEST')
        if selected:
            from .hia_worker_request_native import installed_worker_request, NativeRequestRejected
            try:
                request, terminal = installed_worker_request(selected).admit_for_terminal(
                    raw, identities['catalog_sha256'])
            except NativeRequestRejected as exc:
                request = exc.request
                raise
        else:
            request = decode_data(raw)
            keys(request, ("schema", "tool", "arguments", "request_sha256", "profile_sha256", "catalog_sha256"), label="worker request")
            if request["schema"] != "hia-agent-worker-request-v1":
                raise AgentRejected("E_HIA_WORKER_SCHEMA", "unknown worker envelope")
            for name in ("request_sha256", "profile_sha256", "catalog_sha256"):
                if not canonical_digest(request[name]):
                    raise AgentRejected("E_HIA_WORKER_IDENTITY", "invalid worker digest field")
            digest_input = {key: value for key, value in request.items() if key != "request_sha256"}
            if sha256(wire(digest_input)).hexdigest() != request["request_sha256"]:
                raise AgentRejected("E_HIA_WORKER_IDENTITY", "worker request digest mismatch")
            if request["catalog_sha256"] != identities["catalog_sha256"]:
                raise AgentRejected("E_HIA_CATALOG_STALE", "worker request catalog differs from installed bytes")
            if type(request["tool"]) is not str or len(request["tool"]) > 128:
                raise AgentRejected("E_HIA_WORKER_TOOL", "invalid worker tool name")
        service = _open_service(args, args.state_root, args.artifact_root)
        try:
            service_entered = True
            response = service.call(request["tool"], request["arguments"])
        except BaseException as error:
            note_request_failure(error)
            raise
        finally:
            try:
                service.close()
            except BaseException as error:
                note_request_failure(error, cleanup=True)
                raise
            finally:
                release_healthy_request_failures()
        after = installation_manifest()
        if after != identities:
            identities = after
            raise AgentRejected("E_HIA_IMPLEMENTATION_STALE", "installed source changed during operation; observe original job", retry_action="observe_original")
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
        guard_request_output(None)
        if type(request) is not dict or not all(key in request for key in ("tool", "request_sha256", "profile_sha256", "catalog_sha256")):
            # A malformed or pin-mismatched envelope cannot invent a valid
            # correlation report. No service/store/effect was entered.
            sys.stderr.write(str(exc)[:4096] + "\n")
            return 2
        if service_entered:
            exc = AgentRejected("E_HIA_REQUEST_UNKNOWN", "worker could not attest the terminal result after entering the service; observe the original job",
                                retry_action="observe_original")
        response = {"contract_version": VERSION, "request_id": "worker-" + uuid.uuid4().hex,
            "status": "rejected", "error": {"code": getattr(exc, "code", "E_HIA_WORKER"),
                "phase": "admission", "message": str(exc)[:4096] or type(exc).__name__,
                "retry_action": getattr(exc, "retry_action", "correct_input"), "details_artifact": None}}
    if terminal is not None:
        sys.stdout.buffer.write(guard_request_output(terminal(identities, wire(response)) + b"\n"))
        return 0
    report = {"schema": "hia-agent-worker-report-v1", "tool": request["tool"],
        "request_sha256": request["request_sha256"], "profile_sha256": request["profile_sha256"],
        "catalog_sha256": request["catalog_sha256"], "backend_sha256": identities["backend_sha256"],
        "worker_sha256": identities["worker_sha256"], "complete": True, "response": response}
    if "native_helpers_sha256" in identities:
        report["native_helpers_sha256"] = identities["native_helpers_sha256"]
    sys.stdout.buffer.write(guard_request_output(wire(report) + b"\n"))
    return 0


def _open_service(args, state_root, artifact_roots):
    from .hia_agent_service import HIAAgentService
    selected = getattr(args, 'pinned_native_store', None)
    if selected is not None:
        return HIAAgentService(state_root, artifact_roots=artifact_roots, native_store=selected,
                               native_edit_query=getattr(args, "pinned_native_edit_query", None),
                               native_candidate_import=getattr(args, "pinned_native_candidate_import", None))
    release = getattr(args, "native_store_release", None)
    if release is None:
        return HIAAgentService(state_root, artifact_roots=artifact_roots)
    selected = (release, args.expected_native_store_sha256, args.expected_native_artifact_sha256,
                args.expected_native_capture_sha256)
    return HIAAgentService(state_root, artifact_roots=artifact_roots, native_store=selected)


def _reference_admission(raw, identities, assigned):
    """Explicit retained request-admission boundary for the unselected profile.

    The native report owner does not relabel this validation as HIA. Assignment
    is observed at the original point so later refusal retains correlation.
    The independent worker-request image remains selected after stdin, as in
    the ordinary worker.
    """
    request = decode_data(raw)
    assigned(request)
    keys(request, ("schema", "tool", "arguments", "request_sha256", "profile_sha256", "catalog_sha256"), label="worker request")
    if request["schema"] != "hia-agent-worker-request-v1":
        raise AgentRejected("E_HIA_WORKER_SCHEMA", "unknown worker envelope")
    for name in ("request_sha256", "profile_sha256", "catalog_sha256"):
        if not canonical_digest(request[name]):
            raise AgentRejected("E_HIA_WORKER_IDENTITY", "invalid worker digest field")
    digest_input = {key: value for key, value in request.items() if key != "request_sha256"}
    if sha256(wire(digest_input)).hexdigest() != request["request_sha256"]:
        raise AgentRejected("E_HIA_WORKER_IDENTITY", "worker request digest mismatch")
    if request["catalog_sha256"] != identities["catalog_sha256"]:
        raise AgentRejected("E_HIA_CATALOG_STALE", "worker request catalog differs from installed bytes")
    if type(request["tool"]) is not str or len(request["tool"]) > 128:
        raise AgentRejected("E_HIA_WORKER_TOOL", "invalid worker tool name")
    return request


if __name__ == "__main__":
    raise SystemExit(main())
