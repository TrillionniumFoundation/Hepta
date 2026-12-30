# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare byte-comparison data without ever executing a corpus object."""
from collections import Counter
import json
import lzma
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch import MATRIX, TOOLS, read, cases, route, check, digest, frame


def save(out, name, data):
    with (out/(name+".xz")).open("xb") as f:
        f.write(lzma.compress(data))
    return dict(bytes=len(data), sha256=digest(data))


def arm(tool, data):
    proc = subprocess.run(["qemu-aarch64", tool], input=data, capture_output=True, timeout=45,
                          env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    check(proc.returncode == 0 and not proc.stderr and proc.stdout, (tool.name, proc.returncode))
    return proc.stdout


def main(root, expanded, region, core_json, matrix_file, previous, region_filters, dual, emit, dest):
    os.umask(0o077)
    dest.mkdir()
    os.environ.update(TMPDIR=str(dest), PATH="/usr/bin:/bin", LC_ALL="C")
    sys.path[:0] = [str(core_json), str(expanded), str(root)]
    import layout4
    _, model, cli = layout4.setup(root, region)
    builder = region_filters/"builder"
    read(builder, TOOLS["builder"][1])
    sources = dict(builder=region_filters/"json4.hepta", frontend=dual/"targets/frontend.hepta",
                   emit=emit, lower=dual/"src/lower.hepta", enum=dual/"src/enum.hepta")
    matrix = read(matrix_file, MATRIX)
    typed = json.loads((emit.parent/"results.json").read_bytes())
    check(len(typed["cases"]) == 113 and typed["combined"] ==
          "ca43585ca9f6c167d5c7eef61c0d9300c2cfd5d806bc15500d466461689df38a", "typed text ledger")
    prior = json.loads(read(previous/"results.json",
                            "dac08e64d876f99c9e22bd01b6ca144598c5d4e141e66615c37d56bb526d8570"))
    inputs, outputs, images = bytearray(frame(matrix)), bytearray(), bytearray()
    ledger = []
    report = {}
    routes = Counter()
    with TemporaryDirectory(dir=dest) as temp:
        programs = {}
        for name, (src_pin, small, large) in TOOLS.items():
            raw = read(sources[name], src_pin)
            first, body = model(raw)
            second = layout4.image4(cli, body)
            check(digest(first) == small and digest(second) == large and
                  first[8192:] == second[8192:], ("independent tool model", name))
            check(arm(builder, raw) == second, ("HIA builder", name))
            images.extend(frame(first) + frame(second))
            if name != "builder":
                path = Path(temp)/name
                path.write_bytes(second)
                path.chmod(0o500)
                programs[name] = path
        for row in cases(matrix):
            name = row["path"]
            raw = read(root/name, row["source"])
            inputs.extend(frame(raw))
            mode = route(row, raw)
            routes[mode] += 1
            core = raw if mode == "direct" else arm(programs[mode], raw)
            obj = arm(programs["emit"], core)
            verified = typed["cases"][name]
            check((digest(raw), digest(core), digest(obj), len(obj)) ==
                  (verified["raw"], verified["core"], verified["object"], verified["bytes"]),
                  ("typed text reference", name))
            if mode != "frontend":
                check(digest(obj) == prior["cases"][name]["object"], ("owned reference", name))
            if mode != "direct":
                outputs.extend(frame(core))
            outputs.extend(frame(obj))
            ledger.append(dict(path=name, route=mode, input=digest(raw), core=digest(core),
                               object=digest(obj), bytes=len(obj)))
    check(routes == dict(direct=51, lower=2, enum=3, frontend=57), "protocols")
    report["requests"] = save(dest, "batch", inputs)
    report["images"] = save(dest, "images", images)
    report["responses"] = save(dest, "responses", outputs)
    report["routes"] = routes
    report["objects"] = digest("".join(item["object"] for item in ledger).encode())
    check(report["objects"] == typed["combined"], "combined object digest")
    log = "".join(json.dumps(row, sort_keys=True, separators=(",", ":"))+"\n" for row in ledger).encode()
    (dest/"comparison.jsonl").write_bytes(log)
    report["ledger"] = digest(log)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:]))
