# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-build both HIA tools as objects. No linking, publication or execution."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
FRONT = "5f1b5ac0a22a36a5567e553f5e8e38949a11cc62dae32649abbf3cdbaf4a2cbd"
BYTE_ABI = "41df0bc9d50f92d08e1f30b301924ce8d13d2e4cbc099e7bab49bd01380aa43a"
V9 = "d19aee29e800cef90cf618211412d52211f9a47731af843e111a7b2277ac1585"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, reason):
    if not ok:
        raise AssertionError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    root = parser.parse_args().hepta.resolve(strict=True)
    path = HERE / "word_input.py"
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ) and
         not path.is_symlink() and digest(path.read_bytes()) == FRONT, "reviewed clean -IB")
    front = runpy.run_path(str(path))
    back = front["module"]("native_a64.py", front["NATIVE"])
    windows = front["module"]("trial_windows.py", back["TRIAL"])
    trial, *_ = windows["setup"](root)
    checked = trial["checked"]
    checked(root / "hepta/hia_native_aarch64_byte_abi.py", BYTE_ABI)
    checked(root / "hepta/hia_v9_aarch64.py", V9)
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_program_aarch64_direct as linux
    from hepta import hia_v9_aarch64 as borrowed
    from hepta.object_symbols import inspect_object_symbols
    from hepta.hia_program import verify_program

    def inspect(image, public):
        symbols = inspect_object_symbols(image.object_bytes, "ELF64", 183)
        need(symbols["defined"] == frozenset(public) and symbols["undefined"] <= {"abort","memset"}
             and image.object_bytes.count(image.text_bytes) == 1, "ABI inventory")
        return dict(exports=sorted(public), imports=sorted(symbols["undefined"]),
                    object_bytes=len(image.object_bytes), text_bytes=len(image.text_bytes),
                    object_sha256=digest(image.object_bytes), text_sha256=digest(image.text_bytes))

    rows = []
    loans = (("f0", 32768),)
    for filename, pin, scalar in (
            ("word_input.hepta", front["SOURCE"], set()),
            ("native_a64.hepta", back["EMITTER"], {"f5"})):
        source = checked(HERE / filename, pin)
        program = assemble_program(source)
        need(verify_program(program.canonical_bytes).sha256 == program.sha256 and
             program.scalar_entrypoints == scalar, "verified program and scalar exports")
        functions = program.as_dict()["functions"]
        ops = {instruction["op"] for fn in functions for block in fn["blocks"]
               for instruction in block["ops"]}
        params = dict(target=linux.TARGET, foreign_buffer_exports=loans)
        obj = linux.emit_program_aarch64_direct(program, **params)
        need(obj.core_sha256 == program.sha256 and obj.foreign_buffer_exports == loans and
             obj == linux.emit_program_aarch64_direct(program, **params), "Linux object replay")
        row = dict(source=filename, source_sha256=pin, core_sha256=program.sha256,
                   functions=len(functions), target=linux.TARGET, profile=obj.profile,
                   hosted_sources_sha256=obj.implementation_sha256, loans=loans,
                   additional_scalar_exports=sorted(scalar), **inspect(obj, {"f0"} | scalar))
        gap = sorted(ops - borrowed.OPS - borrowed.WORDS)
        row["android_unsupported_operations"] = gap
        params["target"] = borrowed.ANDROID
        if gap:
            need(gap == ["int.div.checked"], "unexpected Android operation gap")
            try:
                borrowed.emit_v9_object(program, **params)
            except linux.HIAProgramAArch64DirectRejected as error:
                need("unreviewed operation int.div.checked" in str(error), "wrong Android refusal")
                row["android"] = dict(target=borrowed.ANDROID, refused=True, operation=gap[0])
            else:
                raise AssertionError("Android profile silently changed")
        else:
            mobile = borrowed.emit_v9_object(program, **params)
            report = json.loads(mobile.manifest)
            need(report["core_sha256"] == program.sha256 and
                 mobile == borrowed.emit_v9_object(program, **params), "Android object replay")
            row["android"] = dict(target=borrowed.ANDROID, refused=False,
                                  profile=report["profile"], **inspect(mobile, {"f0"}))
        rows.append(row)
    return dict(schema="hepta.experiment.unsigned-word-tools-a64-cross.v1", rows=rows,
                linked=False, executed=False, device_accessed=False, hosted_reference=True,
                complete_application=False, production_selection=False)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
