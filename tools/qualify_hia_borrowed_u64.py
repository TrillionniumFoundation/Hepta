"""Native component qualification for the explicit HIA borrowed-u64 flat ABI.

Pinned independent native seeds build the experimental compiler. Native
generations compile all test programs, the replacement and the original error
route. Python only authors fixtures, starts/calls native images and compares
observations; it never substitutes a compiler or error implementation.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import ctypes as C
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import resource
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_COMMIT = "e9cf979a62b01537c05c9a96ff3880b5e181153e"
REFERENCE_PINS = {
    "examples/hia_bootstrap/selfhost.hepta": "658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e",
    "examples/hia_bootstrap/ndu_rank_native_owner_error.hepta": "04a4f0acc7cdb370ff3586cf92074c346eacc0793e85da6d3e476896d6d91486",
    "examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta": "165aad0af93759b8a424ba948d1892883edaf61052b285c856f300b68e1ae571",
}
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CAP = 1 << 20
MASK = (1 << 64) - 1
GUARD = bytes.fromhex("e03d8561a96f12b9") * 2


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


class Image:
    """Private checked observer: immutable RX image and guarded live buffers."""
    def __init__(self, raw):
        self.raw = raw
        self.mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.mapping.write(raw)
        address = C.addressof(C.c_char.from_buffer(self.mapping))
        libc = C.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = (C.c_void_p, C.c_size_t, C.c_int)
        libc.mprotect.restype = C.c_int
        if libc.mprotect(address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC):
            raise OSError(C.get_errno(), "mprotect")
        self.entry = C.CFUNCTYPE(C.c_uint64, *([C.c_void_p, C.c_uint64] * 3))(address)

    def call(self, source, output, workspace):
        values = (source, output, workspace)
        buffers = [C.create_string_buffer(GUARD + x + GUARD, len(x) + 32) for x in values]
        argv = []
        for buf, raw in zip(buffers, values):
            argv += [C.byref(buf, 16), len(raw)]
        result = self.entry(*argv)
        assert all(buf.raw[:16] == GUARD and buf.raw[-16:] == GUARD for buf in buffers), "native guard changed"
        assert buffers[0].raw[16:-16] == source, "native read-only input changed"
        return result, buffers[1].raw[16:-16], buffers[2].raw[16:-16]

    def close(self):
        self.entry = None
        self.mapping.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def scalar_source(module, typ, value):
    return (f"hia-asm.v1 hepta.hia.program.v9 {module}\n"
            f"fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> ({typ}) effects() entry(b0)\n"
            "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
            f'  v3:{typ} = const() {{"value":{value}}}\n'
            "  ret(v3)\nend\n").encode()


def error_frame(code, *, err=0, detail=0, chunks=(b"", b"", b"", b"")):
    h = bytearray(128)
    h[:8] = b"HIANER01"
    struct.pack_into("<7Q", h, 8, code, err & MASK, detail, *(len(x) for x in chunks))
    return bytes(h) + b"".join(chunks)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-root", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--reference-root", type=Path, help="Git repository retaining the pinned original sources; defaults to --source-root")
    ap.add_argument("--reference-commit", default=REFERENCE_COMMIT)
    ap.add_argument("--compiler-flat", type=Path, help="optional actual full-cold compiler; must equal the component fixed point")
    args = ap.parse_args()
    root = args.source_root.resolve(strict=True)
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    reference_root = (args.reference_root or root).resolve(strict=True)
    if len(args.reference_commit) != 40 or any(ch not in "0123456789abcdef" for ch in args.reference_commit):
        raise ValueError("reference commit must be an exact lowercase 40-digit Git identity")
    reference_env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
    from tools.hia_native_seed_test_support import NativeSeeds
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    assert sys.platform == "linux" and os.uname().machine == "x86_64"
    starts = time.monotonic()
    covered = (
        "examples/hia_bootstrap/selfhost.hepta",
        "examples/hia_bootstrap/ndu_rank_native_owner_error.hepta",
        "examples/hia_bootstrap/ndu_rank_native_owner_error_packer.hepta",
        "tools/hia_ndu_rank_native_owner_error.S",
        "tools/generate_hia_selfhost.py",
        "tools/hia_selfhost_exports.py",
    )
    captured = {name: (root / name).read_bytes() for name in covered}
    original = {}
    for name, digest in REFERENCE_PINS.items():
        result = subprocess.run(["git", "--no-replace-objects", "-C", str(reference_root), "cat-file", "blob", args.reference_commit + ":" + name],
                                check=True, capture_output=True, timeout=30, env=reference_env)
        if sha256(result.stdout).hexdigest() != digest:
            raise ValueError("original reference identity differs: " + name)
        original[name] = result.stdout
    new_source = captured[covered[0]]
    new_error_source = captured[covered[1]]
    new_pack_source = captured[covered[2]]
    report = {
        "schema": "hepta.hia.borrowed-u64-native-qualification.v1",
        "reference_commit": args.reference_commit,
        "passed": False,
        "scope": "isolated native component and ABI experiment; not whole cold/release/installed Worker qualification",
        "whole_cold_qualified": False,
        "source_root_modified_by_experiment": False,
        "profile": "selfhost_flat_u64",
        "target": "x86_64-unknown-linux-gnu",
        "source_pins": {name: pin(raw) for name, raw in original.items()},
        "experiment_source_pins": {
            "compiler": pin(new_source), "error_entry": pin(new_error_source), "packer": pin(new_pack_source)},
        "generations": {}, "native_compiles": [], "checks": [],
    }
    seeds = NativeSeeds(root, root / "native/bootstrap/linux-x86_64/bin", out / "seeds")

    def save():
        seeds.save()
        report["elapsed_seconds"] = time.monotonic() - starts
        (out / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    def check(name, **details):
        report["checks"].append({"name": name, "passed": True, **details})

    def keep(name, raw):
        (out / (name + ".flat")).write_bytes(raw)
        report["generations"][name] = pin(raw)
        save()
        print(name, len(raw), sha256(raw).hexdigest(), flush=True)
        return raw

    def compile_image(compiler, source, name, *, refusal=False, workspace_fill=0):
        rc, body, _ = compiler.call(source, b"\xa5" * CAP, bytes([workspace_fill]) * CAP)
        row = {"name": name, "input": pin(source), "result": rc, "refusal_expected": refusal}
        report["native_compiles"].append(row)
        if refusal:
            assert rc == 0xffffffff, (name, rc)
            return None
        assert 0 < rc <= CAP, (name, rc)
        assert body[rc:] == b"\xa5" * (CAP - rc), (name, "compiler output overrun")
        row["image"] = pin(body[:rc])
        return body[:rc]

    try:
        save()
        print("Building original compiler from pinned native seeds", flush=True)
        old0 = keep("original-B0", seeds.compile(original[covered[0]], "cold-bulk-word"))
        with Image(old0) as native:
            old = keep("original-B1", compile_image(native, original[covered[0]], "original-B1"))
        print("Building experimental compiler from the same pinned native seeds", flush=True)
        new0 = keep("experimental-B0", seeds.compile(new_source, "cold-bulk-word"))
        with Image(new0) as native:
            new1 = keep("experimental-B1", compile_image(native, new_source, "experimental-B1"))
        with Image(new1) as native:
            new2 = keep("experimental-B2", compile_image(native, new_source, "experimental-B2", workspace_fill=0x5a))
        assert new1 == new2 and new1 != old
        check("experimental-native-fixed-point", generations=["experimental-B1", "experimental-B2"],
              nonzero_workspace_checked=True, whole_cold_claim=False)

        if args.compiler_flat:
            supplied = args.compiler_flat.resolve(strict=True).read_bytes()
            if supplied != new2:
                raise ValueError("supplied compiler is not the current source fixed point")
            report["supplied_compiler"] = {"path": str(args.compiler_flat.resolve()), **pin(supplied)}
            new2 = supplied
        with Image(old) as old_compiler, Image(new2) as compiler:
            original_rebuild = compile_image(compiler, original[covered[0]], "old-source-under-new-compiler")
            assert original_rebuild == old
            check("unchanged-old-source-compiler-bytes")
            values = [0, 1, 0x7fffffff, 0x80000000, 0xffffffff, 1 << 32, (1 << 63) - 1,
                      1 << 63, MASK - 1, MASK]
            for value in values:
                source = scalar_source("selfhost_flat_u64", "u64", value)
                compile_image(old_compiler, source, f"old-refuses-u64-{value}", refusal=True)
                raw = compile_image(compiler, source, f"u64-{value}")
                with Image(raw) as leaf:
                    rc, output, work = leaf.call(b"u64 runtime input", b"\xa5" * 17, b"\x5a" * 31)
                assert rc == value and output == b"\xa5" * 17 and work == b"\x5a" * 31
            check("native-full-u64-return-bits", values=values)

            # Read actual caller bytes, perform HIA arithmetic and write back the
            # same u64; this is not a catalogue of constant-return machine images.
            arithmetic = b'''hia-asm.v1 hepta.hia.program.v9 selfhost_flat_u64
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":3}
  v6:u64 = int.mul.wrap(v4,v5)
  _ = buffer.store.u64.le(v1,v3,v6)
  ret(v6)
end
'''
            with Image(compile_image(compiler, arithmetic, "u64-input-arithmetic")) as leaf:
                for value in values:
                    expected = (value * 3) & MASK
                    rc, output, work = leaf.call(struct.pack("<Q", value), b"\xa5" * 16, b"\x5a" * 16)
                    assert rc == expected and output == struct.pack("<Q", expected) + b"\xa5" * 8
                    assert work == b"\x5a" * 16
            check("native-u64-caller-data-and-memory", observations=len(values))

            for module in ("ordinary", "selfhost", "selfhost_elf", "selfhost_exec",
                           "selfhost_flat_u640", "Selfhost_flat_u64"):
                compile_image(compiler, scalar_source(module, "u64", MASK), module + "-rejects-u64", refusal=True)
                good = scalar_source(module, "u32", 0xffffffff)
                first = compile_image(old_compiler, good, module + "-old-u32")
                second = compile_image(compiler, good, module + "-new-u32")
                assert first == second
                if module not in ("selfhost_elf", "selfhost_exec"):
                    with Image(second) as leaf:
                        rc, _, _ = leaf.call(b"", b"", b"")
                    assert rc == 0xffffffff
            for typ, value in (("u32", 7), ("usize", 7), ("i64", -1), ("u8", 7)):
                compile_image(compiler, scalar_source("selfhost_flat_u64", typ, value), "u64-rejects-" + typ, refusal=True)
            good = scalar_source("selfhost_flat_u64", "u64", 7)
            compile_image(compiler, good.replace(b"v0:readbuf", b"v0:mutbuf"), "u64-rejects-source-type", refusal=True)
            compile_image(compiler, good.replace(b"v2:mutbuf", b"v2:readbuf"), "u64-rejects-work-type", refusal=True)
            compile_image(compiler, good.replace(b"v2:mutbuf", b"v2:mutbuf,v4:u64"), "u64-rejects-extra-param", refusal=True)
            compile_image(compiler, good.replace(b"-> (u64)", b"-> (u64,u64)").replace(b"ret(v3)", b"ret(v3,v3)"),
                          "u64-rejects-multiple-results", refusal=True)
            exported = b'''hia-asm.v1 hepta.hia.program.v9 selfhost_flat_u64
exports(f0)
fn f0() -> (u64) effects() entry(b0)
block b0()
  v0:u64 = const() {"value":18446744073709551615}
  ret(v0)
end
'''
            compile_image(compiler, exported, "u64-refuses-exports-profile-mixture", refusal=True)
            compile_image(compiler, exported.replace(b"selfhost_flat_u64", b"ordinary"), "ordinary-scalar-exports")
            check("legacy-u32-and-exec-shape-retained", legacy_modules=6, new_profile_negative_cases=9)

            refusals = {
                "u64-overflow-literal": scalar_source("selfhost_flat_u64", "u64", 1 << 64),
                "u64-missing-read-effect": arithmetic.replace(b"effects(read,write,trap)", b"effects(write,trap)"),
                "u64-missing-write-effect": arithmetic.replace(b"effects(read,write,trap)", b"effects(read,trap)"),
                "u64-missing-trap-effect": arithmetic.replace(b"effects(read,write,trap)", b"effects(read,write)"),
                "u64-unknown-syscall-effect": good.replace(b"effects()", b"effects(syscall)"),
                "u64-no-syscall-opcode": good.replace(b'const() {"value":7}', b"syscall()"),
                "u64-v8-still-rejects-word-access": arithmetic.replace(b"hepta.hia.program.v9", b"hepta.hia.program.v8"),
                "u64-mutable-call-alias": b'''hia-asm.v1 hepta.hia.program.v9 selfhost_flat_u64
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u64) effects() entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:u64 = call(v1,v1) {"function":"f1"}
  ret(v3)
end
fn f1(v0:mutbuf,v1:mutbuf) -> (u64) effects() entry(b0)
block b0(v0:mutbuf,v1:mutbuf)
  v2:u64 = const() {"value":7}
  ret(v2)
end
''',
            }
            for label, source in refusals.items():
                compile_image(compiler, source, label, refusal=True)
            check("u64-preserves-scalar-effect-version-and-loan-refusals", observations=len(refusals))

            cli_source = b'''hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u8 = const() {"value":42}
  _ = buffer.store(v1,v3,v4)
  v5:u32 = const() {"value":1}
  ret(v5)
end
'''
            cli = compile_image(compiler, cli_source, "legacy-exec-actual")
            assert cli == compile_image(old_compiler, cli_source, "legacy-exec-baseline")
            cli_path = out / "legacy-exec"
            cli_path.write_bytes(cli)
            cli_path.chmod(0o500)
            proc = subprocess.run([str(cli_path)], input=b"retained CLI", capture_output=True, timeout=5,
                                  env={"PATH": "", "LANG": "C", "LC_ALL": "C"})
            assert proc.returncode == 0 and proc.stdout == b"*" and not proc.stderr
            check("actual-legacy-exec-unchanged", stdout_hex=proc.stdout.hex())

            old_body = compile_image(old_compiler, original[covered[1]], "old-error-render")
            old_pack = compile_image(old_compiler, original[covered[2]], "old-error-packer")
            new_body = keep("pure-HIA-error-u64", compile_image(compiler, new_error_source, "new-error-entry"))
            new_pack = keep("pure-HIA-error-packer", compile_image(compiler, new_pack_source, "new-error-packer"))
            with Image(old_pack) as packer:
                rc, body, _ = packer.call(b"HIAERR01" + struct.pack("<Q", len(old_body)) + old_body,
                                          b"\xa5" * (2 << 20), bytes(512))
            assert 0 < rc < 2 << 20
            old_adapter = keep("original-assembly-plus-HIA-error", body[:rc])
            with Image(new_pack) as packer:
                rc, body, _ = packer.call(b"HIAERR01" + struct.pack("<Q", len(new_body)) + new_body,
                                          b"\xa5" * (2 << 20), bytes(512))
                assert rc == len(new_body) and body[:rc] == new_body and body[rc:] == b"\xa5" * ((2 << 20) - rc)
            check("replacement-packer-copies-only-complete-HIA-image", image=pin(new_body),
                  assembly_prefix_bytes_in_replacement=0)

            frames = [("code-" + str(code), error_frame(code)) for code in
                      (0, 1, 10, 11, 12, 13, 14, 15, 16, 20, 21, 22, 23, 30, 31, 32,
                       33, 40, 41, 42, 43, 44, 45, 46, 47, 48, 50, 90, 99, 100, MASK)]
            frames += [("type-" + str(n), error_frame(11, detail=n)) for n in range(8)]
            frames += [("errno-" + str(n), error_frame(50, err=-n)) for n in (1, 2, 4, 5, 9, 12, 13, 20, 21, 32, 110, 133, 134)]
            frames += [("seal-" + str(n), error_frame(42, detail=n)) for n in (0, 1001, 1002)]
            frames += [("path-" + str(n), error_frame(20, chunks=(p, b"", b"", b"")))
                       for n, p in enumerate((b"/tmp/example", b'a"b\\c', b"", b"\xff", b"\0", b"x" * 4096))]
            frames += [("short-" + str(n), bytes(n)) for n in (0, 1, 7, 8, 63, 127)]
            frames += [("bad-magic", b"BADMAGIC" + error_frame(90)[8:]),
                       ("trailing-data", error_frame(90) + b"x"),
                       ("nonzero-reserved", error_frame(90)[:127] + b"\1")]
            observations = 0
            statuses = {}
            with Image(old_adapter) as original_entry, Image(new_body) as pure_entry:
                for label, frame in frames:
                    for capacity in (0, 1, 31, 128, 4096):
                        for work_size in (0, 32767, 32768):
                            initial_output = b"\xa5" * capacity
                            initial_work = b"\x5a" * work_size
                            before = original_entry.call(frame, initial_output, initial_work)
                            after = pure_entry.call(frame, initial_output, initial_work)
                            assert before == after, (label, capacity, work_size, before[0], after[0])
                            observations += 1
                            statuses[str(after[0])] = statuses.get(str(after[0]), 0) + 1
            assert str(MASK) in statuses and str(MASK - 1) in statuses
            assert any(int(status) < MASK - 1 for status in statuses)
            check("full-error-route-native-semantic-equivalence", frames=len(frames),
                  observations=observations, compared_fields=["u64_return", "complete_output", "complete_workspace"],
                  observed_return_counts=statuses)

            invalid_frames = [b"", b"HIAERR01" + struct.pack("<Q", 16) + bytes(15),
                              b"BADMAGIC" + struct.pack("<Q", 16) + bytes(16),
                              b"HIAERR01" + struct.pack("<Q", 0)]
            with Image(old_pack) as original_packer, Image(new_pack) as pure_packer:
                for frame in invalid_frames:
                    for capacity in (1, 2 << 20):
                        a = original_packer.call(frame, b"\xa5" * capacity, bytes(512))
                        b = pure_packer.call(frame, b"\xa5" * capacity, bytes(512))
                        assert a == b
            check("packer-refusal-observations-preserved", observations=len(invalid_frames) * 2)

        assert all((root / name).read_bytes() == raw for name, raw in captured.items()), "covered root source changed"
        check("product-native-source-files-untouched", files=len(captured))
        report["passed"] = True
        save()
        print(json.dumps({"passed": True, "checks": len(report["checks"]),
                          "native_compiles": len(report["native_compiles"]),
                          "semantic_observations": observations,
                          "report": str(out / "qualification.json")}, sort_keys=True), flush=True)
    except BaseException as exc:
        report["failure"] = {"type": type(exc).__name__, "message": str(exc)[:4096]}
        save()
        raise


if __name__ == "__main__":
    main()
