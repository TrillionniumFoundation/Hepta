"""Direct AArch64 owned-memory Core in a relocation-free Android ELF object.

The original Linux emitter owns every business instruction, including Linux
memory syscalls. The Android NDK may link the container and independent caller;
it never receives Core or generated C for the business program. This profile
does not itself grant physical-device, installation or recovery qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
import struct

from . import hia_program_aarch64_memory as memory
from . import hia_program_aarch64_native as scalar

TARGET = "aarch64-linux-android26"
PROFILE = "hepta.hia.program.direct-aarch64-android-owned-memory.v1"
BEGIN, END = "__hia_arm_payload_begin", "__hia_arm_payload_end"
NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")
MAX_IMAGE = 64 << 20
IDENT = b"\x7fELF" + bytes((2, 1, 1, 0)) + bytes(8)


def _need(ok, why):
    if not ok:
        raise ValueError("direct Android ELF: " + why)


def _implementation_hash():
    h = sha256(memory._implementation_hash().encode("ascii"))
    h.update(Path(__file__).name.encode("ascii") + b"\0" + Path(__file__).read_bytes())
    return h.hexdigest()


def write_object(text, symbols):
    _need(type(text) is bytes and 0 < len(text) <= 16 << 20 and len(text) % 4 == 0,
          "bounded immutable aligned text required")
    _need(type(symbols) is tuple and 1 <= len(symbols) <= 4094, "symbol inventory")
    seen, spans = set(), []
    for row in symbols:
        _need(type(row) is tuple and len(row) == 4, "symbol record")
        name, at, size, public = row
        _need(type(name) is str and NAME.fullmatch(name) and name not in seen
              and name not in {BEGIN, END, "_start", "main"}
              and type(at) is int and type(size) is int and at >= 0 and size > 0
              and at % 4 == size % 4 == 0 and at + size <= len(text)
              and type(public) is bool, "symbol identity or extent")
        seen.add(name); spans.append((at, at + size))
    spans.sort()
    _need(spans[0][0] == 0 and spans[-1][1] == len(text)
          and all(a[1] == b[0] for a, b in zip(spans, spans[1:])),
          "functions must cover the complete payload without overlap or holes")
    local = sorted((r for r in symbols if not r[3]), key=lambda r: r[0])
    public = sorted((r for r in symbols if r[3]), key=lambda r: r[0])
    _need(bool(public), "at least one public entry")
    names, name_offsets = bytearray(b"\0"), {}
    for name in sorted(seen | {BEGIN, END}):
        name_offsets[name] = len(names); names.extend(name.encode("ascii") + b"\0")
    table = bytearray(24)
    for name, at, size, exported in local + public:
        table.extend(struct.pack("<IBBHQQ", name_offsets[name], 0x12 if exported else 2,
                                 0 if exported else 2, 1, at, size))
    for name, at in ((BEGIN, 0), (END, len(text))):
        table.extend(struct.pack("<IBBHQQ", name_offsets[name], 0x10, 2, 1, at, 0))
    shnames = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    data = bytearray(64); text_at = len(data); data.extend(text)
    data.extend(bytes(-len(data) % 8)); sym_at = len(data); data.extend(table)
    strings_at = len(data); data.extend(names)
    shnames_at = len(data); data.extend(shnames)
    data.extend(bytes(-len(data) % 8)); sections_at = len(data)
    data.extend(bytes(64))
    data.extend(struct.pack("<IIQQQQIIQQ", 1, 1, 6, 0, text_at, len(text), 0, 0, 16, 0))
    data.extend(struct.pack("<IIQQQQIIQQ", 7, 2, 0, 0, sym_at, len(table), 3,
                            len(local) + 1, 8, 24))
    data.extend(struct.pack("<IIQQQQIIQQ", 15, 3, 0, 0, strings_at, len(names), 0, 0, 1, 0))
    data.extend(struct.pack("<IIQQQQIIQQ", 23, 3, 0, 0, shnames_at, len(shnames), 0, 0, 1, 0))
    data.extend(struct.pack("<IIQQQQIIQQ", 33, 1, 0, 0, sections_at, 0, 0, 0, 1, 0))
    data[:64] = struct.pack("<16sHHIQQQIHHHHHH", IDENT, 1, 183, 1, 0, 0, sections_at,
                            0, 64, 0, 0, 64, 6, 4)
    return bytes(data)


def _elf(raw, kind):
    _need(type(raw) is bytes and 64 <= len(raw) <= MAX_IMAGE, "bounded complete ELF required")
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    _need(h[0] == IDENT and h[1:4] == (kind, 183, 1) and h[7] == 0 and h[8] == 64,
          "ELF64 little-endian AArch64 identity")
    ph_at, sh_at, ph_size, ph_count, sh_size, sh_count, name_index = h[5], h[6], *h[9:]
    _need(sh_size == 64 and 1 <= sh_count <= 4096 and name_index < sh_count
          and sh_at >= 64 and sh_at <= len(raw) and sh_count <= (len(raw) - sh_at) // 64,
          "section table bounds")
    if kind == 1:
        _need(h[4] == ph_at == ph_size == ph_count == 0, "relocatable header")
    else:
        _need(ph_size == 56 and 1 <= ph_count <= 4096 and ph_at >= 64
              and ph_at <= len(raw) and ph_count <= (len(raw) - ph_at) // 56, "program table bounds")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, sh_at + 64 * n) for n in range(sh_count)]
    _need(sections[0] == (0,) * 10, "null section")
    for s in sections[1:]:
        _need(s[8] == 0 or (s[8] <= 1 << 30 and s[8] & (s[8] - 1) == 0), "section alignment")
        if s[1] != 8:
            _need(s[4] <= len(raw) and s[5] <= len(raw) - s[4], "section file extent")
    names = sections[name_index]
    _need(names[1] == 3, "section-name string table")
    def string(table, at):
        _need(type(at) is int and 0 <= at < len(table), "string offset")
        end = table.find(b"\0", at); _need(end >= at, "string terminator")
        return table[at:end].decode("ascii")
    section_names = raw[names[4]:names[4] + names[5]]
    named = [(string(section_names, s[0]), s) for s in sections]
    symbol_tables = [(i, s) for i, s in enumerate(sections) if s[1] == 2]
    _need(len(symbol_tables) == 1, "one complete static symbol table is required")
    _, sym = symbol_tables[0]
    _need(sym[9] == 24 and sym[5] % 24 == 0 and 1 <= sym[5] // 24 <= 65536
          and 0 < sym[6] < len(sections) and sections[sym[6]][1] == 3,
          "symbol/string table bounds")
    strings_section = sections[sym[6]]
    strings = raw[strings_section[4]:strings_section[4] + strings_section[5]]
    symbols = []
    for at in range(sym[4], sym[4] + sym[5], 24):
        name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", raw, at)
        symbols.append((string(strings, name), info, other, section, value, size))
    programs = [struct.unpack_from("<IIQQQQQQ", raw, ph_at + 56 * n) for n in range(ph_count)]
    return h, sections, named, symbols, programs


def inspect_object(raw):
    _, sections, named, symbols, _ = _elf(raw, 1)
    _need(len(sections) == 6 and [n for n, _ in named]
          == ["", ".text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack"],
          "closed object section inventory")
    text_section = sections[1]
    text = raw[text_section[4]:text_section[4] + text_section[5]]
    _need(symbols[0] == ("", 0, 0, 0, 0, 0), "null symbol")
    rows, anchors = [], {}
    for name, info, other, section, value, size in symbols[1:]:
        _need(section == 1, "undefined or foreign-section symbol")
        if name in {BEGIN, END}:
            _need(name not in anchors and info == 0x10 and other == 2 and size == 0, "payload anchor")
            anchors[name] = value
        else:
            _need(info in (2, 0x12) and other == (2 if info == 2 else 0), "function binding")
            rows.append((name, value, size, info == 0x12))
    _need(anchors == {BEGIN: 0, END: len(text)}, "complete payload anchors")
    _need(write_object(text, tuple(rows)) == raw, "noncanonical object or incomplete binding")
    return {"text_offset": text_section[4], "text_bytes": len(text), "text_sha256": sha256(text).hexdigest(),
            "symbols": tuple(rows), "exports": tuple(r[0] for r in rows if r[3]),
            "relocations": (), "undefined_symbols": (), "nonexecuting_stack": True}


class _Emitter(memory._Emitter):
    def admit(self):
        super().admit()
        _need(not set(self.exports).intersection({BEGIN, END, "main"}), "reserved Android symbol")

    def render_object(self):
        self.admit()
        for index, fn in enumerate(self.document["functions"]):
            memory._Function(self, fn, index).render()
        for fn in self.document["functions"]:
            if fn["name"] in self.exports:
                self.wrapper(fn)
        self.abort()
        text, symbols = self.c.finalize(), tuple(self.symbols)
        return text, write_object(text, symbols), symbols


@dataclass(frozen=True)
class DirectAArch64AndroidObject:
    object_bytes: bytes
    text_bytes: bytes
    sha256: str
    core_sha256: str
    input_sha256: str
    implementation_sha256: str
    exports: tuple[str, ...]
    symbols: tuple
    function_frames: tuple
    target: str = TARGET
    profile: str = PROFILE


def emit_aarch64_android_object(program, *, target=TARGET):
    from .hia_program import VerifiedProgram, verify_program
    _need(type(target) is str and target == TARGET, "explicit Android arm64 target required")
    _need(isinstance(program, VerifiedProgram), "immutable verified Core required")
    before = _implementation_hash(); checked = verify_program(program)
    _need(checked.canonical_bytes == program.canonical_bytes and checked.input_sha256 == program.input_sha256,
          "verified Core changed")
    emitter = _Emitter(checked.as_dict(), checked.scalar_entrypoints)
    text, raw, symbols = emitter.render_object()
    observed = inspect_object(raw)
    _need(raw[observed["text_offset"]:observed["text_offset"] + observed["text_bytes"]] == text,
          "object lost business instructions")
    _need(_implementation_hash() == before, "emitter or verifier changed")
    return DirectAArch64AndroidObject(raw, text, sha256(raw).hexdigest(), checked.sha256,
        checked.input_sha256, before, emitter.exports, symbols, tuple(emitter.frames))


def validate_final_payload(binary, original, observed=None):
    """Bind unchanged object instructions and every function to the linked PIE."""
    obj = inspect_object(original)
    _, sections, _, symbols, programs = _elf(binary, 3)
    def symbol(name):
        matches = [s for s in symbols if s[0] == name and s[3] not in (0, 0xfff1)]
        _need(len(matches) == 1, "unique final payload symbol " + name)
        return matches[0]
    begin, end = symbol(BEGIN), symbol(END)
    _need(0 < begin[3] < len(sections) and begin[3] == end[3]
          and end[4] - begin[4] == obj["text_bytes"], "full final payload extent")
    sec = sections[begin[3]]
    _need(sec[1] == 1 and sec[2] == 6 and sec[3] <= begin[4]
          and end[4] <= sec[3] + sec[5], "final RX code section")
    offset = sec[4] + begin[4] - sec[3]
    original_text = original[obj["text_offset"]:obj["text_offset"] + obj["text_bytes"]]
    _need(binary[offset:offset + len(original_text)] == original_text, "business instruction changed at link")
    loads = [p for p in programs if p[0] == 1]
    _need(bool(loads) and all(p[1] & 3 != 3 and p[2] <= len(binary) and p[5] <= len(binary) - p[2]
          and p[5] <= p[6] and p[7] >= 16384 and p[7] & (p[7] - 1) == 0
          and p[2] % p[7] == p[3] % p[7] for p in loads), "16 KiB-aligned bounded W^X load segments")
    payload_loads = [p for p in loads if p[3] <= begin[4] and end[4] <= p[3] + p[5]]
    _need(len(payload_loads) == 1 and payload_loads[0][1] == 5
          and payload_loads[0][2] + begin[4] - payload_loads[0][3] == offset,
          "unique complete RX load mapping")
    stacks = [p for p in programs if p[0] == 0x6474e551]
    _need(len(stacks) == 1 and stacks[0][1] == 6, "explicit nonexecuting stack")
    for name, at, size, public in obj["symbols"]:
        actual = symbol(name)
        _need(actual[3] == begin[3] and actual[4] == begin[4] + at and actual[5] == size
              and actual[1] & 15 == 2, "final function extent differs: " + name)
    result = {"payload_bytes": len(original_text), "payload_vaddr": begin[4], "payload_file_offset": offset,
              "payload_sha256": sha256(original_text).hexdigest(), "object_sha256": sha256(original).hexdigest(),
              "final_elf_sha256": sha256(binary).hexdigest(), "no_business_relocations": True,
              "full_business_text_unchanged": True, "all_payload_symbols_bound": True,
              "minimum_load_alignment": min(p[7] for p in loads),
              "public_entry_vaddrs": {name: symbol(name)[4] for name in obj["exports"]},
              "actual_loaded_bytes_verified": False}
    if observed is not None:
        _need(type(observed) is dict and observed.get("machine") == "aarch64"
              and observed.get("payload_bytes") == len(original_text)
              and observed.get("payload_file_offset") == offset
              and observed.get("payload_vaddr") == begin[4] and observed.get("protection") == "r-xp"
              and observed.get("readback_before_entry") is True and observed.get("readback_after_entry") is True,
              "actual mapping metadata")
        _need(observed.get("payload_address") == observed.get("load_bias", -1) + begin[4]
              and observed.get("entry_address") == observed.get("load_bias", -1) + symbol("digest")[4],
              "actual call entry binding")
        _need(bytes.fromhex(observed["payload_before_hex"]) == original_text
              and bytes.fromhex(observed["payload_after_hex"]) == original_text,
              "complete actual payload readback")
        _need(observed.get("cpu_limit_seconds") == [2, 2]
              and observed.get("address_space_limit_bytes") == [256 << 20, 256 << 20]
              and observed.get("core_limit_bytes") == [0, 0], "original child resource limits")
        result["actual_loaded_bytes_verified"] = True
    return result
