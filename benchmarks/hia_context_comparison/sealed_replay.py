"""Fresh x86-64 linker and sealed-load observations for two frozen corpora.

Run on the same Linux build host. The two input digests, object identities,
link outputs, source commit and workload identities are mandatory. Do not
use as a loader for arbitrary input. No production authority is granted.
"""
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory

PIN = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
REPORTS = ["735c483a324991adfcce661c049757b0a1bc4d5772c147b03c5c4b31f13b0597",
           "e29fe9cad15265d50be4da6fe1aded4374efbb0b9d1ea341cc019127e18ac268"]


def require(test, why):
    if not test:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def layout(obj, final, names):
    # Only the frozen compiler's actual x86 PLT32 sites are permitted to
    # differ in .text. Follow each to an indirect PLT jump and the named
    # JUMP_SLOT. This does not check the implementation of libc.
    text, linked = obj.section(".text"), final.section(".text")
    final.load_binding(linked, 5)
    syms, dyn = obj.symbols(".symtab"), final.symbols(".dynsym")
    defined = {s["name"]: s for s in syms if s["info"] == 18 and s["shndx"] == text["index"]}
    entries = {s["name"]: s for s in dyn if s["info"] == 18 and s["shndx"] == linked["index"]}
    require(set(defined) == set(entries) == set(names), "entry sets")
    offsets = {}
    for name, source in defined.items():
        target = entries[name]
        require(target["value"] == source["value"] + linked["addr"]
                and 0 < source["size"] == target["size"]
                and source["value"] + source["size"] <= linked["size"], "export extent")
        offsets[name] = linked["offset"] + source["value"]
    patched = bytearray(text["data"])
    require(len(patched) == len(linked["data"]), "text extent")
    sites = []
    if obj.by_name.get(".rela.text", {}).get("size", 0):
        reloc, jump, plt = obj.section(".rela.text"), final.section(".rela.plt"), final.section(".plt")
        require(reloc["entsize"] == jump["entsize"] == 24, "relocation width")
        final.load_binding(plt, 5)
        slots = {}
        for pos in range(0, jump["size"], 24):
            slot, info, addend = final.unpack("<QQq", jump["offset"] + pos)
            label = dyn[info >> 32]["name"]
            require(info & 0xffffffff == 7 and addend == 0 and label in ("calloc", "free")
                    and slot not in slots, "expected allocator jump slot")
            slots[slot] = label
        require(sorted(slots.values()) == ["calloc", "free"], "frozen import set")
        occupied = set()
        for pos in range(0, reloc["size"], 24):
            off, info, addend = obj.unpack("<QQq", reloc["offset"] + pos)
            name = syms[info >> 32]["name"]
            require(info & 0xffffffff == 4 and addend == -4 and off >= 1 and off + 4 <= len(patched)
                    and patched[off - 1] == 0xe8 and patched[off:off + 4] == bytes(4)
                    and not occupied.intersection(range(off, off + 4)), "expected rel32 call")
            occupied.update(range(off, off + 4))
            span = linked["data"][off:off + 4]
            dest = linked["addr"] + off + 4 + int.from_bytes(span, "little", signed=True)
            stub = dest - plt["addr"]
            require(0 <= stub <= plt["size"] - 6 and stub % 16 == 0
                    and plt["data"][stub:stub + 2] == b"\xff\x25", "PLT jump")
            disp = int.from_bytes(plt["data"][stub + 2:stub + 6], "little", signed=True)
            require(slots.get(dest + 6 + disp) == name, "PLT import target")
            patched[off:off + 4] = span
            sites.append(name)
    else:
        require(not any(s["name"] and not s["shndx"] for s in syms + dyn)
                and not final.by_name.get(".rela.plt", {}).get("size", 0), "unexpected import")
    require(bytes(patched) == linked["data"], "non-relocation bytes changed")
    return offsets, sites


def observations(repo, name, record, scores):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program, execute_program
    from hepta.hia_program_runtime import HIAProgramTrap, HIAProgramBudgetExceeded
    data = (repo / name).read_bytes()
    checked = assemble_program(data) if data.startswith(b"hia-") else verify_program(data)
    require(checked.sha256 == record["core"], "original source identity")
    calls, values, traps, missed = [], [], [], []
    for fn in checked.as_dict()["functions"]:
        key = fn["name"]
        if key not in checked.scalar_entrypoints:
            continue
        typ, = fn["returns"]
        for args in scores([p["type"] for p in fn["params"]]):
            call = {"function": key, "arguments": [int(x) % 2**64 for x in args], "return_type": typ}
            try:
                answer = execute_program(checked, key, args)
            except HIAProgramTrap:
                traps.append(call)
                continue
            except HIAProgramBudgetExceeded as exc:
                require(exc.code == "steps", "unexpected VM limit")
                missed.append(call)
                continue
            require(answer["status"] == "returned", "reference completion")
            values.append({"function": key, "value": int(answer["values"][0])})
            calls.append(call)
    require(missed == record.get("not_executed_reference_step_limit", [])
            and len(calls) == record["returned"]
            and digest(json.dumps([calls, values, traps], sort_keys=True).encode())
            == record["observations_sha256"], "call transcript")
    return calls, values


def sealed(blob, offsets, final, calls, values):
    from hepta.hia_safe_core_loaded import _executable_ranges
    from hepta.native_mapping_identity import verify_loaded_symbols
    seg, = [s for s in final.segments if s["type"] == 1 and s["flags"] & 1]
    size, pos = seg["filesz"], seg["offset"]
    require(0 < size <= 1048576 and seg["flags"] == 5, "one bounded RX segment")
    fd = os.memfd_create("hia-local-audit", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        require(os.write(fd, blob) == len(blob), "incomplete image")
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW |
                    fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL)
        lib = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        symbols = {key: getattr(lib, key) for key in offsets}

        def capture():
            mapping = verify_loaded_symbols(fd, symbols)
            require(os.pread(fd, len(blob), 0) == blob and
                    all(mapping["symbols"][k]["file_offset"] == loc for k, loc in offsets.items()),
                    "sealed symbol offsets")
            starts = {ctypes.cast(fn, ctypes.c_void_p).value - offsets[key] + pos
                      for key, fn in symbols.items()}
            start, = starts
            spans = _executable_ranges(start, size, pos, mapping)
            with open("/proc/self/mem", "rb", buffering=0) as live:
                data = os.pread(live.fileno(), size, start)
            require(data == blob[pos:pos + size] and verify_loaded_symbols(fd, symbols) == mapping
                    and _executable_ranges(start, size, pos, mapping) == spans, "live RX bytes")
            return digest(data)

        before = capture()
        for call, answer in zip(calls, values, strict=True):
            func = symbols[call["function"]]
            func.argtypes = [ctypes.c_uint64] * len(call["arguments"])
            func.restype = ctypes.c_int64 if call["return_type"].startswith("i") else ctypes.c_uint64
            require(func(*call["arguments"]) == answer["value"], "sealed return")
        after = capture()
        require(before == after, "RX changed over workload")
        return {"before": before, "after": after, "rx_bytes": size, "entry_offsets": offsets,
                "called": sorted({call["function"] for call in calls}), "returns": len(calls)}
    finally:
        os.close(fd)

def audit(repo, report1, report2, driver1, driver2, folder1, folder2):
    require(sys.flags.isolated and sys.dont_write_bytecode and os.geteuid() != 0, "isolated non-root")
    require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
            and not subprocess.check_output(["git", "-C", repo, "status", "--porcelain"]), "source identity")
    sys.path.insert(0, str(repo))
    from hepta.hia_safe_core_elf import _ELF
    from tools.qualify_hia_selfhost import observe_native_tool
    result = {}
    rows = []
    for report, driver, folder, pin in zip((report1, report2), (driver1, driver2),
                                            (folder1, folder2), REPORTS, strict=True):
        raw = report.read_bytes()
        require(digest(raw) == pin, "pinned report")
        data = json.loads(raw)
        require(digest(driver.read_bytes()) == data["driver"], "pinned generator")
        scores = runpy.run_path(str(driver))["scores"]
        for name, record in data["rows"].items():
            rows.append((name, record, folder, scores))
    for name, record, folder, scores in sorted(rows, key=lambda row: row[1]["returned"]):
        with TemporaryDirectory() as tmp:
            work = Path(tmp)
            objfile = folder / (record["object"] + ".o")
            binary = objfile.read_bytes()
            require(digest(binary) == record["object"], "object")
            path = work / "test.so"
            linked = observe_native_tool(work, "link", "cc", ["-nostartfiles", "-shared",
                "-Wl,-z,defs,-z,noexecstack,-z,relro,-z,now,--build-id=none", objfile, "-o", path])
            require(linked["returncode"] == 0 and binary == objfile.read_bytes(), "link")
            blob = path.read_bytes()
            require(digest(blob) == record["linked"], "relinked image")
            obj, final = _ELF(binary, 1), _ELF(blob, 3)
            names = record.get("exports") or sorted(record["calls"])
            offsets, sites = layout(obj, final, names)
            calls, values = observations(repo, name, record, scores)
            # A fresh child retains one dlopen reference and one sealed file.
            # Only known-returning, identity-checked inputs run here.
            target = work / "observed.json"
            pid = os.fork()
            if pid == 0:
                try:
                    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
                    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    observed = sealed(blob, offsets, final, calls, values)
                    target.write_text(json.dumps(observed))
                except BaseException:
                    import traceback
                    traceback.print_exc()
                    os._exit(1)
                os._exit(0)
            require(os.waitpid(pid, 0) == (pid, 0), "child " + name)
            entry = json.loads(target.read_bytes())
            entry.update(object=record["object"], linked=record["linked"], relocations=sites,
                         text=digest(final.section(".text")["data"]), observations=record["observations_sha256"])
            result[name] = entry
            print(name, len(offsets), len(calls), file=sys.stderr, flush=True)
    require(len(result) == 38, "all objects")
    return {"hepta": PIN, "reports": REPORTS, "driver": digest(Path(__file__).read_bytes()),
            "rows": result, "trap_inputs_replayed": False, "libc_correctness_proved": False,
            "whole_language_proved": False, "production_activated": False}


if __name__ == "__main__":
    print(json.dumps(audit(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),
                     sort_keys=True, separators=(",", ":")))
