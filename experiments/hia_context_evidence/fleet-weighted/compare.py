"""Check fixed-subject JSON receipts. Group repetitions without counting devices."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
LINUX = "a3c9104181b7be1b1374a8ebfd31a1af35cff37baa5852b55d852bacdc687ac7"
MAC = "7892840b3583e27c49017e0f292952a71297a9ba98710a8b85990daaebe1666a"


def require(ok):
    if not ok:
        raise ValueError("receipt or reference mismatch")


def tool(path, pin):
    require(sha256(path.read_bytes()).hexdigest() == pin)
    return runpy.run_path(str(path))


def unique(pairs):
    require(len(dict(pairs)) == len(pairs))
    return dict(pairs)


def encode(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def version(s):
    require(re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", s))
    return s


def check(raws):
    linux = tool(HERE / "replay_linux.py", LINUX)
    mac = tool(HERE.parent / "weighted-macos" / "native_macos.py", MAC)
    groups = {linux["TARGET"]: [], mac["TARGET"]: []}
    for k in ("SOURCE", "CORE", "ZIP", "PACKED"):
        require(linux[k] == mac[k])
    standard = linux["trials"](lambda x, g, b, c: (x*g+b-c) & (2**64-1))
    for raw in raws:
        require(len(raw) < 8192)
        r = json.loads(raw, object_pairs_hook=unique)
        target, e = r["target"], r["execution"]
        expected = dict(standard, python=version(e["python"]))
        base = dict(source_sha256=mac["SOURCE"], core_sha256=mac["CORE"],
                    expected_rows_sha256=mac["PACKED"], verified_zip_sha256=mac["ZIP"],
                    target=target, ok=True, native_execution=True, execution=expected)
        if target == mac["TARGET"]:
            base.update(schema="hia.weighted.macos-native.v1", text_bytes=164,
                        text_sha256=mac["TEXT"], object_sha256=mac["OBJ"])
            n, off, exe = e["executable_bytes"], e["entry_file_offset"], e["executable_sha256"]
            require(type(n) is type(off) is int and 0 < off <= n-164 and off % 4 == 0
                    and re.fullmatch("[0-9a-f]{64}", exe))
            expected.update(apple_clang=version(e["apple_clang"]), macos=version(e["macos"]),
                            link_args=mac["LINK"], linker_stderr_bytes=0, entry_file_offset=off,
                            executable_bytes=n, executable_sha256=exe, rx_text_verified=True,
                            caller_sha256=sha256(mac["CALLER"]).hexdigest(),
                            live_before_after_sha256=mac["TEXT"])
        else:
            require(target == linux["TARGET"] and type(e["unmapped_after_dlclose"]) is bool)
            base.update(schema="hia.weighted.linux-fixed.v1", text_sha256=linux["TEXT"],
                        object_sha256=linux["OBJECT"], shared_sha256=linux["SHARED"],
                        linked_rx_sha256=linux["RX"])
            expected.update(runtime_pages=linux["PAGES"], sealed=True, resolved_import="abort",
                            verified_before_after=True, unmapped_after_dlclose=e["unmapped_after_dlclose"])
        require(encode(r) == encode(base))
        groups[target].append(sha256(encode(r)).hexdigest())
    require(all(groups.values()))
    count = sum(map(len, groups.values()))
    return dict(schema="hia.weighted.fleet-comparison.v1", ok=True, **standard,
                verified_zip_sha256=linux["ZIP"], source_sha256=linux["SOURCE"],
                core_sha256=linux["CORE"], linux_runner_sha256=LINUX, mac_runner_sha256=MAC,
                canonical_receipts={k: sorted(v) for k, v in groups.items()},
                receipt_count=count, distinct_receipt_contents=len(set().union(*groups.values())),
                receipts_by_target={k: len(v) for k,v in groups.items()},
                matched_across_receipts=count*standard["matched"], extra_control_calls=count*2,
                distinct_devices_verified=False, network_test=False)


# File identity and multiplicity, without hardware or account identifiers.
SLOTS = [("linux-1", "e7b73d80f3f33e2820bc50c51c01158cbec60783a3600a64f6c0716206afd262"),
         ("linux-2", "e7b73d80f3f33e2820bc50c51c01158cbec60783a3600a64f6c0716206afd262"),
         ("linux-3", "5525d8c2cda6a8e56dce2806f93d4e045da7f9591e0b0fe6975a24f575b64082"),
         ("linux-4", "5525d8c2cda6a8e56dce2806f93d4e045da7f9591e0b0fe6975a24f575b64082"),
         ("linux-5", "5525d8c2cda6a8e56dce2806f93d4e045da7f9591e0b0fe6975a24f575b64082"),
         ("macos-1", "70181cdea6fca144efb5d90455d4c91e30ec105eb46743cc9131175115257117"),
         ("macos-2", "70181cdea6fca144efb5d90455d4c91e30ec105eb46743cc9131175115257117")]


def observed():
    files = HERE / "receipts"
    require({p.stem for p in files.glob("*.json")} == {k for k,_ in SLOTS})
    raws = []
    for slot, pin in SLOTS:
        raw = (files / (slot+".json")).read_bytes()
        require(sha256(raw).hexdigest() == pin)
        if slot == "macos-1":
            require(raw == (HERE.parent / "weighted-macos" / "observed.json").read_bytes())
        raws.append(raw)
    return dict(check(raws), configured_slots=len(raws), includes_prior_mac_receipt_once=True)


if __name__ == "__main__":
    try:
        def read(path):
            with open(path, "rb") as f:
                return f.read(8192)
        result = check(read(p) for p in sys.argv[1:]) if sys.argv[1:] else observed()
        print(json.dumps(result, sort_keys=True, indent=2))
    except (ValueError, KeyError, TypeError, OSError, OverflowError, RecursionError):
        print(json.dumps({"ok": False, "error": "expected matching Linux and Mac native receipts"}))
        sys.exit(1)
