# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional fixed HIA composition for the narrower borrowed-byte v9 profile."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FRONT = "5f1b5ac0a22a36a5567e553f5e8e38949a11cc62dae32649abbf3cdbaf4a2cbd"
HELPER = "9864218ee1bb13dec175fd55fc2724af3ee826be51f9fa5d6ba7f1654c9c2202"
SOURCE = "b47956033d0c239d6c27f4248f8b67310e26e000b4f454c742229422945f0182"
EXECUTABLE = "c1cf9e01e153a80dbe4f08acc7184b0001ef599a609906121376e194a57b0d86"
V9 = "d19aee29e800cef90cf618211412d52211f9a47731af843e111a7b2277ac1585"
BYTE_ABI = "41df0bc9d50f92d08e1f30b301924ce8d13d2e4cbc099e7bab49bd01380aa43a"


def digest(data):
    return sha256(data).hexdigest()


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def combined(base, helper):
    """Exact source-level edits. No opt-in change to either hosted producer."""
    pairs = [
        (b"fn f5(v0:u64)", b"fn f5(v0:u64,v7:mutbuf)"),
        (b"call f5(v158)", b"call f5(v158,v155)"),
        (b"call f5(v4)", b"call f5(v4,v1)"),
        (b"int.div.checked(v5,v14)", b"call f25(v5,v14,v1)"),
        (b"int.div.checked(v10,v14)", b"call f25(v10,v14,v1)"),
        (b"int.div.checked(v61,v62)", b"call f25(v61,v62,v59)"),
        (b"int.div.checked(v62,v73)", b"call f25(v62,v73,v59)"),
    ]
    for old, new in pairs:
        need(base.count(old) == 1, "source occurrence")
        base = base.replace(old, new)
    source = base + helper.split(b"\n", 3)[3]
    need(digest(source) == SOURCE and b"int.div.checked" not in source, "composed source")
    return source


def objects(program, api, inspect_symbols):
    need(not program.scalar_entrypoints, "unexpected scalar helper exposed")
    rows = []
    for target in (api.base.TARGET, api.ANDROID):
        parameters = dict(target=target, foreign_buffer_exports=(("f0", 32768),))
        image = api.emit_v9_object(program, **parameters)
        report = json.loads(image.manifest)
        public = [symbol["name"] for symbol in report["symbols"] if symbol["global"]]
        inventory = inspect_symbols(image.object_bytes, "ELF64", 183)
        need(image == api.emit_v9_object(program, **parameters) and
             report["core_sha256"] == program.sha256 and report["target"] == target and
             report["object_sha256"] == digest(image.object_bytes) and
             public == ["f0"] and inventory["defined"] == {"f0"} and
             inventory["undefined"] <= {"abort", "memset"}, "explicit object and imports")
        rows.append(dict(target=target, object_sha256=report["object_sha256"],
                         text_sha256=report["text_sha256"], object_bytes=len(image.object_bytes),
                         imports=report["imports"], global_symbols=public,
                         hosted_implementation_sha256=report["implementation_sha256"]))
    need(rows[0]["object_sha256"] == rows[1]["object_sha256"], "ELF mismatch")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--prove", action="store_true")
    args = parser.parse_args()
    root = args.hepta.resolve(strict=True)
    path = HERE / "word_input.py"
    need(sys.platform == "linux" and sys.flags.isolated and sys.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ) and
         not path.is_symlink() and digest(path.read_bytes()) == FRONT, "clean Linux -IB")
    front = runpy.run_path(str(path))
    back = front["module"]("native_a64.py", front["NATIVE"])
    windows = front["module"]("trial_windows.py", back["TRIAL"])
    trial, matrix, *_ = windows["setup"](root)
    checked = trial["checked"]
    checked(root / "hepta/hia_native_aarch64_byte_abi.py", BYTE_ABI)
    checked(root / "hepta/hia_v9_aarch64.py", V9)
    from hepta.hia_agent_assembly import assemble_program
    from hepta import hia_v9_aarch64 as api
    from hepta.object_symbols import inspect_object_symbols

    first = checked(HERE / "word_input.hepta", front["SOURCE"])
    original = checked(HERE / "native_a64.hepta", back["EMITTER"])
    helper = checked(HERE / "word_quotient.hepta", HELPER)
    replacement = combined(original, helper)
    host_tools = {}
    for name, source in (("frontend", first), ("emitter", replacement)):
        program = assemble_program(source)
        host_tools[name] = dict(source_sha256=digest(source), core_sha256=program.sha256,
                                objects=objects(program, api, inspect_object_symbols))
    proof = None
    if args.prove:
        proof = front["module"]("word_quotient.py", "41b176019a77463343304c1cb4205c175e1c6da463eb60d0a3f3eb27bbe0b57d")["prove"](program)
    compiler = args.compiler.resolve(strict=True)
    seed = digest(compiler.read_bytes())
    need(seed in back["SEEDS"], "compiler identity")
    text_trace, object_trace, inputs = sha256(), sha256(), {}
    denied = 0
    with TemporaryDirectory(prefix="hia-v9-cross-") as work:
        def run(path, data, reject=False):
            result = subprocess.run([str(path)], cwd=work, input=data, capture_output=True,
                                    env={"LANG":"C", "LC_ALL":"C"}, timeout=60)
            need(not result.stderr and ((reject and result.returncode > 0 and not result.stdout) or
                 (not reject and result.returncode == 0 and result.stdout)),
                 (path.name, digest(data), result.returncode))
            return result.stdout

        def build(name, source, expected):
            image = run(compiler, source)
            need(digest(image) == expected and run(compiler, source) == image,
                 ("binary identity", digest(image)))
            path = Path(work).resolve() / name
            path.write_bytes(image)
            path.chmod(0o500)
            need(path.read_bytes() == image, "binary changed")
            return path

        parse = build("parse", first, front["EXECUTABLE"])
        emit = build("emit", replacement, EXECUTABLE)
        for name, text, pin, _ in windows["sources"](trial, matrix):
            for mode in range(7):
                packet = run(parse, front["request"](text.encode("ascii"), mode))
                output = run(emit, packet)
                if mode == 0:
                    inputs[name] = packet
                trace = text_trace if mode == 0 else object_trace
                trace.update((digest(packet)+digest(output)+"\n").encode("ascii"))
        for _, data in back["negatives"](inputs):
            run(emit, data, reject=True)
            denied += 1
        need(digest(compiler.read_bytes()) == seed and digest(parse.read_bytes()) == front["EXECUTABLE"]
             and digest(emit.read_bytes()) == EXECUTABLE, "changed executable")
    need(len(inputs) == 42 and denied == 265 and text_trace.hexdigest() == back["TRACE"] and
         object_trace.hexdigest() == back["OBJECT_TRACE"], "behavioral trace")
    return dict(schema="hepta.experiment.unsigned-word-portable-tools.v1",
                compiler_sha256=seed, host_tools=host_tools, helper_sha256=HELPER,
                x64_emitter_sha256=EXECUTABLE, x64_checked_results=7*len(inputs),
                x64_refusals=denied, text_trace_sha256=text_trace.hexdigest(),
                packaging_trace_sha256=object_trace.hexdigest(), quotient_step=proof,
                a64_cross_compiled=True, a64_linked=False, a64_executed=False,
                device_accessed=False, production_selection=False)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
