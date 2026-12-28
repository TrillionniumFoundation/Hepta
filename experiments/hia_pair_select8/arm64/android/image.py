"""Pinned Android leaves and an independent narrow reader for the linked JNI image."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from, calcsize
import sys

HERE = Path(__file__).resolve().parent
ARM = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_machine_aarch64_elf import write_elf_object

TARGET = "aarch64-linux-android"
LIB = "libhiapair.so"
PACKAGE = "org.hepta.pair"
PREFIX = "Java_org_hepta_pair_PairSmoke_p"
RELATIONS = ("eq", "ne", "lt", "le", "gt", "ge")
KEYS = tuple(bytes((r, d)).hex() for r in range(6) for d in range(2))
MATRIX = "9a427cc62265a8d61f26ce1d3b238bc786f056e9b522ce54efe4c7684b8843cc"
NATIVE = "6eb3727e29041524390cdf63ccbf8c98243b2671d9e178202e246f274e38436b"
REFERENCE = "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79"
BASE = "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, f"{path.name} differs from the recorded input")
    return data


def rename(obj, key):
    before, after = b"\0calculate\0", b"\0hia_p" + key.encode() + b"\0"
    require(key in KEYS and len(before) == len(after) and obj.count(before) == 1, "unexpected export")
    return obj.replace(before, after)


def subjects():
    matrix = json.loads(pinned(ARM / "matrix.json", MATRIX))
    native = json.loads(pinned(ARM / "native12.json", NATIVE))
    reference = json.loads(pinned(ARM / "reference.json", REFERENCE))
    base = pinned(ROOT / "benchmarks/hia_checked_plan/minimum.hepta", BASE)
    require(native["prior_matrix_sha256"] == MATRIX and native["reference_sha256"] == REFERENCE and
            set(native["subjects"]) == set(matrix["subjects"]) == set(KEYS), "inventory mismatch")
    result = {}
    for key in KEYS:
        r, d = bytes.fromhex(key)
        relation = RELATIONS[r]
        row = matrix["subjects"][key]
        prior = native["subjects"][key]
        code = bytes.fromhex(reference[f"{relation}:{d}"])
        expected = row["arm_targets"][TARGET]["object"]
        src = base.replace(b"compare.lt", b"compare." + relation.encode())
        if d:
            src = src.replace(b"select(lt,x,y)", b"select(lt,y,x)")
        require(digest(src) == row["x64"]["source_sha256"] == prior["assembly_sha256"]
                and row["x64"]["core_sha256"] == prior["core_sha256"]
                and row["x64"]["relation"] == relation and row["x64"]["reverse"] is bool(d)
                and code.hex() == row["a64_text"] == prior["text"], "wrong source, Core or code")
        obj = write_elf_object(code, [{"name":"calculate", "offset":0, "size":12, "global":True}], [])
        require(digest(obj) == expected == prior["objects"][TARGET], "wrong original object")
        renamed = rename(obj, key)
        for buf, label in ((obj, "calculate"), (renamed, "hia_p" + key)):
            bound = bind_arm64_scalar_object(buf, label, TARGET)
            require(bound.text == code and bound.binding["object_sha256"] == digest(buf), "bad bound object")
        result[key] = dict(source=src, core=prior["core_sha256"], code=code,
                           original=obj, renamed=renamed, x64=row["x64"])
    require(len({v["code"] for v in result.values()}) == 12, "duplicate literal")
    return result


def glue():
    # An ordinary static JNI call supplies JNIEnv*, jclass, jlong and jlong
    # in X0..X3. Tail branches leave the ART return link and SP intact.
    lines = [".text", ".p2align 2"]
    for key in KEYS:
        name = PREFIX + key
        lines.extend((f".hidden hia_p{key}", f".globl {name}", f".type {name},%function",
                      name + ":", "  mov w0, w2", "  mov w1, w3", f"  b hia_p{key}",
                      f".size {name}, .-{name}"))
    return "\n".join(lines) + '\n.section .note.GNU-stack,"",%progbits\n'


def inspect(data, fixtures):
    """Resolve every dynamic entry and its direct target in the file-backed RX load."""
    require(type(data) is bytes and 64 <= len(data) <= 1 << 20, "invalid shared image size")

    def region(offset, n):
        require(0 <= offset <= len(data)-n and n >= 0, "truncated image")
        return data[offset:offset+n]

    def get(fmt, off):
        region(off, calcsize(fmt))
        return unpack_from(fmt, data, off)

    def string(table, at):
        require(0 <= at < len(table), "invalid string index")
        end = table.find(b"\0", at)
        require(end >= at, "unterminated string")
        return table[at:end].decode("ascii")

    ident, kind, arch, version, entry, ph, sh, flags, hs, ps, pn, ss, sn, names = get("<16sHHIQQQIHHHHHH", 0)
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and (kind,arch,version,entry,flags,hs,ps,ss)
            == (3,183,1,0,0,64,56,64) and 1 <= pn <= 32 and 1 <= sn <= 64 and 0 < names < sn,
            "expected AArch64 shared ELF")
    programs = [get("<IIQQQQQQ", ph+i*ps) for i in range(pn)]
    loads = [p for p in programs if p[0] == 1]
    require(loads and all(p[7] >= 16384 and p[7] & (p[7]-1) == 0 and p[2]%p[7] == p[3]%p[7]
                          and p[5] <= p[6] and p[2]+p[5] <= len(data) and p[1]&3 != 3 for p in loads),
            "load alignment, permissions or size differs")
    require([p[1] for p in programs if p[0] == 0x6474e551] == [6], "expected non-executable stack")
    require(not any(p[0] == 3 for p in programs), "interpreter forbidden")
    execute = [p for p in loads if p[1]&1]
    require(len(execute) == 1 and execute[0][1] == 5, "expected one read-execute load")
    rx = execute[0]
    for p in loads:
        if p != rx:
            require(p[3]+p[6] <= rx[3] or rx[3]+rx[6] <= p[3], "overlapping code load")
    sections = [get("<IIQQQQIIQQ", sh+i*ss) for i in range(sn)]
    content = lambda row: region(row[4], row[5])
    shstr = content(sections[names])
    named = {string(shstr, section[0]):section for section in sections}
    require(len(named) == sn and {".text",".symtab",".strtab",".dynsym",".dynstr",".dynamic"} <= set(named),
            "missing or duplicate sections")
    text = named[".text"]
    require([s for s in sections if s[2]&4] == [text] and text[1:3] == (1,6)
            and text[3:6] == (rx[3],rx[2],rx[5]) and rx[6] == rx[5],
            "text differs from executable load")
    require(not any(s[1] in (4,9,19) and s[5] for s in sections), "unexpected relocation table")
    dynamic = named[".dynamic"]
    require([p[2:4] for p in programs if p[0] == 2] == [(dynamic[4],dynamic[3])]
            and dynamic[5]%16 == 0 and dynamic[5] <= 4096, "unexpected dynamic table")
    tags = [get("<QQ", dynamic[4]+i) for i in range(0,dynamic[5],16)]
    require(tags and tags[-1] == (0,0) and len(dict(tags)) == len(tags)
            and all(tag in {0,4,5,6,10,11,14,30,0x6ffffef5,0x6ffffffb} for tag,_ in tags),
            "unexpected dependency, relocation or initializer")
    dyn = dict(tags)
    require(dyn.get(5) == named[".dynstr"][3] and dyn.get(6) == named[".dynsym"][3] and
            dyn.get(10) == named[".dynstr"][5] and dyn.get(11) == 24 and not (dyn.get(30,0)&4)
            and string(content(named[".dynstr"]),dyn.get(14,-1)) == LIB, "dynamic names or flags differ")

    def symbols(label, strings):
        section = named[label]
        require(section[9] == 24 and section[5] % 24 == 0 and section[5] <= 24576
                and section[6] < len(sections) and sections[section[6]] == named[strings], "incorrect symbol table")
        names = content(named[strings])
        found = {}
        for index in range(24,section[5],24):
            name, info, visibility, sec, address, size = get("<IBBHQQ", section[4]+index)
            if label == ".symtab" and info & 15 != 2:
                continue
            key = string(names,name)
            require(key not in found and sec < len(sections) and sections[sec] == text and size == 12
                    and address%4 == 0 and rx[3] <= address <= rx[3]+rx[5]-size,
                    "unexpected function symbol")
            if label == ".dynsym":
                require(info == 18 and visibility == 0, "unexpected dynamic binding")
            found[key] = address
        return found

    public, all_symbols = symbols(".dynsym",".dynstr"), symbols(".symtab",".strtab")
    require(set(public) == {PREFIX+k for k in KEYS}
            and set(all_symbols) == set(public) | {"hia_p"+k for k in KEYS}
            and all(all_symbols[name] == pos for name,pos in public.items()), "incorrect JNI exports")
    locations = sorted(all_symbols.values())
    require(all(a+12 <= b for a,b in zip(locations,locations[1:])), "overlapping function bodies")
    result = {}
    for key in KEYS:
        start, target = public[PREFIX+key], all_symbols["hia_p"+key]
        offset, leaf = (rx[2]+x-rx[3] for x in (start,target))
        first, second, jump = get("<III",offset)
        disp = jump & 0x3ffffff
        if disp & 0x2000000:
            disp -= 0x4000000
        require((first,second) == (0x2a0203e0,0x2a0303e1) and jump>>26 == 5
                and start+8+disp*4 == target, "JNI argument transfer or branch differs")
        require(region(leaf,12) == fixtures[key]["code"], "wrong linked HIA literal")
        result[key] = {"entry":start, "target":target, "entry_offset":offset, "leaf_offset":leaf}
    return {"sha256":digest(data), "bytes":len(data), "load_alignment":min(p[7] for p in loads),
            "rx_offset":rx[2], "rx_address":rx[3], "rx_size":rx[5], "subjects":result}
