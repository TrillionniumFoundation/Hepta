"""Verify the recorded test package and optionally inspect its complete linked ARM64 text."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
BUILD = "26e084d465127d0426bbcb8005d9785af802c11e8a24841cbed48e618451e8f4"
RECEIPT = "ddfd1477a48983b65912a8234d9111eca5ddcb716f407c1214a9702c4d1de421"
LIB = "lib/arm64-v8a/libhia_probe.so"


def pin(data):
    return sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(raw, expected):
    require(raw[:6] == b"\x7fELF\x02\x01" and unpack_from("<HH", raw, 16) == (3, 183), "AArch64 ELF")
    shoff, = unpack_from("<Q", raw, 40)
    width, n = unpack_from("<HH", raw, 58)
    require(width == 64 and 0 < n <= 512 and shoff + n * width <= len(raw), "sections")
    sections = [unpack_from("<IIQQQQIIQQ", raw, shoff + i * width) for i in range(n)]
    symbols, = [s for s in sections if s[1] == 11]
    strings = sections[symbols[6]]
    table = raw[strings[4]:strings[4] + strings[5]]
    require(symbols[9] == 24 and symbols[5] % 24 == 0, "symbol width")
    matches = set()
    for i in range(0, symbols[5], 24):
        name, info, _, ndx, addr, size = unpack_from("<IBBHQQ", raw, symbols[4] + i)
        key = table[name:table.index(b"\0", name)].decode()
        if key not in expected:
            continue
        section = sections[ndx]
        require(key not in matches and info == 18 and section[2] & 7 == 6
                and section[3] <= addr and addr + size <= section[3] + section[5], "function section")
        offset = section[4] + addr - section[3]
        require(size == expected[key]["bytes"] and pin(raw[offset:offset + size]) == expected[key]["sha256"], key)
        matches.add(key)
    require(matches == set(expected), "missing functions")


def audit(apk):
    br, rr = ((HERE / name).read_bytes() for name in ("build.json", "receipt.json"))
    require((pin(br), pin(rr)) == (BUILD, RECEIPT), "receipt drift")
    build, receipt = json.loads(br), json.loads(rr)
    for name, expected in build["sources"].items():
        require(pin((HERE / name).read_bytes()) == expected, name)
    source = json.loads((HERE.parent / "hia_scan_mobile/build.json").read_bytes())["android"]["receipts"]
    expected = {r["name"]: r for item in source.values() for r in item["functions"]}
    require(len(expected) == 18 and all(build["objects"][k + ".o"] == item["object_sha256"]
            for k, item in source.items()), "object mismatch")
    require(receipt["apk_sha256"] == build["apk_sha256"] and build["signature_schemes_verified"] == [2, 3]
            and not build["replacement_allowed"] and not build["requests_permissions"]
            and build["signing_key_removed"] and set(receipt["members"]) == {LIB, "classes.dex"}
            and all(build["apk_members"][k] == v for k, v in receipt["members"].items()), "packaging")
    require(receipt["status"] == "PASS" and receipt["abi"] == "arm64-v8a" and receipt["api"] == 36
            and receipt["package_removed"] and receipt["temporary_files_removed"]
            and len(receipt["rounds"]) == 2, "installation or cleanup")
    for trial, row in enumerate(receipt["rounds"], 1):
        observed = (HERE / ("trial-%d.txt" % trial)).read_bytes()
        require(row["result_sha256"] == pin(observed) and row["trial"] == trial
                and row["checks"] == 4 * len(expected) * 13 == 936
                and observed.decode().splitlines() == ["INSTRUMENTATION_RESULT: verified=round-%d-checks-936" % trial,
                                                         "INSTRUMENTATION_CODE: -1"], "instrumentation")
    if apk:
        blob = apk.read_bytes()
        require(len(blob) == build["apk_bytes"] and pin(blob) == build["apk_sha256"], "APK identity")
        with ZipFile(BytesIO(blob)) as z:
            require(len(set(z.namelist())) == len(z.namelist())
                    and {n: pin(z.read(n)) for n in z.namelist()} == build["apk_members"], "APK contents")
            inspect(z.read(LIB), expected)
        print("All 18 ELF functions in the installed APK match their HIA object text.")
    print("Two instrumentation processes, 1,872 native observations and cleanup verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path)
    audit(parser.parse_args().apk)
