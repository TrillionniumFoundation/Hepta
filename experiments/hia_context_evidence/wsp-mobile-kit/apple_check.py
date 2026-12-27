"""Offline iOS SDK linker check. Use only as the hash-locked zipapp."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import plistlib
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile

MANIFEST = "PIN_MANIFEST"
LIB = "libHIAWSP.a"
XC = "HIAWSP.xcframework"
NAMES = (
    "wsp_quality_gate",
    "wsp_clock_select",
    "wsp_local_fosd_select",
    "weighted",
    "merge_bits",
)
SLICES = (
    ("ios-arm64", 2, "iphoneos", "arm64-apple-ios16.0"),
    ("ios-arm64-simulator", 7, "iphonesimulator", "arm64-apple-ios16.0-simulator"),
)


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return sha256(raw).hexdigest()


def image(raw, platform, kind):
    """Adapted from v5-arm-run. Check symbols in actual __text and CPU/platform."""

    def u(fmt, offset):
        return struct.unpack_from("<" + fmt, raw, offset)

    magic, cpu, sub, typ, n, total = u("6I", 0)
    need(
        (magic, cpu, sub, typ) == (0xFEEDFACF, 0x0100000C, 0, kind)
        and 0 < n <= 128
        and 32 + total <= len(raw),
        "arm64 image",
    )
    pos = 32
    versions = []
    text = []
    tables = []
    ordinal = 0
    for _ in range(n):
        cmd, size = u("2I", pos)
        need(
            8 <= size <= 32 + total - pos and size % 8 == 0 and cmd != 0x1D,
            "command or code signature",
        )
        if cmd == 0x19:
            seg, base, vm, start, length, _, prot, count = u("16s4Q3I", pos + 8)
            need(size == 72 + 80 * count and start + length <= len(raw), "segment")
            if kind != 1:
                need(prot & 6 != 6, "writable executable segment")
            for j in range(count):
                ordinal += 1
                name, owner, addr, extent, off, alignment, rel, nrel = u(
                    "16s16sQQ4I", pos + 72 + 80 * j
                )
                if name.rstrip(b"\0") == b"__text":
                    need(
                        owner.rstrip(b"\0") == b"__TEXT"
                        and addr - base == off - start >= 0
                        and off + extent <= start + length
                        and not nrel,
                        "text section",
                    )
                    need(
                        kind == 1
                        or (seg == owner and prot == 5 and addr + extent <= base + vm),
                        "text protections",
                    )
                    text.append((ordinal, addr, extent, off))
        elif cmd == 2:
            tables.append(u("4I", pos + 8))
        elif cmd == 0x32:
            versions.append(u("2I", pos + 8))
        pos += size
    need(
        pos == 32 + total
        and versions == [(platform, 16 << 16)]
        and len(text) == len(tables) == 1,
        "iOS slice or version",
    )
    section, addr, length, start = text[0]
    tab, count, strings, span = tables[0]
    need(tab + count * 16 <= len(raw) and strings + span <= len(raw), "symbol table")
    entries = {}
    for i in range(count):
        label, ty, ix, desc, va = u("IBBHQ", tab + 16 * i)
        if ix != section or ty != 15:
            continue
        at = strings + label
        end = raw.find(b"\0", at, strings + span)
        need(label < span and end > at, "symbol name")
        name = raw[at:end].decode()
        if name not in ("_" + n for n in NAMES):
            continue
        need(name not in entries and addr <= va < addr + length, "symbol bounds")
        entries[name] = start + va - addr
    return entries, start, length


def check_link(raw, platform, records):
    labels, start, length = image(raw, platform, 6)
    need(len(labels) == 5, "linked exports")
    locations = {}
    for name in NAMES:
        p = labels["_" + name]
        end = p + records[name]["text_bytes"]
        need(
            end <= start + length and sha(raw[p:end]) == records[name]["text_sha256"],
            "linked machine body",
        )
        locations[name] = p
    return locations


def unpack(raw):
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        need(
            len(names) == len(set(names))
            and all(not n.startswith("/") and ".." not in n.split("/") for n in names),
            "zip names",
        )
        return {k: z.read(k) for k in names}


def prepare(blob):
    files = unpack(blob)
    need(sha(files["manifest.json"]) == MANIFEST, "frozen SDK bundle")
    manifest = json.loads(files["manifest.json"])
    for name in ("manifest.json", "__main__.py"):
        files.pop(name)
    need({k: sha(v) for k, v in files.items()} == manifest["files"], "SDK files")
    package = unpack(files.pop(XC + ".zip"))
    doc = plistlib.loads(package[XC + "/Info.plist"])
    need(
        {r["LibraryIdentifier"] for r in doc["AvailableLibraries"]}
        == {s[0] for s in SLICES},
        "xcframework slices",
    )
    return {**files, **package}, manifest


def apple(files, manifest):
    for name, data in files.items():
        p = Path(name)
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(data)
    env = dict(
        PATH="/usr/bin:/bin:/usr/sbin:/sbin",
        HOME=str(Path.home()),
        TMPDIR=str(Path.cwd()),
        ZERO_AR_DATE="1",
        LANG="C",
        LC_ALL="C",
        CLANG_MODULE_CACHE_PATH=str(Path.cwd() / "cache"),
    )

    def run(*argv, refuse=False):
        ret = subprocess.run(
            ["/usr/bin/xcrun", *argv],
            cwd=Path.cwd(),
            env=env,
            capture_output=True,
            timeout=180,
        )
        if refuse:
            need(
                ret.returncode != 0 and b"HIAWSP requires" in ret.stderr,
                "wrong header accepted",
            )
        elif ret.returncode:
            # Avoid disclosing home, SDK and temporary paths.
            raise RuntimeError(
                "SDK tool rejected "
                + str(argv[0])
                + " "
                + str(argv[2] if argv[0] == "--sdk" else argv[1])
                + " status "
                + str(ret.returncode)
            )
        return ret.stdout.decode().strip()

    result = dict(
        apple_clang=run("clang", "--version").splitlines()[0],
        swift=run("swiftc", "--version").splitlines()[0],
        target_execution=False,
        signature=False,
        xcframework_sha256=manifest["files"][XC + ".zip"],
        targets={},
        case_count=892,
    )
    create = ["xcodebuild", "-create-xcframework"]
    for key, platform, sdk, triple in SLICES:
        here = Path(XC) / key
        inc = str(here / "Headers")
        lib = str(here / LIB)
        base = ["--sdk", sdk]
        path = run(*base, "--show-sdk-path")
        clang = [*base, "clang", "-target", triple, "-isysroot", path]
        run(
            *clang, "-std=c11", "-Werror", "-I", inc, "-c", "HIAWSPTests.c", "-o", "C.o"
        )
        run(
            *clang,
            "-dynamiclib",
            "-Wl,-no_uuid,-no_adhoc_codesign",
            "C.o",
            lib,
            "-o",
            "C.dylib",
        )
        other = SLICES[1 if platform == 2 else 0][0]
        run(
            *clang,
            "-I",
            str(Path(XC) / other / "Headers"),
            "-fsyntax-only",
            "HIAWSPTests.c",
            refuse=True,
        )
        swift = [
            *base,
            "swiftc",
            "-parse-as-library",
            "-target",
            triple,
            "-sdk",
            path,
            "-I",
            inc,
            "-module-cache-path",
            "swift-modules-" + key,
            "-module-name",
            "WSPCheck",
        ]
        run(*swift, "-emit-object", "HIAWSPClient.swift", "-o", "Swift.o")
        run(
            *swift,
            "-emit-library",
            "Swift.o",
            lib,
            "-Xlinker",
            "-no_adhoc_codesign",
            "-o",
            "Swift.dylib",
        )
        checks = {}
        for lang in ("C", "Swift"):
            raw = Path(lang + ".dylib").read_bytes()
            offsets = check_link(raw, platform, manifest["records"])
            checks[lang] = dict(
                text_checked=len(offsets),
                exports=sorted(offsets),
                minimum_os="16.0",
                platform=platform,
            )
        result["targets"][key] = dict(
            sdk=run(*base, "--show-sdk-version"),
            compile_and_link=checks,
            archive_sha256=sha(Path(lib).read_bytes()),
            crossed_header_refused=True,
        )
        create.extend(["-library", lib, "-headers", inc])
    run(*create, "-output", "Rebuilt.xcframework")
    original = plistlib.loads(Path(XC + "/Info.plist").read_bytes())
    rebuilt = plistlib.loads(Path("Rebuilt.xcframework/Info.plist").read_bytes())
    rebuilt["AvailableLibraries"].sort(key=lambda r: r["LibraryIdentifier"])
    need(rebuilt == original, "xcodebuild metadata mismatch")
    for field, data in files.items():
        if field.startswith(XC + "/") and not field.endswith(".plist"):
            need(
                (Path("Rebuilt.xcframework") / field[len(XC) + 1 :]).read_bytes()
                == data,
                "Xcode repack",
            )
    result["xcodebuild_roundtrip"] = True
    return result


def main():
    need(
        sys.flags.isolated
        and sys.dont_write_bytecode
        and sys.argv[1:] in (["--sdk"], ["--inspect"]),
        "use python3 -I -B apple-accept.zip --sdk or --inspect",
    )
    data = Path(sys.argv[0]).read_bytes()
    files, manifest = prepare(data)
    if sys.argv[1] == "--inspect":
        print(
            json.dumps(
                dict(
                    verified_files=len(files), target_execution=False, sha256=sha(data)
                ),
                sort_keys=True,
            )
        )
        return
    need(
        sys.platform == "darwin" and os.uname().machine == "arm64",
        "Apple Silicon required",
    )
    os.umask(0o077)
    base = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="hia-wsp-") as root:
        os.chdir(Path(root).resolve())
        try:
            result = apple(files, manifest)
        finally:
            os.chdir(base)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error))
