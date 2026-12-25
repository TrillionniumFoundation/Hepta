"""Build the fixed iOS scalar sample from a clean Hepta source checkout."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def object_platform(data, wanted):
    # The device and simulator AArch64 C ABI coincide for these integer
    # leaves. Only the LC_BUILD_VERSION platform word differs in MH_OBJECT.
    magic, cpu, subtype, kind, count, length = struct.unpack_from("<6I", data)
    require((magic, cpu, subtype, kind) == (0xfeedfacf, 0x100000c, 0, 1), "arm64 object")
    pos = 32
    locations = []
    for _ in range(count):
        op, n = struct.unpack_from("<II", data, pos)
        require(n >= 8 and n % 8 == 0 and pos + n <= 32 + length, "command")
        if op == 0x32:
            require(struct.unpack_from("<6I", data, pos) == (0x32, 24, 2, 16 << 16, 0, 0),
                    "device iOS 16.0 with no build tools")
            locations.append(pos + 8)
        pos += n
    require(pos == 32 + length and len(locations) == 1 and wanted in (2, 7), "platform")
    address, = locations
    return data[:address] + struct.pack("<I", wanted) + data[address + 4:]


def main(root, dest):
    def clean():
        require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == PIN
                and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "checkout")

    clean()
    require(root != dest and root not in dest.parents and sys.flags.isolated and sys.dont_write_bytecode,
            "fresh external output, isolated Python")
    dest.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from hepta.hia_arm64_scalar import _source_snapshot, _checked_scalar, _lower_checked_scalar_a64
    from hepta.hia_machine_aarch64_macho import write_macho_object
    from hepta.hia_program import verify_program
    from tools.qualify_hia_macos_arm64_scalar import fixtures

    snapshot = _source_snapshot()
    header = ['#ifndef HIA_SCALARS_H', '#define HIA_SCALARS_H', '#include <stdint.h>',
              '#ifdef __cplusplus', 'extern "C" {', '#endif']
    calls = ['#include "HIAScalars.h"', 'int hia_test_vectors(void) {', '    int hits = 0;']
    rows = []
    for platform in ("device", "simulator", "include"):
        (dest / platform).mkdir()
    for i, fixture in enumerate(fixtures()):
        source = verify_program(fixture["document"])
        raw = render_assembly(source).encode().replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)
        checked, function, block = _checked_scalar(assemble_program(raw))
        require(source.canonical_bytes == checked.canonical_bytes, "assembly changed the program")
        text, frame = _lower_checked_scalar_a64(function, block)
        name = fixture["name"]
        require(function["name"] == name and function["returns"] == [fixture["type"]], "symbol")
        obj = write_macho_object(text, [
            {"name": name, "offset": 0, "size": len(text), "global": True}], [], platform="ios")
        images = {}
        for target, platform in (("device", 2), ("simulator", 7)):
            blob = object_platform(obj, platform)
            (dest / target / (name + ".o")).write_bytes(blob)
            images[target] = digest(blob)
        signatures = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}
        param_types = [signatures[x["type"]] for x in function["params"]]
        header.append(signatures[fixture["type"]] + " " + name + "(" + (", ".join(param_types) or "void") + ");")
        cases = fixture["cases"]
        width = len(param_types)
        require(all(len(x["arguments"]) == width for x in cases), name)
        calls.append(f"    static const uint64_t batch{i}[][{width + 1}] = {{")
        for case in cases:
            items = [*case["arguments"], case["expected"]]
            calls.append("        {" + ", ".join(f"0x{x:x}ULL" for x in items) + "},")
        calls.append("    };")
        values = ", ".join(f"({typ})batch{i}[j][{k}]" for k, typ in enumerate(param_types))
        calls.extend([f"    for (unsigned j = 0; j < {len(cases)}; ++j) {{",
                      f"        if ({name}({values}) != batch{i}[j][{width}]) return -{i + 1};",
                      "        ++hits;", "    }"])
        rows.append({"name": name, "core": source.sha256, "v2": digest(raw), "objects": images,
                     "text_sha256": digest(text), "text_bytes": len(text), "frame_bytes": frame,
                     "cases": len(cases)})
    header += ["#ifdef __cplusplus", "}", "#endif", "#endif", ""]
    calls += ["    return hits;", "}", "int main(void) { return hia_test_vectors() == 868 ? 0 : 1; }", ""]
    require(_source_snapshot() == snapshot and len(rows) == 11 and sum(r["cases"] for r in rows) == 868,
            "source snapshot or fixture drift")
    (dest / "include/HIAScalars.h").write_text("\n".join(header))
    (dest / "include/module.modulemap").write_text('module HIAScalars { header "HIAScalars.h" export * }\n')
    (dest / "vectors.c").write_text("\n".join(calls))
    files = {p.relative_to(dest).as_posix(): digest(p.read_bytes()) for p in sorted(dest.rglob("*")) if p.is_file()}
    index = {"hepta": PIN, "driver_sha256": digest(Path(__file__).read_bytes()), "files": files, "rows": rows}
    (dest / "index.json").write_text(json.dumps(index, sort_keys=True, indent=2) + "\n")
    clean()
    print(digest((dest / "index.json").read_bytes()))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve())
