"""Build one unsigned UIKit host around the exact prepared iOS HIA object.

No Core emitter, compiler, signing, installation or device execution occurs here.
Clang compiles only the reviewed host/caller and links the already prepared HIA
object. The original 36-call caller is included unchanged and renamed at compile
time. Complete parent sources, prepared inputs, tools and final HIA text are
read back. An unsigned build never grants native iOS or network qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import plistlib
import stat
import struct
import sys
import time
import traceback

PARENT = "7a6cb89c4693261be7b1583f16c5b370b7bff7f3"
PARENT_TREE = "c11de8b263622bc842b8a327bf3a513432c6c04b"
PARENT_PINS_SHA256 = "3393d59d33a0f8b822b4cdabc1abc38eaa0e5f0591f848d3bcf1ca6c9558231b"
SOURCE_PATHS = (
    "tools/build_hia_ios_unsigned_app.py",
    "tools/hia_ios_app_protocol.py",
    "examples/hia_apple/HIAFiniteApp.m",
    "examples/hia_apple/IOS_PARENT_SOURCE_PINS.json",
)
CASE_DIRECTORY = "cases/33-shipping-sha256-word"
INPUT_NAMES = ("ios.o", "caller.c", "core.json", "CASE.json",
               "ios.object.json", "ios.input-execution.json")
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")
WRAPPER = b'#include "caller.c"\nvoid hia_apple_counter_snapshot(hepta_u32 out[4]) {\n    out[0] = successful_allocations;\n    out[1] = releases;\n    out[2] = outstanding;\n    out[3] = denied_allocations;\n}\n'
PROFILE = "hepta.hia.ios-unsigned-finite-app-build.v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, low, high):
    require(type(value) is int and low <= value <= high, "invalid exact integer")
    return value


def digest(value, width=64):
    require(type(value) is str and len(value) == width
            and all(c in "0123456789abcdef" for c in value) and set(value) != {"0"},
            "invalid full digest")
    return value


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def closed_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def relative_name(name):
    require(type(name) is str and name and len(name) <= 1024 and name.isascii()
            and "\\" not in name and "\0" not in name, "unsafe relative name")
    value = PurePosixPath(name)
    require(not value.is_absolute() and str(value) == name
            and all(p not in ("", ".", "..") for p in value.parts), "unsafe relative name")
    return name


def physical(info):
    return {key: getattr(info, key) for key in FIELDS}


def read(path, limit=128 << 20):
    path = Path(path)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit,
                "not a bounded ordinary input")
        pieces = []
        remaining = before.st_size + 1
        while remaining:
            piece = os.read(descriptor, min(65536, remaining))
            if not piece:
                break
            pieces.append(piece)
            remaining -= len(piece)
        raw = b"".join(pieces)
        stamp = physical(before)
        require(len(raw) == before.st_size and stamp == physical(os.fstat(descriptor))
                and stamp == physical(path.lstat()), "complete input changed during descriptor/path read")
        return raw, {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "physical": stamp}
    finally:
        os.close(descriptor)


def directory_inventory(root):
    root = Path(root)
    require(root.absolute() == root.resolve(strict=True), "input root has a symlink or lexical alias")
    rows, files = [], []
    for base, directories, leaves in os.walk(root, followlinks=False):
        path = Path(base)
        stamp = path.lstat()
        require(stat.S_ISDIR(stamp.st_mode), "input directory is not ordinary")
        names = sorted(directories + leaves)
        for name in names:
            require(not (path / name).is_symlink(), "symlink in complete inventory")
        rows.append({"path": str(path.relative_to(root)), "physical": physical(stamp), "names": names})
        files.extend(str((path / name).relative_to(root)) for name in leaves)
    return sorted(files), sorted(rows, key=lambda row: row["path"])


def git_blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def admit_app_sources(root, manifest_path, expected):
    root = Path(root).absolute()
    raw, pin = read(manifest_path, 1 << 20)
    require(pin["sha256"] == digest(expected), "app source manifest differs")
    document = closed_json(raw)
    require(type(document) is dict and set(document) == {"schema", "parent", "files"}
            and document["schema"] == "hepta.hia.ios-app-sources.v1"
            and document["parent"] == PARENT, "app source manifest shape or parent differs")
    rows = document["files"]
    require(type(rows) is list and [row.get("path") for row in rows] == sorted(SOURCE_PATHS),
            "complete four-file app build source inventory required")
    captured = {}
    for row in rows:
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "git_blob", "mode"},
                "source row shape differs")
        name = relative_name(row["path"])
        source, source_pin = read(root / name, 2 << 20)
        require(len(source) == integer(row["bytes"], 1, 2 << 20)
                and source_pin["sha256"] == digest(row["sha256"])
                and git_blob(source) == digest(row["git_blob"], 40)
                and row["mode"] == "100644"
                and stat.S_IMODE(source_pin["physical"]["st_mode"]) == 0o644,
                "app build source bytes, Git identity or mode differ")
        captured[name] = {"pin": source_pin, "raw": source}
    require(captured["examples/hia_apple/IOS_PARENT_SOURCE_PINS.json"]["pin"]["sha256"]
            == PARENT_PINS_SHA256, "retained parent source manifest changed")
    return {"manifest": pin, "files": {k: v["pin"] for k, v in captured.items()}}, captured


def admit_parent_sources(bundle, raw_manifest):
    require(sha256(raw_manifest).hexdigest() == PARENT_PINS_SHA256, "parent manifest SHA differs")
    manifest = closed_json(raw_manifest)
    require(manifest["schema"] == "hepta.hia.ios-prepared-parent-sources.v1"
            and manifest["commit"] == PARENT and manifest["tree"] == PARENT_TREE,
            "parent source commit/tree differs")
    rows = manifest["files"]
    require(type(rows) is list and len(rows) == 3926
            and sum(integer(r["bytes"], 0, 8 << 20) for r in rows) == 53264775,
            "parent source denominator differs")
    names = [relative_name(row["path"]) for row in rows]
    require(names == sorted(set(names)), "parent source paths are not sorted and unique")
    actual, before = directory_inventory(Path(bundle) / "source")
    require(actual == names, "prepared parent source inventory differs")
    captured = []
    for row in rows:
        raw, pin = read(Path(bundle) / "source" / row["path"], 8 << 20)
        require(len(raw) == row["bytes"] and git_blob(raw) == digest(row["git_blob"], 40)
                and row["mode"] in ("100644", "100755")
                and stat.S_IMODE(pin["physical"]["st_mode"]) == int(row["mode"][-3:], 8),
                "prepared source is not the exact parent Git blob and mode")
        captured.append({"path": row["path"], **pin, "git_blob": row["git_blob"]})
    require(directory_inventory(Path(bundle) / "source") == (actual, before),
            "parent directories changed during admission")
    return {"commit": PARENT, "tree": PARENT_TREE, "files": captured, "directories": before}


def admit_bundle(bundle, expected):
    root = Path(bundle).absolute()
    actual, directories = directory_inventory(root)
    raw, manifest_pin = read(root / "BUNDLE.json", 4 << 20)
    require(manifest_pin["sha256"] == digest(expected), "prepared bundle SHA differs")
    manifest = closed_json(raw)
    require(type(manifest) is dict and manifest.get("schema") == "hepta.hia.apple-aarch64-prepared-bundle.v1"
            and manifest.get("prepared") is True and manifest.get("native_apple_execution") is False
            and type(manifest.get("source_files")) is int and manifest["source_files"] == 3926
            and type(manifest.get("source_bytes")) is int and manifest["source_bytes"] == 53264775,
            "prepared bundle scope differs")
    rows = manifest.get("files")
    require(type(rows) is list and 1 <= len(rows) <= 10000, "prepared file inventory differs")
    names = [relative_name(row["path"]) for row in rows]
    require(len(names) == len(set(names)) and "BUNDLE.json" not in names
            and sorted(names + ["BUNDLE.json"]) == actual, "complete bundle names differ")
    records, total, report_raw = [], 0, None
    for row in rows:
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "mode"},
                "prepared row shape differs")
        raw, pin = read(root / row["path"])
        total += len(raw)
        require(total <= 256 << 20 and len(raw) == integer(row["bytes"], 0, 128 << 20)
                and pin["sha256"] == digest(row["sha256"])
                and stat.S_IMODE(pin["physical"]["st_mode"]) == integer(row["mode"], 0, 0o777),
                "complete prepared member differs")
        records.append({"path": row["path"], **pin})
        if row["path"] == "REPORT.json":
            report_raw = raw
    require(report_raw is not None and sha256(report_raw).hexdigest() == manifest["report_sha256"],
            "preparation report is not bound")
    report = closed_json(report_raw)
    require(report.get("prepared") is True and report.get("passed") is False
            and report.get("sources_unchanged") is True and report.get("status") == "prepared-only"
            and type(report.get("results")) is list and len(report["results"]) == 36
            and type(report.get("commands")) is list and len(report["commands"]) == 36,
            "all original preparation scenarios/commands required")
    require(all(row.get("terminal_echild") is True and type(row.get("returncode")) is int
                and row["returncode"] == 0 and row.get("complete") is True for row in report["commands"]),
            "an original preparation command is not complete and terminal")
    require(directory_inventory(root) == (actual, directories), "bundle inventory changed during read")
    return {"manifest": manifest_pin, "files": records, "directories": directories}, report


def macho(raw, filetype):
    require(type(raw) is bytes and 32 <= len(raw) <= 64 << 20, "bounded Mach-O bytes required")
    header = struct.unpack_from("<8I", raw)
    require(header[:4] == (0xfeedfacf, 0x100000c, 0, filetype) and header[7] == 0,
            "ordinary arm64 Mach-O type required")
    require(1 <= header[4] <= 512 and 32 + header[5] <= len(raw), "load-command bounds differ")
    cursor, end, sections, segments, symbols, platform_ids, uuids, codesign = 32, 32 + header[5], [], [], None, [], [], []
    for _ in range(header[4]):
        require(cursor + 8 <= end, "truncated Mach-O command")
        kind, size = struct.unpack_from("<II", raw, cursor)
        require(size >= 8 and size % 8 == 0 and cursor + size <= end, "invalid Mach-O command")
        if kind == 0x19:
            require(size >= 72, "truncated Mach-O segment")
            f = struct.unpack_from("<II16sQQQQiiII", raw, cursor)
            require(72 + 80 * f[9] == size and f[5] + f[6] <= len(raw)
                    and f[6] <= f[4] and not (f[8] & 2 and f[8] & 4), "segment extent/protection differs")
            segments.append({"name": f[2].rstrip(b"\0").decode("ascii"), "address": f[3],
                             "memory_bytes": f[4], "file_offset": f[5], "file_bytes": f[6],
                             "initprot": f[8]})
            for index in range(f[9]):
                s = struct.unpack_from("<16s16sQQIIIIIIII", raw, cursor + 72 + 80 * index)
                # Zero-fill sections have no file bytes; only __text is used below.
                sections.append({"section": s[0].rstrip(b"\0").decode("ascii"),
                                 "segment": s[1].rstrip(b"\0").decode("ascii"), "address": s[2],
                                 "bytes": s[3], "offset": s[4], "reloc_offset": s[6],
                                 "reloc_count": s[7], "flags": s[8]})
        elif kind == 2:
            require(size == 24 and symbols is None, "duplicate/truncated symbol table")
            _, _, sym_at, count, str_at, str_bytes = struct.unpack_from("<6I", raw, cursor)
            require(count <= 65536 and sym_at + 16 * count <= len(raw) and str_at + str_bytes <= len(raw),
                    "symbol/string bounds differ")
            symbols = (sym_at, count, str_at, str_bytes)
        elif kind == 0x32:
            require(size >= 24, "truncated platform")
            platform_ids.append(struct.unpack_from("<I", raw, cursor + 8)[0])
        elif kind == 0x1b:
            require(size == 24 and any(raw[cursor+8:cursor+24]), "invalid LC_UUID")
            uuids.append(raw[cursor+8:cursor+24].hex())
        elif kind == 0x1d:
            codesign.append(kind)
        cursor += size
    require(cursor == end and platform_ids == [2] and symbols is not None, "iOS platform/symbol inventory differs")
    require(not codesign, "code signature is outside this unsigned build")
    if filetype == 1:
        require(header[6] == 0 and len(sections) == 1, "one indivisible original HIA atom required")
    else:
        require(header[6] & 0x200000 and not header[6] & 0x20000 and len(uuids) == 1,
                "PIE, one UUID and non-executable stack required")
    sym_at, count, str_at, str_bytes = symbols
    table = raw[str_at:str_at + str_bytes]
    rows = []
    for index in range(count):
        at, kind, section, description, address = struct.unpack_from("<IBBHQ", raw, sym_at + 16 * index)
        require(at < len(table) and b"\0" in table[at:], "invalid symbol name")
        name = table[at:table.index(b"\0", at)].decode("ascii")
        rows.append({"name": name, "type": kind, "section": section, "description": description, "address": address})
    text, = [s for s in sections if s["section"] == "__text" and s["segment"] == "__TEXT"]
    require(text["bytes"] > 0 and text["offset"] + text["bytes"] <= len(raw), "text file extent differs")
    return {"header": list(header), "segments": segments, "sections": sections, "symbols": rows,
            "text": text, "uuid": uuids[0] if uuids else None}


def bind_hia_text(object_raw, final_raw):
    """Compare the complete original HIA atom, permitting only its exact BL fixups."""
    obj, final = macho(object_raw, 1), macho(final_raw, 2)
    text = obj["text"]
    original = object_raw[text["offset"]:text["offset"] + text["bytes"]]
    defined = [s for s in obj["symbols"] if (s["type"] & 0x0e) == 0x0e and not s["type"] & 0xe0]
    required, = [s for s in defined if s["name"] == "_digest" and s["type"] & 1]
    allowed = {"_hia_apple_rt_" + name for name in ("abort", "calloc", "malloc", "free", "memset", "memcpy", "memmove")}
    needed = {s["name"] for s in defined} | allowed
    final_defs = {}
    for symbol in final["symbols"]:
        if (symbol["type"] & 0x0e) == 0x0e and not symbol["type"] & 0xe0 and symbol["name"] in needed:
            require(symbol["name"] not in final_defs, "duplicate final defined symbol")
            final_defs[symbol["name"]] = symbol
    require("_digest" in final_defs, "final HIA digest missing")
    base = final_defs["_digest"]["address"] - required["address"]
    for symbol in defined:
        require(symbol["name"] in final_defs
                and final_defs[symbol["name"]]["address"] == base + symbol["address"],
                "original single HIA atom was reordered or lost")
    segment, = [s for s in final["segments"] if s["initprot"] & 4
                and s["address"] <= base and base + len(original) <= s["address"] + s["file_bytes"]]
    at = segment["file_offset"] + base - segment["address"]
    require(at + len(original) <= len(final_raw), "final HIA atom outside file")
    expected = bytearray(original)
    count, table_at = text["reloc_count"], text["reloc_offset"]
    require(count <= len(original) // 4 and table_at + count * 8 <= len(object_raw),
            "original relocation table exceeds bounds")
    seen, fixups = set(), []
    for index in range(count):
        offset, attrs = struct.unpack_from("<II", object_raw, table_at + index * 8)
        symbol_index = attrs & 0xffffff
        require(attrs >> 24 == 0x2d and symbol_index < len(obj["symbols"]) and offset % 4 == 0
                and offset + 4 <= len(original) and offset not in seen
                and original[offset:offset+4] == b"\0\0\0\x94", "original BL relocation profile differs")
        seen.add(offset)
        symbol = obj["symbols"][symbol_index]
        require(symbol["type"] == 1 and symbol["section"] == 0 and symbol["address"] == 0
                and symbol["name"] in allowed and symbol["name"] in final_defs,
                "unreviewed external HIA call")
        delta = final_defs[symbol["name"]]["address"] - (base + offset)
        require(delta % 4 == 0 and -(1 << 27) <= delta < (1 << 27), "external HIA BL exceeds original range")
        struct.pack_into("<I", expected, offset, 0x94000000 | ((delta >> 2) & 0x3ffffff))
        fixups.append({"offset": offset, "symbol": symbol["name"], "target_address": final_defs[symbol["name"]]["address"]})
    actual = final_raw[at:at+len(expected)]
    require(actual == expected, "final executable changes HIA bytes outside exact original BL relocations")
    return {"object_sha256": sha256(object_raw).hexdigest(), "original_text_sha256": sha256(original).hexdigest(),
            "final_atom_sha256": sha256(actual).hexdigest(), "bytes": len(actual), "file_offset": at,
            "virtual_address": base, "external_bl_fixups": fixups, "defined_symbols": len(defined),
            "original_text_all_bytes_compared": True, "actual_mapped_bytes_proved": False,
            "native_ios_execution": False, "unsigned_macho_uuid": final["uuid"]}


def application_plist(identity_sha):
    return {
        "CFBundleDevelopmentRegion": "en", "CFBundleDisplayName": "HIA Finite",
        "CFBundleExecutable": "HIAFinite", "CFBundleIdentifier": "org.trillionnium.hepta.finite",
        "CFBundleInfoDictionaryVersion": "6.0", "CFBundleName": "HIAFinite",
        "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1.0", "CFBundleVersion": "1",
        "MinimumOSVersion": "15.0", "LSRequiresIPhoneOS": True, "UIDeviceFamily": [1, 2],
        "UIRequiredDeviceCapabilities": ["arm64"], "UILaunchScreen": {},
        "NSLocalNetworkUsageDescription": "Run explicitly enabled finite HIA checks and replay the same saved request on your local network.",
        "UIApplicationSceneManifest": {"UIApplicationSupportsMultipleScenes": False,
            "UISceneConfigurations": {"UIWindowSceneSessionRoleApplication": [
                {"UISceneConfigurationName": "HIA Finite", "UISceneDelegateClassName": "HIASceneDelegate"}]}},
        "HIAIdentitySHA256": digest(identity_sha),
    }


def make_identity(case, inputs, prepared_sha, app_source_sha, source_pins, startup):
    return {
        "schema": "hepta.hia.ios-finite-app-identity.v1",
        "parent": PARENT, "parent_tree": PARENT_TREE, "prepared_bundle_sha256": digest(prepared_sha),
        "app_source_manifest_sha256": digest(app_source_sha), "source_pins": source_pins,
        "case": case["name"], "runtime": case["runtime"], "inputs": inputs,
        "startup": startup, "caller_entry": "hia_apple_finite_cases",
        "caller_source_unchanged": True, "counter_snapshot_read_only": True,
        "business_export": "digest", "business_source_compiled_by_clang": False,
        "original_case_denominator": 36, "persistent_request_limit": 64,
        "request_pairs": [[0,0],[0,1],[165,55],[165,56],[255,63],[97,64],[97,65],[127,127],[49,128]],
        "request_native_calls": 4, "connection_seconds": 25,
        "watchdog_scope": "foreground-process-exit-not-kernel-owner",
        "reference_implementation": "CommonCrypto.CC_SHA256-independent-only",
        "host_responsibilities": ["UIKit lifecycle", "TCP framing", "private durable request ledger",
                                  "independent result and cumulative allocator observation"],
        "signed_ios_application": False, "physical_device_execution": False,
        "actual_mapped_bytes_proved": False, "whole_backend_qualified": False, "whole_runtime_qualified": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--bundle-sha256", required=True)
    parser.add_argument("--source-pins", required=True)
    parser.add_argument("--source-pins-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    root = Path(__file__).absolute().parents[1]
    source_before, captured = admit_app_sources(root, Path(args.source_pins), args.source_pins_sha256)
    bundle = Path(args.bundle).absolute()
    bundle_before, prepared = admit_bundle(bundle, args.bundle_sha256)
    parent_before = admit_parent_sources(bundle, captured["examples/hia_apple/IOS_PARENT_SOURCE_PINS.json"]["raw"])
    require(platform.system() == "Darwin" and platform.machine() == "arm64"
            and struct.calcsize("P") == 8 and sys.byteorder == "little", "actual Darwin arm64 build host required")
    require(not any(name == "hepta" or name.startswith("hepta.") or name == "tools" or name.startswith("tools.")
                    for name in sys.modules), "prepared Python source must be admitted before import")
    spec = importlib.util.spec_from_file_location("_hia_ios_protocol", root / "tools/hia_ios_app_protocol.py")
    protocol = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(protocol)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(bundle / "source"))
    from tools.qualify_hia_aarch64_direct_linux import Gate
    from tools.hia_apple_aarch64_direct_fixtures import driver
    gate = Gate(args.output, prepare_only=False)
    gate.report.update(schema=PROFILE, status="building-unsigned", passed=False, built=False,
                       native_ios_execution=False, native_macos_execution=False,
                       signed_ios_application=False, physical_device_execution=False,
                       lan_recovery_qualified=False, original_parent=PARENT,
                       app_sources_before=source_before, prepared_before=bundle_before,
                       parent_sources_before=parent_before)
    started = time.monotonic_ns()
    try:
        case = prepared["results"][33]
        protocol.original_case(case)
        folder = bundle / CASE_DIRECTORY
        actual_case = closed_json(read(folder / "CASE.json", 1 << 20)[0])
        require(actual_case == case, "selected case and original report disagree")
        contents = {name: read(folder / name, 64 << 20)[0] for name in INPUT_NAMES}
        require(len(contents["caller.c"]) == 15311 and sha256(contents["caller.c"]).hexdigest() == case["caller_sha256"]
                and len(contents["core.json"]) == case["core_bytes"]
                and sha256(contents["core.json"]).hexdigest() == case["core_sha256"], "original caller/Core pins differ")
        scenario = {**case, "document": closed_json(contents["core.json"])}
        regenerated, exports = driver(scenario)
        require(regenerated.encode("ascii") == contents["caller.c"] and exports == ["digest"],
                "original unmodified caller author relationship differs")
        object_identity = closed_json(contents["ios.object.json"])
        require(object_identity["target"] == "aarch64-apple-ios"
                and object_identity["object_sha256"] == sha256(contents["ios.o"]).hexdigest()
                and object_identity["object_bytes"] == len(contents["ios.o"])
                and object_identity["supplied_core_sha256"] == case["core_sha256"]
                and object_identity["exports"] == ["digest"]
                and object_identity["llvm_imported"] is False
                and object_identity["external_object_compiler_or_assembler"] is False
                and contents["ios.input-execution.json"].endswith(b"\n")
                and sha256(contents["ios.input-execution.json"][:-1]).hexdigest()
                    == object_identity["input_execution_sha256"], "direct iOS object provenance differs")
        object_structure = macho(contents["ios.o"], 1)
        t = object_structure["text"]
        require(sha256(contents["ios.o"][t["offset"]:t["offset"]+t["bytes"]]).hexdigest()
                == object_identity["text_sha256"] and t["bytes"] == object_identity["text_bytes"],
                "direct object text differs")
        tools = {}
        def tool(path):
            selected = Path(path).resolve(strict=True)
            raw, pin = read(selected)
            require(os.access(selected, os.X_OK), "selected build tool is not executable")
            tools[str(selected)] = pin
            return str(selected)
        xcrun = tool("/usr/bin/xcrun")
        def discover(label, arguments):
            result = gate.run(label, [xcrun, *arguments], timeout=30)
            require(result.returncode == 0 and not result.raw_stderr, "SDK/tool discovery failed")
            value = result.stdout.strip()
            require(value.startswith("/") and "\n" not in value, "SDK/tool path differs")
            return value
        clang = tool(discover("find-iphone-clang", ["--sdk", "iphoneos", "--find", "clang"]))
        tool(discover("find-iphone-ld", ["--sdk", "iphoneos", "--find", "ld"]))
        sdk = Path(discover("find-iphone-sdk", ["--sdk", "iphoneos", "--show-sdk-path"])).resolve(strict=True)
        require(sdk.is_dir() and "iPhoneOS" in sdk.name, "an actual iPhoneOS SDK is required")
        tool(sys.executable)
        app = gate.output / "HIAFinite.app"
        app.mkdir()
        resources = app / "Inputs"
        resources.mkdir()
        pins = []
        for name in INPUT_NAMES:
            (resources / name).write_bytes(contents[name])
            (resources / name).chmod(0o644)
            pins.append({"path": "Inputs/" + name, "bytes": len(contents[name]), "sha256": sha256(contents[name]).hexdigest()})
        startup_raw = protocol.expected_startup_stdout(case)
        startup = {"bytes": len(startup_raw), "sha256": sha256(startup_raw).hexdigest(),
                   "calls": 36, "counters": [104,104,0,0]}
        identity = make_identity(case, pins, args.bundle_sha256, args.source_pins_sha256,
                                 [{"path": p, "bytes": v["bytes"], "sha256": v["sha256"]}
                                  for p, v in sorted(source_before["files"].items())], startup)
        identity_raw = canonical(identity)
        identity_sha = sha256(identity_raw).hexdigest()
        (app / "HIAIdentity.json").write_bytes(identity_raw)
        (app / "Info.plist").write_bytes(plistlib.dumps(application_plist(identity_sha), fmt=plistlib.FMT_XML, sort_keys=True))
        build = gate.output / "host-build"
        build.mkdir()
        (build / "caller.c").write_bytes(contents["caller.c"])
        (build / "caller_wrapper.c").write_bytes(WRAPPER)
        (build / "HIAFiniteApp.m").write_bytes(captured["examples/hia_apple/HIAFiniteApp.m"]["raw"])
        prefix = [clang, "-arch", "arm64", "-miphoneos-version-min=15.0", "-isysroot", str(sdk)]
        caller = build / "caller.o"
        compiled = gate.run("original-caller", prefix + ["-O2", "-fno-builtin", "-fno-stack-protector",
            "-fno-unwind-tables", "-fno-asynchronous-unwind-tables", "-Dmain=hia_apple_finite_cases",
            "-c", str(build / "caller_wrapper.c"), "-o", str(caller)], timeout=35)
        require(compiled.returncode == 0, "original finite caller compilation failed")
        host_object = build / "app.o"
        compiled = gate.run("uikit-host", prefix + ["-O2", "-fobjc-arc", "-fblocks", "-Wall", "-Wextra",
            "-c", str(build / "HIAFiniteApp.m"), "-o", str(host_object)], timeout=35)
        require(compiled.returncode == 0, "UIKit host compilation failed")
        binary = app / "HIAFinite"
        linked = gate.run("unsigned-static-link", prefix + [str(resources / "ios.o"), str(caller), str(host_object),
            "-framework", "UIKit", "-framework", "Foundation", "-Wl,-dead_strip", "-Wl,-no_deduplicate",
            "-Wl,-no_adhoc_codesign", "-Wl,-fatal_warnings", "-o", str(binary)], timeout=45)
        require(linked.returncode == 0, "unsigned iOS static link failed")
        final_raw, final_pin = read(binary, 64 << 20)
        binding = bind_hia_text(contents["ios.o"], final_raw)
        require(read(build / "caller.c")[0] == contents["caller.c"]
                and read(build / "caller_wrapper.c")[0] == WRAPPER
                and read(build / "HIAFiniteApp.m")[0] == captured["examples/hia_apple/HIAFiniteApp.m"]["raw"],
                "host/caller changed during build")
        files, dirs = directory_inventory(app)
        app_inventory = [{"path": name, **read(app / name, 64 << 20)[1]} for name in files]
        require(directory_inventory(app) == (files, dirs), "unsigned app changed during complete readback")
        source_after, _ = admit_app_sources(root, Path(args.source_pins), args.source_pins_sha256)
        bundle_after, _ = admit_bundle(bundle, args.bundle_sha256)
        parent_after = admit_parent_sources(bundle, captured["examples/hia_apple/IOS_PARENT_SOURCE_PINS.json"]["raw"])
        require(source_after == source_before and bundle_after == bundle_before and parent_after == parent_before,
                "complete build input/source changed")
        require(all(read(path)[1] == pin for path, pin in tools.items()), "selected build tool changed")
        gate.report.update(status="unsigned-app-built", built=True, passed=False,
                           identity_sha256=identity_sha, unsigned_app_files=app_inventory,
                           unsigned_app_directories=dirs, final_executable=final_pin, hia_text_binding=binding,
                           tools=tools, sdk=str(sdk), inputs_unchanged=True, caller_source_unchanged=True,
                           original_main_invocations_during_build=0, clang_business_compilations=0,
                           native_ios_execution=False, signed_ios_application=False,
                           physical_device_execution=False, lan_recovery_qualified=False)
    except BaseException as error:
        gate.report.update(status="failed", built=False, passed=False, error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        gate.report["elapsed_ns"] = time.monotonic_ns() - started
        gate.save()
    print(json.dumps({"built": True, "signed": False, "native_ios_execution": False,
                      "report": str(gate.output / "REPORT.json"), "identity_sha256": identity_sha}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
