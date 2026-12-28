"""Operator-only reproduction for the exact public-f0 compiler, outside the Worker."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f0_contract import (BASE, CLI, CORE, ELF_SOURCE, FLAT, HEAD, OBJECT, PROFILE, SOURCE, TOOL, TREE,
                         admit, checkout, digest, identity, object_evidence, require)
from worker import check_receipt

SHARED = "e9ea4a853e558e707a499fda3289cebd940745a85fbf8f5594c6d8e8805f836c"
EXEC = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
ECHO = "46d312746aa18955f848f0ad4ff7dd4e309cce5a11d2f7781683ff32e21c9f1a"


def retained(directory, selected, chain):
    from hepta.hia_agent_store import decode_data, wire
    from tools import hia_selfhost_process_owner, qualify_hia_selfhost as q
    from hepta.hia_program_selfhost import _read
    require(directory.resolve(strict=True) == directory, "canonical original observation directory")
    work = directory / "evidence"
    pin = selected.sha256
    raw = _read(work / "request.json", 4096).raw
    request = admit(raw, pin)
    owner = decode_data(_read(work / "owner.json", 1 << 20).raw)
    process = _read(work / "owner.json.request.json", 1 << 20).raw
    request_owner = decode_data(process)
    require(request_owner["command"] == [
        sys.executable, "-I", "-B", str(BASE / "emit_child.py"), str(q.ROOT),
        str(selected.root / "module-generation-json-core-manifest.json"), pin, request["request_sha256"]]
        and request_owner["cwd"] == str(work)
        and request_owner["env"] == {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "TZ": "UTC"}
        and request_owner["implementation_sha256"] == owner["implementation_sha256"]
        == digest(Path(hia_selfhost_process_owner.__file__).read_bytes())
        and request_owner["stdout_path"] == str(work / "observation.json")
        and request_owner["stderr_path"] == str(work / "stderr.log")
        and request_owner["receipt_path"] == str(work / "owner.json")
        and request_owner["deadline_ns"] - request_owner["started_ns"] == 45_000_000_000,
        "different installed producer command")
    require(chain.owner_ok(owner) and owner["event_overflow"] is False
            and owner["qualification_seconds"] == 45 and owner["request_sha256"] == digest(process)
            and owner["cleanup"]["errors"] == [] and owner["cleanup"]["leader_reaped"] is True,
            "missing completed original process")
    receipt = decode_data(_read(work / "observation.json", 2 << 20).raw)
    path = directory / "accepted.o"
    data = _read(path, 1 << 20).raw
    inventory = check_receipt(receipt, request, selected, data)
    response = _read(directory / "report.json", 1 << 20).raw
    report = decode_data(response)
    expected = {"schema": "hia-public-f0-worker-report-v1", "tool": TOOL, "status": "emitted",
                "head": HEAD, "tree": TREE, "profile": PROFILE, **identity(pin),
                "manifest_sha256": pin, "request_sha256": request["request_sha256"],
                "compiler_sha256": CLI, "source_sha256": SOURCE, "core_sha256": CORE,
                "inventory": inventory, "native_intake": receipt["intake"]["completed_owner_calls_by_role"],
                "worker_target_invocations": 0, "execution_authority": False, "release_qualified": False,
                "publication": {"sha256": OBJECT, "bytes": len(data)}}
    require(report == expected and response == wire(expected) + b"\n", "Worker report mismatch")
    return data, response, receipt["admission"]["observation_scope"], digest(process)


def cross(work, first, original, flat):
    from hepta.elf_shared_abi import inspect_owned_shared_elf
    from hepta.hia_program_selfhost import _read
    from tools import qualify_hia_selfhost as q, qualify_hia_selfhost_cli as cli

    source = q.SOURCE.read_bytes()
    elf_source = q.profile_source(source, "selfhost_elf")
    require(digest(source) == SOURCE and digest(elf_source) == ELF_SOURCE, "compiler source")
    links, calls, cli_calls = [], [], []
    current = first

    def build(label, image, text, expected, suffix):
        require(digest(image.read_bytes()) == SHARED, "unlisted linked image")
        out, row = q.compile_stage(work, label, image, text, image_format="linked-selfhost",
                                   workspace_fill=90, output_extension=suffix)
        require(digest(out.read_bytes()) == row["produced_sha256"] == expected, label)
        calls.append({key: row[key] for key in ("case", "input_sha256", "artifact_sha256",
                     "produced_sha256", "produced_bytes", "abi_status", "source_unchanged",
                     "forbidden_compiler_modules_loaded")})
        return out

    for generation in (1, 2, 3):
        require(_read(current, 1 << 20).raw == original, "changed object")
        object_evidence(original, flat)
        shared = work / ("compiler-%d.so" % generation)
        linker = q.observe_native_tool(work, "link-%d" % generation, "ld", [
            "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
            "-z", "relro", "-z", "now", "--build-id=none", current, "-o", shared])
        final = _read(shared, 1 << 20).raw
        abi = inspect_owned_shared_elf(final, ("f0",))
        require(digest(final) == SHARED and final.count(flat) == 1 and not abi["unresolved_imports"]
                and _read(current, 1 << 20).raw == original, "unsupported GNU ld result")
        links.append({"object_sha256": digest(original), "linked_sha256": digest(final),
                      "linker_sha256": linker["tool_sha256"], "exports": abi["dynamic_exports"]})
        current = build("reproduce-%d" % (generation + 1), shared, elf_source, OBJECT, ".o")
        require(current.read_bytes() == original, "object fixed point")
    rebuilt = build("flat", shared, source, FLAT, ".bin")
    require(rebuilt.read_bytes() == flat, "wrong B3/M3 compiler bytes")
    exe = build("standalone", shared, q.profile_source(source, "selfhost_exec"), EXEC, ".elf")
    require(exe.read_bytes()[542:] == flat, "standalone payload")
    echo = build("echo", shared, q.profile_source(cli.echo_source(), "selfhost_exec"), ECHO, ".elf")
    for image in (exe, echo):
        cli.inspect_executable(image.read_bytes())
        image.chmod(0o700)
    for name, image, raw, expected, status in (
            ("exec-object", exe, elf_source, original, 0),
            ("exec-flat", exe, source, flat, 0),
            ("reject-header", exe, b"bad", b"", 2),
            ("reject-empty", exe, b"", b"", 2),
            ("echo-zero", echo, b"\x00", b"\x00", 0),
            ("echo-mid", echo, b"I", b"I", 0),
            ("echo-high", echo, b"\xff", b"\xff", 0)):
        pin = EXEC if image == exe else ECHO
        require(digest(image.read_bytes()) == pin, "changed executable")
        row, actual = cli.execute(work, name, image, raw, empty_path=True)
        require(row["status"] == ("OWNED_PROCESS_COMPLETED" if status == 0 else "QUALIFICATION_FAILED")
                and row["cleanup"]["complete"] is row["cleanup"]["observed_echild"] is True
                and row["returncode"] == status and row["stderr_hex"] == row["runtime_path"] == ""
                and actual == expected and row["executable_sha256"] == pin, name)
        cli_calls.append({"case": name, **{key: row[key] for key in (
            "executable_sha256", "input_sha256", "output_sha256", "returncode")}})
    return {"links": links, "f0_calls": calls, "standalone_processes": cli_calls,
            "worker_publication_plus_three_identical_successors": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkout", "work", "cold", "first", "second", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--cold-sha256", required=True)
    parser.add_argument("--approve-compiler-selftest", action="store_true", required=True)
    args = parser.parse_args()
    root = args.checkout
    checkout(root)
    readers = root / "experiments/hia_worker_chain_replay"
    require(digest((readers / "check_chain.py").read_bytes()) ==
            "e31084bdd2a6e0c06a9722268e1838e788659b4fd069b01585229d9180342637", "reader identity")
    sys.path[:0] = [str(root), str(readers)]
    import check_chain as chain
    from hepta.hia_agent_store import wire, decode_data
    from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonSelection
    require(chain.HEAD == "e34644b877621cb6e549c15f2cfd2f894d1b24ae", "archive identity")
    chain.HEAD, chain.TREE = HEAD, TREE
    sources, captured, _, _, _ = chain.cold._capture(args.cold, args.cold_sha256)
    inputs = chain.LocalInputs(args.work)
    _, pins, controls = chain.verify_chain(inputs, args.cold_sha256)
    manifest = args.work / "m3-json-core/installation-files/module-generation-json-core-manifest.json"
    require(pins["json-core"]["sha256"] == args.manifest_sha256, "manifest pin")
    selected = ModuleV9GenerationJsonSelection(manifest, args.manifest_sha256)
    first, second = (retained(path, selected, chain) for path in (args.first, args.second))
    require(first[:2] == second[:2] and first[2] != second[2] and first[3] != second[3],
            "two matching publications with fresh native observations required")
    flat = inputs.read("m3-install/installation-files/generation.m3-slot.compiler.image.bin")
    require(args.output.resolve() == args.output and not args.output.is_relative_to(root), "new external output")
    args.output.mkdir(mode=0o700)
    result = cross(args.output, args.first / "accepted.o", first[0], flat)
    require(first == retained(args.first, selected, chain) and second == retained(args.second, selected, chain),
            "observation changed")
    inputs.check()
    selected.check()
    checkout(root)
    require(chain.cold.current_sources() == sources
            and all(chain.cold._read(item.path, len(item.raw)) == item for item in captured), "cold inputs changed")
    summary = {"schema": "hia.public-f0.reproduction.v1", "status": "PASS", "head": HEAD, "tree": TREE,
               "cold_sha256": args.cold_sha256, "manifest_pins": pins, "controls": controls,
               "installation_interruptions": 3, "m3_transitions": 3, "worker_requests": 2,
               "independent_native_observations": 2, "worker_response": decode_data(first[1]),
               "worker_response_sha256": digest(first[1]), "qualification": result,
               "driver_sha256": digest(Path(__file__).read_bytes()), "ordinary_worker_changed": False,
               "release_qualified": False, "rust_mcp_exercised": False, "semantic_proof": False}
    with (args.output / "qualification.json").open("xb") as stream:
        stream.write(wire(summary) + b"\n")
    print(digest(wire(summary) + b"\n"))


if __name__ == "__main__":
    main()
