"""Generate pinned HIA objects and build unsigned iOS acceptance bundles via the selected Xcode."""
import argparse
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import (KEYS, PINS, PLATFORM, bit_controls, compare_all, core_orders, digest,
                   linked, other_sdk, reject, require, table, validate_object, variant)

BUNDLES = KEYS + ["suite"]


def dump(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def entries(bundle):
    return {k: "pair_" + k for k in KEYS} if bundle == "suite" else {bundle: "calculate"}


def binary(work):
    return work / "HIA.app" / "HIA"


def prepare(rows, out, sdk):
    builds = {}
    texts = {"direct": {}, "suite": {}}
    negatives = 0
    for bundle in BUNDLES:
        work = out / bundle
        work.mkdir()
        record = {}
        declarations, cases = [], []
        for key, name in entries(bundle).items():
            row = rows[key]
            if bundle != "suite":
                (work / "source.hepta").write_bytes(row["source"])
                (work / "core.json").write_bytes(row["core"])
            path = work / (name + ".o")
            path.write_bytes(variant(row, sdk, name))
            obj = path.read_bytes()
            validate_object(obj, row, sdk, name)
            reject(validate_object, obj, row, other_sdk(sdk), name)
            negatives += bit_controls(validate_object, obj, 320, row, sdk, name)
            texts["suite" if bundle == "suite" else "direct"][key] = obj[320:332]
            record[key] = {"entry": name, "source_sha256": digest(row["source"]),
                           "core_sha256": digest(row["core"]), "orders": core_orders(row["core"]),
                           "original_iphoneos_sha256": digest(row["device"]),
                           "object_sha256": digest(obj), "text_hex": row["text"].hex()}
            declarations.append("extern uint32_t %s(uint32_t, uint32_t);" % name)
            cases.append('    {"%s", %s, "%s"},' % (key, name, core_orders(row["core"])))
        manifest = work / "manifest.json"
        dump(manifest, {"sdk": sdk, "subjects": record})
        sha = digest(manifest.read_bytes())
        body = ['#define HIA_MANIFEST "%s"' % sha, '#define HIA_SDK "%s"' % sdk]
        body += declarations + ["static const struct Entry cases[] = {"] + cases + ["};", ""]
        (work / "Cases.inc").write_text("\n".join(body), encoding="ascii")
        builds[bundle] = {"manifest_sha256": sha, "objects": record}
    return {"bundles": builds, "object_bit_changes_rejected": negatives,
            "object_wrong_platform_rejected": 24,
            "object_full_domain": {k: compare_all(rows, v) for k, v in texts.items()}}


def info(bundle, sdk):
    return {"CFBundleExecutable": "HIA", "CFBundleName": "HIA " + bundle,
            "CFBundleIdentifier": "org.hepta.selector12.k" + bundle,
            "CFBundleInfoDictionaryVersion": "6.0", "CFBundleVersion": "1",
            "CFBundleShortVersionString": "1.0", "CFBundlePackageType": "APPL",
            "CFBundleSupportedPlatforms": ["iPhoneOS" if sdk == "iphoneos" else "iPhoneSimulator"],
            "UIDeviceFamily": [1, 2], "LSRequiresIPhoneOS": True, "MinimumOSVersion": "16.0",
            "UIRequiredDeviceCapabilities": ["arm64"], "UILaunchScreen": {},
            "UIApplicationSceneManifest": {"UIApplicationSupportsMultipleScenes": False,
                "UISceneConfigurations": {"UIWindowSceneSessionRoleApplication": [
                    {"UISceneConfigurationName": "Default", "UISceneDelegateClassName": "HIAWindow"}]}}}


def inspect_bundles(rows, out, sdk, builds):
    texts = {"direct": {}, "suite": {}}
    negatives = 0
    for bundle in BUNDLES:
        work = out / bundle
        data = binary(work).read_bytes()
        names = entries(bundle)
        expected = {name: rows[k]["text"] for k, name in names.items()}
        offsets = linked(data, sdk, expected)
        reject(linked, data, other_sdk(sdk), expected)
        for key, name in names.items():
            at = offsets[name]
            texts["suite" if bundle == "suite" else "direct"][key] = data[at:at + 12]
            negatives += bit_controls(linked, data, at, sdk, expected)
        builds[bundle].update({"executable_sha256": digest(data), "text_file_offsets": offsets})
    return {"linked_full_domain": {k: compare_all(rows, v) for k, v in texts.items()},
            "linked_bit_changes_rejected": negatives, "linked_wrong_platform_rejected": len(BUNDLES)}


def run(*args, fail=False):
    cmd = list(map(str, args))
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                       env=dict(os.environ, ZERO_AR_DATE="1", LC_ALL="C"))
    if fail:
        message = p.stderr.lower()
        require(p.returncode and "ios" in message and "simulator" in message and "wrong-platform.o" in message,
                "no platform-specific linker failure: " + p.stderr[:1200])
        return p.stderr
    if p.returncode:
        raise RuntimeError(str(cmd) + "\n" + p.stderr[:3000])
    if p.stderr:
        print(p.stderr, file=sys.stderr, end="")
    return p.stdout.strip()


def xcode(rows, out, sdk, builds):
    require(sys.platform == "darwin", "full build needs Xcode on macOS, see --objects-only")
    xcrun = ["/usr/bin/xcrun", "--sdk", sdk]
    sysroot = run(*xcrun, "--show-sdk-path")
    clang = run(*xcrun, "--find", "clang")
    libtool = run(*xcrun, "--find", "libtool")
    target = "arm64-apple-ios16.0" + ("-simulator" if sdk == "iphonesimulator" else "")
    cc = [clang, "-target", target, "-isysroot", sysroot, "-O2", "-fno-lto", "-Wall", "-Wextra"]
    run(*cc, "-fobjc-arc", "-c", HERE / "App.m", "-o", out / "App.o")
    for bundle in BUNDLES:
        work = out / bundle
        exe = binary(work)
        exe.parent.mkdir()
        (exe.parent / "Info.plist").write_bytes(plistlib.dumps(info(bundle, sdk)))
        run(*cc, "-std=c11", "-I", work, "-c", HERE / "Vectors.c", "-o", work / "Vectors.o")
        symbols = list(entries(bundle).values())
        exports = work / "exports.txt"
        exports.write_text("_main\n" + "".join("_" + s + "\n" for s in symbols), encoding="ascii")
        if bundle == "suite":
            artifact = work / "selectors.a"
            run(libtool, "-static", "-o", artifact, *(work / (s + ".o") for s in symbols))
            builds[bundle]["archive_sha256"] = digest(artifact.read_bytes())
        else:
            artifact = work / "calculate.o"
        linker = cc + [out / "App.o", work / "Vectors.o", "-framework", "UIKit",
                       "-framework", "Foundation", "-Xlinker", "-no_adhoc_codesign",
                       "-Xlinker", "-exported_symbols_list", "-Xlinker", exports]
        run(*linker, artifact, "-o", exe)
        if bundle == KEYS[0]:
            wrong = work / "wrong-platform.o"
            wrong.write_bytes(variant(rows[bundle], other_sdk(sdk), "calculate"))
            diagnostic = run(*linker, wrong, "-Wl,-fatal_warnings", "-o", work / "invalid", fail=True)
            (work / "wrong-platform.log").write_text(diagnostic, encoding="utf-8")
            wrong.unlink()
    result = inspect_bundles(rows, out, sdk, builds)
    result.update({"target": target, "sdk_version": run(*xcrun, "--show-sdk-version"),
                   "clang": run(clang, "--version").splitlines()[0], "wrong_platform_link_rejected": True})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parents[3], help="Hepta root")
    parser.add_argument("--output", type=Path, required=True, help="new directory")
    parser.add_argument("--sdk", choices=list(PLATFORM), default="iphoneos")
    parser.add_argument("--objects-only", action="store_true", help="no Apple tooling or app build")
    args = parser.parse_args()
    out = args.output.resolve()
    rows = table(args.root.resolve())
    out.mkdir(parents=True, exist_ok=False)
    result = prepare(rows, out, args.sdk)
    if not args.objects_only:
        result.update(xcode(rows, out, args.sdk, result["bundles"]))
    result.update({"schema": "hia.ios.build.v1", "sdk": args.sdk, "pins": PINS, "status": "PASS",
                   "unsigned_apps": 0 if args.objects_only else len(BUNDLES),
                   "signed": False, "installed": False, "executed": False,
                   "build_sources": {p: digest((HERE / p).read_bytes())
                                     for p in ("model.py", "build.py", "App.m", "Vectors.c")}})
    dump(out / "report.json", result)
    print(json.dumps({k: result[k] for k in ("status", "sdk", "unsigned_apps", "executed")}))


if __name__ == "__main__":
    main()
