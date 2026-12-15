"""Pinned one-request worker used by hepta-runtime's existing process owner.

The stdio envelope is not MCP. The Rust adapter owns MCP negotiation, caller
authorization, durable job identity, cancellation and terminal-report checks.
All executable/path/profile options below are administrator configuration.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
import sys
import uuid

from .hia_agent_contract import VERSION, installation_manifest
from .hia_agent_store import AgentRejected, canonical_digest, decode_data, keys, wire


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation-manifest", action="store_true")
    parser.add_argument("--state-root")
    parser.add_argument("--artifact-root", action="append", default=[])
    parser.add_argument("--request-json-stdin", action="store_true")
    parser.add_argument("--expected-worker-sha256")
    parser.add_argument("--expected-backend-sha256")
    parser.add_argument("--expected-catalog-sha256")
    parser.add_argument("--native-helpers-manifest")
    parser.add_argument("--expected-native-helpers-sha256")
    parser.add_argument("--selfhost-compiler-manifest")
    parser.add_argument("--selfhost-compiler-sha256")
    parser.add_argument("--selfhost-delivery-profile")
    parser.add_argument("--selfhost-execution-profile")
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
    from .hia_resource_workspace_producer import (
        PROFILE as RESOURCE_WORKSPACE_PROFILE, resource_workspace_producer_scope,
    )
    parser.add_argument("--resource-workspace-profile", choices=(RESOURCE_WORKSPACE_PROFILE,))
    parser.add_argument("--resource-workspace-graph-manifest")
    parser.add_argument("--resource-workspace-graph-manifest-sha256")
    parser.add_argument("--resource-workspace-object-manifest")
    parser.add_argument("--resource-workspace-object-manifest-sha256")
    parser.add_argument("--resource-workspace-linker-manifest")
    parser.add_argument("--resource-workspace-linker-manifest-sha256")
    parser.add_argument("--resource-workspace-frontend-manifest")
    parser.add_argument("--resource-workspace-frontend-manifest-sha256")
    from .hia_compiler_owned_source_producer import (
        PROFILE as COMPILER_OWNED_SOURCE_PROFILE, ROOT as COMPILER_OWNED_SOURCE_ROOT,
        compiler_owned_source_producer_scope,
    )
    parser.add_argument("--compiler-owned-source-profile", choices=(COMPILER_OWNED_SOURCE_PROFILE,))
    parser.add_argument("--compiler-owned-source-root")
    parser.add_argument("--compiler-owned-source-graph-manifest")
    parser.add_argument("--compiler-owned-source-graph-manifest-sha256")
    parser.add_argument("--compiler-owned-source-object-manifest")
    parser.add_argument("--compiler-owned-source-object-manifest-sha256")
    parser.add_argument("--compiler-owned-source-linker-manifest")
    parser.add_argument("--compiler-owned-source-linker-manifest-sha256")
    parser.add_argument("--compiler-owned-source-frontend-manifest")
    parser.add_argument("--compiler-owned-source-frontend-manifest-sha256")
    from .hia_complete_pipeline_producer import (
        PROFILE as COMPLETE_PIPELINE_SOURCE_PROFILE, ROOT as COMPLETE_PIPELINE_SOURCE_ROOT,
        complete_pipeline_producer_scope,
    )
    parser.add_argument("--complete-pipeline-source-profile", choices=(COMPLETE_PIPELINE_SOURCE_PROFILE,))
    parser.add_argument("--complete-pipeline-source-root")
    parser.add_argument("--complete-pipeline-source-manifest")
    parser.add_argument("--complete-pipeline-source-manifest-sha256")
    parser.add_argument("--complete-pipeline-source-cold-report")
    parser.add_argument("--complete-pipeline-source-cold-report-sha256")
    args = parser.parse_args(argv)
    from .hia_native_helpers import native_helpers_scope
    from .hia_compiler_producer import compiler_producer_scope
    try:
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
        resource_fields = (args.resource_workspace_profile,
            args.resource_workspace_graph_manifest,
            args.resource_workspace_graph_manifest_sha256,
            args.resource_workspace_object_manifest,
            args.resource_workspace_object_manifest_sha256,
            args.resource_workspace_linker_manifest,
            args.resource_workspace_linker_manifest_sha256,
            args.resource_workspace_frontend_manifest,
            args.resource_workspace_frontend_manifest_sha256)
        compiler_fields = (args.compiler_owned_source_profile,
            args.compiler_owned_source_graph_manifest,
            args.compiler_owned_source_graph_manifest_sha256,
            args.compiler_owned_source_object_manifest,
            args.compiler_owned_source_object_manifest_sha256,
            args.compiler_owned_source_linker_manifest,
            args.compiler_owned_source_linker_manifest_sha256,
            args.compiler_owned_source_frontend_manifest,
            args.compiler_owned_source_frontend_manifest_sha256)
        pipeline_fields = (args.complete_pipeline_source_profile, args.complete_pipeline_source_root,
            args.complete_pipeline_source_manifest, args.complete_pipeline_source_manifest_sha256,
            args.complete_pipeline_source_cold_report, args.complete_pipeline_source_cold_report_sha256)
        if any(value is not None for value in pipeline_fields):
            from pathlib import Path
            if not all(type(value) is str and value for value in pipeline_fields):
                raise ValueError("complete source pipeline requires all six explicit operator fields")
            root = Path(args.complete_pipeline_source_root)
            if (not root.is_absolute() or root != root.resolve(strict=True)
                    or root != COMPLETE_PIPELINE_SOURCE_ROOT or not root.is_dir()):
                raise ValueError("complete pipeline root differs from the actual source export")
            other_selections = (
                args.native_helpers_manifest, args.expected_native_helpers_sha256,
                args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
                args.selfhost_delivery_profile, args.selfhost_execution_profile,
                args.hosted_scalar_object_profile, args.hosted_scalar_object_proof_profile,
                args.compiler_owned_source_root,
            ) + owner_fields + core_fields + json_fields + packet_fields + typed_fields + resource_fields + compiler_fields
            if any(value is not None for value in other_selections):
                raise ValueError("complete source pipeline is exclusive with every other producer")
            # CLI fields are operator configuration. Do not erase ambient
            # manifests or enter any legacy helper/producer scope here.
            with complete_pipeline_producer_scope(args.complete_pipeline_source_profile,
                    source_root=args.complete_pipeline_source_root,
                    manifest=args.complete_pipeline_source_manifest,
                    manifest_sha256=args.complete_pipeline_source_manifest_sha256,
                    cold_report=args.complete_pipeline_source_cold_report,
                    cold_report_sha256=args.complete_pipeline_source_cold_report_sha256):
                return _reference_run(parser, args)
        compiler_selected = (args.compiler_owned_source_root is not None
                             or any(value is not None for value in compiler_fields))
        if compiler_selected:
            from pathlib import Path
            if (not all(type(value) is str and value for value in compiler_fields)
                    or type(args.compiler_owned_source_root) is not str):
                raise ValueError("compiler source selection requires its explicit root and all nine producer fields")
            supplied_root = Path(args.compiler_owned_source_root)
            if (not supplied_root.is_absolute()
                    or supplied_root != supplied_root.resolve(strict=True)
                    or supplied_root != COMPILER_OWNED_SOURCE_ROOT
                    or not supplied_root.is_dir()):
                raise ValueError("compiler source root differs from the actual canonical source export")
            other_selections = (
                args.native_helpers_manifest, args.expected_native_helpers_sha256,
                args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
                args.selfhost_delivery_profile, args.selfhost_execution_profile,
                args.hosted_scalar_object_profile, args.hosted_scalar_object_proof_profile,
            ) + owner_fields + core_fields + json_fields + packet_fields + typed_fields + resource_fields
            if any(value is not None for value in other_selections):
                raise ValueError("compiler source selection is exclusive with every old producer and native helper")
            # Do not enter the ordinary helper scope, even an empty one.
            # The producer rejects ambient helper manifests and binds the whole
            # real source export before mapping the four original code owners.
            with compiler_owned_source_producer_scope(args.compiler_owned_source_profile,
                    graph_manifest=args.compiler_owned_source_graph_manifest,
                    graph_manifest_sha256=args.compiler_owned_source_graph_manifest_sha256,
                    object_manifest=args.compiler_owned_source_object_manifest,
                    object_manifest_sha256=args.compiler_owned_source_object_manifest_sha256,
                    linker_manifest=args.compiler_owned_source_linker_manifest,
                    linker_manifest_sha256=args.compiler_owned_source_linker_manifest_sha256,
                    frontend_manifest=args.compiler_owned_source_frontend_manifest,
                    frontend_manifest_sha256=args.compiler_owned_source_frontend_manifest_sha256):
                return _reference_run(parser, args)
        resource_selected = any(value is not None for value in resource_fields)
        if resource_selected:
            if not all(type(value) is str and value for value in resource_fields):
                raise ValueError("resource workspace selection requires all nine operator fields")
            other_selections = (
                args.native_helpers_manifest, args.expected_native_helpers_sha256,
                args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
                args.selfhost_delivery_profile, args.selfhost_execution_profile,
                args.hosted_scalar_object_profile, args.hosted_scalar_object_proof_profile,
            ) + owner_fields + core_fields + json_fields + packet_fields + typed_fields
            if any(value is not None for value in other_selections):
                raise ValueError("resource workspace selection is exclusive with all other producer and helper selections")
        typed_selected = any(value is not None for value in typed_fields)
        if typed_selected:
            if not all(type(value) is str and value for value in typed_fields):
                raise ValueError("typed workspace selection requires all seven operator fields")
            other_selections = (
                args.native_helpers_manifest, args.expected_native_helpers_sha256,
                args.selfhost_compiler_manifest, args.selfhost_compiler_sha256,
                args.selfhost_delivery_profile, args.selfhost_execution_profile,
                args.hosted_scalar_object_profile, args.hosted_scalar_object_proof_profile,
            ) + owner_fields + core_fields + json_fields + packet_fields + resource_fields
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
                typed_workspace_owner=(typed_fields if typed_selected else None),
                resource_workspace_owner=(resource_fields if resource_selected else None)),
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
                  linker_manifest_sha256=args.typed_scalar_workspace_linker_manifest_sha256),
              resource_workspace_producer_scope(args.resource_workspace_profile,
                  graph_manifest=args.resource_workspace_graph_manifest,
                  graph_manifest_sha256=args.resource_workspace_graph_manifest_sha256,
                  object_manifest=args.resource_workspace_object_manifest,
                  object_manifest_sha256=args.resource_workspace_object_manifest_sha256,
                  linker_manifest=args.resource_workspace_linker_manifest,
                  linker_manifest_sha256=args.resource_workspace_linker_manifest_sha256,
                  frontend_manifest=args.resource_workspace_frontend_manifest,
                  frontend_manifest_sha256=args.resource_workspace_frontend_manifest_sha256)):
            return _run(parser, args)
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
        # No authenticated envelope, or terminal rendering could not complete.
        # A partial report cannot become a correlated success.
        sys.stderr.write(str(exc)[:4096] + "\n")
        return 2


def _run(parser, args):
    selected = os.environ.get('HEPTA_HIA_WORKER_REPORT_MANIFEST')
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
        sys.stdout.buffer.write(wire(identities) + b"\n")
        return 0
    if not args.state_root or not args.request_json_stdin:
        parser.error("request execution requires --state-root and --request-json-stdin")
    request = None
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
                request = installed_worker_request(selected).admit(raw, identities['catalog_sha256'])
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
        from .hia_agent_service import HIAAgentService
        service = HIAAgentService(args.state_root, artifact_roots=args.artifact_root)
        try:
            service_entered = True
            response = service.call(request["tool"], request["arguments"])
        finally:
            service.close()
        after = installation_manifest()
        if after != identities:
            identities = after
            raise AgentRejected("E_HIA_IMPLEMENTATION_STALE", "installed source changed during operation; observe original job", retry_action="observe_original")
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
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
    report = {"schema": "hia-agent-worker-report-v1", "tool": request["tool"],
        "request_sha256": request["request_sha256"], "profile_sha256": request["profile_sha256"],
        "catalog_sha256": request["catalog_sha256"], "backend_sha256": identities["backend_sha256"],
        "worker_sha256": identities["worker_sha256"], "complete": True, "response": response}
    if "native_helpers_sha256" in identities:
        report["native_helpers_sha256"] = identities["native_helpers_sha256"]
    sys.stdout.buffer.write(wire(report) + b"\n")
    return 0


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
