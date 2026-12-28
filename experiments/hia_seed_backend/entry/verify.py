"""Check a fresh selfhost_exec compiler without executing any Worker object."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys


SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
OBJECT = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"
DIGEST = "689d39e74566f2bf369f71120f26639c8988674c96c890b9ece894fcd0fc340b"
FRAME = "285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea"
FLAT = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
SCALAR = ["f32", "f66", "f67", "f92", "f96", "f97", "f98", "f99"]
ENCODING = "examples/hia_bootstrap/machine_encoding.hepta"
CURRENT = "b348e7aa6a652750f05fb24b79fc38dbfb1e8586"
EARLIER = "4a937257d1763cead7844c905743bd5203fd2ba9"
BLOBS = "9a94fd4e1da518e7685e30fcf883e5ef23f519aa54ae395e94040b83f316a349"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def inspect_rel(path, functions):
    data = path.read_bytes()
    check(data[:7] == b"\x7fELF\x02\x01\x01", "ELF64 required")
    kind, machine, _, entry, phoff, shoff, _, _, _, phnum, shentsize, count, names = struct.unpack_from(
        "<HHIQQQIHHHHHH", data, 16)
    check((kind, machine, entry, phoff, phnum, shentsize) == (1, 62, 0, 0, 0, 64), "unexpected object profile")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize) for i in range(count)]
    strings = data[sections[names][4]:][:sections[names][5]]
    bodies = [data[s[4]:][:s[5]] for s in sections if strings[s[0]:].split(b"\x00", 1)[0] == b".text"]
    check(len(bodies) == 1, "expected one text section")
    symbols = subprocess.check_output(["/usr/bin/readelf", "-W", "--syms", path],
                                      env={"LC_ALL": "C"}, text=True)
    actual = [row.split()[-1] for row in symbols.splitlines() if "FUNC" in row and "GLOBAL" in row]
    check(actual == functions, "export set changed")
    return {"type": "ET_REL", "bytes": len(data), "sha256": digest(data), "entry": entry,
            "program_headers": phnum, "global_functions": actual, "text_sha256": digest(bodies[0])}


def main():
    parser = ArgumentParser()
    parser.add_argument("--root", required=True, type=Path, help="4a93725 sources")
    parser.add_argument("--new-encoder", required=True, type=Path, help="b348e7a machine_encoding.hepta")
    parser.add_argument("--seed", required=True, type=Path, help="reviewed CLI compiler")
    parser.add_argument("--object", required=True, type=Path, help="read-only Worker artifact")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    seed = args.seed.resolve(strict=True)
    old = args.object.resolve(strict=True)
    target = args.output.resolve()
    check(not target.is_relative_to(root) and not os.path.lexists(target), "new output outside checkout required")
    check(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python3 -IB")
    check(digest(seed.read_bytes()) == SEED and digest(old.read_bytes()) == OBJECT, "input identity")
    index = Path(__file__).with_name("git-blobs.json").read_bytes()
    check(digest(index) == BLOBS, "source index")
    pins = json.loads(index)

    def bind():
        proof = {}
        for commit, mapping in pins.items():
            for name, expected in mapping.items():
                content = (args.new_encoder if commit == CURRENT and name == ENCODING else root / name).read_bytes()
                actual = subprocess.check_output(["/usr/bin/git", "hash-object", "--stdin"], input=content).decode().strip()
                check(actual == expected, f"source mismatch {commit} {name}")
                proof.setdefault(commit, {})[name] = digest(content)
        return proof

    sources = bind()
    target.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_selfhost_cli import execute, inspect_executable, profile_source
    src = root / "examples/hia_bootstrap"
    compiler = (src / "selfhost.hepta").read_bytes()
    profiled = profile_source(compiler, "selfhost_exec")
    check(profiled.split(b"\n", 1)[1] == compiler.split(b"\n", 1)[1], "compiler body changed")
    check(profiled.startswith(b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"), "unexpected executable label")
    data = {"schema": "hia.separate-compiler-entry-observation.v1", "status": "HOLD", "source_sha256": sources,
            "profiled_compiler_sha256": digest(profiled), "worker_object": inspect_rel(old, SCALAR),
            "worker_object_invocations": 0, "worker_object_modifications": 0, "rust_mcp_exercised": False,
            "release_authority": False, "executed_profile": "selfhost_exec", "seed": inspect_executable(seed.read_bytes()),
            "observer_sha256": digest(Path(__file__).read_bytes()), "observations": [], "owners": []}
    trusted = {seed: SEED}

    def run(name, binary, stdin, expected=None, *, status=0, **kwargs):
        check(digest(binary.read_bytes()) == trusted[binary], name + " binary changed")
        inspect_executable(binary.read_bytes())
        receipt, raw = execute(target, name, binary, stdin, empty_path=True, **kwargs)
        cleanup = receipt["cleanup"]
        check(receipt["returncode"] == status and receipt["stderr_hex"] == ""
              and receipt["status"] == ("QUALIFICATION_FAILED" if status else "OWNED_PROCESS_COMPLETED")
              and cleanup["complete"] and cleanup["leader_reaped"] and cleanup["observed_echild"]
              and not cleanup["errors"] and not receipt["timed_out"] and not cleanup["deadline_exceeded"]
              and receipt["runtime_path"] == "", name + " unexpected process result")
        check(expected is None or raw == expected, name + " wrong bytes")
        owner = target / name / "owner.json"
        data["owners"].append({"case": name, "receipt_sha256": digest(owner.read_bytes()),
                               "image_sha256": trusted[binary], "input_sha256": digest(stdin),
                               "output_sha256": digest(raw), "returncode": status})
        return raw

    def install(name, raw, approved):
        check(digest(raw) == approved, name + " unreviewed executable")
        inspect_executable(raw)
        out = target / name
        with out.open("xb") as stream:
            stream.write(raw)
        out.chmod(0o500)
        trusted[out] = approved
        return out

    previous = seed
    vectors = [b"", b"abc", b"\x00\xff\x00", bytes(range(256)), bytes(range(256)) * 4096]
    controls = [("empty", b"", 2, {}), ("invalid", b"bad", 2, {}),
                ("oversized", b" " * ((1 << 20) + 1), 3, {}),
                ("unexpected-argument", b"", 64, {"arguments": ["unexpected"]})]
    for generation, ref in enumerate((EARLIER, CURRENT), 1):
        prefix = f"g{generation}-"
        frame_bytes = run(prefix + "frame-build", previous, (root / "experiments/hia_agent_rebuild/agent_rebuild.hepta").read_bytes())
        frame = install(prefix + "frame", frame_bytes, FRAME)
        framed = run(prefix + "compose-source", frame, b"S" + compiler, profiled)
        generated = run(prefix + "compiler-build", previous, framed, seed.read_bytes())
        cli = install(prefix + "compiler", generated, SEED)
        flat = run(prefix + "flat", cli, compiler)
        check(digest(flat) == FLAT, "flat compiler changed")
        run(prefix + "rel", cli, profile_source(compiler, "selfhost_elf"))
        rel = inspect_rel(target / (prefix + "rel") / "stdout.raw", ["f0"])
        check(rel["text_sha256"] == digest(flat), "standalone f0 object differs from flat compiler")
        digest_bytes = run(prefix + "digest-build", cli, (src / "runtime_digest.hepta").read_bytes())
        tool = install(prefix + "digest", digest_bytes, DIGEST)
        for i, vector in enumerate(vectors):
            run(prefix + f"digest-{i}", tool, vector, sha256(vector).digest())
        for label, raw, status, options in controls:
            run(prefix + label, cli, raw, b"", status=status, **options)
        encoded = run(prefix + "encoder", cli, (root / ENCODING if ref == EARLIER else args.new_encoder).read_bytes())
        if ref == CURRENT:
            check(digest(encoded) == "b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445",
                  "current encoder mismatch")
        run(prefix + "engine-digest", tool, encoded, sha256(encoded).digest())
        data["observations"].append({"source_revision": ref, "compiler": inspect_executable(generated),
            "separate_borrowed_object": rel, "flat_sha256": digest(flat), "digest": inspect_executable(digest_bytes),
            "digest_input_lengths": [len(v) for v in vectors] + [len(encoded)], "invalid_input_controls": len(controls),
            "encoder_bytes": len(encoded), "encoder_sha256": digest(encoded)})
        previous = cli
    check(bind() == sources and digest(old.read_bytes()) == OBJECT and digest(seed.read_bytes()) == SEED,
          "final inputs changed")
    data.update(status="STANDALONE_F0_EXEC_PASS", process_count=len(data["owners"]), empty_path=True)
    with (target / "summary.json").open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print(data["status"], data["process_count"])


if __name__ == "__main__":
    main()
