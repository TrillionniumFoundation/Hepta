"""Replay the 12 actual assembly-to-Core wire bindings in the Core VM."""
import argparse
import json
import os
import platform
import struct
import subprocess
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import static_images as s

FRONT = s.ROOT / "examples/hia_bootstrap/assembly_core_frontend.hepta"
SELECTOR = HERE / "selector/pair_selector.hepta"
SOURCE_PINS = {
    FRONT: "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e",
    SELECTOR: "413af94bc959a9471d42618e776b47d0b8e134c6a797801514337c7dc66d7385",
    HERE / "native-front.json": "5b4e4291af24b238718ca7036fad8195cebc49674e8df2e0260fa5c0887a2b4a",
    HERE / "cold-static.json": "84e5486b1a6e7fc9061058fc0f16d1cadd7f0707f7f30d30395245a91abf3c3a",
}


def parse(frontend, source):
    vm = s._Machine(frontend, 5_000_000, 0, None, 64)
    src = s._Owner(-1, bytearray(source))
    dst = s._Owner(-2, bytearray(b"\xa5" * 8192))
    tmp = s._Owner(-3, bytearray(65536))
    size, = vm.invoke(vm.functions["f0"], [s._View(src, False), s._View(dst, True), s._View(tmp, True)])
    s.require(0 < size <= 8192 and dst.data[size:] == b"\xa5" * (8192 - size)
              and src.data == source and not vm.allocation_attempts
              and vm.loans_started == vm.loans_ended, "parser output or resources")
    return bytes(dst.data[:size])


def check_history(data, obj, original):
    # The last negative control placed a non-power-of-two alignment in the
    # caller. Reconstruct it independently from the HIA object writers.
    entry = s.assemble_program(data["entry_calculate8.hepta"])
    caller = bytearray(s._vm(entry, bytes(3), 752))
    s.require(s.digest(caller) == json.loads(data["cold-static.json"])["caller_objects"]["000000"],
              "wrong entry object")
    struct.pack_into("<Q", caller, 416, 3)
    frame = struct.pack("<8sQQQ", b"HIALNK01", 2, 5, 0) + b"entry"
    for item in (caller, obj):
        frame += struct.pack("<Q", len(item)) + item
    s.require(len(frame) == 1469 and s.digest(frame) == original, "historical frame mismatch")


def replay(data):
    import fcntl
    s.require((platform.system(), platform.machine()) == ("Linux", "x86_64"), "Linux x86-64 only")
    history = json.loads(data["cold-static.json"])["valid"]
    observed = {key: [] for key in sorted(history)}
    for case in s.corpus(data):
        # The helper also checks the complete 192-file inventory. Match this
        # exact case against the immutable history again before execution.
        pos = len(observed[case.key])
        s.require(len(case.raw) == 4096 and s.digest(case.raw) == history[case.key]["executables"][pos],
                  "unreviewed executable")
        fd = os.memfd_create("pair8", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            s.require(os.write(fd, case.raw) == 4096, "short write")
            seals = fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE | fcntl.F_SEAL_SEAL
            fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
            s.require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals == seals
                      and os.pread(fd, 4097, 0) == case.raw, "sealed file mismatch")
            proc = subprocess.run([f"/proc/self/fd/{fd}"], pass_fds=(fd,), env={}, input=b"",
                                  capture_output=True, timeout=5)
            s.require(proc.stdout == proc.stderr == b"" and proc.returncode == case.status, "exit mismatch")
            observed[case.key].append(proc.returncode)
        finally:
            os.close(fd)
    s.require(len(observed) == 12 and all(row == [65, 65, 64, 64] * 4 for row in observed.values()),
              "incomplete observations")
    return observed


def run(execute=False):
    data = s.sources()
    extra = {p: p.read_bytes() for p in SOURCE_PINS}
    s.require({p: s.digest(v) for p, v in extra.items()} == SOURCE_PINS
              and data["cold-static.json"] == extra[HERE / "cold-static.json"], "pin mismatch")
    old = json.loads(data["cold-static.json"])["valid"]
    prior = json.loads(extra[HERE / "native-front.json"])["rows"]
    frontend, selector = (s.assemble_program(extra[p]) for p in (FRONT, SELECTOR))
    encoder, writer = (s.assemble_program(data[k + ".hepta"]) for k in ("pair_select8", "elf_calculate8"))
    inventory, stale = {}, {}
    for i, relation in enumerate(s.RELATIONS):
        for d in (0, 1):
            source = data["minimum.hepta"].replace(b"compare.lt", b"compare." + relation.encode())
            if d:
                source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
            core = s.assemble_program(source)
            wire = parse(frontend, source)
            s.require(json.loads(wire) == core.as_dict(), "hosted and HIA parsers disagree")
            request = s._vm(selector, wire, 2, 57)
            s.require(request == bytes([i, d]), "descriptor mismatch")
            key = request.hex()
            text = s._vm(encoder, request, 8)
            obj = s._vm(writer, text, 664)
            inventory[key] = [s.digest(source), s.digest(wire), core.sha256, text.hex()]
            v2 = prior[key]["v2"]
            s.require(inventory[key] == [v2["assembly_sha256"], v2["wire_sha256"], v2["core_sha256"], v2["x64"]]
                      and old[key]["object_sha256"] == s.digest(obj)
                      and old[key]["core_sha256"] == core.sha256 and old[key]["text"] == text.hex()
                      and old[key]["assembly_sha256"] == s.digest(source), "archived association differs")
            if key == "0000":
                check_history(data, obj, old[key]["native_wire_sha256"])
            if old[key]["native_wire_sha256"] != s.digest(wire):
                stale[key] = {"historical": old[key]["native_wire_sha256"], "vm_rebuilt": s.digest(wire)}
    s.require(set(stale) == {"0000"}, "unexpected historical discrepancies")
    digest = s.digest(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode())
    s.require(digest == "0a9b89ee8e7d9b1f5a15e21dfee164ea4e0dee92eee5b7c0965004fe88889f48", "source inventory")
    return {"schema": "hia.pair8.rebuilt-wire.v1", "inputs": len(inventory), "inventory": inventory,
            "columns": ["source_sha256", "wire_sha256", "core_sha256", "text_hex"],
            "inventory_sha256": digest, "wire_discrepancies": stale, "b3_rerun": False,
            "linux_exit_codes": replay(data) if execute else None,
            "executable_inventory_sha256": s.EXECUTABLES_SHA,
            "driver": s.digest(Path(__file__).read_bytes()), "helper": s.digest(Path(s.__file__).read_bytes()),
            "frontend_core": frontend.sha256, "selector_core": selector.sha256}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="run the 192 exact pinned x86-64 images")
    print(json.dumps(run(parser.parse_args().execute), sort_keys=True, indent=2))
