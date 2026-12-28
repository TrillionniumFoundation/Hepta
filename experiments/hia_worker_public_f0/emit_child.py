"""Owned, one-request producer. A private staging file is never a publication."""
import os
from pathlib import Path
import resource
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f0_contract import CLI, OBJECT, admit, checkout, digest, fixture, identity, object_evidence, require


def emit(root, manifest, pin, expected):
    checkout(root)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import wire
    from hepta.hia_module_compiler_v9_generation_json_producer import module_compiler_v9_generation_json_scope
    from hepta.hia_program_selfhost import _read, _run, _sealed_executable

    raw = _read(Path.cwd() / "request.json", 4096)
    request = admit(raw.raw, pin)
    require(request["request_sha256"] == expected, "wrong owned request")
    checked = fixture()
    with module_compiler_v9_generation_json_scope(manifest, pin) as producer:
        service = HIAAgentService(Path.cwd() / "state")
        try:
            require(service.producer is producer, "service changed producer")
            ref = service.store.put(checked.canonical_bytes, "hia-core")
            program, intake, original = service._program(ref, with_intake=True)
            require(original == program.canonical_bytes == checked.canonical_bytes, "noncanonical intake")
            service._check_raw_intake(intake, original, program, ref)
            admission = producer.core_admission_evidence(program)
            selection = producer.module_selection
            flat = _read(selection.base_path.parent / "generation.m3-slot.compiler.image.bin", 1 << 20)
            producer.check_selection()
            producer.selection.check()
            cli = producer.selection.executable
            require(cli == selection.base.executable and digest(cli) == CLI, "installed M3 compiler")
            # This is the one operator-selected object profile. No arbitrary
            # exports, arbitrary Core, shared output or target loading here.
            deadline = time.monotonic() + 10
            fd, seals = _sealed_executable(cli)
            try:
                with tempfile.TemporaryDirectory(dir=Path.cwd()) as scratch:
                    data, capture = _run(fd, original, 10, scratch, deadline=deadline)
            finally:
                os.close(fd)
            inventory = object_evidence(data, flat.raw)
            producer.selection.check()
            producer.check_selection()
            require(time.monotonic() < deadline, "original native build deadline exceeded")
            require(service.store.get(ref)[0] == original and _read(raw.path, 4096) == raw
                    and _read(flat.path, 1 << 20) == flat, "original inputs changed")
            receipt = {"request_sha256": expected, **identity(pin), "compiler_sha256": digest(cli),
                       "seals": seals, "capture": capture, "inventory": inventory,
                       "core_artifact": ref, "intake": intake, "admission": admission}
        finally:
            service.close()
    checkout(root)
    require(admit(raw.raw, pin) == request and digest(data) == OBJECT, "identity drift")
    with open("pending-stage.bin", "xb") as target:
        target.write(data)
        target.flush()
        os.fsync(target.fileno())
    sys.stdout.buffer.write(wire(receipt) + b"\n")


if __name__ == "__main__":
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (44, 44))
    resource.setrlimit(resource.RLIMIT_AS, (768 << 20, 768 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    emit(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
