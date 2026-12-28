"""Negative controls for the recorded run, with optional private binary checks."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit import manifest, verify
from verify import LIB, linked, need


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("negative fixture accepted")


def controls(apk, inputs):
    build, report, binding = [json.loads((HERE / file).read_bytes())
                              for file in ("build.json", "receipt.json", "binding.json")]
    trials = [(HERE / f"trial-{n}.txt").read_text() for n in (1, 2)]
    verify(build, report, binding, trials)
    reject(verify, build, report, binding, trials[::-1])
    reject(verify, build, report, binding, [trials[0], trials[1].replace(" 200888 ", " 200887 ")])
    for path, replacement in (((0, "requested_permissions"), ["INTERNET"]),
                              ((0, "members", "assets/requests.bin"), "changed"),
                              ((0, "text_sha256"), "other"),
                              ((1, "package_removed"), False),
                              ((1, "staging_removed"), False),
                              ((1, "runs", 0, "warm_ns"), 0),
                              ((2, "image", "core_sha256"), "changed")):
        args = deepcopy([build, report, binding, trials])
        cursor = args
        for key in path[:-1]:
            cursor = cursor[key]
        cursor[path[-1]] = replacement
        reject(verify, *args)
    xml = (HERE / "AndroidManifest.xml").read_bytes()
    for before, after in ((b"<uses-sdk", b"<uses-permission/><uses-sdk"),
                          (b'exported="false"', b'exported="true"'),
                          (b'testOnly="true"', b'testOnly="false"')):
        reject(manifest, xml.replace(before, after))
    print("12 counterexamples rejected")
    need((apk is None) == (inputs is None), "provide APK and input folder together")
    if apk:
        with ZipFile(apk) as z:
            lib = z.read(LIB)
        obj = (inputs / "planner.o").read_bytes()
        linked(lib, obj, binding["image"])
        for i in range(18):
            image = deepcopy(binding["image"])
            image["calls"][i]["symbol"] = "__hia_aarch64_fn_0" if i != 17 else "abort"
            reject(linked, lib, obj, image)
        reject(linked, lib, obj[:-1]+bytes((obj[-1] ^ 1,)), binding["image"])
        print("18 changed branch destinations and a changed object rejected")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("apk", "inputs"):
        p.add_argument("--"+flag, type=Path)
    opts = p.parse_args()
    controls(opts.apk, opts.inputs)
