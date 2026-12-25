"""Rebind the checked ARM64 Android fixture and its new x86-64 sibling."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "hia_context_comparison"
sys.path.insert(0, str(PRIOR))
from portable_jni import check_image

HEPTA = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
MOBILE = "32ad41b177bc69f0af9c615d0672d1c3e6716c55fabe0a54117f7fa5fd4eedd2"
ANDROID = "8a9349835b01cc91c8b869cb827937b20f94b752887a1b403e4a0dc43b94ee12"
ARM_APK = "5ad8fcf1ea819d1cb0a776da1bcbcba1740668e59fa7bcc40d428239e1fb0596"
ARM_AAR = "8ad885189cc152cebbb094aaf951846bbd0e9a4def1dffb98a38cafc7f0a30f5"
APK = "HIA-ScalarCheck-dual-unsigned.apk"
AAR = "hia-scalars-dual.aar"
IMAGE = "/libhia_scalars.so"
ABIS = {"arm64-v8a": "arm.so", "x86_64": "x86.so"}


def digest(raw):
    return sha256(raw).hexdigest()


def require(flag, what):
    if not flag:
        raise ValueError(what)


def read(path, expected):
    require(digest(path.read_bytes()) == expected, "input identity")
    with ZipFile(path) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "duplicate ZIP member")
        return {n: z.read(n) for n in z.namelist()}


def symbols(raw, kind):
    # Android shared objects have NOBITS sections. Keep Safe Core's
    # narrower file profile unmodified and inspect only these pinned tables.
    start = struct.unpack_from("<Q", raw, 40)[0]
    stride, count = struct.unpack_from("<HH", raw, 58)
    require(stride == 64 and start+count*stride <= len(raw), "section extent")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, start + i*stride) for i in range(count)]
    section, = [s for s in sections if s[1] == kind]
    table = sections[section[6]]
    require(section[9] == 24 and section[5] % 24 == 0 and table[1] == 3, "symbol table")
    names = raw[table[4]:table[4]+table[5]]
    for pos in range(section[4], section[4]+section[5], 24):
        key, info, _, index, value, size = struct.unpack_from("<IBBHQQ", raw, pos)
        require(key < len(names) and b"\0" in names[key:], "string table")
        yield dict(name=names[key:].split(b"\0",1)[0].decode("ascii"),
                   info=info, shndx=index, value=value, size=size)


def check_text(source, inputs, so):
    sys.path.insert(0, str(source))
    from hepta.hia_safe_core_elf import _ELF
    meta = json.loads(inputs["inputs.json"])
    require(meta["hepta"] == HEPTA and meta["driver"] == digest((HERE / "prepare_inputs.py").read_bytes()),
            "input driver")
    require({k: digest(v) for k, v in inputs.items() if k != "inputs.json"} == meta["source_files"],
            "input manifest")
    rows = meta["rows"]
    require(len(rows) == 11 and sum(row["cases"] for row in rows) == 868, "case count")
    ph = struct.unpack_from("<Q", so, 32)[0]
    size, count = struct.unpack_from("<HH", so, 54)
    loads = [struct.unpack_from("<IIQQQQQQ", so, ph + i*size) for i in range(count)]
    rx, = [p for p in loads if p[:2] == (1,5)]
    jni = {row["jni"] for row in rows}
    public = [s for s in symbols(so, 11) if s["shndx"]]
    require(len(public) == len(jni) and {s["name"] for s in public if s["info"] == 18} == jni,
            "dynamic export set")
    bodies, spans = {}, []
    for i, row in enumerate(rows):
        raw = inputs[f"f{i}.o"]
        require(digest(raw) == row["object"], "object")
        obj = _ELF(raw, 1)
        text = obj.section(".text")["data"]
        require(len(text) == row["bytes"] and digest(text) == row["text"], "text")
        require(not any(s["type"] in (4,9) and s["size"] for s in obj.sections), "relocation")
        name = row["symbol"]
        sym, = [s for s in symbols(so, 2) if s["name"] == name]
        exp, = [s for s in obj.symbols(".symtab") if s["name"] == name]
        require(exp["value"] == row["export_offset"] and sym["info"] == 2 and
                sym["size"] == exp["size"] == len(text)-exp["value"], "extent")
        at = sym["value"] - rx[3] + rx[2] - exp["value"]
        require(rx[2] <= at and at + len(text) <= rx[2] + rx[5] and so[at:at+len(text)] == text
                and so.count(text) == 1, "complete RX text mismatch")
        bodies[name] = text[exp["value"]:]
        spans.append({**row, "rx_offset": at})
    order = sorted(spans, key=lambda r:r["rx_offset"])
    require(all(a["rx_offset"] + a["bytes"] <= b["rx_offset"] for a,b in zip(order,order[1:])), "overlap")
    with TemporaryDirectory() as work:
        path = Path(work) / "lib.so"
        path.write_bytes(so)
        result = check_image(path, 62, 16384, bodies, jni)
    return {**result, "spans": spans, "text_bytes": sum(r["bytes"] for r in spans)}


def pack(path, files):
    offsets = {}
    with ZipFile(path, "x") as z:
        for name, data in sorted(files.items()):
            item = ZipInfo(name, date_time=(2026,1,1,0,0,0))
            at = z.fp.tell() + 30 + len(name.encode("ascii"))
            alignment = 16384 if name.endswith(".so") else 4
            extra = (-at) % alignment
            if extra:
                if extra < 4:
                    extra += alignment
                item.extra = struct.pack("<HH", 0x4850, extra-4) + bytes(extra-4)
            offsets[name] = at + extra
            z.writestr(item, data)
    raw = path.read_bytes()
    with ZipFile(path) as z:
        for key, data in files.items():
            item = z.getinfo(key)
            pos = item.header_offset + 30 + sum(struct.unpack_from("<HH", raw, item.header_offset + 26))
            require(item.compress_type == 0 and pos == offsets[key] and raw[pos:pos+len(data)] == data
                    and z.read(key) == data, "APK placement")
    return {"sha256": digest(raw), "size": len(raw), "offsets": offsets}



def build(source, original, android, out):
    inputs = read(original, MOBILE)
    images = read(android, ANDROID)
    a = read(PRIOR / "hia-scalars-arm64.aar", ARM_AAR)
    p = read(PRIOR / "HIA-ScalarCheck-arm64-test.apk", ARM_APK)
    require(p["classes.dex"] == images["classes.dex"] == inputs["classes.dex"]
            and a["classes.jar"] == inputs["classes.jar"]
            and p["lib/arm64-v8a"+IMAGE] == a["jni/arm64-v8a"+IMAGE] == images["arm.so"]
            == inputs["arm.so"], "original ARM, DEX and JAR")
    a["jni/x86_64"+IMAGE] = p["lib/x86_64"+IMAGE] = images["x86.so"]
    check = check_text(source, inputs, images["x86.so"])
    out.mkdir(mode=0o700)
    result = {"hepta": HEPTA, "inputs": MOBILE, "android": ANDROID, "x86_64": check,
              "apk": pack(out / APK, p), "aar": pack(out / AAR, a),
              "abis": {abi:digest(images[n]) for abi,n in ABIS.items()},
              "signed": False, "arm64_runtime_tested": False,
              "dex": digest(images["classes.dex"]), "helper":digest(images["helper.zip"]),
              "driver": digest(Path(__file__).read_bytes())}
    (out / "dual.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(result["apk"], result["aar"])


if __name__ == "__main__":
    build(*(Path(p).resolve() for p in sys.argv[1:]))
