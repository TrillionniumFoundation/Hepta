"""Verified PEP 517 source snapshots for the native build frontend.

A source distribution contains development inputs. Its installed wheel is
still produced by the native default backend. When extracted without Git,
the frontend creates a new local commit from the recorded exact bytes; that
commit is explicitly a new build identity, never the historical origin hash.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import gzip
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
MARKER = "HIA_SOURCE_DISTRIBUTION.json"
SCHEMA = "hepta.hia.native-default-source-distribution.v1"
# Fixed development trust inputs, separate from the native-only source authority.
BOOTSTRAP_RESOURCES = (
    "native/bootstrap/linux-x86_64/bin/hia-cold-build",
    "native/bootstrap/linux-x86_64/bin/hia-cold-process-owner",
    "native/bootstrap/linux-x86_64/bin/hia-cold-qualification-driver",
    "native/bootstrap/linux-x86_64/bin/hia-independent-subprocess",
    "native/bootstrap/linux-x86_64/bin/hia-seed-assembly",
    "native/bootstrap/linux-x86_64/bin/hia-seed-backend",
    "native/bootstrap/linux-x86_64/bin/hia-seed-filter-pack",
    "native/bootstrap/linux-x86_64/bin/hia-seed-projector",
    "native/bootstrap/linux-x86_64/evidence/construction-report.json",
    "native/bootstrap/linux-x86_64/evidence/custody.json",
    "native/bootstrap/linux-x86_64/evidence/entry-packet.hiaqbe",
    "native/bootstrap/linux-x86_64/evidence/initial-tools-report.json",
    "native/bootstrap/linux-x86_64/evidence/published-build-campaign.json",
    "native/bootstrap/linux-x86_64/evidence/source-manifest.json",
    "native/bootstrap/linux-x86_64/manifest.json",
)
# Independently derived HIA frontend products; these add no bootstrap trust roots.
DERIVED_FRONTEND_RESOURCES = (
    "native/frontend/linux-x86_64/bin/hia-native-distribution",
    "native/frontend/linux-x86_64/bin/hia-subprocess-wheel",
    "native/frontend/linux-x86_64/manifest.json",
    "native/frontend/linux-x86_64/sources.hiasxm",
)
# Explicit development imports of the native metadata and default build frontends.
# This is independent of the native-only source authority and reference selection.
FRONTEND_MODULES = (
    "hepta/__init__.py",
    "hepta/artifact_publication.py",
    "hepta/artifact_publication_native.py",
    "hepta/clang_capture.py",
    "hepta/elf_shared_abi.py",
    "hepta/hia_agent_artifact_capture_native.py",
    "hepta/hia_agent_assembly.py",
    "hepta/hia_agent_binary64_format_native.py",
    "hepta/hia_agent_binary64_native.py",
    "hepta/hia_agent_buffers.py",
    "hepta/hia_agent_candidate_native.py",
    "hepta/hia_agent_contract.py",
    "hepta/hia_agent_contract_profile.py",
    "hepta/hia_agent_data_json_native.py",
    "hepta/hia_agent_describe_answer_native.py",
    "hepta/hia_agent_discovery_native.py",
    "hepta/hia_agent_edit_query_native.py",
    "hepta/hia_agent_identity_native.py",
    "hepta/hia_agent_inspection_native.py",
    "hepta/hia_agent_journal_native.py",
    "hepta/hia_agent_read_page_native.py",
    "hepta/hia_agent_store.py",
    "hepta/hia_agent_store_native.py",
    "hepta/hia_agent_store_transport_native.py",
    "hepta/hia_artifact_delivery.py",
    "hepta/hia_artifact_delivery_protocol.py",
    "hepta/hia_artifact_delivery_worker.py",
    "hepta/hia_artifact_page_native.py",
    "hepta/hia_artifact_page_policy_native.py",
    "hepta/hia_artifact_page_worker_bundle.py",
    "hepta/hia_bounded_memory.py",
    "hepta/hia_bounded_memory_native.py",
    "hepta/hia_bounded_read_native.py",
    "hepta/hia_budget_resource_custody.py",
    "hepta/hia_byte_wrapper_native.py",
    "hepta/hia_byte_wrapper_selection.py",
    "hepta/hia_capability_flow.py",
    "hepta/hia_capability_renaming_native.py",
    "hepta/hia_carrier_build_identity.py",
    "hepta/hia_carrier_policy_release.py",
    "hepta/hia_cell_frame.py",
    "hepta/hia_composite_constructor_errors.py",
    "hepta/hia_composite_constructor_native.py",
    "hepta/hia_composite_function_tokens.py",
    "hepta/hia_composite_functions_errors.py",
    "hepta/hia_composite_functions_native.py",
    "hepta/hia_composite_outer_native.py",
    "hepta/hia_composite_types_native.py",
    "hepta/hia_core_admission_native.py",
    "hepta/hia_core_companion_worker_bundle.py",
    "hepta/hia_core_compare_native.py",
    "hepta/hia_core_diagnostic_protocol.py",
    "hepta/hia_core_emitter_native.py",
    "hepta/hia_core_integer_native.py",
    "hepta/hia_core_json_bytes_native.py",
    "hepta/hia_core_lowering_native.py",
    "hepta/hia_core_lowering_selection.py",
    "hepta/hia_core_patch_native.py",
    "hepta/hia_current_carrier_worker_bundle.py",
    "hepta/hia_default_native.py",
    "hepta/hia_default_native_pin.py",
    "hepta/hia_edit_query.py",
    "hepta/hia_elf_shared_linker_native.py",
    "hepta/hia_emission_native.py",
    "hepta/hia_emission_protocol.py",
    "hepta/hia_evaluate_reference_wire_native.py",
    "hepta/hia_exception_delivery.py",
    "hepta/hia_execution_budget.py",
    "hepta/hia_execution_budget_native.py",
    "hepta/hia_execution_ledger_native.py",
    "hepta/hia_execution_observation_native.py",
    "hepta/hia_execution_observation_selection.py",
    "hepta/hia_function_shape_native.py",
    "hepta/hia_heap_bound.py",
    "hepta/hia_host_import.py",
    "hepta/hia_instruction_policy_native.py",
    "hepta/hia_json_canonical_native.py",
    "hepta/hia_json_decode.py",
    "hepta/hia_json_decode_native.py",
    "hepta/hia_json_preflight.py",
    "hepta/hia_json_preflight_native.py",
    "hepta/hia_json_wire_native.py",
    "hepta/hia_loaded_source.py",
    "hepta/hia_machine_elf.py",
    "hepta/hia_machine_encoding_native.py",
    "hepta/hia_machine_instructions_native.py",
    "hepta/hia_machine_object_native.py",
    "hepta/hia_machine_object_selection.py",
    "hepta/hia_machine_plan.py",
    "hepta/hia_machine_state_native.py",
    "hepta/hia_machine_transport.py",
    "hepta/hia_machine_x64.py",
    "hepta/hia_mechanical_worker_bundle.py",
    "hepta/hia_native_admission_io.py",
    "hepta/hia_native_byte_abi.py",
    "hepta/hia_native_carrier_worker_bundle.py",
    "hepta/hia_native_continuation.py",
    "hepta/hia_native_continuation_inprocess.py",
    "hepta/hia_native_continuation_selection.py",
    "hepta/hia_native_delivery.py",
    "hepta/hia_native_helpers.py",
    "hepta/hia_native_host_support.py",
    "hepta/hia_native_image.py",
    "hepta/hia_nominal_json_native.py",
    "hepta/hia_opcodes.py",
    "hepta/hia_program.py",
    "hepta/hia_program_composite.py",
    "hepta/hia_program_native.py",
    "hepta/hia_program_runtime.py",
    "hepta/hia_program_shape_native.py",
    "hepta/hia_program_tools.py",
    "hepta/hia_safe_core_elf.py",
    "hepta/hia_safe_core_elf_inventory_native.py",
    "hepta/hia_scalar_reference_native.py",
    "hepta/hia_scalar_reference_wire.py",
    "hepta/hia_schema.py",
    "hepta/hia_service_artifact_bridge.py",
    "hepta/hia_service_artifact_native.py",
    "hepta/hia_service_artifact_protocol.py",
    "hepta/hia_sha256_native.py",
    "hepta/hia_sha256_stream_native.py",
    "hepta/hia_slot_continuations.py",
    "hepta/hia_slot_mechanical.py",
    "hepta/hia_slot_operation_series.py",
    "hepta/hia_sqlite_cold_admission.py",
    "hepta/hia_sqlite_connection_native.py",
    "hepta/hia_sqlite_connection_selection.py",
    "hepta/hia_sqlite_default.py",
    "hepta/hia_sqlite_store_native.py",
    "hepta/hia_static_budget.py",
    "hepta/hia_static_budget_native.py",
    "hepta/hia_store_artifact_profile_native.py",
    "hepta/hia_store_artifact_profile_protocol.py",
    "hepta/hia_store_file_capture_native.py",
    "hepta/hia_store_file_capture_protocol.py",
    "hepta/hia_store_lifecycle_native.py",
    "hepta/hia_store_lifecycle_selection.py",
    "hepta/hia_store_transaction_native.py",
    "hepta/hia_store_transaction_protocol.py",
    "hepta/hia_task_helpers_native.py",
    "hepta/hia_worker_bundle.py",
    "hepta/hia_worker_report_native.py",
    "hepta/hia_worker_request_native.py",
    "hepta/hia_worker_scheduling_bundle.py",
    "hepta/hia_worker_store_profile.py",
    "hepta/native_tool_identity.py",
    "hepta/object_structure.py",
    "hepta/object_symbols.py",
    "tools/bind_hia_worker_store.py",
    "tools/build_hia_agent_batch_commit.py",
    "tools/build_hia_agent_binary64.py",
    "tools/build_hia_agent_binary64_format.py",
    "tools/build_hia_agent_data_json.py",
    "tools/build_hia_agent_read_page.py",
    "tools/build_hia_artifact_publication.py",
    "tools/build_hia_core_edit.py",
    "tools/build_hia_core_edit_link.py",
    "tools/build_hia_core_static.py",
    "tools/build_hia_cost_ledger.py",
    "tools/build_hia_direct_call.py",
    "tools/build_hia_evaluation.py",
    "tools/build_hia_json_preflight.py",
    "tools/build_hia_native_build_admission.py",
    "tools/build_hia_native_command_wheel.py",
    "tools/build_hia_native_continuation.py",
    "tools/build_hia_native_distribution.py",
    "tools/build_hia_native_filter.py",
    "tools/build_hia_native_store_release.py",
    "tools/build_hia_nominal_constructor.py",
    "tools/build_hia_nominal_json.py",
    "tools/build_hia_owned_reference_cli.py",
    "tools/build_hia_read_launcher.py",
    "tools/build_hia_release_install.py",
    "tools/build_hia_scalar_reference_cli.py",
    "tools/build_hia_service_context.py",
    "tools/build_hia_sha256.py",
    "tools/build_hia_slot_ledger.py",
    "tools/build_hia_source_build.py",
    "tools/build_hia_sqlite_components.py",
    "tools/build_hia_sqlite_pager.py",
    "tools/build_hia_worker_flow.py",
    "tools/build_hia_worker_release.py",
    "tools/build_hia_worker_report.py",
    "tools/build_hia_worker_scheduling_bundle.py",
    "tools/generate_hia_agent_binary64.py",
    "tools/generate_hia_agent_binary64_format.py",
    "tools/generate_hia_agent_data_json.py",
    "tools/generate_hia_agent_journal_transport.py",
    "tools/generate_hia_agent_stdio.py",
    "tools/generate_hia_artifact_publication.py",
    "tools/generate_hia_borrowed_export_wire.py",
    "tools/generate_hia_core_json_cli.py",
    "tools/generate_hia_core_json_frontend.py",
    "tools/generate_hia_describe_bind.py",
    "tools/generate_hia_direct_load_plan.py",
    "tools/generate_hia_discovery_artifact.py",
    "tools/generate_hia_discovery_bootstrap_plan.py",
    "tools/generate_hia_discovery_effect.py",
    "tools/generate_hia_elf_embed.py",
    "tools/generate_hia_elf_linker.py",
    "tools/generate_hia_exec_release.py",
    "tools/generate_hia_function_shape.py",
    "tools/generate_hia_instruction_policy.py",
    "tools/generate_hia_job_receipt.py",
    "tools/generate_hia_journal_stdio_packer.py",
    "tools/generate_hia_json_canonical.py",
    "tools/generate_hia_json_decode.py",
    "tools/generate_hia_json_preflight.py",
    "tools/generate_hia_machine_plan.py",
    "tools/generate_hia_mcp_connection.py",
    "tools/generate_hia_mcp_negotiation.py",
    "tools/generate_hia_mcp_reply.py",
    "tools/generate_hia_mcp_request.py",
    "tools/generate_hia_mcp_stdio_packer.py",
    "tools/generate_hia_native_filter.py",
    "tools/generate_hia_native_observer.py",
    "tools/generate_hia_owned_reference.py",
    "tools/generate_hia_read_capsule.py",
    "tools/generate_hia_readonly_worker_capsule.py",
    "tools/generate_hia_release_install.py",
    "tools/generate_hia_scalar_reference.py",
    "tools/generate_hia_selfhost.py",
    "tools/generate_hia_sha256.py",
    "tools/generate_hia_sha256_stream.py",
    "tools/generate_hia_shared_build_report.py",
    "tools/generate_hia_source_build.py",
    "tools/generate_hia_source_release_cold_admit.py",
    "tools/generate_hia_subprocess.py",
    "tools/generate_hia_verified_register_report.py",
    "tools/generate_hia_worker_artifact_authority.py",
    "tools/generate_hia_worker_block_layout.py",
    "tools/generate_hia_worker_context_request.py",
    "tools/generate_hia_worker_flow_packer.py",
    "tools/generate_hia_worker_inspection_effect.py",
    "tools/generate_hia_worker_register_layout.py",
    "tools/generate_hia_worker_request.py",
    "tools/hia_cold_compiler.py",
    "tools/hia_cold_native_transport_bridge.py",
    "tools/hia_component_input_custody.py",
    "tools/hia_emit_metadata_layout.py",
    "tools/hia_native_cold_admission.py",
    "tools/hia_native_cold_chain.py",
    "tools/hia_native_cold_preseed.py",
    "tools/hia_native_owned_inputs.py",
    "tools/hia_native_sdist.py",
    "tools/hia_native_worker_source_authority.py",
    "tools/hia_release_contract.py",
    "tools/hia_selfhost_bulk.py",
    "tools/hia_selfhost_cases.py",
    "tools/hia_selfhost_chain_elf.py",
    "tools/hia_selfhost_cli.py",
    "tools/hia_selfhost_contract.py",
    "tools/hia_selfhost_effects.py",
    "tools/hia_selfhost_exports.py",
    "tools/hia_selfhost_keywords.py",
    "tools/hia_selfhost_limits.py",
    "tools/hia_selfhost_linked_observer.py",
    "tools/hia_selfhost_multi_results.py",
    "tools/hia_selfhost_names.py",
    "tools/hia_selfhost_native_observer.py",
    "tools/hia_selfhost_owned_elf.py",
    "tools/hia_selfhost_process_owner.py",
    "tools/hia_selfhost_returned_loans.py",
    "tools/hia_selfhost_signed.py",
    "tools/hia_selfhost_traps.py",
    "tools/hia_selfhost_word_memory.py",
    "tools/hia_sqlite_build_inputs.py",
    "tools/hia_wheel_backend.py",
    "tools/qualify_hia_selfhost.py",
    "tools/qualify_hia_selfhost_cli.py",
    "tools/qualify_native_wheel_dispatch.py",
    "tools/read_hia_cold_native_transport.py",
    "tools/replay_hia_native_cold.py",
    "tools/replay_hia_selfhost_cold.py",
)
# Explicit hosted record-profile inputs are development build resources.
# They remain separate from the HIA native source authority.
HOST_BINDING_RESOURCES = (
    'hepta/hia_record_host_binding.py',
    'hepta/native/verified_record_mechanical.c',
    'examples/hia_bootstrap/verified_record.hepta',
    'tools/build_hia_native_host_binding.py',
    'tools/generate_hia_verified_record.py',
    'tools/generate_hia_verified_record_payload.py',
    'tools/hia_selfhost_child.py',
    'tests/fixtures/hia_verified_record_original_02230712.py.txt',
    'tools/hia_verified_record_generator_source.py',
    'tools/hia_verified_record_reference.py',
    'tools/hia_verified_record_replace_source.py',
    'tools/hia_verified_record_report_source.py',
    'tools/hia_verified_record_state_source.py',
    'tools/qualify_hia_verified_record_build.py',
)
REQUIRED = (
    "pyproject.toml", "docs/HIA_NATIVE_SOURCE_AUTHORITY.json",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    *FRONTEND_MODULES, *BOOTSTRAP_RESOURCES, *DERIVED_FRONTEND_RESOURCES,
    *HOST_BINDING_RESOURCES,
)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            _require(key not in result, "duplicate source distribution field")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _safe(name):
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and all(p not in ("", ".", "..", ".git", "__pycache__") for p in path.parts)
             and "\\" not in name and "\0" not in name,
             "source distribution member escapes its declared scope")
    return path


def is_portable_source(root=ROOT):
    root = Path(root).absolute()
    if not (root / MARKER).is_file():
        return False
    result = subprocess.run(["/usr/bin/git", "rev-parse", "--show-toplevel"], cwd=root,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return result.returncode != 0 or Path(result.stdout.strip()) != root


def stamp_source_distribution(path, root=ROOT):
    """Bind the exact archive inputs before publishing the portable source marker."""
    path, root = Path(path).absolute(), Path(root).absolute()
    before = _pin(path.read_bytes())
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        _require(members and len(members) <= 32768, "source distribution member domain differs")
        names = [m.name for m in members]
        _require(len(names) == len(set(names)), "source distribution has duplicate members")
        top = _safe(names[0]).parts[0]
        files = {}
        for member in members:
            rel = _safe(member.name)
            _require(rel.parts[0] == top, "source distribution has multiple roots")
            _require(member.isdir() or member.isfile(), "source distribution contains a redirected member")
            if member.isdir():
                continue
            _require(len(rel.parts) >= 2, "source distribution file has no project root")
            name = "/".join(rel.parts[1:])
            if name == MARKER:
                _require(_json(archive.extractfile(member).read()).get("schema") == SCHEMA,
                         "source distribution has an unrecognized existing marker")
                continue
            raw = archive.extractfile(member).read()
            _require(len(raw) == member.size, "source distribution member is truncated")
            original = root / name
            if original.exists():
                _require(not original.is_symlink() and original.is_file()
                         and original.read_bytes() == raw,
                         "source distribution changed a physical source: " + name)
            else:
                _require(name in ("PKG-INFO", "setup.cfg") or ".egg-info/" in name,
                         "source distribution invented an unrecognized input: " + name)
            files[name] = {**_pin(raw), "mode": member.mode & 0o777}
        _require(set(REQUIRED) <= set(files), "source distribution omitted the native frontend")
        contract = _json(archive.extractfile(top + "/docs/HIA_SELFHOST_CORE_SUPPORT.json").read())
        source_files = contract["source_identity"]["files"]
        for name, digest in source_files.items():
            _require(name in files and files[name]["sha256"] == digest,
                     "source distribution omitted or changed native authority: " + name)
        origin = subprocess.run(["/usr/bin/git", "rev-parse", "HEAD"], cwd=root,
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        record = {
            "schema": SCHEMA, "default_wheel_profile": "complete-native-command-distribution",
            "reference_profile_requires_explicit_selection": True,
            "source_archive_contains_development_inputs": True,
            "origin_head": origin.stdout.strip() if origin.returncode == 0 else None,
            "origin_head_is_not_a_reconstructed_build_identity": True,
            "files": files,
        }
        marker = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode()
        temporary = path.with_name(path.name + ".native-pending")
        with temporary.open("xb") as output:
            with gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as target:
                    for member in members:
                        if member.name != top + "/" + MARKER:
                            target.addfile(member, archive.extractfile(member) if member.isfile() else None)
                    extra = tarfile.TarInfo(top + "/" + MARKER)
                    extra.size, extra.mode, extra.mtime = len(marker), 0o644, 0
                    target.addfile(extra, io.BytesIO(marker))
        _require(_pin(path.read_bytes()) == before, "source distribution changed while being bound")
    os.replace(temporary, path)
    with tarfile.open(path, "r:gz") as archive:
        _require(archive.extractfile(top + "/" + MARKER).read() == marker,
                 "published source marker differs")
        for name, expected in files.items():
            info = archive.getmember(top + "/" + name)
            _require(info.isfile() and (info.mode & 0o777) == expected["mode"]
                     and _pin(archive.extractfile(info).read()) ==
                     {key: expected[key] for key in ("bytes", "sha256")},
                     "published source archive changed an input")
    return record


@contextmanager
def materialized_source(root=ROOT):
    root = Path(root).absolute()
    marker_path = root / MARKER
    marker = marker_path.read_bytes()
    record = _json(marker)
    _require(record.get("schema") == SCHEMA
             and record.get("default_wheel_profile") == "complete-native-command-distribution"
             and record.get("reference_profile_requires_explicit_selection") is True
             and record.get("origin_head_is_not_a_reconstructed_build_identity") is True
             and type(record.get("files")) is dict and set(REQUIRED) <= set(record["files"]),
             "unrecognized native source distribution")
    files = record["files"]
    captured = {}
    with TemporaryDirectory(prefix="hia-source-distribution-") as temporary:
        source = Path(temporary) / "source"
        source.mkdir(mode=0o700)
        for name, expected in files.items():
            _safe(name)
            _require(type(expected) is dict and set(expected) == {"bytes", "sha256", "mode"}
                     and type(expected["mode"]) is int and expected["mode"] in (0o400, 0o500, 0o600, 0o644, 0o700, 0o744, 0o755),
                     "source distribution member declaration differs")
            original = root / name
            _require(not any(p.is_symlink() for p in (original, *original.parents)),
                     "source distribution source is redirected")
            raw = original.read_bytes()
            _require(_pin(raw) == {key: expected[key] for key in ("bytes", "sha256")},
                     "source distribution source changed: " + name)
            captured[name] = _pin(raw)
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
            target.chmod(expected["mode"])
        (source / MARKER).write_bytes(marker)
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
                   GIT_AUTHOR_NAME="HIA source distribution", GIT_AUTHOR_EMAIL="source@hia.invalid",
                   GIT_COMMITTER_NAME="HIA source distribution", GIT_COMMITTER_EMAIL="source@hia.invalid",
                   GIT_AUTHOR_DATE="2000-01-01T00:00:00+0000",
                   GIT_COMMITTER_DATE="2000-01-01T00:00:00+0000")
        subprocess.run(["/usr/bin/git", "init", "--quiet"], cwd=source, env=env, check=True)
        subprocess.run(["/usr/bin/git", "add", "--all", "--force"], cwd=source, env=env, check=True)
        message = ("Materialize exact HIA source distribution for a new native build\n\n"
                   "Source marker SHA256: " + sha256(marker).hexdigest() + "\n"
                   "Historical origin: " + str(record["origin_head"]) + "\n")
        subprocess.run(["/usr/bin/git", "-c", "commit.gpgsign=false", "commit", "--quiet",
                        "-m", message], cwd=source, env=env, check=True)
        head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source,
                                       env=env, text=True).strip()
        _require(head != record["origin_head"],
                 "materialized source must not impersonate its historical origin")
        try:
            yield source, {"source_marker_sha256": sha256(marker).hexdigest(),
                           "new_build_source_head": head, "origin_head": record["origin_head"],
                           "historical_commit_recovered": False}
        finally:
            _require(marker_path.read_bytes() == marker, "source marker changed during build")
            for name, expected in captured.items():
                _require(_pin((root / name).read_bytes()) == expected,
                         "source distribution input changed during build: " + name)


def run_portable_hook(hook, args, kwargs, root=ROOT):
    _require(hook in ("build_wheel", "build_editable", "build_sdist", "prepare_metadata_for_build_wheel", "get_requires_for_build_wheel", "get_requires_for_build_sdist"),
             "unsupported portable native build hook")
    with materialized_source(root) as (source, identity):
        result_path = source.parent / "hook-result.json"
        request = {"source": str(source), "hook": hook, "args": args, "kwargs": kwargs,
                   "result": str(result_path), "identity": identity}
        code = ("import json,sys\nfrom pathlib import Path\n"
                "r=json.loads(sys.argv[1]);sys.path.insert(0,r['source'])\n"
                "from tools import hia_wheel_backend as backend\n"
                "result=getattr(backend,r['hook'])(*r['args'],**r['kwargs'])\n"
                "Path(r['result']).write_text(json.dumps({'result':result,'source':r['identity']})+'\\n')\n")
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        environment.pop("PYTHONHOME", None)
        environment.pop("PYTHONPATH", None)
        subprocess.run([sys.executable, "-I", "-B", "-c", code, json.dumps(request)],
                       cwd=source, env=environment, check=True)
        result = _json(result_path.read_bytes())
        _require(result["source"] == identity, "portable build changed source identity")
        return result["result"]


@contextmanager
def _staging_input(path, before):
    """Read only the captured regular inode, bounded by its original extent."""
    from tools.build_hia_native_distribution import (
        _bounded_chunks, _identity, _open_bound_input,
    )

    with _open_bound_input(path, before["identity"]) as stream:
        yield _bounded_chunks(stream, before["bytes"] + 1)
        _require(_identity(os.fstat(stream.fileno())) == before["identity"],
                 "source staging descriptor changed during read: " + str(path))
    _require(_identity(path.stat(follow_symlinks=False)) == before["identity"],
             "source staging path changed during read: " + str(path))


def stage_frontend_sources(destination, root=ROOT):
    """Stage exact frontend bytes and modes, including pre-existing copies."""
    from tools.build_hia_native_distribution import _identity, fingerprint

    root, destination = Path(root).absolute(), Path(destination).absolute()
    _require(destination.is_dir(), "frontend snapshot destination is missing")
    captured, original_records, staged_records = {}, {}, {}
    for name in REQUIRED:
        _safe(name)
        original = root / name
        _require(original.is_file() and not any(p.is_symlink() for p in
                 (original, *original.parents)), "frontend source is redirected: " + name)
        original_records[name] = fingerprint(original)
        with _staging_input(original, original_records[name]) as chunks:
            raw = b"".join(chunks)
        captured[name] = _pin(raw)
        _require(captured[name] == {key: original_records[name][key]
                                  for key in ("bytes", "sha256")},
                 "frontend source changed during staging: " + name)
        target = destination / name
        _require(not any(p.is_symlink() for p in (target, *target.parents)),
                 "frontend snapshot target is redirected: " + name)
        if target.exists():
            _require(target.is_file(),
                     "packaging fixture changed a frontend input: " + name)
            target_before = fingerprint(target)
            with _staging_input(target, target_before) as chunks:
                _require(b"".join(chunks) == raw,
                         "packaging fixture changed a frontend input: " + name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(raw)
        actual = fingerprint(target)
        _require({key: actual[key] for key in ("bytes", "sha256")} == captured[name],
                 "frontend snapshot bytes differ: " + name)
        expected_mode = original_records[name]["mode"] & 0o777
        if actual["mode"] != expected_mode:
            # Earlier fixture copies preserve bytes but not executable bits.
            # Change only this single-link staged inode after complete readback.
            _require(actual["identity"][4] == 1,
                     "frontend snapshot mode repair would affect a hard link: " + name)
            descriptor = os.open(target, os.O_RDONLY | os.O_CLOEXEC
                                  | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                _require(_identity(os.fstat(descriptor)) == actual["identity"],
                         "frontend snapshot changed before mode restoration: " + name)
                os.fchmod(descriptor, expected_mode)
            finally:
                os.close(descriptor)
        actual = fingerprint(target)
        _require({key: actual[key] for key in ("bytes", "sha256")} == captured[name]
                 and actual["mode"] == expected_mode,
                 "frontend snapshot bytes or mode differ: " + name)
        staged_records[name] = actual
    for name, expected in original_records.items():
        _require(fingerprint(root / name) == expected,
                 "frontend source changed during staging: " + name)
        _require(fingerprint(destination / name) == staged_records[name],
                 "frontend snapshot changed at staging readback: " + name)
    return captured


def stage_source_snapshot(destination, root=ROOT):
    """Stage the complete declared development inputs for an explicit QA build."""
    from tools.hia_selfhost_contract import CONTRACT_PATH, SOURCE_FILES
    from tools.hia_release_contract import validate_release_contract
    from tools.build_hia_native_distribution import fingerprint
    root, destination = Path(root).absolute(), Path(destination).absolute()
    _require(destination.is_dir() and not any(destination.iterdir()),
             "source snapshot needs a new empty destination")
    contract_before = fingerprint(root / CONTRACT_PATH)
    contract = validate_release_contract(root)
    _require(fingerprint(root / CONTRACT_PATH) == contract_before,
             "source contract changed during admission")
    admitted = {**contract["source_identity"]["files"],
                CONTRACT_PATH: contract_before["sha256"]}
    # MANIFEST.in is also the explicit development-source catalog. Those
    # optional target authors and qualification inputs are not native runtime
    # authority, but must survive a source snapshot just as they survive sdist.
    manifest_sources = set()
    manifest_before = None
    manifest_path = root / "MANIFEST.in"
    if manifest_path.exists() or manifest_path.is_symlink():
        manifest_before = fingerprint(manifest_path)
        with _staging_input(manifest_path, manifest_before) as chunks:
            manifest_raw = b"".join(chunks)
        _require(_pin(manifest_raw) == {key: manifest_before[key]
                                      for key in ("bytes", "sha256")},
                 "source manifest changed while being read")
        for line in manifest_raw.decode("utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            fields = line.split()
            _require(len(fields) == 2 and fields[0] == "include"
                     and not any(char in fields[1] for char in "*?["),
                     "source snapshot requires exact manifest include paths")
            _safe(fields[1])
            manifest_sources.add(fields[1])
        manifest_sources.add("MANIFEST.in")
        _require(fingerprint(manifest_path) == manifest_before,
                 "source manifest changed during selection")
    # The hosted source contract also captures the complete Python package.
    # Its static tuple alone omits build-time helpers such as the Slot extension
    # builder. Keep those development inputs under the same physical-file
    # checks below; they do not enter the native source authority.
    package_sources = {path.relative_to(root).as_posix()
                       for path in (root / "hepta").rglob("*.py")}
    # Reference packaging changes the wheel profile, not the current cold
    # source domain. Preserve every admitted native or hosted input, including
    # files absent from the historical hosted frontend's static inventory.
    names = sorted(set(SOURCE_FILES) | set(REQUIRED) | package_sources
                   | set(admitted) | manifest_sources)
    files, captures = {}, {}
    for name in names:
        _safe(name)
        original = root / name
        before = fingerprint(original)
        if name == CONTRACT_PATH:
            _require(before == contract_before, "source contract changed during staging")
        if name == "MANIFEST.in" and manifest_before is not None:
            _require(before == manifest_before, "source manifest changed during staging")
        if name in admitted:
            _require(before["sha256"] == admitted[name],
                     "source input differs from the admitted contract: " + name)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with _staging_input(original, before) as chunks, target.open("xb") as out:
            for part in chunks:
                out.write(part)
        target.chmod(before["mode"])
        _require(fingerprint(original) == before, "source input changed during staging")
        actual = fingerprint(target)
        _require({k: actual[k] for k in ("bytes", "sha256")} ==
                 {k: before[k] for k in ("bytes", "sha256")}, "staged source input differs")
        files[name] = {k: actual[k] for k in ("bytes", "sha256", "mode")}
        captures[name] = before
    origin = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=root,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"), text=True).strip()
    record = {"schema": SCHEMA, "default_wheel_profile": "complete-native-command-distribution",
              "reference_profile_requires_explicit_selection": True,
              "source_archive_contains_development_inputs": True, "origin_head": origin,
              "origin_head_is_not_a_reconstructed_build_identity": True, "files": files}
    (destination / MARKER).write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    for name, before in captures.items():
        _require(fingerprint(root / name) == before, "source input changed at staging readback")
    return record
