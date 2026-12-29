# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-build the retained 62 three-buffer programs with reverse_cold.sh.

The optional QEMU replay reassembles all products under AArch64 and
runs the exact recorded, noninteractive entry probes in private images.
No general file, arbitrary source, device, worker or network interface.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import tempfile


ROLES = "4b24802f00d5f07427a34c8aec4316dd78f6524b47ca36e97dd133be7bfd1291"
CORPUS = "72b0ea76ba6c671f046c2cafb1245fe1e461c9141c3af50d00aed376fa511904"
PROBES = "963a0e4a0eb4a43ec5ee2ede22320816ad1517b862981b15665c6975f79693b0"
COMPILER = "51baaaafde3d81b2821cc5ed652e8384fc615abdf6248690de6523f9b98bdfd4"
C3 = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
C3_TEXT = "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5"
PRODUCT_TRACE = "612cc5fd6718e5c6bb2daf5c0e3bb36d1b576195a9ddae05f5704202bd8041dd"
PROBE_TRACE = "e84ffcd8ef1baa5dd6c213663e8ee73c8fee875c778268b0dada09a85a1b7ca0"
MODES = ((".packet", 1), (".text", 2), (".object", 3), ("", 0))
PAYLOADS = (b"", b"{}", b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}' + b"\n",
            bytes(range(32)))
CAP = 1 << 20


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read(root, path, pin):
    file = root / path
    need(not file.is_symlink() and file.resolve(strict=True).is_relative_to(root)
         and file.is_file(), path)
    raw = file.read_bytes()
    need(digest(raw) == pin, path + " identity")
    return raw


def fixtures(root):
    roster = json.loads(read(root, "docs/evidence/hia-native-f94386a/roles.json", ROLES))
    groups = json.loads(read(root, "experiments/hia_a64_cold/corpus.json", CORPUS))
    probes = json.loads(read(root, "experiments/hia_a64_cold/probes.json", PROBES))
    frames = {}
    sources = {}
    roles = []
    functions = blocks = 0
    for meta in roster["cases"]:
        path = meta["path"]
        need(re.fullmatch(r"examples/hia_bootstrap/[a-z0-9_]+\.hepta", path), path)
        name = Path(path).stem
        raw = read(root, path, meta["source_sha256"])
        need(name not in sources and len(raw) == meta["source_bytes"], path)
        need(raw.count(b"\nfn ") == meta["functions"] and
             raw.count(b"\nblock ") == meta["blocks"], path + " counts")
        sources[name] = raw
        roles.extend(meta["roles"])
        functions += meta["functions"]
        blocks += meta["blocks"]
        for suffix, mode in MODES:
            frames[name + suffix] = struct.pack("<8s4Q", b"HIA64CF1", mode, 0, 0, len(raw)) + raw
    totals = [len(sources), len(roles), functions, blocks, sum(map(len, sources.values()))]
    need(totals == [62, 64, 2112, 28174, 8209909], "source coverage")
    work = {}
    for group in groups:
        need(group["key"] == "generation3" and group["status"] == 0, "compiler group")
        for row in group["rows"]:
            key = row["name"]
            need(key not in work and len(frames[key]) == row["input_bytes"]
                 and digest(frames[key]) == row["input_sha256"], key + " frame")
            work[key] = row
    need(len(groups) == 11 and len(probes) == 83 and work.keys() == frames.keys(), "fixtures")
    need(sorted((g["key"], r["name"]) for g in probes for r in g["rows"]) ==
         sorted((n, "probe" + str(i)) for n in sources for i in range(4)), "probe coverage")
    return sources, frames, groups, work, probes, totals


def private_image(directory, name, raw, pin):
    need(digest(raw) == pin, name + " executable identity")
    file = directory / name
    with file.open("xb") as stream:
        stream.write(raw)
    file.chmod(0o500)
    need(file.read_bytes() == raw, name + " image readback")
    return file


def process(command, wire, status, cwd):
    result = subprocess.run(command, input=wire, capture_output=True, cwd=cwd,
                            env={"LC_ALL": "C"}, timeout=180, check=False)
    need(result.returncode == status and not result.stderr,
         f"{Path(command[-1]).name} returned {result.returncode}, expected {status}")
    return result.stdout


def product(trace, row, raw):
    key = row["name"]
    pin = digest(raw)
    need(0 < len(raw) == row["rc"] == row["output_bytes"] <= CAP
         and pin == row["output_sha256"], key + " product")
    trace.update(f"{key} {row['input_sha256']} {len(raw)} {pin}\n".encode())


def check_layout(name, products):
    obj, text, image = (products[name + s] for s in (".object", ".text", ""))
    for kind, raw in enumerate((obj, image), 1):
        need(raw[:7] == b"\x7fELF\x02\x01\x01" and
             struct.unpack_from("<HHI", raw, 16) == (kind, 183, 1), name + " ELF type")
    # This writer uses section index 1 for .text and has no unresolved relocations.
    table, = struct.unpack_from("<Q", obj, 40)
    need(struct.unpack_from("<HHH", obj, 58) == (64, 7, 5)
         and table + 7 * 64 == len(obj), name + " section table")
    need(struct.unpack_from("<IIQQQQ", obj, table + 64) == (1, 1, 6, 0, 64, len(text))
         and struct.unpack_from("<Q", obj, table + 2 * 64 + 32) == (0,),
         name + " sections")
    need(obj[64:64+len(text)] == text == image[8192:8192+len(text)],
         name + " text in object and executable")
    need(struct.unpack_from("<Q", image, 24) == (0x4000f0,)
         and struct.unpack_from("<IIQQQQQ", image, 64) ==
         (1, 5, 0, 0x400000, 0x400000, 8192+len(text), 8192+len(text)),
         name + " RX segment")


def emulate(qemu, file, text, group, requests):
    # Match the full, previously recorded wire, including scratch-fill bytes.
    rows = group["rows"]
    need(len(requests) == len(rows) and digest(text) == group["loaded_before"], "image text")
    wire = bytearray(struct.pack("<I", len(rows)))
    for data, row in zip(requests, rows):
        need(digest(data) == row["input_sha256"] and not row.get("full"), "probe input")
        wire.extend(struct.pack("<5I", len(data), CAP, CAP, row.get("fill", 0), 0))
        wire.extend(data)
    need(len(wire) == group["wire_bytes"] and digest(wire) == group["wire_sha256"], "wire")
    rc = group["status"]
    need(rc in (0, 86), "process status")
    raw = process([qemu, file], wire, rc, file.parent)
    need(len(raw) == group["stdout_bytes"] and raw.startswith(text), "first text readback")
    if rc == 86:
        need(len(rows) == 1 and rows[0]["trap_status"] == 86 and group["loaded_after"] is None
             and raw == text and digest(raw) == group["stdout_sha256"], "controlled exit")
        return [(None, b"", None)]
    need(raw.endswith(text) and digest(text) == group["loaded_after"], "last text readback")
    # Validate fresh elapsed times, then replace just those fields in a copy
    # to compare every other byte to the historical response commitment.
    canonical = bytearray(raw)
    offset = len(text)
    observed = []
    for row in rows:
        status, elapsed, unchanged = struct.unpack_from("<QQQ", raw, offset)
        need(0 < elapsed <= 20_000_000_000 and status == row["rc"]
             and unchanged == int(row["output_unchanged"]), row["name"] + " status")
        struct.pack_into("<Q", canonical, offset + 8, row["elapsed_ns"])
        offset += 24
        length = status if status <= CAP else 0
        value = raw[offset:offset+length]
        need(len(value) == length == row["output_bytes"] and
             digest(value) == row["output_sha256"], row["name"] + " payload")
        observed.append((status, value, unchanged))
        offset += length
    need(offset + len(text) == len(raw) and digest(canonical) == group["stdout_sha256"],
         "all response bytes except elapsed times")
    return observed


def guest(tmp, raw, sources, frames, groups, work, probes, actual):
    qemu = shutil.which("qemu-aarch64", path="/usr/bin:/bin") or shutil.which(
        "qemu-aarch64-static", path="/usr/bin:/bin")
    need(qemu and process([qemu, "--version"], b"", 0, tmp).startswith(
        b"qemu-aarch64 version 10.2.1"), "QEMU AArch64 10.2.1 required")
    c3 = private_image(tmp, "compiler", raw, C3)
    text = raw[8192:8192+272408]
    need(digest(text) == C3_TEXT, "compiler text")
    compiled = {}
    build_trace = hashlib.sha256()
    for group in groups:
        values = emulate(qemu, c3, text, group, [frames[r["name"]] for r in group["rows"]])
        for (_, result, _), row in zip(values, group["rows"]):
            key = row["name"]
            product(build_trace, row, result)
            need(actual[key] == result, key + " cross-host bytes")
            compiled[key] = result
    need(build_trace.hexdigest() == PRODUCT_TRACE and compiled.keys() == actual.keys(), "builds")
    images = {n: private_image(tmp, n, compiled[n], work[n]["output_sha256"]) for n in sources}
    trace = hashlib.sha256()
    normal = traps = changed = changed_nonempty = 0
    for group in probes:
        name = group["key"]
        rows = group["rows"]
        payloads = [PAYLOADS[int(r["name"][-1])] for r in rows]
        values = emulate(qemu, images[name], compiled[name + ".text"], group, payloads)
        for row, (status, output, unchanged) in zip(rows, values):
            if status is None:
                traps += 1
                record = "trap86 - -"
            else:
                normal += 1
                changed += int(not unchanged)
                changed_nonempty += int(not unchanged and len(output) > 0)
                record = f"{status} {digest(output)} {unchanged}"
            trace.update(f"{name} {row['name']} {row['input_sha256']} {record}\n".encode())
    need((normal, traps, changed, changed_nonempty) == (220, 28, 50, 46)
         and trace.hexdigest() == PROBE_TRACE, "entry controls")
    return dict(qemu_linux_user="10.2.1", compiler_processes=len(groups), role_processes=len(probes),
                assembled=len(compiled), product_trace_sha256=build_trace.hexdigest(),
                entry_trace_sha256=trace.hexdigest(), controlled_exits_86=traps,
                ordinary_returns=normal, output_region_changed=changed,
                changed_with_nonempty_body=changed_nonempty, physical_device=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--reverse", required=True, type=Path)
    parser.add_argument("--emulate", action="store_true")
    args = parser.parse_args()
    need((platform.system(), platform.machine()) == ("Linux", "x86_64"), "Linux x86-64 required")
    root, reverse = args.hepta.resolve(strict=True), args.reverse.resolve(strict=True)
    sources, frames, groups, work, probes, totals = fixtures(root)
    trace = hashlib.sha256()
    results = {}
    report = dict(schema="hia.reverse_corpus.v1", compiler_sha256=COMPILER,
                  roles_sha256=ROLES, reference_sha256=CORPUS,
                  programs=totals[0], roles=totals[1], functions=totals[2], blocks=totals[3],
                  source_bytes=totals[4], production_service_started=False)
    with tempfile.TemporaryDirectory(prefix="hia-roles-") as folder:
        tmp = Path(folder).resolve()
        engine = private_image(tmp, "reverse", read(reverse, "x64/reverse", COMPILER), COMPILER)
        for key, row in work.items():
            raw = process([engine], frames[key], 0, tmp)
            product(trace, row, raw)
            results[key] = raw
        need(trace.hexdigest() == PRODUCT_TRACE, "cross compiler trace")
        for name in sources:
            check_layout(name, results)
        sizes = [sum(len(results[k+s]) for k in sources) for s, _ in MODES]
        need(sizes == [11712888, 8861144, 8903408, 11337728], "sizes")
        report.update(x64_processes=len(results), packet_bytes=sizes[0], text_bytes=sizes[1],
                      object_bytes=sizes[2], executable_bytes=sizes[3],
                      product_trace_sha256=trace.hexdigest(), text_checks=2*len(sources))
        if args.emulate:
            report["aarch64"] = guest(tmp, read(reverse, "arm/c3", C3), sources, frames,
                                     groups, work, probes, results)
        else:
            report["aarch64"] = None
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
