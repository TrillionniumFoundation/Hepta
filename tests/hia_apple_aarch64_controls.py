"""Independent Mach-O relocation and packed-ABI instruction controls.

These observations are Unicorn development execution. No test below claims an
Apple process, installed application, physical device or loaded-memory proof.
"""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from unicorn import Uc, UcError, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn import arm64_const as reg
from tests.hia_aarch64_direct_emulator import A64Emulator, EmulatedAbort
from hepta.hia_program import verify_program
from hepta.hia_machine_aarch64_macho import write_macho_object, AppleMachineObjectRejected
from hepta.hia_program_apple_aarch64_direct import (
    emit_program_apple_aarch64_direct, _AppleCode, scalar_stack_layout)
from tools.hia_apple_aarch64_direct_fixtures import scenarios, apple_abi_scenarios

ROOT = Path(__file__).resolve().parents[1]


def inspect_macho(data):
    assert type(data) is bytes and len(data) >= 312
    header = struct.unpack_from("<8I", data)
    assert header[:5] == (0xfeedfacf, 0x100000c, 0, 1, 4)
    assert header[6:] == (0, 0), "the full text must remain one linker atom"
    cursor, limit = 32, 32 + header[5]
    commands = {}
    for _ in range(header[4]):
        kind, size = struct.unpack_from("<II", data, cursor)
        assert kind not in commands and size % 8 == 0 and size >= 8 and cursor + size <= limit
        commands[kind] = (cursor, size)
        cursor += size
    assert cursor == limit and set(commands) == {0x19, 2, 0xb, 0x32}
    start, size = commands[0x19]
    segment = struct.unpack_from("<II16sQQQQiiII", data, start)
    assert size == 152 and segment[2] == b"\0" * 16 and segment[3] == 0
    assert segment[7:] == (5, 5, 1, 0)
    section = struct.unpack_from("<16s16sQQIIIIIIII", data, start + 72)
    assert section[:3] == (b"__text" + b"\0" * 10, b"__TEXT" + b"\0" * 10, 0)
    nbytes, at, alignment, reloc_at, nreloc, flags = section[3:9]
    assert nbytes > 0 and nbytes % 4 == 0 and at >= limit and at % (1 << alignment) == 0
    assert flags == 0x80000400 and section[9:] == (0, 0, 0)
    assert segment[4:7] == (nbytes, at, nbytes)
    assert at + nbytes <= len(data)
    sym = struct.unpack_from("<6I", data, commands[2][0])
    _, _, sym_at, nsym, str_at, nstr = sym
    assert sym_at + nsym * 16 == str_at and str_at + nstr == len(data)
    assert nreloc == 0 and reloc_at == 0 or (
        at + nbytes <= reloc_at and reloc_at + nreloc * 8 == sym_at)
    assert at + nbytes <= sym_at
    strings = data[str_at:]
    assert strings[:1] == b"\0"
    symbols, definitions, imports = [], {}, []
    for index in range(nsym):
        name_at, typ, section_id, desc, value = struct.unpack_from("<IBBHQ", data, sym_at + index * 16)
        assert 0 < name_at < nstr and desc == 0
        name = strings[name_at:].split(b"\0", 1)[0].decode("ascii")
        assert name.startswith("_") and len(name) > 1
        name = name[1:]
        symbols.append(name)
        if typ in (0xe, 0xf):
            assert section_id == 1 and 0 <= value < nbytes and value % 4 == 0 and name not in definitions
            definitions[name] = value
        else:
            assert typ == 1 and section_id == 0 and value == 0
            assert name.startswith("hia_apple_rt_") and name not in imports
            imports.append(name)
    dynamic = struct.unpack_from("<20I", data, commands[0xb][0])
    assert dynamic[2] == 0 and dynamic[4] == dynamic[3]
    assert dynamic[6] == dynamic[3] + dynamic[5] and dynamic[7] == len(imports)
    assert sum((dynamic[3], dynamic[5], dynamic[7])) == nsym and not any(dynamic[8:])
    platform = struct.unpack_from("<6I", data, commands[0x32][0])
    assert platform[2:4] in ((1, 11 << 16), (2, 15 << 16)) and platform[4:] == (0, 0)
    relocations, previous = [], nbytes
    for index in range(nreloc):
        offset, attributes = struct.unpack_from("<II", data, reloc_at + index * 8)
        assert offset < previous and offset % 4 == 0 and offset + 4 <= nbytes
        previous = offset
        assert attributes >> 24 == 0x2d
        symbol_index = attributes & 0xffffff
        assert 0 <= symbol_index < nsym and symbols[symbol_index] in imports
        assert data[at + offset:at + offset + 4] == b"\0\0\0\x94"
        relocations.append((offset, symbols[symbol_index]))
    return {"text": data[at:at + nbytes], "text_offset": at,
            "definitions": definitions, "imports": imports,
            "relocations": relocations, "platform": platform[2]}


class AppleEmulator(A64Emulator):
    def __init__(self, data):
        layout = inspect_macho(data)
        self.entries = {n: self.BASE + p for n, p in layout["definitions"].items()}
        self.stub_names = {self.IMPORTS + i * 16: n.removeprefix("hia_apple_rt_")
                           for i, n in enumerate(layout["imports"])}
        targets = {"hia_apple_rt_" + n: p for p, n in self.stub_names.items()}
        text = bytearray(layout["text"])
        for offset, name in layout["relocations"]:
            displacement = targets[name] - (self.BASE + offset)
            assert displacement % 4 == 0 and -(1 << 27) <= displacement < 1 << 27
            struct.pack_into("<I", text, offset, 0x94000000 | ((displacement >> 2) & 0x3ffffff))
        self.uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.uc.mem_map(self.BASE, (len(text) + 4095) & -4096)
        self.uc.mem_write(self.BASE, bytes(text))
        self.uc.mem_map(self.IMPORTS, 4096)
        for address in self.stub_names:
            self.uc.mem_write(address, struct.pack("<I", 0xd65f03c0))
        self.uc.mem_map(self.HEAP, 4 * 1024 * 1024)
        self.uc.mem_map(self.STACK, self.STACK_BYTES)
        self.uc.mem_map(self.STOP, 4096)
        self.uc.hook_add(UC_HOOK_CODE, self._runtime, begin=self.IMPORTS, end=self.IMPORTS + 4095)

    def call(self, name, arguments, types, result_type, *, failure=None):
        assert name in self.entries and len(arguments) == len(types)
        self.events, self.active, self.cursor = [], {}, self.HEAP
        self.allocations = self.releases = self.denied = self.attempts = 0
        self.aborted, self.fail_alloc_on, self.max_allocation = False, failure, 4096
        # Independently pack natural-width scalar slots. The next page is
        # unmapped; a last-byte load must not read the caller's padding guard.
        stack_bytes = bytearray()
        for value, typ in zip(arguments[8:], types[8:]):
            width = 1 if typ == "bool" else 8 if typ.endswith("size") else int(typ[1:]) // 8
            while len(stack_bytes) % width:
                stack_bytes.append(0xa7)
            stack_bytes.extend((int(value) & ((1 << (width * 8)) - 1)).to_bytes(width, "little"))
        size = (len(stack_bytes) + 15) // 16 * 16
        sp = self.STACK + self.STACK_BYTES - size
        if size:
            self.uc.mem_write(sp, bytes(stack_bytes) + b"\xa7" * (size - len(stack_bytes)))
        for index in range(31):
            self.uc.reg_write(self.reg(index), 0x1234000000000000 | index)
        saved = {i: self.uc.reg_read(self.reg(i)) for i in range(18, 30)}
        for index, value in enumerate(arguments[:8]):
            self.uc.reg_write(self.reg(index), int(value) & ((1 << 64) - 1))
        self.uc.reg_write(reg.UC_ARM64_REG_SP, sp)
        self.uc.reg_write(self.reg(30), self.STOP)
        self.uc.emu_start(self.entries[name], self.STOP, timeout=2000000, count=3000000)
        if self.aborted:
            raise EmulatedAbort(name)
        assert self.uc.reg_read(reg.UC_ARM64_REG_PC) == self.STOP, "instruction bound exhausted"
        assert self.uc.reg_read(reg.UC_ARM64_REG_SP) == sp
        assert all(self.uc.reg_read(self.reg(i)) == v for i, v in saved.items())
        raw = self.uc.reg_read(self.reg(0))
        if result_type == "bool":
            return bool(raw & 1)
        bits = 64 if result_type.endswith("size") else int(result_type[1:])
        raw &= (1 << bits) - 1
        return raw - (1 << bits) if result_type.startswith("i") and raw >> (bits - 1) else raw


class AppleDirectControls(unittest.TestCase):
    def test_narrow_loads_have_exact_isa_width_and_no_platform_register(self):
        code = _AppleCode()
        for width in (1, 2, 4, 8):
            code.load_scalar("x9", "x29", 17, width)
        text, _ = code.finalize()
        decoded = list(Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN).disasm(text, 0))
        self.assertEqual([x.mnemonic for x in decoded], ["add", "ldrb", "add", "ldrh", "add", "ldr", "add", "ldr"])
        self.assertEqual([x.op_str.split(",")[0] for x in decoded[1::2]], ["w9", "w9", "w9", "x9"])
        self.assertFalse(any("x18" in x.op_str for x in decoded))

    def test_internal_calls_and_external_relocations_have_distinct_exact_contracts(self):
        code = struct.pack("<4I", 0x94000000, 0x94000000, 0xd65f03c0, 0xd65f03c0)
        symbols = [{"name": "entry", "offset": 0, "size": 12, "global": True},
                   {"name": "private", "offset": 12, "size": 4, "global": False}]
        relocs = [{"offset": 0, "symbol": "private", "type": 2, "addend": 0},
                  {"offset": 4, "symbol": "hia_apple_rt_abort", "type": 2, "addend": 0}]
        text, obj = write_macho_object(code, symbols, relocs, target="aarch64-apple-darwin")
        layout = inspect_macho(obj)
        self.assertEqual(layout["text"], text)
        self.assertEqual(struct.unpack_from("<I", text)[0], 0x94000003)
        self.assertEqual(layout["relocations"], [(4, "hia_apple_rt_abort")])
        for change in ({"type": 283}, {"addend": 4}, {"offset": True}, {"offset": 1}):
            with self.subTest(change=change), self.assertRaises(AppleMachineObjectRejected):
                write_macho_object(code, symbols, [{**relocs[0], **change}], target="aarch64-apple-darwin")
        with self.assertRaises(AppleMachineObjectRejected):
            write_macho_object(code, symbols, relocs + [relocs[0]], target="aarch64-apple-darwin")
        with self.assertRaises(AppleMachineObjectRejected):
            write_macho_object(code, symbols, [], target="aarch64-apple-ios-simulator")

    def test_platform_metadata_changes_without_relabeling_linux_or_business_text(self):
        item = apple_abi_scenarios()[1]
        checked = verify_program(item["document"])
        mac = emit_program_apple_aarch64_direct(checked, target="aarch64-apple-darwin")
        ios = emit_program_apple_aarch64_direct(checked, target="aarch64-apple-ios")
        self.assertEqual(mac.text_bytes, ios.text_bytes)
        self.assertEqual(mac.core_sha256, ios.core_sha256)
        self.assertEqual(inspect_macho(mac.object_bytes)["platform"], 1)
        self.assertEqual(inspect_macho(ios.object_bytes)["platform"], 2)
        self.assertNotEqual(mac.sha256, ios.sha256)
        self.assertEqual(mac.sha256, sha256(mac.object_bytes).hexdigest())
        for kwargs in ({"target": "aarch64-unknown-linux-gnu"},
                       {"target": "arm64e-apple-ios"},
                       {"target": "aarch64-apple-ios", "machine_plan": {}},
                       {"target": "aarch64-apple-ios", "foreign_buffer_exports": []}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                emit_program_apple_aarch64_direct(checked, **kwargs)

    def test_packed_stack_layout_has_independently_fixed_offsets(self):
        self.assertEqual(scalar_stack_layout(["u64"] * 8 + ["u64", "u32", "u16", "u8", "u8"]),
                         ((0, 8), (8, 4), (12, 2), (14, 1), (15, 1)))
        self.assertEqual(scalar_stack_layout(["u64"] * 8 + ["u8", "u8", "u64", "i16", "bool"]),
                         ((0, 1), (1, 1), (8, 8), (16, 2), (18, 1)))

    def test_same_36_scenarios_execute_through_independent_macho_relocation(self):
        returns = traps = 0
        for scenario in scenarios():
            if scenario["expected_returncode"] not in (0, 134):
                continue  # Deliberate observer negatives are native-C checks.
            checked = verify_program(scenario["document"])
            image = emit_program_apple_aarch64_direct(checked, target="aarch64-apple-darwin")
            emulator = AppleEmulator(image.object_bytes)
            functions = {f["name"]: f for f in scenario["document"]["functions"]}
            for row in scenario["rows"]:
                function = functions[row["name"]]
                args = (row["name"], row["arguments"], [p["type"] for p in function["params"]],
                        function["returns"][0])
                with self.subTest(scenario=scenario["name"], name=row["name"], arguments=row["arguments"]):
                    if row.get("trap"):
                        with self.assertRaises(EmulatedAbort):
                            emulator.call(*args, failure=row.get("failure"))
                        traps += 1
                    else:
                        self.assertEqual(emulator.call(*args, failure=row.get("failure")), row["expected"])
                        self.assertFalse(emulator.active)
                        returns += 1
        self.assertEqual((returns, traps), (447, 25))

    def test_old_wide_stack_load_really_crosses_an_unmapped_guard(self):
        scenario = apple_abi_scenarios()[1]
        image = emit_program_apple_aarch64_direct(verify_program(scenario["document"]),
                                                   target="aarch64-apple-darwin")
        layout = inspect_macho(image.object_bytes)
        modified = bytearray(image.object_bytes)
        changed = 0
        for offset in range(0, len(layout["text"]), 4):
            at = layout["text_offset"] + offset
            if struct.unpack_from("<I", modified, at)[0] == 0x39400209:
                struct.pack_into("<I", modified, at, 0xf9400209)
                changed += 1
        self.assertGreater(changed, 0)
        functions = scenario["document"]["functions"]
        row = scenario["rows"][0]
        with self.assertRaises(UcError):
            AppleEmulator(bytes(modified)).call(row["name"], row["arguments"],
                [p["type"] for p in functions[0]["params"]], functions[0]["returns"][0])

    def test_fresh_emission_has_no_external_compiler_or_alternate_backend(self):
        script = r'''
import builtins,json,subprocess,sys
original=builtins.__import__
def admitted(name,*a,**kw):
    if any(x in name for x in ("llvm","hia_program_native","hia_machine_x64")):
        raise AssertionError("forbidden alternate backend: "+name)
    return original(name,*a,**kw)
builtins.__import__=admitted
def rejected(*a,**kw): raise AssertionError("external process during direct object emission")
subprocess.Popen=rejected
from hepta.hia_program import verify_program
from hepta.hia_program_apple_aarch64_direct import emit_program_apple_aarch64_direct
v=emit_program_apple_aarch64_direct(verify_program(json.loads(sys.argv[1])),target="aarch64-apple-ios")
assert not any("llvm" in m for m in sys.modules)
print(v.sha256)
'''
        document = apple_abi_scenarios()[0]["document"]
        result = subprocess.run([sys.executable, "-B", "-c", script, json.dumps(document)],
                                cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(result.stdout.strip()), 64)


if __name__ == "__main__":
    unittest.main()

