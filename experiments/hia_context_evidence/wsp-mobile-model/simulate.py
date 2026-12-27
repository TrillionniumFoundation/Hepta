"""Instruction-level mobile acceptance for a single immutable HIA release."""

from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assets as a  # noqa: E402

PIN = "cc7fcd9e7526786a5feb81d36e14efcfbc036545e00ce3061eef489a7dac6b65"
BASE, STACK, STOP = 0x100000, 0x500000, 0x700000
HANDLES = (0x1111222233334444, 0x5555666677778888)
need = a.need


def start(directory):
    global uc, arm, x, q
    need(
        sys.flags.isolated
        and sys.dont_write_bytecode
        and sys.flags.no_site
        and __debug__,
        "use python3 -I -S -B",
    )
    root = Path(directory).resolve(strict=True) / "unicorn"
    raw = (HERE / "unicorn-pin.json").read_bytes()
    need(a.sha(raw) == PIN, "CPU model lock")
    pins = json.loads(raw)

    def recheck():
        files = {}
        for p in root.rglob("*"):
            if "__pycache__" in p.parts:
                continue
            need(not p.is_symlink(), "symlink")
            if p.is_file() and (p.suffix == ".py" or ".so" in p.name):
                files[p.relative_to(root).as_posix()] = a.sha(p.read_bytes())
        need(files == pins, "CPU model installation")

    recheck()
    sys.pycache_prefix = os.devnull
    os.environ["LIBUNICORN_PATH"] = str(root / "lib")
    spec = importlib.util.spec_from_file_location("unicorn", root / "__init__.py")
    uc = importlib.util.module_from_spec(spec)
    sys.modules["unicorn"] = uc
    spec.loader.exec_module(uc)
    from unicorn import arm64_const as arm
    from unicorn.unicorn_py3.unicorn import uclib

    need(
        Path(uclib._name) == root / "lib/libunicorn.so.2" and uc.__version__ == "2.1.4",
        "Unicorn runtime",
    )
    x = [getattr(arm, f"UC_ARM64_REG_X{i}") for i in range(31)]
    q = [getattr(arm, f"UC_ARM64_REG_Q{i}") for i in range(32)]
    return recheck


class Cpu:
    def __init__(self, page, guest, records):
        self.page = page
        self.jni = isinstance(guest, bytes)
        m = self.vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
        m.ctl_set_page_size(page)
        need(m.ctl_get_page_size() == page, "page granule")
        self.mapping = {}
        self.rows = []
        if self.jni:
            loads, self.rows = a.android(guest, records)
            for off, va, n, mem, flags in loads:
                begin = va & -page
                file = off & -page
                end = (va + mem + page - 1) & -page
                need((va - off) % page == 0, "ELF page congruence")
                m.mem_map(BASE + begin, end - begin, {4: 1, 5: 5, 6: 3}[flags])
                m.mem_write(BASE + begin, guest[file : off + n])
                if flags == 6:
                    m.mem_protect(BASE + begin, end - begin, uc.UC_PROT_READ)
                self.mapping[BASE + va] = guest[off : off + n]
            need(
                [p[2] for p in sorted(m.mem_regions())] == [1, 5, 1],
                "ELF final permissions",
            )
        else:
            # Relocation-free __text from each actual archive member. One private RX page per leaf.
            for i, code in enumerate(guest):
                addr = 2 * i * page
                need(a.sha(code) == records[a.NAMES[i]]["text_sha256"], "leaf identity")
                m.mem_map(BASE + addr, page, 5)
                m.mem_write(BASE + addr, code)
                self.mapping[BASE + addr] = code
                self.rows.append((addr, 0, addr, len(code)))
            need([p[2] for p in m.mem_regions()] == [5] * 5, "iOS code permissions")
        m.mem_map(STACK, page, 3)
        self.top = STACK + page
        self.inspect()
        self.coverage = Counter()
        m.hook_add(uc.UC_HOOK_CODE, self.step)
        m.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE, self.access)

    def inspect(self):
        for addr, data in self.mapping.items():
            need(
                self.vm.mem_read(addr, len(data)) == data, "guest code or data changed"
            )

    def step(self, vm, pc, n, _):
        self.trace.append(pc - BASE)
        need(n == 4, "A64 instruction size")
        if pc == self.body:
            self.seen.append(tuple(vm.reg_read(r) for r in x[: self.arity]))
            self.frame.append(
                (
                    vm.reg_read(arm.UC_ARM64_REG_SP),
                    vm.reg_read(x[30]),
                    vm.reg_read(x[29]),
                )
            )
        if pc == self.end:
            self.at_ret.append(vm.reg_read(x[0]))

    def access(self, vm, event, addr, size, value, _):
        self.memory.append((event, addr - self.top, size))

    def call(self, i, args, serial, negative=False):
        m = self.vm
        public, n, body, k = self.rows[i]
        self.body, self.end = BASE + body, BASE + body + k - 4
        self.arity = len(args)
        self.trace, self.seen, self.at_ret, self.memory, self.frame = [], [], [], [], []
        # Distinct nonzero values per row. Never map the two JNI handles.
        salt = (0x98A7654321000000 + serial * 64) & a.FULL
        regs = [salt + j for j in range(31)]
        if self.jni:
            abi = tuple(args) + (0, 0) if negative else (*HANDLES, *args)
            regs[: len(abi)] = abi
            forwarded = tuple(regs[2 : 2 + self.arity])
        else:
            abi = tuple(args[1:] + args[:1]) if negative else tuple(args)
            regs[: len(abi)] = abi
            forwarded = abi
        regs[30] = STOP
        for reg, num in zip(x, regs, strict=True):
            m.reg_write(reg, num)
        protected = {x[j]: regs[j] for j in range(18, 31)}
        protected[arm.UC_ARM64_REG_SP] = self.top
        for j in range(8, 16):
            protected[q[j]] = ((salt + j) << 64) | (salt + 32 + j)
        for reg, num in protected.items():
            m.reg_write(reg, num)
        m.reg_write(arm.UC_ARM64_REG_NZCV, (serial & 15) << 28)
        m.mem_write(self.top - 64, b"\xa5" * 64)
        expected = list(range(body, body + k, 4))
        stack_events = []
        frame = (self.top, STOP, regs[29])
        if self.jni:
            expected = [
                *range(public, public + n - 8, 4),
                *expected,
                public + n - 8,
                public + n - 4,
            ]
            frame = (self.top - 16, BASE + public + n - 8, self.top - 16)
            stack_events = [
                (kind, at, 8)
                for kind in (uc.UC_MEM_WRITE, uc.UC_MEM_READ)
                for at in (-16, -8)
            ]
        m.emu_start(BASE + public, STOP, count=len(expected) + 1)
        need(
            self.trace == expected and m.reg_read(arm.UC_ARM64_REG_PC) == STOP,
            "entry, BL, return and PC trace",
        )
        need(
            self.memory == stack_events and self.frame == [frame],
            "private stack and saved frame",
        )
        need(self.seen == [forwarded], "body argument tuple")
        need(
            all(m.reg_read(r) == v for r, v in protected.items()),
            "reserved, nonvolatile, SP or LR change",
        )
        retained = b"\xa5" * 48 + (
            struct.pack("<QQ", regs[29], STOP) if self.jni else b"\xa5" * 16
        )
        need(m.mem_read(self.top - 64, 64) == retained, "saved register bytes")
        result = m.reg_read(x[0])
        need(self.at_ret == [result], "bridge result changed")
        if not negative:
            need(forwarded == tuple(args), "forwarded arguments")
            self.coverage.update(expected)
        return forwarded, result


def exercise(page, guest, records, groups):
    machine = Cpu(page, guest, records)
    serial = 0
    summary = {}
    controls = {}
    observed = sha256()
    for i, (name, rows) in enumerate(zip(a.NAMES, groups, strict=True)):
        h = sha256()
        for args, want in rows:
            serial += 1
            actual_args, actual = machine.call(i, args, serial)
            need(actual == want, "return differs")
            payload = a.ROW.pack(
                i, len(args), actual, *actual_args, *([0] * (6 - len(args)))
            )
            h.update(payload)
            observed.update(payload)
        start, bsize, body, size = machine.rows[i]
        pcs = [*range(start, start + bsize, 4), *range(body, body + size, 4)]
        need(
            all(machine.coverage[p] == len(rows) for p in pcs), "incomplete PC coverage"
        )
        summary[name] = dict(
            matched=len(rows),
            body_sites=size // 4,
            bridge_sites=bsize // 4,
            instruction_visits=len(pcs) * len(rows),
            each_site_visits=len(rows),
            observed_rows_sha256=h.hexdigest(),
            body_sha256=records[name]["text_sha256"],
        )
        # Do not mutate native instructions. Change only the caller's register convention.
        for j, (args, want) in enumerate(rows):
            wrong = (args[2:] + [0, 0]) if machine.jni else (args[1:] + args[:1])
            if a.expectation(i, wrong) != want:
                actual_args, actual = machine.call(
                    i, args, serial + j + 1, negative=True
                )
                need(
                    list(actual_args) == wrong
                    and actual == a.expectation(i, wrong)
                    and actual != want,
                    "negative not distinguished",
                )
                controls[name] = dict(
                    source_index=j,
                    correct=str(want),
                    wrong=str(actual),
                    wrong_arguments=[str(v) for v in actual_args],
                )
                break
    machine.inspect()
    need(
        len(controls) == 5 and serial == 892 and observed.hexdigest() == a.DATA,
        "suite identity",
    )
    need(len(machine.coverage) == (108 if machine.jni else 61), "unique sites")
    return dict(
        page_bytes=page,
        matched=serial,
        checked_body_arguments=serial,
        checked_preservation=serial,
        matched_rows_sha256=observed.hexdigest(),
        instructions=sum(machine.coverage.values()),
        distinct_pcs=len(machine.coverage),
        max_local_stack=16 if machine.jni else 0,
        calls=summary,
        wrong_call="omitted_jni_prefix" if machine.jni else "rotated_arguments",
        controls=controls,
    )


def campaign(root, path):
    finish = start(root)
    groups, shared, libraries, records = a.read(path)
    variants = {}
    for page in (4096, 16384):
        variants["android_" + str(page)] = exercise(page, shared, records, groups)
    rejected = []
    for key, platform in a.SLICES.items():
        lib = libraries[key]
        try:
            a.ios(lib, 9 - platform, records)
        except ValueError as e:
            need(str(e) == "iOS platform", "crossed platform result")
            rejected.append(key)
        else:
            raise ValueError("wrong platform accepted")
        variants[key] = exercise(16384, a.ios(lib, platform, records), records, groups)
    try:
        a.android(shared[:-1] + bytes([shared[-1] ^ 1]), records)
    except ValueError as e:
        need(str(e) == "shared object identity", "altered ELF")
        rejected.append("altered_elf")
    else:
        raise ValueError("altered ELF accepted")
    finish()
    return dict(
        unicorn_version=uc.__version__,
        unicorn_lock_sha256=PIN,
        kit_sha256=a.KIT,
        aar_sha256=a.AAR,
        xcframework_sha256=a.XC,
        so_sha256=a.SO,
        cases_sha256=a.DATA,
        cases=892,
        original_wsp=884,
        extra=8,
        matched_invocations=sum(v["matched"] for v in variants.values()),
        positive_instruction_visits=sum(v["instructions"] for v in variants.values()),
        negative_calls=sum(len(v["controls"]) for v in variants.values()),
        identity_controls=rejected,
        modeled=True,
        native_execution=False,
        device_run=False,
        os_loader=False,
        variants=variants,
    )


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("simulate.py UNICORN_ROOT [HIA-Mobile-Kit.zip]")
    source = (
        Path(sys.argv[2])
        if len(sys.argv) == 3
        else HERE.parent / "wsp-mobile-kit/HIA-Mobile-Kit.zip"
    )
    print(json.dumps(campaign(sys.argv[1], source), sort_keys=True, indent=2))
