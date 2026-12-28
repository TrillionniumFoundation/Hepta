"""Private isolated supervisor and child. No target execution or publication."""
import os
from pathlib import Path
import sys
import tempfile
import time


def emit(manifest, pin, expected):
    import resource
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_module_compiler_v9_generation_json_producer import module_compiler_v9_generation_json_scope
    from hepta.hia_program_selfhost import _run, _sealed_executable

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (44, 44))
    resource.setrlimit(resource.RLIMIT_AS, (768 << 20, 768 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    with module_compiler_v9_generation_json_scope(manifest, pin) as producer:
        service = HIAAgentService(Path.cwd() / "state")
        try:
            require(service.producer is producer, "unexpected selected producer")
            ref = service.store.put(expected.canonical_bytes, "hia-core")
            checked, intake, raw = service._program(ref, with_intake=True)
            require(raw == checked.canonical_bytes == expected.canonical_bytes, "wrong raw artifact")
            service._check_raw_intake(intake, raw, checked, ref)
            admission = producer.core_admission_evidence(checked)
            producer.check_selection()
            producer.selection.check()
            cli = producer.selection.executable
            require(cli == producer.module_selection.base.executable and digest(cli) == CLI,
                    "different M3 compiler")
            deadline = time.monotonic() + 10
            fd, seals = _sealed_executable(cli)
            try:
                with tempfile.TemporaryDirectory(dir=Path.cwd()) as scratch:
                    data, capture = _run(fd, raw, 10, scratch, deadline=deadline)
            finally:
                os.close(fd)
            require(seals == 15 and digest(data) == OBJECT and time.monotonic() < deadline,
                    "unrecognized result or native budget exceeded")
            producer.selection.check()
            producer.check_selection()
            require(service.store.get(ref)[0] == raw, "changed Core input")
        finally:
            service.close()
    with open("compiler.bin", "xb") as stream:
        stream.write(data)
    return {"ref": ref, "intake": intake, "admission": admission, "capture": capture}


def supervise(manifest, pin, expected):
    from hepta.hia_agent_store import decode_data
    from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonSelection
    from hepta.hia_module_core_json_intake import validate_intake
    from hepta.hia_module_compiler_v9_core_producer import validate_observation
    from hepta.hia_program_selfhost import _read
    from tools.hia_selfhost_process_owner import run_owned
    from tools.qualify_hia_selfhost import inspect_selfhost_object

    selected = ModuleV9GenerationJsonSelection(manifest, pin)
    work = Path.cwd()
    owner = run_owned([sys.executable, "-I", "-S", "-B", *sys.argv, "--produce"],
        cwd=str(work), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "TZ": "UTC"},
        stdout_path=work / "observation.json", stderr_path=work / "stderr.log",
        receipt_path=work / "owner.json", qualification_seconds=45, cleanup_seconds=3)
    cleanup = owner.get("cleanup", {})
    require(owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner["returncode"]) is int
            and owner["returncode"] == owner["supervisor_returncode"] == 0
            and owner["timed_out"] is owner["event_overflow"] is False
            and owner["exit_observed_before_deadline"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["complete"] is cleanup["observed_echild"] is cleanup["leader_reaped"] is True
            and cleanup["errors"] == cleanup["remaining_direct_children"] == []
            and (work / "stderr.log").stat().st_size == 0, "native owner did not complete cleanly")
    data = _read(work / "compiler.bin", 1 << 20).raw
    observation = decode_data(_read(work / "observation.json", 2 << 20).raw)
    raw = expected.canonical_bytes
    intake = observation["intake"]
    validate_intake(intake, raw, raw, observation["ref"], selected.owner_identities())
    validate_observation(observation["admission"], expected, selected.core_selection.identity())
    require(intake["caller_kind"] == "agent_program", "wrong private intake")
    capture = observation["capture"]
    require(capture["stdin_sha256"] == CORE and capture["stdin_written_bytes"] == capture["stdin_bytes"]
            == len(raw) and capture["stdout_sha256"] == digest(data) == OBJECT
            and capture["stdout_bytes"] == len(data) and capture["stderr_bytes"] == capture["returncode"] == 0
            and capture["stdout_complete"] is capture["stderr_complete"] is capture["leader_reaped"] is True
            and capture["execution"] == "sealed-memfd-exec" and capture["runtime_executable_dependencies"] == []
            and 0 < capture["wall_seconds"] < 10, "incomplete compiler observation")
    info = inspect_selfhost_object(data)
    installation = selected.module_selection.base_path.parent
    flat = _read(installation / "generation.m3-slot.compiler.image.bin", 1 << 20).raw
    require(digest(selected.module_selection.base.executable) == CLI and info["exports"] == ["f0"]
            and info["entry_wrapper_bytes"] == 78 and info["text_bytes"] == len(flat)
            and info["text_sha256"] == digest(flat) == FLAT and data[64:64+len(flat)] == flat,
            "compiler object does not reproduce installed M3 slot")
    selected.check()
    return {"manifest_sha256": pin, "compiler_sha256": CLI, "core_sha256": CORE,
            "artifact_sha256": digest(data), "intake": intake["completed_owner_calls_by_role"],
            "owner_reaped": True, "native_admission": True}


def main():
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,
            "isolated standard library process required")
    require(sys.argv[4:] in ([], ["--produce"]), "wrong internal mode")
    os.umask(0o077)
    root, manifest, pin = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    check_checkout(root)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_agent_store import wire
    from hepta.hia_program_selfhost import _read
    from tools import qualify_hia_selfhost as q
    original = _read(q.SOURCE, 1 << 20).raw
    source = q.profile_source(original, "selfhost_elf")
    require(digest(original) == SOURCE and digest(source) == ELF_SOURCE, "unexpected compiler source")
    checked = assemble_program(source)
    require(checked.sha256 == CORE and "exports" not in checked.as_dict(), "different compiler Core")
    action = emit if sys.argv[4:] else supervise
    sys.stdout.buffer.write(wire(action(manifest, pin, checked)) + b"\n")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from hia_public_f0 import (CLI, CORE, ELF_SOURCE, FLAT, OBJECT, SOURCE, check_checkout,
                               digest, require)
    main()
