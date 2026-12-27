#!/usr/bin/env python3
"""Offline execution of *only* the frozen 4a83936 scalar corpus. See README.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

import unicorn as uc
import unicorn.arm64_const as reg

REVISION = "4a83936dafebe1783a4174edfaf6a7dbf1909a70"
SUMMARY = "480b843d26bfe640b2ce4cb3bf24ebfbdd8a277ec41565f3dbca2dea0ee6575b"
TARGETS = {"arm64-apple-ios16": ("ios", 2, 16),
           "arm64-apple-macos13": ("macos", 1, 13),
           "aarch64-linux-android": ("android", None, None)}
MASK = (1 << 64) - 1
PAGE, CODE, SP, EXIT = 4096, 0x100000, 0x300000, 0x400000
X = tuple(getattr(reg, f"UC_ARM64_REG_X{i}") for i in range(31))
D = tuple(getattr(reg, f"UC_ARM64_REG_D{i}") for i in range(8, 16))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen(path, digest):
    require(path.is_file() and not path.is_symlink(), f"expected regular file {path.name}")
    with path.open("rb") as stream:
        data = stream.read(131073)
    require(len(data) <= 131072 and sha256(data).hexdigest() == digest,
            f"unaudited bytes refused in {path.name}")
    return data


def workload():
    """Compute expectations from unsigned polynomial identities, independent of HIA."""
    for width in (8, 32, 64):
        modulus = 1 << width
        m = modulus - 1
        inputs = range(256) if width == 8 else sorted({
            0, 1, 2, 3, 127, 128, 255, 256, m // 3, m // 3 + 1, m // 2,
            m // 2 + 1, m - 2, m - 1, m})
        for stage, scale, offset in (("added", 1, 1), ("multiplied", 3, 3), ("subtracted", 3, 4)):
            yield (f"hia_portable_u{width}_{stage}", width,
                   [((x,), (x * scale - offset) % modulus) for x in inputs])
    vectors = [(0,) * 6, (1, 2, 3, 4, 5, 6), (MASK,) * 6]
    vectors += [tuple(MASK if i == j else 0 for i in range(6)) for j in range(6)]
    yield ("hia_portable_six_u64", 64,
           [(v, sum(x * 17 ** (5 - i) for i, x in enumerate(v)) & MASK) for v in vectors])
    yield "hia_portable_constant_u64", 64, [((), 0xFEDCBA9876543210)]


def cstr(data, offset):
    return data[offset:data.index(b"\0", offset)]


def mach_text(image, name, linked, platform, version):
    header = unpack_from("<8I", image)
    require(header[:4] == (0xFEEDFACF, 0x100000C, 0, 6 if linked else 1), "wrong Mach-O")
    cursor, sections, symbols, versions = 32, [], [], []
    for _ in range(header[4]):
        cmd, size = unpack_from("<II", image, cursor)
        if cmd == 0x19:  # LC_SEGMENT_64
            count, = unpack_from("<I", image, cursor + 64)
            for i in range(count):
                sections.append(unpack_from("<16s16sQQIIIIIIII", image, cursor + 72 + 80 * i))
        elif cmd == 2:  # LC_SYMTAB
            table, count, strings, _ = unpack_from("<4I", image, cursor + 8)
            for i in range(count):
                index, kind, section, _, addr = unpack_from("<IBBHQ", image, table + 16 * i)
                if cstr(image, strings + index) == b"_" + name.encode():
                    symbols.append((kind, section, addr))
        elif cmd == 0x32:  # LC_BUILD_VERSION
            versions.append(unpack_from("<II", image, cursor + 8))
        require(cmd != 0x1D, "unexpected LC_CODE_SIGNATURE")
        cursor += size
    require(versions == [(platform, version << 16)], "Apple platform mismatch")
    (text,) = sections
    sect, seg, addr, size, offset = text[:5]
    require(cstr(sect, 0) == b"__text" and cstr(seg, 0) == b"__TEXT" and text[7] == 0
            and symbols == [(0xF, 1, addr)], "Mach-O text or external entry mismatch")
    return image[offset:offset + size]


def elf_text(image, name, linked):
    h = unpack_from("<16sHHIQQQIHHHHHH", image)
    require(h[0][:6] == b"\x7fELF\x02\x01" and h[1:3] == (3 if linked else 1, 183)
            and h[11] == 64, "wrong ELF")
    sections = [unpack_from("<IIQQQQIIQQ", image, h[6] + 64 * i) for i in range(h[12])]
    strings = sections[h[13]][4]
    (entry,) = [i for i, s in enumerate(sections) if cstr(image, strings + s[0]) == b".text"]
    _, kind, flags, addr, offset, size, *_ = sections[entry]
    require((kind, flags) == (1, 6), "ELF text flags mismatch")
    (table,) = [s for s in sections if s[1] == (11 if linked else 2)]
    names = sections[table[6]][4]
    symbols = []
    for p in range(table[4], table[4] + table[5], 24):
        index, *sym = unpack_from("<IBBHQQ", image, p)
        if cstr(image, names + index) == name.encode():
            symbols.append(sym)
    require(symbols == [[0x12, 0, entry, addr, size]], "ELF function or export mismatch")
    return image[offset:offset + size]


def verified_inputs(root):
    # No paths from the manifest. Check *all* 77 input files before creating any VM.
    summary = json.loads(frozen(root / "SUMMARY.json", SUMMARY))
    records = {(r["name"], r["target"]): r for r in summary["objects"]}
    require(len(records) == len(summary["objects"]) == 33, "incomplete matrix")
    jobs = []
    for name, width, cases in workload():
        source = frozen(root / (name + ".core.hepta"),
                        records[name, "arm64-apple-ios16"]["core_sha256"])
        texts = set()
        for target, (system, platform, version) in TARGETS.items():
            record = records[name, target]
            require(record["cases"] == len(cases) and 1 <= record["instructions"] <= 99
                    and sha256(source).hexdigest() == record["core_sha256"], "fixture mismatch")
            for stage, suffix in (("object", ".o"), ("linked", ".dylib" if platform else ".so")):
                linked = stage == "linked"
                image = frozen(root / (system + "-" + name + suffix), record[stage + "_sha256"])
                code = (mach_text(image, name, linked, platform, version) if platform
                        else elf_text(image, name, linked))
                require(len(code) == 4 * record["instructions"]
                        and sha256(code).hexdigest() == record["text_sha256"], "text mismatch")
                texts.add(code)
                jobs.append((record, stage, code, width, cases))
        require(len(texts) == 1, "text differs across targets or stages")
    require(len(jobs) == 66, "incomplete corpus")
    return summary, jobs


def emulate(record, stage, code, width, cases):
    count = record["instructions"]
    save, fp, alloc = unpack_from("<III", code)
    frame = (alloc >> 10) & 0xFFF
    require(save == 0xA9BF7BFD and fp == 0x910003FD and alloc == (0xD10003FF | frame << 10)
            and frame in (16, 64, 144) and unpack_from("<III", code, len(code) - 12)
            == (0x910003BF, 0xA8C17BFD, 0xD65F03C0), "unexpected leaf frame")
    bottom = SP - 16 - frame
    vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    vm.mem_map(CODE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    vm.mem_write(CODE, code)
    vm.mem_protect(CODE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_map(SP - PAGE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    sp_trace = [SP, SP - 16, SP - 16] + [bottom] * (count - 5) + [SP - 16, SP]
    reads = writes = 0

    def step(machine, address, size, _):
        nonlocal index
        require(index < count and address == CODE + 4 * index and size == 4,
                "unexpected control flow")
        require(machine.reg_read(reg.UC_ARM64_REG_SP) == sp_trace[index], "SP drift")
        require(machine.reg_read(X[18]) == entry[X[18]], "x18 changed")
        if 2 <= index <= count - 2:
            require(machine.reg_read(X[29]) == SP - 16, "invalid frame pointer")
        index += 1

    def access(machine, kind, address, size, value, _):
        nonlocal reads, writes
        require(size == 8 and address % 8 == 0 and bottom <= address < SP, "bad stack access")
        if address >= SP - 16:
            require(index == (1 if kind == uc.UC_MEM_WRITE else count - 1), "bad saved pair access")
        else:
            require(machine.reg_read(reg.UC_ARM64_REG_SP) == bottom, "inactive stack access")
        if kind == uc.UC_MEM_WRITE:
            initialized.add(address)
            writes += 1
        else:
            require(address in initialized, "read before stack initialization")
            reads += 1

    vm.hook_add(uc.UC_HOOK_CODE, step)
    vm.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE, access)
    digest = sha256()
    for stress in (False, True):
        for case, (args, expected) in enumerate(cases):
            # Change all non-argument sentinels, plus upper argument bits in the extra pass.
            salt = (case + 1) * 0x71AD123456789ABC ^ (MASK if stress else 0)
            entry = {r: (salt ^ i * 0x9E3779B97F4A7C15) & MASK
                     for i, r in enumerate(X + D, 1)}
            for i, arg in enumerate(args):
                entry[X[i]] = arg | (((MASK << width) & MASK) if stress else 0)
            entry[X[30]] = EXIT
            entry[reg.UC_ARM64_REG_SP] = SP
            for r, value in entry.items():
                vm.reg_write(r, value)
            vm.reg_write(reg.UC_ARM64_REG_NZCV, 0xF0000000 if stress else 0)
            vm.mem_write(SP - PAGE, bytes([0x55 if stress else 0xAA]) * PAGE)
            initialized, index = set(), 0
            vm.emu_start(CODE, EXIT, count=count)
            require(index == count and vm.reg_read(reg.UC_ARM64_REG_PC) == EXIT, "wrong return")
            for r in X[18:31] + D + (reg.UC_ARM64_REG_SP,):
                require(vm.reg_read(r) == entry[r], f"register {r} not restored")
            result = vm.reg_read(X[0])
            require(result == expected, f"wrong x0 for {record['name']} case {case}")
            digest.update(result.to_bytes(8, "little"))
    return {"name": record["name"], "target": record["target"], "stage": stage,
            "image_sha256": record[stage + "_sha256"], "text_sha256": record["text_sha256"],
            "cases_per_pass": len(cases), "runs": 2 * len(cases), "frame_bytes": frame + 16,
            "steps_per_run": count, "executed_instructions": 2 * len(cases) * count,
            "stack_reads": reads, "stack_writes": writes, "x0_stream_sha256": digest.hexdigest()}


def check(root):
    require(uc.__version__ == "2.1.4" and uc.uc_version()[:2] == (2, 1), "expected Unicorn 2.1.4")
    summary, jobs = verified_inputs(root)
    rows = [emulate(*job) for job in jobs]
    totals = {k: sum(r[k] for r in rows) for k in
              ("cases_per_pass", "runs", "executed_instructions", "stack_reads", "stack_writes")}
    require(totals["runs"] == 10416, "incomplete execution")
    totals.update({"programs": 11, "source_cases": 868, "targets": 3, "object_images": 33,
                   "linked_images": 33, "unique_texts": len({r["text_sha256"] for r in rows}),
                   "stress_runs_with_upper_argument_ones": sum(len(j[-1]) for j in jobs if j[-2] < 64)})
    return {"schema": "hepta.hia.frozen-arm64-emulation.v1", "status": "PASS",
            "revision": REVISION, "cross_summary_sha256": SUMMARY, "fixture_sha256": summary["fixture_sha256"],
            "package_snapshot_sha256": summary["package_snapshot_sha256"],
            "tool_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "unicorn": uc.__version__, "native_target_execution": False, "device_qualification": False,
            "library_loaded_by_os": False, "sdk_or_signing_verified": False,
            "scope": "ARM64 scalar leaf text only, relocated to a synthetic address, no loader or syscalls",
            "passes": ["zero-extended scalar arguments", "alternate sentinels and ones above narrow inputs"],
            "observations": ["x0 unsigned zero-extended result", "x18 unchanged at each step",
                             "x19-x29 and d8-d15 restored", "x30 and SP restored, PC returned to LR",
                             "linear execution, aligned SP trace, active frame and initialized stack reads"],
            "counts": totals, "images": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--cross", type=Path, required=True, help="frozen cross-check output directory")
    args = parser.parse_args()
    try:
        report = check(args.cross)
    except (OSError, ValueError, uc.UcError) as exc:
        parser.exit(1, f"FAIL {exc}\n")
    print(json.dumps(report, sort_keys=True, indent=2))
