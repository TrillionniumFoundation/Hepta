"""Link-only SDK-free cross-check with local ld64.lld and Hepta's existing call writer."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from package import run as r, build  # noqa: E402


def trusted(name, pin):
    p = Path(sys.argv[1]).resolve() / "hepta" / (name + ".py")
    b = p.read_bytes()
    assert r.sha(b) == pin
    m = ModuleType(name)
    exec(compile(b, name, "exec"), vars(m))
    return m


def main():
    assert (
        __debug__
        and sys.flags.isolated
        and sys.flags.no_site
        and sys.dont_write_bytecode
    )
    writer = trusted(
        "hia_machine_aarch64_macho",
        "dfec5b7a97c3dbce35b82cf329570b54fbcf7c5ffad8d224c0b61d57e317294a",
    )
    direct = trusted(
        "hia_machine_aarch64_direct",
        "3dc939414a1c69e5db69a818123e89389b4b3d51eb739443f05fd25f8c52ecf0",
    )
    ld = str(Path(sys.argv[2]).resolve(strict=True))
    assert subprocess.check_output([ld, "--version"]).startswith(b"LLD 20.1.8 ")
    zipdata = build()
    assert zipdata == (HERE / "arm-leaf-mac.zip").read_bytes()
    pins, files, _ = r.read_package(zipdata)
    report = []
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        root = Path(d)
        for idx, (platform, minos) in enumerate(
            (("macos", "13"), ("ios", "16"), ("ios-simulator", "16"))
        ):
            for name in r.NAMES:
                code = direct.A64Code()
                code.push("x29")
                code.mov_rr("x29", "sp")
                code.call(name)
                code.leave()
                code.ret()
                words, calls = code.finalize()
                relocs = [
                    dict(
                        kind="branch26",
                        offset=v["offset"],
                        symbol=v["symbol"],
                        addend=0,
                    )
                    for v in calls
                ]
                symbols = [
                    {
                        "name": "probe_" + name,
                        "offset": 0,
                        "size": len(words),
                        "global": True,
                    }
                ]
                obj = writer.write_macho_object(
                    words, symbols, relocs, platform=platform
                )
                (root / ("probe_" + name + ".o")).write_bytes(obj)
            for alt in (0, 1):
                members = r.release(pins, files, idx, alt)
                for name, (obj, _) in members.items():
                    (root / (name + ".o")).write_bytes(obj)
                for layout in (0, 1):
                    order = list(r.NAMES) + ["probe_" + n for n in r.NAMES]
                    if layout:
                        order.reverse()
                    (root / "order.txt").write_text(
                        "".join("_" + n + "\n" for n in order)
                    )
                    cmd = [
                        ld,
                        "-arch",
                        "arm64",
                        "-dylib",
                        "-no_adhoc_codesign",
                        "-no_deduplicate",
                        "-platform_version",
                        platform,
                        minos,
                        minos,
                        "-order_file",
                        "order.txt",
                        *[n + ".o" for n in order],
                        "-o",
                        "dry.dylib",
                    ]
                    subprocess.run(
                        cmd,
                        check=True,
                        cwd=root,
                        env={"PATH": "/usr/bin:/bin", "TMPDIR": d},
                        timeout=30,
                    )
                    image = (root / "dry.dylib").read_bytes()
                    labels, off, size, addr, nrel = r.macho(image, 6, idx)
                    assert not nrel
                    assert sorted(order, key=lambda n: labels["_" + n]) == order
                    for name, (_, b) in members.items():
                        start = labels["_" + name]
                        assert image[start : start + len(b)] == b and start % 16 == 0
                        at = labels["_probe_" + name] + 8
                        op = int.from_bytes(image[at : at + 4], "little")
                        imm = op & 0x3FFFFFF
                        assert (
                            op >> 26 == 0x25
                            and at + 4 * (imm - (1 << 26) if imm >= 1 << 25 else imm)
                            == start
                        )
                    if idx:
                        r.inspect_link(image, idx, members)
                    report.append(
                        dict(
                            platform=platform,
                            alt=alt,
                            layout=layout,
                            edges=5,
                            rx=True,
                            static_only=True,
                            first=order[0],
                        )
                    )
    return dict(
        linker="LLD 20.1.8",
        sdk=False,
        linked_images=len(report),
        cases=report,
        caller="Hepta A64Code probe",
        executed=False,
        zip_sha256=r.sha(zipdata),
    )


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True))
