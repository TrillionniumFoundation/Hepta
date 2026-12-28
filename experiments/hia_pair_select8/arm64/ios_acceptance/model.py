"""Closed u32 selector model. No Apple SDK or external Python package required."""
from hashlib import sha256
import json
from pathlib import Path
import struct

KEYS = [bytes([op, order]).hex() for op in range(6) for order in range(2)]
OPS = ("eq", "ne", "lt", "le", "gt", "ge")
TARGET = "arm64-apple-ios16"
PLATFORM = {"iphoneos": 2, "iphonesimulator": 7}
ARM = "experiments/hia_pair_select8/arm64/"
PINS = {
    ARM + "matrix.json": "9a427cc62265a8d61f26ce1d3b238bc786f056e9b522ce54efe4c7684b8843cc",
    ARM + "native12.json": "6eb3727e29041524390cdf63ccbf8c98243b2671d9e178202e246f274e38436b",
    ARM + "reference.json": "237cc4c2539bfe7b6fef859e0ca2bffbaa466dce91856190cfed2ea1ba0bec79",
    "benchmarks/hia_checked_plan/minimum.hepta": "755a2602898569c2a483a1e1832434520118285b6afe16e99a9faeb9a8ee903b",
    "hepta/hia_machine_aarch64_macho.py": "1bb62a114f63f63f8d88701df5119bc0751e43eb371095b5d5ac5447f5690fe5",
}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def inputs(root):
    files = {path: (root / path).read_bytes() for path in PINS}
    require({p: digest(b) for p, b in files.items()} == PINS, "pinned HIA sources or evidence changed")
    return files


def original(base, op, reverse):
    source = base.replace(b"compare.lt", b"compare." + op.encode())
    if reverse:
        source = source.replace(b"select(lt,x,y)", b"select(lt,y,x)")
    params = [{"name": k, "type": "u32"} for k in ("x", "y")]
    selected = ["y", "x"] if reverse else ["x", "y"]
    ops = [{"args": ["x", "y"], "attrs": {}, "op": "compare." + op,
            "out": [{"name": "lt", "type": "bool"}]},
           {"args": ["lt"] + selected, "attrs": {}, "op": "select",
            "out": [{"name": "result", "type": "u32"}]}]
    block = {"id": "start", "ops": ops, "params": params, "term": {"op": "ret", "values": ["result"]}}
    fn = {"blocks": [block], "effects": [], "entry": "start", "name": "calculate",
          "params": params, "returns": ["u32"]}
    core = {"exports": ["calculate"], "functions": [fn], "module": "selectcost",
            "schema": "hepta.hia.program.v9"}
    return source, json.dumps(core, sort_keys=True, separators=(",", ":")).encode()


def core_orders(raw):
    cmp_, select = json.loads(raw)["functions"][0]["blocks"][0]["ops"]
    relation = cmp_["op"].split(".")[1]
    _, a, b = select["args"]
    return "".join("e" if r == 0 else a if {"eq": r == 0, "ne": r != 0,
        "lt": r < 0, "le": r <= 0, "gt": r > 0, "ge": r >= 0}[relation] else b
        for r in (-1, 0, 1))


def machine_orders(text):
    # SUBS WZR,W0,W1 sets Z iff x==y and C iff unsigned x>=y.
    # Other flags are never consumed. W writes zero-extend the selected u32.
    cmp_, csel, ret = struct.unpack("<III", text)
    cond, yes, no = csel >> 12 & 15, csel >> 5 & 31, csel >> 16 & 31
    require(cmp_ == 0x6b01001f and ret == 0xd65f03c0 and {yes, no} == {0, 1}
            and cond in (0, 1, 2, 3, 8, 9)
            and csel == (0x1a800000 | no << 16 | cond << 12 | yes << 5), "unmodeled instruction")
    answer = ""
    for carry, zero in ((False, False), (True, True), (True, False)):
        take = {0: zero, 1: not zero, 2: carry, 3: not carry, 8: carry and not zero,
                9: not carry or zero}[cond]
        answer += "e" if zero else "xy"[yes if take else no]
    return answer


def table(root):
    files = inputs(root)
    matrix, native, reference = [json.loads(files[ARM + name])
                                 for name in ("matrix.json", "native12.json", "reference.json")]
    require(matrix["status"] == native["status"] == "PASS"
            and native["prior_matrix_sha256"] == PINS[ARM + "matrix.json"]
            and sorted(matrix["subjects"]) == sorted(native["subjects"]) == KEYS, "matrix inventory")
    writer = "hepta/hia_machine_aarch64_macho.py"
    namespace = {}
    exec(compile(files[writer], writer, "exec"), namespace)
    rows = {}
    for key in KEYS:
        r, rev = bytes.fromhex(key)
        item, prior = matrix["subjects"][key], native["subjects"][key]
        src, core = original(files["benchmarks/hia_checked_plan/minimum.hepta"], OPS[r], rev)
        text = bytes.fromhex(prior["text"])
        require(digest(src) == item["x64"]["source_sha256"] == prior["assembly_sha256"]
                and digest(core) == item["x64"]["core_sha256"] == prior["core_sha256"]
                and text.hex() == item["a64_text"] == reference[OPS[r] + ":" + str(rev)]
                and machine_orders(text) == core_orders(core), "Core or instruction mismatch " + key)
        obj = namespace["write_macho_object"](text, [
            {"name": "calculate", "offset": 0, "size": 12, "global": True}], [], platform="ios")
        require(digest(obj) == prior["objects"][TARGET] == item["arm_targets"][TARGET]["object"]
                and obj[320:332] == text and obj.count(b"_calculate\0") == 1
                and struct.unpack_from("<6I", obj, 184) == (0x32, 24, 2, 16 << 16, 0, 0),
                "wrong original iPhoneOS object")
        rows[key] = {"source": src, "core": core, "text": text, "device": obj}
    require(len(set(row["text"] for row in rows.values())) == 12, "duplicate text")
    return rows


def variant(row, sdk, symbol):
    # Only the suite uses distinct names. Keep offsets and all code bytes fixed.
    data = bytearray(row["device"])
    if sdk == "iphonesimulator":
        struct.pack_into("<I", data, 192, PLATFORM[sdk])
    require(symbol == "calculate" or symbol in {"pair_" + k for k in KEYS}, "unknown entry")
    return bytes(data).replace(b"_calculate\0", b"_" + symbol.encode() + b"\0")


def validate_object(raw, row, sdk, symbol):
    require(raw == variant(row, sdk, symbol) and struct.unpack_from("<II", raw, 192)
            == (PLATFORM[sdk], 16 << 16) and raw[320:332] == row["text"], "wrong object/platform/entry")


def compare_all(rows, texts):
    require(list(texts) == KEYS, "missing selector")
    oracles = {k: core_orders(r["core"]) for k, r in rows.items()}
    results = {k: machine_orders(texts[k]) for k in KEYS}
    require(oracles == results, "Core / machine diagonal disagreement")
    matches = {k: [i for i in KEYS if oracles[i] == results[k]] for k in KEYS}
    same = sum(map(len, matches.values()))
    require(same == 40, "unexpected cross-comparison result")
    return {"equivalent": same, "refuted": 144 - same, "equivalent_core_keys": matches}


def linked(raw, sdk, symbols):
    """Read a freshly linked, unsigned, single-architecture executable, never load it."""
    def u(fmt, offset):
        return struct.unpack_from("<" + fmt, raw, offset)

    magic, cpu, sub, kind, count, size, _, _ = u("8I", 0)
    require((magic, cpu, sub, kind) == (0xfeedfacf, 0x0100000c, 0, 2), "not arm64 MH_EXECUTE")
    pos, sections, tables, builds = 32, [], [], []
    require(0 < count <= 256 and 32 + size <= len(raw), "bad load commands")
    for _ in range(count):
        cmd, length = u("II", pos)
        require(length >= 8 and length % 8 == 0 and pos + length <= 32 + size, "bad command")
        require(cmd != 0x1d, "unexpected LC_CODE_SIGNATURE")
        if cmd == 0x19:
            seg, va, vs, off, fs, _, perm, n, _ = u("16s4Q4I", pos + 8)
            require(length == 72 + n * 80 and off + fs <= len(raw), "invalid segment")
            for i in range(n):
                section, owner, addr, extent, start = u("16s16sQQI", pos + 72 + i * 80)
                require(seg == owner, "invalid section owner")
                valid = (seg.rstrip(b"\0") == b"__TEXT" and section.rstrip(b"\0") == b"__text"
                         and perm == 5 and va <= addr <= addr + extent <= va + vs
                         and off <= start <= start + extent <= off + fs and addr - va == start - off)
                sections.append((valid, addr, extent, start))
        elif cmd == 2:
            require(length == 24, "bad LC_SYMTAB")
            tables.append(u("4I", pos + 8))
        elif cmd == 0x32:
            require(length >= 24, "bad LC_BUILD_VERSION")
            builds.append(u("II", pos + 8))
        pos += length
    require(pos == 32 + size and len(tables) == 1 and builds == [(PLATFORM[sdk], 16 << 16)],
            "bad link target or symbol tables: " + str(builds))
    base, n, names, capacity = tables[0]
    require(base + 16 * n <= names and names + capacity <= len(raw), "bad symbol extent")
    hits = {}
    for i in range(n):
        name, typ, idx, _, value = u("IBBHQ", base + 16 * i)
        require(name < capacity, "bad string index")
        label = raw[names + name:raw.index(b"\0", names + name, names + capacity)]
        if label != b"_calculate" and not label.startswith(b"_pair_"):
            continue
        symbol = label[1:].decode("ascii")
        require(symbol in symbols and symbol not in hits and typ == 15 and 1 <= idx <= len(sections),
                "bad selector symbol " + symbol)
        valid, addr, extent, start = sections[idx - 1]
        require(valid and value % 4 == 0 and addr <= value <= addr + extent - 12, "bad code extent")
        at = start + value - addr
        require(raw[at:at + 12] == symbols[symbol], "linked selector differs: " + symbol)
        hits[symbol] = at
    require(hits.keys() == symbols.keys(), "missing linked entry")
    return hits


def reject(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise ValueError("negative control accepted by " + f.__name__)


def other_sdk(sdk):
    return "iphonesimulator" if sdk == "iphoneos" else "iphoneos"


def bit_controls(check, raw, offset, *args):
    for bit in range(96):
        changed = bytearray(raw)
        changed[offset + bit // 8] ^= 1 << (bit % 8)
        reject(check, bytes(changed), *args)
    return 96
