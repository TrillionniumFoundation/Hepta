"""Explicit public current-module objects from the existing closed producers.

The operator supplies one complete composition manifest and its SHA256. This
route selects no profile by input shape and grants no execution or slot rights.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
from importlib import import_module
import math
from pathlib import Path
import tempfile
import time
from uuid import uuid4

from .hia_current_module_sources import (
    CURRENT_MODULE_BUILD_BACKEND, MODULE_CORE_SCHEMAS, MODULE_TARGET,
    current_module_profile, current_module_profiles,
)


def public_build_profile():
    return {
        "profile": "explicit-current-module-composition-v1",
        "target": MODULE_TARGET, "isa": "x86-64", "format": "ELF64",
        "producer": "hia-native-current-module", "core_schemas": list(MODULE_CORE_SCHEMAS),
        "composite_schemas": [], "kinds": ["object"], "self_hosted_compiler": True,
        "compiler_host": "Linux x86-64 LP64",
        "input_scope": "explicit primitive Core v8/v9; original bytes required by native JSON profile",
        "selection": "closed module_profile and complete operator-pinned composition manifest",
        "profiles": current_module_profiles(), "external_linker_kinds": [],
        "required_api_options": ["module_profile", "manifest", "manifest_sha256"],
        "required_cli_options": ["--module-profile", "--selfhost-manifest", "--selfhost-manifest-sha256"],
        "native_cli_supported": False, "native_cli_fallback": False,
        "input_artifact_reference_authority": "call-local bytes only; not an issued Agent artifact",
        "max_timeout_seconds": 3600, "default_timeout_seconds": 30,
        "execution_authority": False, "slot_authority": False,
        "installed_worker_qualified": False,
    }


def _unselected():
    # Preserve the complete pipeline's conservative check, then cover every
    # other build owner already checked by the public encoding route.
    from .hia_complete_pipeline_source import _unselected as source_unselected
    from .hia_core_api import _require_encoding_isolation
    source_unselected()
    _require_encoding_isolation()


def validate_public_selection(module_profile, manifest, pin, *, target, kind, linker,
                              encoding_manifest=None, encoding_manifest_sha256=None, **options):
    declaration = current_module_profile(module_profile)
    if (target != MODULE_TARGET or type(target) is not str or kind != "object" or linker is not None
            or encoding_manifest is not None or encoding_manifest_sha256 is not None
            or options.get("machine_plan") is not None
            or type(options.get("foreign_buffer_exports", ())) not in (tuple, list)
            or options.get("foreign_buffer_exports", ())):
        raise ValueError("current-module accepts only its canonical x86-64 object composition")
    if set(options) - {"target", "timeout_seconds", "machine_plan", "foreign_buffer_exports"}:
        raise ValueError("unknown current-module build option")
    from .hia_native_helpers import _digest, _path
    if manifest is None or not _digest(pin):
        raise ValueError("a complete current-module manifest and exact SHA256 are required")
    _path(manifest)
    timeout = options.get("timeout_seconds", 30)
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 3600:
        raise ValueError("current-module timeout must be finite and in (0,3600] seconds")
    _unselected()
    return declaration


@contextmanager
def _selected(module_profile, manifest, pin):
    # Lookup happens here, never from a caller-supplied module or scope name.
    declaration = current_module_profile(module_profile)
    implementation = import_module("." + declaration["producer_module"], __package__)
    scope = getattr(implementation, declaration["scope_function"])
    with scope(manifest, pin) as producer:
        if type(producer) is not getattr(implementation, declaration["producer_class"]):
            raise ValueError("current-module scope returned another producer")
        yield producer, declaration
        producer.description()


def _admit(program, producer, declaration):
    if not declaration["native_json_intake"]:
        return producer.require_core(program), None, None
    from .hia_module_core_json_intake import MAX_BYTES
    if type(program) is not bytes or not 0 < len(program) <= MAX_BYTES:
        raise TypeError("native JSON current-module builds require original bounded JSON bytes")
    # These fields name this call's input. They are not Agent-store references
    # and cannot authorize read_artifact, replay, slots or execution.
    call = uuid4().hex
    reference = {"id": "public-core-" + call, "sha256": sha256(program).hexdigest(),
                 "uri": "hia-core-input:" + call}
    from .hia_agent_service import _admit_raw_core_artifact
    checked, observation = _admit_raw_core_artifact(
        program, reference, "public_build_core")
    producer.check_raw_core_intake(observation, program, checked, reference)
    return checked, observation, reference


def build_current_module(program, output, *, module_profile, manifest, manifest_sha256, deadline):
    """Retain original source/owner/receipt checks until no-replace publication."""
    from .artifact_publication import publish_verified, verify_published, withdraw_own_link
    from .hia_program_selfhost import (
        _require_host, _path, _OutputDirectory, _read, MAX_OBJECT_BYTES, SelfhostBuildRejected,
    )

    def remaining():
        value = deadline - time.monotonic()
        if value <= 0:
            raise SelfhostBuildRejected("E_HIA_SELFHOST_TIMEOUT",
                "current-module exhausted its original build deadline")
        return value

    from contextlib import ExitStack
    import os
    import stat

    publication_fd = None
    publication_identity = None
    publication_committed = False
    publication_native_selected = False
    withdrawal_attempted = False

    def close_publication_pin():
        nonlocal publication_fd, publication_identity
        if publication_fd is not None:
            descriptor = publication_fd
            try:
                publication_identity = os.fstat(descriptor)
            finally:
                publication_fd = None
                os.close(descriptor)

    def withdraw_retained_publication():
        nonlocal withdrawal_attempted
        if publication_identity is None or not publication_committed or withdrawal_attempted:
            return False
        withdrawal_attempted = True
        # A native publication owner has no retained-inode withdrawal protocol.
        # Keep that selection and the original failure instead of deleting via
        # a different owner after the staging path has been removed.
        if publication_native_selected or os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"):
            return False
        try:
            current = destination.lstat()
            fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                      "st_size", "st_mtime_ns", "st_ctime_ns")
            # A closed inode number can be reused. Match the complete final
            # descriptor identity under the existing point-in-time publication
            # contract; this does not promise atomic compare-and-unlink.
            if (stat.S_ISREG(current.st_mode)
                    and all(getattr(current, key) == getattr(publication_identity, key)
                            for key in fields)):
                destination.unlink()
                return True
        except OSError:
            pass
        return False

    def delivery_boundary(exc_type, _exception, _traceback):
        # The real temporary-directory cleanup, directory close and retained
        # descriptor close run first. The complete result is already built.
        if exc_type is not None:
            withdraw_retained_publication()
            return False
        try:
            remaining()
        except BaseException:
            withdraw_retained_publication()
            raise
        return False

    _unselected()
    _require_host()
    declaration = current_module_profile(module_profile)
    if declaration["native_json_intake"] and type(program) is not bytes:
        raise TypeError("native JSON current-module builds require original bounded JSON bytes")
    destination = _path(output)
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
        raise ValueError("current-module output must be a new path in an existing directory")
    remaining()
    with ExitStack() as lifetime:
        lifetime.push(delivery_boundary)
        lifetime.callback(close_publication_pin)
        directory = _OutputDirectory(destination.parent)
        lifetime.callback(directory.close)
        temporary = lifetime.enter_context(tempfile.TemporaryDirectory(
            prefix=".hia-current-module-", dir=destination.parent))
        stage = Path(temporary) / "program.o"
        captured_destination = directory.anchor / destination.name
        try:
            with _selected(module_profile, manifest, manifest_sha256) as (producer, selected):
                remaining()
                checked, observation, reference = _admit(program, producer, selected)
                remaining()
                receipt = producer.build(checked, stage, kind="object", machine_plan=None,
                    foreign_buffer_exports=(), timeout_seconds=remaining())
                data = _read(stage, MAX_OBJECT_BYTES).raw
                producer.check_receipt(receipt, checked, data)
                if observation is not None:
                    producer.check_raw_core_intake(observation, program, checked, reference)
                identity = producer.description()
                directory.check()
                remaining()
                publication_fd = os.open(stage,
                    os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
                publication_identity = os.fstat(publication_fd)
                observed_stage = stage.lstat()
                if (not stat.S_ISREG(publication_identity.st_mode)
                        or (publication_identity.st_dev, publication_identity.st_ino)
                            != (observed_stage.st_dev, observed_stage.st_ino)):
                    raise ValueError("current-module retained staging inode differs")
                remaining()
                publication_native_selected = bool(os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"))
                publication = publish_verified(stage, captured_destination, data)
                publication_committed = True
                # The original complete producer check is repeated on the
                # far side of publication; no inner classic manifest escape.
                producer.check_receipt(receipt, checked, data)
                producer.description()
                directory.check()
                verify_published(stage, destination, data)
                remaining()
            # Scope exit can itself reject changed owner state. Only then
            # may this public call return a completed object observation.
            _unselected()
            directory.check()
            publication_native_selected = (publication_native_selected
                or bool(os.environ.get("HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST")))
            verify_published(stage, destination, data)
            observed_publication = destination.lstat()
            if ((observed_publication.st_dev, observed_publication.st_ino)
                    != (publication_identity.st_dev, publication_identity.st_ino)):
                raise ValueError("current-module retained publication inode differs")
            remaining()
            result = {
            "schema": "hepta.hia.current-module-build.v1", "ok": True,
            "status": "native_emitted_not_executed", "backend": CURRENT_MODULE_BUILD_BACKEND,
            "module_profile": module_profile, "target": MODULE_TARGET, "kind": "object",
            "output": str(destination), "core_sha256": checked.sha256,
            "input_sha256": checked.input_sha256, "object_sha256": sha256(data).hexdigest(),
            "artifact_sha256": sha256(data).hexdigest(), "artifact_bytes": len(data),
            "producer": identity, "producer_receipt": receipt, "publication": publication,
            "raw_core_intake": observation, "call_local_input_reference": reference,
            "generated_program_executed": False, "backend_refinement_proved": False,
            "whole_worker_self_hosted": False, "installed_worker_qualified": False,
            "whole_native_delivery_qualified": False,
        }
        except BaseException:
            if publication_committed:
                # Preserve a refused or uncertain original withdrawal; do not
                # retry it after cleanup under another publication owner.
                withdrawal_attempted = True
                withdraw_own_link(stage, captured_destination)
            raise
    return result
