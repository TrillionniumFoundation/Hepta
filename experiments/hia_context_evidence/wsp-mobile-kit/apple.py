"""Pair five proven Mach-O leaves into two indexed static XCFramework slices."""

from pathlib import Path
import plistlib
import struct
import subprocess
from tempfile import TemporaryDirectory

from common import HERE, APPLE, ROW, NAMES, SHORT, need, sha, wire, zip_bytes, unzip
from apple_check import LIB, XC, image, check_link


def archive(objects):
    # BSD extended name format, 32-bit ranlib table. Align each object to 8
    # without changing any byte or size of the member itself.
    def member(at, name, data):
        n = len(name) + 1
        n += (-(at + 60 + n)) % 8
        payload = name.encode().ljust(n, b"\0") + data
        h = f"{'#1/' + str(n):<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(payload):<10}".encode()
        return h + b"\x60\n" + payload + (b"\n" if len(payload) % 2 else b"")

    strings = b""
    entries = {}
    for name in sorted(objects):
        entries[name] = len(strings)
        strings += ("_" + name).encode() + b"\0"

    def index(offsets):
        rows = b"".join(
            struct.pack("<II", i, offsets.get(name, 0)) for name, i in entries.items()
        )
        tab = (
            struct.pack("<I", len(rows))
            + rows
            + struct.pack("<I", len(strings))
            + strings
        )
        return member(8, "__.SYMDEF", tab + bytes(-len(tab) % 8))

    offsets = {}
    start = 8 + len(index(offsets))
    rest = b""
    for name, slug in zip(NAMES, SHORT, strict=True):
        offsets[name] = start + len(rest)
        rest += member(offsets[name], slug + ".o", objects[name])
    return b"!<arch>\n" + index(offsets) + rest


def check_archive(data, objects, platform, records):
    need(data[:8] == b"!<arch>\n", "archive magic")

    def member(p):
        h = data[p : p + 60]
        need(h[:3] == b"#1/" and h[58:] == b"\x60\n", "BSD header")
        n = int(h[3:16])
        x = p + 60
        end = x + int(h[48:58])
        need(
            n >= 1 and (x + n) % 8 == 0 and x + n < end <= len(data),
            "BSD bounds or alignment",
        )
        return data[x : x + n].rstrip(b"\0").decode(), data[x + n : end], end + end % 2

    key, table, at = member(8)
    need(
        key == "__.SYMDEF" and struct.unpack_from("<I", table)[0] == 40, "archive index"
    )
    n = struct.unpack_from("<I", table, 44)[0]
    names = table[48 : 48 + n]
    mapping = {}
    for i in range(5):
        pos, off = struct.unpack_from("<II", table, 4 + 8 * i)
        text = names[pos : names.index(0, pos)].decode()
        mapping[text] = off
    for name, slug in zip(NAMES, SHORT, strict=True):
        need(mapping.get("_" + name) == at, "symbol index")
        key, obj, at = member(at)
        labels, start, length = image(obj, platform, 1)
        need(
            key == slug + ".o"
            and objects[name] == obj
            and labels == {"_" + name: start},
            "archive member",
        )
        need(
            records[name]["text_sha256"] == sha(obj[start : start + length]),
            "member text",
        )
    need(at == len(data) and archive(objects) == data, "archive trailer")


def c_cases(data):
    return "".join(
        "{" + ",".join("0x%xULL" % v for v in (k, expected, *args)) + "},\n"
        for k, n, expected, *args in ROW.iter_unpack(data)
    ).encode()


def payload(members, records, vectors):
    files = {}
    libs = []
    for key, platform, _ in APPLE:
        objects = {n: members[key, n] for n in NAMES}
        data = archive(objects)
        check_archive(data, objects, platform, records)
        base = XC + "/" + key + "/"
        files[base + LIB] = data
        files[base + "Headers/HIAWSP.h"] = (
            (HERE / "HIAWSP.h.in")
            .read_bytes()
            .replace(b"@SIMULATOR@", b"1" if platform == 7 else b"0")
        )
        files[base + "Headers/module.modulemap"] = (
            HERE / "module.modulemap"
        ).read_bytes()
        libs.append(
            dict(
                BinaryPath=LIB,
                HeadersPath="Headers",
                LibraryIdentifier=key,
                LibraryPath=LIB,
                SupportedArchitectures=["arm64"],
                SupportedPlatform="ios",
                **(dict(SupportedPlatformVariant="simulator") if platform == 7 else {}),
            )
        )
    plist = dict(
        AvailableLibraries=libs,
        CFBundlePackageType="XFWK",
        XCFrameworkFormatVersion="1.0",
    )
    files[XC + "/Info.plist"] = plistlib.dumps(plist, sort_keys=True)
    xc = zip_bytes(files, store=True)
    examples = {
        "WSPCases.inc": c_cases(vectors),
        **{k: (HERE / k).read_bytes() for k in ("HIAWSPTests.c", "HIAWSPClient.swift")},
    }
    sdk_files = {XC + ".zip": xc, **examples}
    stamp = wire(
        dict(
            files={k: sha(v) for k, v in sdk_files.items()},
            records={
                k: {j: v[j] for j in ("text_bytes", "text_sha256")}
                for k, v in records.items()
            },
        )
    )
    sdk_files["manifest.json"] = stamp
    sdk_files["__main__.py"] = (
        (HERE / "apple_check.py")
        .read_bytes()
        .replace(b"PIN_MANIFEST", sha(stamp).encode())
    )
    return xc, examples, zip_bytes(sdk_files)


def links(lld, xc, members, records):
    report = {}
    files = unzip(xc)
    with TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp)
        for key, platform, _ in APPLE:
            lib = files[XC + "/" + key + "/" + LIB]
            (root / LIB).write_bytes(lib)

            def run(*args):
                return subprocess.run(
                    args,
                    cwd=root,
                    env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                    timeout=30,
                    capture_output=True,
                    check=True,
                )

            for name, slug in zip(NAMES, SHORT, strict=True):
                need(
                    run("ar", "p", LIB, slug + ".o").stdout == members[key, name],
                    "GNU ar extraction",
                )
            flags = []
            for n in NAMES:
                flags += ["-u", "_" + n, "-exported_symbol", "_" + n]
            cmd = [
                lld,
                "-flavor",
                "darwin",
                "-arch",
                "arm64",
                "-dylib",
                "-platform_version",
                "ios" if platform == 2 else "ios-simulator",
                "16.0",
                "0.0",
                "-Z",
                "-no_adhoc_codesign",
                "-no_uuid",
                "-fatal_warnings",
                "-undefined",
                "error",
                "-why_load",
                *flags,
                LIB,
                "-o",
                "Probe.dylib",
            ]
            log = run(*cmd)
            need(
                all(
                    ("_" + n + " forced load of ").encode() in log.stdout for n in NAMES
                ),
                "indexed extraction",
            )
            raw = (root / "Probe.dylib").read_bytes()
            offsets = check_link(raw, platform, records)
            report[key] = dict(
                archive_sha256=sha(lib),
                image_sha256=sha(raw),
                text_file_offsets=offsets,
                platform=platform,
                minimum_os="16.0",
                executed=False,
            )
    return report
