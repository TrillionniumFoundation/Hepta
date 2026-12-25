"""Static consistency of recorded observations. This does not run ART or Wine."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "hia_context_comparison/evidence"


def load(name):
    return json.loads((HERE/"evidence"/(name+".json")).read_bytes())


def need(check, label):
    if not check:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    info, builds = load("runs"), load("primitive-build")
    android = info["android"]
    dual, replay = load("dual"), load("replay")
    cold, win = info["cold"], info["win64"]
    for name,code in (("dual_android.py", dual), ("primitive_replay.py",replay)):
        need(digest(HERE/name) == code["driver"], name)
    for key,h in replay["references"].items():
        need(digest(PREVIOUS/(key+".json")) == h, key)
    need(cold["sha256"] == builds["cold"] and cold["generation_sha256"] == [builds["compiler"]]*3
         and cold["commit"] == replay["commit"] and cold["checks_passed"] == cold["checks_total"] == 11
         and cold["nested_checks_total"] == cold["nested_checks_passed"] == 5173, "cold observations")
    for name,key in (("hia-assembly-to-json","syntax"),("hia-import-primitive-elf","import")):
        need(builds["executables"][name]["sha256"] == replay["entries"][key], name)
    rows = replay["rows"]
    need(len({r["path"] for r in rows}) == len(rows) == 392, "census")
    need(Counter(r["group"] for r in rows) == replay["counts"] ==
         {"direct":353,"native-import":24,"refused":14,"new-source":1}, "group counts")
    need(Counter(r["remaining"] for r in rows if r["group"]=="refused") == replay["remaining"]
         and sum(r.get("import_matches_old_object",False) for r in rows) ==
         replay["import_same_bytes"] == 35, "import groups")
    raw = json.loads((PREVIOUS/"shared-raw.json").read_bytes())
    prior = {r["path"]:r for r in raw["rows"]}
    cmp = json.loads((PREVIOUS/"shared-census.json").read_bytes())["rows"]
    for r in rows:
        path = r["path"]
        if r["group"]=="new-source":
            need(r["artifact"] == builds["images"]["primitive_import"] and path not in prior, "added source")
            continue
        old = prior[path]
        need(old["input_sha256"] == r["input"] and old["profile"] == r["original_profile"] and
             r["direct_exit"] == old.get("exit",0), "source profile")
        if r["group"]=="direct":
            need(r["artifact"] == old["sha256"], "direct")
        if r.get("import_matches_old_object"):
            need(r["artifact"] == cmp[path]["sha256"] and r["import_exit"] == 0, "import")
    apk = HERE/"HIA-ScalarCheck-dual-test.apk"
    aar = HERE/"hia-scalars-dual.aar"
    need(digest(apk) == android["sha256"] and digest(aar) == dual["aar"]["sha256"], "package hashes")
    raw = apk.read_bytes()
    with ZipFile(apk) as z, ZipFile(aar) as a:
        need(len(z.namelist()) == 4 and set(z.namelist()) == set(dual["apk"]["offsets"]), "APK contents")
        need(sha256(z.read("classes.dex")).hexdigest()==dual["dex"],"DEX")
        for abi, expected in dual["abis"].items():
            entry = f"lib/{abi}/libhia_scalars.so"
            item = z.getinfo(entry)
            pos = item.header_offset+30+sum(struct.unpack_from("<HH",raw,item.header_offset+26))
            lib = z.read(entry)
            need(sha256(lib).hexdigest()==expected and lib == a.read("jni"+entry[3:])
                 and raw[pos:pos+len(lib)]==lib and pos % 16384 == 0 and not item.compress_type, "ABI")
            if abi=="x86_64":
                need(pos==android["library_file_offset"] and expected==dual["x86_64"]["sha256"], "loaded image")
                for r in dual[abi]["spans"]:
                    at = r["rx_offset"]
                    need(sha256(lib[at:at+r["bytes"]]).hexdigest() == r["text"], "linked HIA text")
    need(sum(r["cases"] for r in dual["x86_64"]["spans"]) == info["unique_vectors"] == 868, "case count")
    need(android["transcript"].count("HIA_ART 868 868 37 4096 x86_64 Dalvik RX 98304")==2
         and win["transcript"].count("HIA_WIN64 868 868")==2 and not win["native_windows"]
         and not android["arm64_run"], "platform observations")
    print("Recorded chains consistent. Re-run platform tests to observe a new execution.")


if __name__=="__main__":
    verify()
