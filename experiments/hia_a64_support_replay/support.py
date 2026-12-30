"""Rebuild the original assembly and C support. Keep tool provenance explicit."""

import hashlib
import json
from pathlib import Path
import struct
import subprocess

LLVM = {
    "llvm-20/bin/clang": "7e4d6422313004d3652ce436fc7fcf3a0fa0e5a3f5da4ecc350af6b51448824b",
    "x86_64-linux-gnu/libclang-cpp.so.20.1": "f2559505d04450877c9c2834b6fdcb99c70f502009a090d5c01a772530ce9584",
    "x86_64-linux-gnu/libLLVM.so.20.1": "ab246317c277c0442232efac81fe58c85f684e820a24f9f884a0636612bbfebb",
}
SOURCE = {
    "tools/android_arm64_scalar_observer.S": "2a449cd7c0f10fa6ae6f232feee20eb9b2731adcadc33fec16c7f3997643eb2f",
    "tools/hia_linux_proc_maps.h": "233825843ad9a2d6975239442671b4c4b30c2931fb2a447da9ca6a0a1bacde4f",
    "experiments/hia_compiler_android/observer.c": "5a7a485362c3121d74fa615dbe381585ff65c50ed21b9209dbecafd10a0b3dc2",
    "experiments/hia_a64_self/observe.c": "e165f6212c49c1e146537d33c6048806b3e000a91fc6b67227c357b1810c75bf",
}
PREPARED = "43db552f2fc23b8a32fac4b6a7f525bf5a0017c436f8597d768e42b61fa4067b"
VERSION_RECORD = "5c32af6d29b08fa810d8d216f712bacc78b3c147032ffefde47cb70f2f813bfe"
RUNTIME = "d33bfe13950185e7dfbdb751b5c3e7f670ed99e5bb4a470ed34231df711040ce"
CALLER = "0b7ed36f3ae40c60c589ae347f21c11db47ba5c3b3b273df58b962b2f247347c"
ENV = {"PATH": "", "LC_ALL": "C"}


def need(value, reason):
    if not value:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(raw, expected, name):
    need(digest(raw) == expected, "unexpected SHA-256 for " + str(name))
    return raw


def read(path, expected):
    return checked(path.read_bytes(), expected, path.name)


def inventory(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def comment_variant(raw, before, after):
    """Only for these pinned ET_REL layouts. No altered object is published."""
    need(raw[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", raw, 16) == (1, 183),
         "AArch64 ET_REL")
    table, = struct.unpack_from("<Q", raw, 40)
    need(struct.unpack_from("<HHH", raw, 58) == (64, 11, 1) and table + 704 == len(raw),
         "pinned section table")
    rows = [list(struct.unpack_from("<IIQQQQIIQQ", raw, table + i * 64)) for i in range(11)]
    names = raw[rows[1][4]:rows[1][4] + rows[1][5]]
    comment = rows[7]
    old, new = [b"\0" + label.encode("ascii") + b"\0" for label in (before, after)]
    start = comment[4]
    need(names[comment[0]:].split(b"\0", 1)[0] == b".comment"
         and comment[1:4] == [1, 48, 0] and comment[5] == len(old)
         and start % 8 == 0 and rows[8][4:6] == [start + len(old), 0], "nonallocated comment")
    old += bytes(-len(old) % 8)
    need(raw[start:start + len(old)] == old, "compiler identifier or padding")
    new_padded = new + bytes(-len(new) % 8)
    shift = len(new_padded) - len(old)
    result = bytearray(raw[:start] + new_padded + raw[start + len(old):])
    struct.pack_into("<Q", result, 40, table + shift)
    for i, row in enumerate(rows):
        if i == 7:
            row[5] = len(new)
        elif i == 8:
            row[4] = start + len(new)
        elif row[4] > start:
            need(row[4] >= start + len(old), "overlapping section")
            row[4] += shift
        struct.pack_into("<IIQQQQIIQQ", result, table + shift + i * 64, *row)
    return bytes(result)


def rebuild(root, llvm, work):
    manifest = json.loads(read(root / "experiments/hia_a64_static/prepared.json", PREPARED))
    tools = json.loads(read(root / "docs/evidence/hia-aarch64-main-20261211/OBSERVED.json", VERSION_RECORD))
    historical = tools["tools"]["clang"]
    need(historical["sha256"] == manifest["tools"]["clang"], "historical Clang identity")
    original = historical["version"]
    paths = {Path(k).name: read(root / k, v) for k, v in SOURCE.items()}
    # Match hia_a64_self/link.py observer() and hia_a64_static/prepare.py source(False).
    prefix, _ = paths["observer.c"].split(b"int observer_main(void) {")
    observer = prefix + paths["observe.c"]
    before = b"code((u64)f0 - OFFSET, BYTES);"
    after = (b"extern const byte __hia_begin[], __hia_end[]; "
             b"code((u64)__hia_begin, (u64)__hia_end - (u64)__hia_begin);")
    need(observer.count(before) == 1, "observer composition")
    runtime = checked(observer.replace(before, after), manifest["observers"]["runtime"], "runtime.c")
    (work / "seed").mkdir(mode=0o700)
    for name, data in (("observer.S", paths["android_arm64_scalar_observer.S"]),
                       ("hia_linux_proc_maps.h", paths["hia_linux_proc_maps.h"]),
                       ("observe.c", observer), ("runtime.c", runtime)):
        (work / name).write_bytes(data)

    for name, witness in LLVM.items():
        read(llvm / name, witness)
    clang = llvm / "llvm-20/bin/clang"
    env = dict(ENV, LD_LIBRARY_PATH=str(llvm / "x86_64-linux-gnu"), TMPDIR=str(work))

    def compile_file(argv):
        proc = subprocess.run([clang, *argv], cwd=work, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, check=True, timeout=25)
        need(not proc.stderr, "unexpected Clang diagnostics")
        return proc.stdout

    current = compile_file(["--version"]).decode().splitlines()[0]
    compile_file(["--target=aarch64-linux-gnu", "-c", "observer.S", "-o", "start.o"])
    compile_file(manifest["runtime_commands"][0])
    compile_file(manifest["first"]["commands"][0])
    start = read(work / "start.o", manifest["files"]["start.o"])
    direct = read(work / "runtime.o", RUNTIME)
    caller = read(work / "seed/caller.o", CALLER)

    def archived(data, target):
        variant = checked(comment_variant(data, current, original), target, "archived .comment layout")
        need(comment_variant(variant, original, current) == data, "non-reversible metadata change")
        return variant

    historical_runtime = archived(direct, manifest["files"]["runtime.o"])
    historical_caller = archived(caller, manifest["first"]["observer_sha256"])
    return start, direct, historical_runtime, {
        "sources_sha256": SOURCE, "prepared_sha256": PREPARED, "version_record_sha256": VERSION_RECORD,
        "actual_llvm_sha256": LLVM, "actual_clang": current, "archived_clang": original,
        "archived_clang_sha256": historical["sha256"], "archived_clang_used": False,
        "runtime_source": inventory(runtime), "observer_source": inventory(observer),
        "start_direct": inventory(start), "runtime_direct": inventory(direct), "caller_direct": inventory(caller),
        "runtime_reconstructed_comment": inventory(historical_runtime),
        "caller_reconstructed_comment": inventory(historical_caller), "comment_round_trip": True,
    }
