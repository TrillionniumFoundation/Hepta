# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Crosscheck the hosted, G3 CLI and two native-source acceptance boundaries."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BRIDGE = "9a1f25d5aea3a03a706aad5a71545b3ca13cc48999c85903d833b2489070a673"
TEST = "fdf4843f7c5c98fcf6bfce1091096fbb2e78e5b111d46c4c601f582cbc52cab6"
N = 1 << 20
REFUSED = 0xffffffff


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, expected):
    need(path.is_file() and not path.is_symlink(), "missing " + path.name)
    raw = path.read_bytes()
    need(digest(raw) == expected, "changed " + path.name)
    return raw


def assemble(g3, source):
    return subprocess.run([g3 / "flat", "assemble"], input=source, capture_output=True,
                          timeout=60, env={})


def run(image, raw):
    # Exactly the three buffers declared by the two checked-in f0 entries.
    data = ctypes.create_string_buffer(raw)
    out = ctypes.create_string_buffer(N+16)
    work = ctypes.create_string_buffer(N+16)
    count = image._checked_default_entry(data, len(raw), out, N, work, N)
    need(data.raw == raw+b"\0" and out[N:] == work[N:] == bytes(16), "native buffers")
    need(count == REFUSED or 0 < count <= N, "unexpected native status")
    return None if count == REFUSED else out[:count]


COMPONENTS = (
    ("assembly_v2_frontend.hepta",
     "ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad",
     "0c6b3d173378745a9f568e69a4020f76e048b5e7c0efeea30fec32eadaaf1ffe"),
    ("selfhost.hepta",
     "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",
     "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"),
)


def main(root, g3):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "run Python -IB")
    pinned(HERE / "bridge.py", BRIDGE)
    pinned(HERE / "qualify.py", TEST)
    lib = runpy.run_path(str(HERE / "bridge.py"))
    test = runpy.run_path(str(HERE / "qualify.py"))
    app = lib["Bridge"](root, g3)
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from hepta.hia_program import verify_program, HIAProgramRejected
    images = []
    for name, src, obj in COMPONENTS:
        raw = pinned(root / "examples/hia_bootstrap" / name, src)
        built = assemble(g3, raw)
        need(built.returncode == 0 and not built.stderr and digest(built.stdout) == obj,
             "native component " + name)
        images.append(NativeHiaJsonImage(built.stdout, obj))
    frontend, compiler = images
    # Keep the trusted program and ABI constant. Use explicit standalone
    # test inputs at each level. Never change an application's declared version.
    explicit = test["MACHINE"].encode()
    compact = app.native(b"V", explicit)
    reference = app.asm.assemble_program(explicit)
    rows = []
    json_accepted = []
    hosted = {"v1": [], "v2": []}
    native = {"v1": [], "v2": []}
    cli = {"v1": [], "v2": []}
    mismatches = []
    for version in range(1, 11):
        schema = "hepta.hia.program.v" + str(version)
        primitive = dict(reference.as_dict(), schema=schema)
        try:
            core = verify_program(primitive)
        except HIAProgramRejected as error:
            core = None
            json_status = error.code
        else:
            json_accepted.append(version)
            json_status = "accepted"
        record = dict(core=version, primitive_json=json_status)
        for syntax, template in (("v1", explicit), ("v2", compact)):
            raw = template.replace(b"hepta.hia.program.v9 ", schema.encode()+b" ", 1)
            language = app.asm.diagnose_assembly(raw)
            if language["accepted"]:
                admitted = app.asm.assemble_program(raw)
                need(core is not None and core.canonical_bytes == admitted.canonical_bytes and
                     language["core_schema"] == schema, "different hosted Core")
                hosted[syntax].append(version)
            expanded = run(frontend, raw)
            executable = run(compiler, expanded) if expanded is not None else None
            if executable is not None:
                need(len(executable) == 328 and digest(executable) == test["FLAT"], "native image differs")
                native[syntax].append(version)
            observed = assemble(g3, raw)
            need(observed.returncode >= 0, "abnormal G3 termination")
            if observed.returncode == 0:
                need(not observed.stderr and digest(observed.stdout) == test["FLAT"], "G3 image differs")
                cli[syntax].append(version)
            else:
                need(not observed.stdout, "unexpected G3 output on refusal")
            record[syntax] = dict(hosted="accepted" if language["accepted"] else language["diagnostic"]["code"],
                                  expansion_bytes=None if expanded is None else len(expanded),
                                  compiler=("not_called" if expanded is None else
                                            "refused" if executable is None else "assembled"),
                                  cli_exit=observed.returncode, cli_stderr_bytes=len(observed.stderr))
            if (language["accepted"] != (6 <= version <= 9)
                    or (executable is not None) != (8 <= version <= 9)
                    or (observed.returncode == 0) != (executable is not None)):
                mismatches.append([syntax, version])
        rows.append(record)
    passed = not mismatches and json_accepted == list(range(1, 10))
    report = dict(schema="hepta.experimental.hia.author-versions.v1", passed=passed, base=lib["BASE"],
                  bridge_sha256=BRIDGE, test_sha256=TEST, g3_sha256=lib["G3"], components=COMPONENTS,
                  program_sha256=digest(explicit), v2_program_sha256=digest(compact),
                  image_sha256=test["FLAT"], image_bytes=328, primitive_json=json_accepted,
                  hosted=hosted, native_pair=native, g3=cli, rows=rows, mismatches=mismatches,
                  scope="One fixed buffer ABI example under explicit version headers. No output executed.")
    print(json.dumps(report, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    need(len(sys.argv) == 3, "usage: python3 -IB versions.py HEPTA_ROOT G3_DIR")
    raise SystemExit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
