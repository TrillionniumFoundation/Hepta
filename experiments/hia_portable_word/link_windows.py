# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-link fixed COFF fixtures and inspect the produced bytes. No PE is loaded."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TRIAL = "6014d402f453968d68d40cf2ecec2dead28908ae0020721801ad5fcd76b696d4"
CAPTURE = "9e57d955ec8456ebee4b78148c8542faaf3142f9521b17e171749ca7349733a7"


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def digest(data):
    return sha256(data).hexdigest()


def inspect(image, machine, name, expected):
    """Closed one-export, no-entry DLL check, at its actual export address."""
    need(image[:2] == b"MZ" and len(image) <= 65536, "DOS header")
    header = unpack_from("<I", image, 60)[0]
    need(image[header:header+4] == b"PE\0\0", "PE signature")
    cpu, count, stamp, _, _, size, flags = unpack_from("<HHIIIHH", image, header+4)
    need(cpu == machine and 1 <= count <= 8 and stamp == 0 and flags & 0x2000, "machine or DLL")
    opt = header+24
    need(size >= 240 and unpack_from("<H", image, opt)[0] == 0x20b and
         unpack_from("<I", image, opt+16)[0] == 0 and
         unpack_from("<I", image, opt+108)[0] == 16, "PE32+ with no entry")
    tables = [unpack_from("<II", image, opt+112+8*i) for i in range(16)]
    need(all(tables[i] == (0,0) for i in (1,9,11,12,13)), "imports, TLS or delay table")
    sections = []
    for i in range(count):
        tag, extent, rva, raw, offset, _, _, _, _, permissions = unpack_from(
            "<8sIIIIIIHHI", image, opt+size+40*i)
        need(0 < extent <= raw and offset+raw <= len(image), "section extent")
        sections.append((tag.rstrip(b"\0"), extent, rva, offset, permissions))

    def at(rva, n):
        matches = [offset+rva-base for _, extent, base, offset, _ in sections
                   if base <= rva and rva+n <= base+extent]
        need(len(matches) == 1, "ambiguous or absent data")
        return matches[0]

    export, extent = tables[0]
    need(extent >= 40, "export directory")
    directory = at(export, extent)
    functions, names, address_list, name_list, ordinal_list = unpack_from("<5I", image, directory+20)
    need(functions == names == 1 and unpack_from("<H", image, at(ordinal_list,2))[0] == 0,
         "export inventory")
    name_rva = unpack_from("<I", image, at(name_list,4))[0]
    raw = name.encode("ascii") + b"\0"
    address = at(name_rva,len(raw))
    need(image[address:address+len(raw)] == raw, "export spelling")
    rva = unpack_from("<I", image, at(address_list,4))[0]
    need(not export <= rva < export+extent, "forwarded export")
    text, = [s for s in sections if s[0] == b".text"]
    need(text[2] == rva and text[1] == len(expected) and
         (text[4] & 0xe0000000) == 0x60000000, "export must span one RX text section")
    start = at(rva,len(expected))
    need(image[start:start+len(expected)] == expected, "linked instructions changed")
    return dict(image_bytes=len(image), image_sha256=digest(image), export_rva=rva,
                export=name, text_sha256=digest(expected), entry_rva=0, imports=[])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    root = parser.parse_args().hepta.resolve(strict=True)
    path = HERE / "trial_windows.py"
    need(not path.is_symlink() and digest(path.read_bytes()) == TRIAL, "Windows trial pin")
    reviewed = runpy.run_path(str(path))
    trial, matrix, win, _, checker = reviewed["setup"](root)
    trial["checked"](root / "hepta/clang_capture.py", CAPTURE)
    from hepta.clang_capture import run_bounded
    from hepta.hia_agent_assembly import assemble_program
    # Keep the driver's basename. It selects LLD's COFF interface.
    driver = shutil.which("lld-link-21") or shutil.which("lld-link")
    need(driver, "existing lld-link required")
    tool = Path(driver).absolute()
    tool_pin = digest(tool.read_bytes())
    rows = []
    with TemporaryDirectory(prefix="hia-coff-") as temporary:
        work = Path(temporary)
        environment = {"LANG":"C", "LC_ALL":"C", "HOME":str(work), "TMPDIR":str(work)}

        def call(folder, *flags):
            response = run_bounded([str(tool), *flags], cwd=folder, env=environment,
                                   timeout=30, stdout_limit=65536, stderr_limit=65536)
            need(response.returncode == 0, ("linker status", response.returncode, flags,
                 response.stderr[:180]))
            return response

        version = call(work, "--version").stdout.splitlines()[0]
        for name, source, pin, _ in reviewed["sources"](trial, matrix):
            core = assemble_program(source)
            need(pin is None or pin == core.sha256, "Core")
            symbol = core.as_dict()["functions"][0]["name"]
            for target, machine in win["MACHINES"].items():
                product = win["emit"](core, target=target)
                obj, archive = product.object_bytes, product.library_bytes
                need(checker["read_library"](archive, symbol) == obj and
                     checker["read_object"](obj, machine, symbol) == product.text_bytes, "COFF")
                base = work / ("case-" + str(len(rows)))
                base.mkdir()
                (base / "word.obj").write_bytes(obj)
                call(base, "/lib", "/out:reference.lib", "word.obj")
                ref = (base / "reference.lib").read_bytes()
                need((base / "word.obj").read_bytes() == obj and ref == archive, "LLD archive mismatch")
                outputs = []
                for suffix, material in (("obj", obj), ("lib", archive)):
                    folder = base / suffix
                    folder.mkdir()
                    input_file = folder / ("word." + suffix)
                    input_file.write_bytes(material)
                    # An explicit exported symbol pulls the sole archive member.
                    call(folder, "/nodefaultlib", "/noentry", "/dll", "/noimplib", "/timestamp:0",
                         "/machine:"+win["TARGETS"][machine][0], "/export:"+symbol, "/out:word.dll",
                         input_file.name)
                    need(input_file.read_bytes() == material, "changed input")
                    outputs.append((folder / "word.dll").read_bytes())
                need(outputs[0] == outputs[1], "object and archive links differ")
                rows.append(dict(name=name, target=target, core_sha256=core.sha256,
                                 object_sha256=digest(obj), library_sha256=digest(archive),
                                 **inspect(outputs[0], machine, symbol, product.text_bytes)))
    need(len(rows) == 84 and digest(tool.read_bytes()) == tool_pin, "inventory or linker identity")
    return dict(schema="hepta.experiment.unsigned-word-pe-link.v1", driver_sha256=TRIAL,
                linker_sha256=tool_pin, linker_version=version, rows=rows,
                original_archives=len(rows), identical_reference_archives=len(rows),
                pe_link_count=2*len(rows), identical_pe_pairs=len(rows), linked_text_checks=len(rows),
                loaded=False, native_execution=False, device_accessed=False, deployment_authorized=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
