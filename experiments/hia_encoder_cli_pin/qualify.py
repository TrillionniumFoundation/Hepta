"""Exercise both ordinary, installed hia build parsers in a new empty directory."""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


ASSEMBLY = b"""hia-asm.v1 hepta.hia.program.v8 agent_entry
fn calculate(x:u32) -> (u32) effects() entry(entry)
block entry(x:u32)
  one:u32 = const() {"value":1}
  y:u32 = int.add.wrap(x,one)
  ret(y)
end
fn caller(input:u32) -> (u32) effects() entry(entry)
block entry(input:u32)
  answer:u32 = call(input) {"function":"calculate"}
  ret(answer)
end
"""


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def exercise(cli, encoder, pin):
    import hepta
    package = Path(hepta.__file__).resolve()
    entry = Path(sys.executable).parent / "hia"
    require(sys.prefix != sys.base_prefix and package.is_relative_to(Path(sys.prefix))
            and "site-packages" in package.parts and sys.flags.isolated and entry.is_file(),
            "run with the installed virtual environment's python -I")
    require(digest(encoder) == pin, "encoder pin differs")
    selection = json.loads(encoder.read_bytes())
    image = encoder.parent / selection["image_path"]
    require(digest(image) == selection["image_sha256"], "encoder image differs")
    expected = {**selection, "manifest_sha256": pin}
    del expected["image_path"]
    base = {"PATH": "", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
            "PYTHON_COLORS": "0", "COLUMNS": "80", "LINES": "24", "TERM": "dumb"}
    path_flag = ["--encoding-manifest", str(encoder)]
    pin_flag = ["--encoding-manifest-sha256", pin]
    wrong = ("1" if pin[0] == "0" else "0") + pin[1:]
    witness = None
    outcomes = {}
    objects = []
    errors = {}
    receipts = []
    invocations = 0
    linked = 0
    with TemporaryDirectory(prefix="hia-pinned-object-") as temporary:
        d = Path(temporary)
        (d / "input.hepta").write_bytes(ASSEMBLY)
        (d / "invalid.hepta").write_bytes(ASSEMBLY.replace(b"int.add.wrap", b"invalid.op"))
        bad = d / "wrong-source.json"
        bad.write_text(json.dumps({**selection, "source_sha256": "0" * 64}))
        altered = d / "changed.bin"
        original = image.read_bytes()
        altered.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        changed = d / "changed.json"
        changed.write_text(json.dumps({**selection, "image_path": altered.name}))
        variants = [
            ("partial-pin", path_flag, {}, "input.hepta"),
            ("partial-manifest", pin_flag, {}, "input.hepta"),
            ("bad-digest", path_flag + ["--encoding-manifest-sha256", wrong], {}, "input.hepta"),
            ("relative", ["--encoding-manifest", "encoder.json"] + pin_flag, {}, "input.hepta"),
            ("native-compiler", path_flag + pin_flag + ["--selfhost-manifest", str(encoder)], {}, "input.hepta"),
            ("non-native", path_flag + pin_flag + ["--backend", "aarch64-direct"], {}, "input.hepta"),
            ("changed-source", ["--encoding-manifest", str(bad),
                                "--encoding-manifest-sha256", digest(bad)], {}, "input.hepta"),
            ("changed-image", ["--encoding-manifest", str(changed),
                               "--encoding-manifest-sha256", digest(changed)], {}, "input.hepta"),
            ("ambient-encoder", path_flag + pin_flag,
             {"HEPTA_HIA_MACHINE_ENCODING_MANIFEST": str(encoder)}, "input.hepta"),
            ("ambient-state", path_flag + pin_flag,
             {"HEPTA_HIA_MACHINE_STATE_MANIFEST": "/missing"}, "input.hepta"),
            ("invalid-core", path_flag + pin_flag, {}, "invalid.hepta"),
            ("occupied", path_flag + pin_flag, {}, "input.hepta"),
        ]
        for mode, env in (("reference", base), ("hia", {**base, "HEPTA_HIA_CLI_MANIFEST": str(cli)})):
            def invoke(*argv, extra=None):
                nonlocal invocations
                invocations += 1
                return subprocess.run([entry, *argv], env={**env, **(extra or {})},
                                      cwd=d, timeout=30, capture_output=True)

            core = invoke("import-assembly", "input.hepta")
            require(core.returncode == 0 and not core.stderr, "assembly import failed")
            if mode == "reference":
                (d / "core.json").write_bytes(core.stdout)
            require(core.stdout == (d / "core.json").read_bytes(), "Core imports differ")
            for name, flags, extra, source in variants:
                dest = d / ("reject-" + name + ".o")
                if name == "occupied":
                    dest.write_bytes(b"keep")
                outcome = invoke("build", source, "-o", dest.name, *flags, extra=extra)
                require(outcome.returncode == 2 and (outcome.stdout or outcome.stderr),
                        (name, outcome.returncode, outcome.stdout[:180], outcome.stderr[:180]))
                if name == "occupied":
                    require(dest.read_bytes() == b"keep", "replaced existing output")
                    dest.unlink()
                else:
                    require(not os.path.lexists(dest), "published after " + name)
                errors.setdefault(name, (outcome.stdout, outcome.stderr))
                require(errors[name] == (outcome.stdout, outcome.stderr),
                        "different refusal diagnostics for " + name)
            for source in ("input.hepta", "core.json"):
                for case, flags in (("before", []), ("pinned", path_flag + pin_flag), ("after", [])):
                    dest = d / ("-".join((mode, source, case)) + ".o")
                    call = invoke("build", source, "-o", dest.name, "--backend", "native", *flags)
                    require(call.returncode == 0 and not call.stderr, (call.returncode, call.stderr[:200]))
                    result = json.loads(call.stdout)
                    require(result["ok"] and result["output"] == str(dest)
                            and result["artifact_sha256"] == result["object_sha256"] == digest(dest)
                            and not result["claims"]["fallback_used"]
                            and not result["claims"]["native_execution_qualified"]
                            and not result["claims"]["external_linker_used"], "build receipt differs")
                    pinned = case == "pinned"
                    if pinned:
                        require(result["machine_encoding"] == expected and sum(result["encoding_calls"].values()) > 0,
                                "pinned byte owner receipt differs")
                        witness = witness or result["encoding_calls"]
                        require(witness == result["encoding_calls"], "encoder calls differ")
                    else:
                        require("machine_encoding" not in result and "encoding_calls" not in result,
                                "ordinary build retained explicit selection")
                    key = "pinned" if pinned else "default"
                    outcomes.setdefault(key, result["implementation_sha256"])
                    require(outcomes[key] == result["implementation_sha256"], "unstable implementation")
                    objects.append(digest(dest))
                    receipts.append(result["core_sha256"])
                    # A separate conformance observation after the CLI exits.
                    # The product command has empty PATH and never runs the object.
                    shared = dest.with_suffix(".so")
                    subprocess.run([shutil.which("ld"), "-shared", "-z", "defs", "-z", "noexecstack",
                                    "-z", "now", "-z", "relro", "-o", shared, dest, "-lc"],
                                   timeout=20, check=True, capture_output=True)
                    lib = ctypes.CDLL(str(shared))
                    for symbol in ("caller", "calculate"):
                        fn = getattr(lib, symbol)
                        fn.argtypes = (ctypes.c_uint32,)
                        fn.restype = ctypes.c_uint32
                        for number in (0, 1, 7, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff):
                            require(fn(number) == (number + 1) & 0xffffffff, "u32 execution differs")
                            linked += 1
        require(len(set(objects)) == len(set(receipts)) == 1, "Core or ELF object bytes differ")
        require(outcomes["default"] != outcomes["pinned"], "producer identity did not change")
        require(not any(d.glob(".hia-*")), "staging directory leaked")
    return {"schema": "hia.encoder.installed-object-cli-comparison.v1", "status": "PASS",
            "python": sys.version.split()[0], "installed_virtualenv_only": True,
            "cli_bundle_sha256": digest(cli), "encoder": expected,
            "parsers": ["reference", "hia"], "cli_path_empty": True,
            "input_grammars": ["hia-asm.v1", "hepta.hia.program.v8"], "cli_invocations": invocations,
            "ordinary_and_pinned_objects": len(objects), "pinned_objects": 4,
            "refusals_per_parser": sorted(errors), "equal_refusal_diagnostics": True,
            "core_sha256": receipts[0], "object_sha256": objects[0],
            "encoder_calls_per_pinned_build": witness, "implementation_sha256": outcomes,
            "separately_linked_u32_observations": linked, "worker_route_changed": False,
            "whole_toolchain_selfhost_claimed": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli-manifest", type=Path, required=True)
    parser.add_argument("--encoding-manifest", type=Path, required=True)
    parser.add_argument("--encoding-manifest-sha256", required=True)
    args = parser.parse_args()
    result = exercise(args.cli_manifest.absolute(), args.encoding_manifest.absolute(),
                      args.encoding_manifest_sha256)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
