"""Read-only Apple arm64 platform gate for one scalar HIA provider and one caller."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo

TARGETS = {
    "arm64-apple-macos13": ("macos", 1, 13),
    "arm64-apple-ios16": ("ios", 2, 16),
    "arm64-apple-ios16-simulator": ("ios-simulator", 7, 16),
}
CHECKERS = {
    "__init__.py": "43cd8172431b605cf0dde08fded7f88fce808aab7018b2b0158334c114ff7fec",
    "object_structure.py": "4fb0b3d962e4b7f6ba508257bf605f4403d402e4f3d7e05cffa084b91651f5a8",
    "object_symbols.py": "aff81d724d08ed4a8c3189e3370f75e234daa010ec9e9855aedc1019d55a693f",
    "hia_arm64_object_format.py": "11e6aaf04f3a1b6b485f676b9497a9a293b013e57cd3a7f75ad3e5e82900f7b3",
}
MAX_OBJECT = 65536
MAX_BUNDLE = 4 * 1024 * 1024
SCHEMA = "hia.apple-pair-contract.v1"
NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}")
HEX = re.compile(r"[0-9a-f]{64}")
HINT = {
    "PLATFORM": "Select the device, simulator or macOS object matching the requested platform.",
    "MINIMUM_OS": "Rebuild this input for the exact deployment version declared in the contract.",
    "DECLARATION": "Use the explicit target and matching contract entry for both roles.",
    "HASH": "Obtain the reviewed object matching the independent contract digest.",
    "BUNDLE_TARGET": "Build the requested target. Simulator objects require --ios-simulator.",
    "CPU": "Provide a thin 64-bit little-endian arm64 object, CPU subtype ALL.",
    "CALL": "Use one direct external zero-addend BRANCH26 call to the declared HIA symbol.",
    "BUNDLE": "Supply the original portable scalar ZIP, with no extra or repacked members.",
    "MANIFEST": "Check the target, backend, format and export declared by the original builder.",
    "MANIFEST_HASH": "Use the exact object bytes recorded by the portable scalar builder.",
    "SOURCE": "Restore the source and canonical Core recorded in the bundle.",
    "COMMON_TEXT": "Compare the selected object's text against the declared portable scalar text.",
    "SYMBOL": "Match the exported caller and HIA symbols and the single caller import.",
    "CHECKER": "Use the reviewed Hepta source files in an isolated Python process.",
    "INPUT": "Use a bounded, ordinary non-symlink file.",
}


class Rejected(ValueError):
    def __init__(self, code, role, expected=None, actual=None):
        super().__init__(code)
        self.detail = dict(
            ok=False,
            code=code,
            role=role,
            linker_invoked=False,
            hint=HINT.get(code, "Check the declared scalar object profile and rebuild the input."),
        )
        if expected is not None:
            self.detail.update(expected=expected, actual=actual)


def need(ok, code, role, *detail):
    if not ok:
        raise Rejected(code, role, *detail)


def digest(raw):
    return sha256(raw).hexdigest()


def capture(path, role, limit):
    path = Path(path)
    try:
        st = path.lstat()
        need(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= limit, "INPUT", role)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as f:
            before = os.fstat(fd)

            def ids(s):
                return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns

            need(ids(before) == ids(st) and stat.S_ISREG(before.st_mode), "INPUT", role)
            raw = f.read(limit + 1)
            need(len(raw) == before.st_size and ids(os.fstat(fd)) == ids(before), "INPUT", role)
            return raw
    except (OSError, ValueError) as err:
        if isinstance(err, Rejected):
            raise
        raise Rejected("INPUT", role) from None


def official(checkout):
    """Use Hepta's standalone provider binder and shared symbol inventory."""
    need(sys.flags.isolated and sys.dont_write_bytecode, "CHECKER", "tool")
    root = Path(checkout).resolve()
    for name, pin in CHECKERS.items():
        need(digest(capture(root / "hepta" / name, "tool", 262144)) == pin, "CHECKER", "tool")
    old_prefix = sys.pycache_prefix
    sys.pycache_prefix = os.devnull
    sys.path.insert(0, str(root))
    try:
        from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object
        from hepta.object_symbols import inspect_object_symbols
    finally:
        sys.path.pop(0)
        sys.pycache_prefix = old_prefix
    for name, pin in CHECKERS.items():
        module = "hepta" if name == "__init__.py" else "hepta." + name[:-3]
        path = root / "hepta" / name
        need(
            Path(sys.modules[module].__file__) == path and digest(capture(path, "tool", 262144)) == pin,
            "CHECKER",
            "tool",
        )
    return bind_supplied_arm64_scalar_object, inspect_object_symbols


def document(raw, role):
    def unique(parts):
        need(len(dict(parts)) == len(parts), "DUPLICATE_KEY", role)
        return dict(parts)

    def invalid(_):
        raise Rejected("JSON", role)

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)
        need(type(value) is dict, "JSON", role)
        return value
    except Rejected:
        raise
    except (ValueError, RecursionError, UnicodeError):
        raise Rejected("JSON", role) from None


def select(raw, target):
    need(type(target) is str and target in TARGETS, "DECLARATION", "target")
    need(type(raw) is bytes and 0 < len(raw) <= MAX_OBJECT, "CONTRACT", "contract")
    value = document(raw, "contract")
    need(
        set(value) == {"schema", "targets", "provider_export", "caller_export"}
        and value["schema"] == SCHEMA
        and type(value["targets"]) is dict
        and set(value["targets"]) <= set(TARGETS)
        and target in value["targets"],
        "CONTRACT",
        "contract",
    )
    for k in ("provider_export", "caller_export"):
        need(type(value[k]) is str and NAME.fullmatch(value[k]), "CONTRACT", "contract")
    need(value["provider_export"] != value["caller_export"], "CONTRACT", "contract")
    for key, row in value["targets"].items():
        platform, _, minos = TARGETS[key]
        need(
            type(row) is dict
            and set(row) == {"platform", "minimum_os", "provider", "caller"}
            and row["platform"] == platform
            and row["minimum_os"] == f"{minos}.0",
            "DECLARATION",
            "contract",
        )
        for role in ("provider", "caller"):
            record = row[role]
            need(
                type(record) is dict
                and set(record) == {"target", "sha256"}
                and record["target"] == key
                and type(record["sha256"]) is str
                and HEX.fullmatch(record["sha256"]),
                "DECLARATION",
                role,
            )
    return value


def version(n):
    return f"{n >> 16}.{(n >> 8) & 255}.{n & 255}"


def header(data, role, target):
    need(type(data) is bytes and 32 <= len(data) <= MAX_OBJECT, "INPUT", role)
    magic, cpu, subtype, kind, count, size, flags, reserved = struct.unpack_from("<8I", data)
    need((magic, cpu, subtype) == (0xFEEDFACF, 0x100000C, 0), "CPU", role)
    need(
        kind == 1
        and reserved == 0
        and flags in (0, 0x2000)
        and 1 <= count <= 32
        and size <= len(data) - 32,
        "MH_OBJECT",
        role,
    )
    commands = {}
    at = 32
    for _ in range(count):
        need(at + 8 <= 32 + size, "COMMANDS", role)
        code, n = struct.unpack_from("<II", data, at)
        need(n >= 8 and n % 8 == 0 and at + n <= 32 + size and code not in commands, "COMMANDS", role)
        commands[code] = (at, n)
        at += n
    need(at == 32 + size and set(commands) == {25, 50, 2, 11}, "COMMANDS", role)
    start, length = commands[50]
    need(length >= 24, "BUILD_VERSION", role)
    p, minimum, sdk, tools = struct.unpack_from("<4I", data, start + 8)
    need(length == 24 + 8 * tools and tools <= 8, "BUILD_VERSION", role)
    label, expected, minos = TARGETS[target]
    need(p == expected, "PLATFORM", role, expected, p)
    need(minimum == (minos << 16), "MINIMUM_OS", role, version(minos << 16), version(minimum))
    need(sdk == 0 or sdk >= minimum, "SDK", role)
    return (
        commands,
        at,
        dict(
            target=target,
            platform=label,
            platform_id=p,
            minimum_os=version(minimum),
            sdk=version(sdk),
            bytes=len(data),
            sha256=digest(data),
        ),
    )


def caller_contract(data, cmds, end, provider, export):
    """Single text section, one public caller, one import and one real BL relocation."""

    def require(ok, code="CALLER_LAYOUT"):
        need(ok, code, "caller")

    segment, n = cmds[25]
    syms, m = cmds[2]
    dyn, k = cmds[11]
    require((n, m, k) == (152, 24, 80))
    row = struct.unpack_from("<16s16sQQ8I", data, segment + 72)
    name, owner, addr, size, off, align, rel, num, flags, r1, r2, r3 = row
    require(
        name == b"__text".ljust(16, b"\0")
        and owner == b"__TEXT".ljust(16, b"\0")
        and addr == 0
        and align in (2, 3, 4)
        and end <= off
        and off % (1 << align) == 0
        and 0 < size <= 32768
        and size % 4 == 0
        and off + size <= rel <= len(data) - 8
        and rel % 4 == 0
        and num == 1
        and flags == 0x80000400
        and not (r1 or r2 or r3)
    )
    require(
        struct.unpack_from("<16s4Q4I", data, segment + 8) == (bytes(16), 0, size, off, size, 7, 7, 1, 0)
    )
    start, count, strings, total = struct.unpack_from("<4I", data, syms + 8)
    require(
        rel + 8 <= start
        and start % 8 == 0
        and 2 <= count <= 128
        and start + count * 16 == strings
        and strings + total == len(data)
        and total > 1
        and data[strings] == 0
        and data[-1] == 0
    )
    require(not any(data[end:off] + data[off + size : rel] + data[rel + 8 : start]))
    locals_ = count - 2
    require(
        struct.unpack_from("<18I", data, dyn + 8) == (0, locals_, locals_, 1, locals_ + 1, 1) + (0,) * 12
    )
    for i in range(count):
        at, t, section, desc, v = struct.unpack_from("<IBBHQ", data, start + 16 * i)
        require(0 < at < total and desc == 0, "SYMBOL")
        raw = data[strings + at :].split(b"\0", 1)[0]
        require(raw, "SYMBOL")
        if i < locals_:
            require((t, section) == (14, 1) and v < size and v % 4 == 0, "SYMBOL")
        elif i == locals_:
            require((raw, t, section, v) == (b"_" + export.encode(), 15, 1, 0), "SYMBOL")
        else:
            require((raw, t, section, v) == (b"_" + provider.encode(), 1, 0, 0), "SYMBOL")
    site, info = struct.unpack_from("<II", data, rel)
    require(
        site % 4 == 0
        and site + 4 <= size
        and info == (0x2D000000 | (count - 1))
        and data[off + site : off + site + 4] == b"\0\0\0\x94",
        "CALL",
    )
    return dict(offset=site, kind="ARM64_RELOC_BRANCH26", symbol=provider)


@dataclass(frozen=True)
class Pair:
    provider: bytes
    caller: bytes
    receipt: bytes

    def zip_bytes(self):
        out = BytesIO()
        with ZipFile(out, "w", compression=ZIP_STORED) as archive:
            for name, data in (
                ("provider.o", self.provider),
                ("caller.o", self.caller),
                ("receipt.json", self.receipt),
            ):
                archive.writestr(ZipInfo(name), data)
        return out.getvalue()


def check_pair(target, contract, provider, caller, checkers):
    spec = select(contract, target)
    item = spec["targets"][target]
    bind, inventory = checkers
    offered = spec["provider_export"]
    client = spec["caller_export"]
    reports = {}
    for role, data in (("provider", provider), ("caller", caller)):
        cmds, end, row = header(data, role, target)
        if role == "caller":
            row["call"] = caller_contract(data, cmds, end, offered, client)
        expected = (
            {"defined": {offered}, "undefined": set()}
            if role == "provider"
            else {"defined": {client}, "undefined": {offered}}
        )
        try:
            if role == "provider":
                result = bind(data, offered, target)
                need(result.binding["object_sha256"] == row["sha256"], "BINDER", role)
                row["text_sha256"] = result.binding["text_sha256"]
            need(inventory(data, "MACHO64", 0x100000C) == expected, "SYMBOL", role)
        except Rejected:
            raise
        except (ValueError, struct.error):
            raise Rejected("BINDER", role) from None
        need(item[role]["sha256"] == row["sha256"], "HASH", role)
        row["export"] = offered if role == "provider" else client
        reports[role] = row
    receipt = dict(
        schema="hia.apple-prelink.v1",
        ok=True,
        target=target,
        minimum_os=item["minimum_os"],
        contract_sha256=digest(contract),
        inputs=reports,
        linker_invoked=False,
        semantic_proof=False,
        execution_authorized=False,
    )
    return Pair(provider, caller, json.dumps(receipt, sort_keys=True, indent=2).encode() + b"\n")


def canonical_bundle(files):
    """The builder's ordered, stored, ordinary ZIP profile. Nothing is extracted."""
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name in sorted(set(files) - {"manifest.json"}) + ["manifest.json"]:
            archive.writestr(ZipInfo(name), files[name])
    return buf.getvalue()


def read_bundle(raw):
    need(type(raw) is bytes and 22 <= len(raw) <= MAX_BUNDLE, "BUNDLE", "bundle")
    signature, disk, first, entries, total, length, offset, comment = struct.unpack_from(
        "<I4HIIH", raw, len(raw) - 22
    )
    need(
        signature == 0x06054B50
        and disk == first == comment == 0
        and 8 <= entries == total <= 10
        and length <= 8192
        and length + offset == len(raw) - 22,
        "BUNDLE",
        "bundle",
    )
    try:
        with ZipFile(BytesIO(raw)) as archive:
            infos = archive.infolist()
            names = {i.filename for i in infos}
            need(
                8 <= len(infos) <= 10
                and len(names) == len(infos)
                and {"manifest.json", "source.hepta", "program.core.hepta"} <= names,
                "BUNDLE",
                "bundle",
            )
            for i in infos:
                need(
                    i.filename == i.orig_filename
                    and re.fullmatch(r"[a-zA-Z0-9_.-]{1,96}", i.filename)
                    and i.compress_type == ZIP_STORED
                    and not i.flag_bits
                    and 0 < i.file_size == i.compress_size <= len(raw)
                    and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG),
                    "BUNDLE",
                    "bundle",
                )
            need(sum(i.file_size for i in infos) < len(raw), "BUNDLE", "bundle")
            files = {i.filename: archive.read(i) for i in infos}
        need(canonical_bundle(files) == raw, "BUNDLE", "bundle")
        return files
    except Rejected:
        raise
    except (BadZipFile, RuntimeError, ValueError, EOFError, struct.error, OSError, IndexError):
        raise Rejected("BUNDLE", "bundle") from None


def check_bundle(target, contract, raw, caller, checkers):
    """Select exactly one provider. Unselected objects receive no semantic approval."""
    spec = select(contract, target)
    files = read_bundle(raw)
    manifest = document(files["manifest.json"], "bundle")
    rows = manifest.get("objects")
    need(type(rows) is dict and target in rows, "BUNDLE_TARGET", "bundle")
    win = "x86_64-pc-windows-msvc"
    mac, device, sim = "arm64-apple-macos13", "arm64-apple-ios16", "arm64-apple-ios16-simulator"
    android = "aarch64-linux-android"
    required = {mac, device, android, "aarch64-unknown-linux-gnu", "x86_64-unknown-linux-gnu"}
    number = 3 if win in rows else 2 if sim in rows else 1
    need(
        required <= set(rows) <= required | {sim, win}
        and manifest.get("schema") == f"hepta.hia.portable-scalar-object-set.v{number}"
        and manifest.get("export") == spec["provider_export"],
        "MANIFEST",
        "bundle",
    )
    source = files["source.hepta"]
    core = files["program.core.hepta"]
    need(
        manifest.get("source") == dict(bytes=len(source), sha256=digest(source))
        and type(manifest["source"]["bytes"]) is int
        and manifest.get("core_sha256") == digest(core),
        "SOURCE",
        "bundle",
    )
    paths = set()
    for name, row in rows.items():
        path = name + (".obj" if name == win else ".o")
        need(type(row) is dict and row.get("path") == path and path in files, "MANIFEST", "bundle")
        data = files[path]
        need(
            type(row.get("bytes")) is int
            and row["bytes"] == len(data)
            and row.get("sha256") == digest(data),
            "MANIFEST_HASH",
            "bundle",
        )
        paths.add(path)
    need(
        paths | {"manifest.json", "source.hepta", "program.core.hepta"} == set(files),
        "MANIFEST",
        "bundle",
    )
    row = rows[target]
    profile = (
        {
            "backend": "macos-arm64-scalar-object-hosted",
            "profile": "hepta.hia.program.macos-arm64-scalar-object-hosted.v1",
        }
        if target == mac
        else {"backend": "experimental-" + TARGETS[target][0] + "-scalar", "registered_backend": False}
    )
    need(
        set(row) == {"path", "bytes", "sha256", "format", "imports"} | set(profile)
        and row.get("format") == "MACHO64"
        and row.get("imports") == []
        and all(type(row[k]) is type(v) and row[k] == v for k, v in profile.items()),
        "MANIFEST",
        "bundle",
    )
    pair = check_pair(target, contract, files[row["path"]], caller, checkers)
    receipt = json.loads(pair.receipt)
    need(
        manifest.get("common_text")
        == {
            "targets": [mac, android, device] + ([sim] if sim in rows else []),
            "sha256": receipt["inputs"]["provider"]["text_sha256"],
        },
        "COMMON_TEXT",
        "bundle",
    )
    receipt["bundle"] = {
        "sha256": digest(raw),
        "path": row["path"],
        "source_sha256": digest(source),
        "core_sha256": digest(core),
        "schema": manifest["schema"],
    }
    return Pair(
        pair.provider, pair.caller, json.dumps(receipt, sort_keys=True, indent=2).encode() + b"\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--checkout", type=Path, required=True, help="Trusted, reviewed Hepta source tree"
    )
    parser.add_argument("--target", required=True, help="Explicit target triple: " + ", ".join(TARGETS))
    parser.add_argument(
        "--contract", type=Path, required=True, help="Independently trusted JSON contract"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--provider", type=Path, help="HIA thin Mach-O provider")
    group.add_argument("--bundle", type=Path, help="Unchanged HIA portable scalar ZIP")
    parser.add_argument("--caller", type=Path, required=True, help="Thin arm64 caller object")
    parser.add_argument(
        "--pair-zip", action="store_true", help="Return exact checked snapshots and JSON in a ZIP"
    )
    args = parser.parse_args()
    try:
        contract = capture(args.contract, "contract", MAX_OBJECT)
        select(contract, args.target)
        checkers = official(args.checkout)
        caller = capture(args.caller, "caller", MAX_OBJECT)
        if args.bundle is not None:
            pair = check_bundle(
                args.target, contract, capture(args.bundle, "bundle", MAX_BUNDLE), caller, checkers
            )
        else:
            pair = check_pair(
                args.target, contract, capture(args.provider, "provider", MAX_OBJECT), caller, checkers
            )
    except Rejected as err:
        print(json.dumps(err.detail, sort_keys=True), file=sys.stderr)
        return 2
    sys.stdout.buffer.write(pair.zip_bytes() if args.pair_zip else pair.receipt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
