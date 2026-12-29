"""Independently compare the native author and its keyword-compiler replay."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = ROOT / "examples/hia_bootstrap"
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_names import profile_source
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_scalar_leaf_immediates_native import _frame
from hepta.hia_scalar_leaf_immediates_protocol import INSTRUCTION_PROFILE
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core import validate_safe_core_artifact
from examples.hia_optimized_leaf.propose import propose_leaf_plan


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def invoke(exe, data, status=0):
    result = subprocess.run([exe], input=data, capture_output=True, timeout=20, env={"PATH": ""})
    require(result.returncode == status and not result.stderr
            and bool(result.stdout) == (status == 0), "unexpected result for " + exe.name)
    return result.stdout


def controls(author, classic, immediate, patches):
    header, *bodies = patches.split(b"\nfn ")
    require(len(bodies) == 4, "v2 override shape changed")
    first, second, third, last = bodies
    cases = {
        "schema_mismatch": patches + classic,
        "truncated_base": patches + immediate[:-1],
        "noncanonical_index": patches.replace(b"fn f3(", b"fn f03(", 1) + immediate,
        "duplicate_override": b"\nfn ".join([header, first, first, second, third, last]) + immediate,
        "out_of_order": b"\nfn ".join([header, second, first, third, last]) + immediate,
        "appended_gap": patches.replace(b"fn f21(", b"fn f22(", 1) + immediate,
        "missing_base_function": patches + immediate.replace(b"fn f6(", b"fn f7(", 1),
        "missing_base": patches,
    }
    for data in cases.values():
        invoke(author, data, 2)
    return sorted(cases)


def functions(text):
    _, *rows = text.split(b"\nfn ")
    return [row.rstrip(b"\n") for row in rows]


def relation(before, after, patch, changed):
    base, product, overrides = map(functions, (before, after, patch))
    actual = [i for i, fn in enumerate(product) if i >= len(base) or fn != base[i]]
    require(actual == changed and len(product) >= len(base)
            and overrides == [product[i] for i in changed], "function origins changed")
    return {"base": len(base), "complete": len(product), "shared": len(product) - len(changed),
            "from_fragment": changed}


def leaf(folder, build):
    example = ROOT / "examples/hia_optimized_leaf"
    source = (example / "candidate.hepta").read_bytes()
    context = (example / "context.json").read_bytes()
    core = assemble_program(source)
    plan = propose_leaf_plan(core.as_dict(), context)
    frame, plan_bytes, export = _frame(core, plan)
    objects = []
    for label in ("first", "replay"):
        executable = build / label / "immediate.elf"
        require(digest(executable.read_bytes()) ==
                "221ad187ee244ff12d28c8738b5117f05cc24455e7f671de6f91c96b461f654f",
                "unexpected v2 producer")
        executable.chmod(0o500)
        objects.append(invoke(executable, frame))
        invoke(executable, b"HIALFV01" + frame[8:], 2)
    require(objects[0] == objects[1], "different native producer results")
    obj, final = folder / "adjust.o", folder / "adjust.so"
    obj.write_bytes(objects[0])
    linker = Path(shutil.which("ld")).resolve()
    subprocess.run([linker, "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                    "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both",
                    obj, "-o", final], check=True, capture_output=True, timeout=10)
    linked = final.read_bytes()
    proof = validate_safe_core_artifact(core.as_dict(), objects[0], linked,
        artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=INSTRUCTION_PROFILE,
        query_directory=folder / "queries")
    obligations = [row["result"] for row in proof["obligations"]]
    require(proof["ok"] is True and obligations == ["sat"] + ["unsat"] * 4
            and proof["checker"]["producer_reemission_used"] is False,
            "supplied final bytes failed independent verification")
    require(final.read_bytes() == linked and export == "adjust", "final image or export differs")
    library = ctypes.CDLL(str(final))
    function = getattr(library, export)
    function.argtypes = [ctypes.c_uint8]
    function.restype = ctypes.c_uint8
    for x in range(256):
        require(function(x) == (((x ^ 255) + 3) & 255), "wrong u8 result")
    return {"candidate": identity(source), "context": identity(context), "plan": identity(plan_bytes),
            "frame": identity(frame), "v1_header_refused": True, "object": identity(objects[0]),
            "linker_sha256": digest(linker.read_bytes()), "linked": identity(linked),
            "profile": proof["profile"], "obligations": obligations,
            "producer_reemission_used": False, "native_u8_matches": 256}


def observe(cold, pin, out):
    require(not out.is_relative_to(ROOT) and not out.is_relative_to(HERE), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    outer = json.loads(raw)
    nested = Path(outer["nested_report"]).read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)

    def source(name):
        path = BASE / (name + ".hepta")
        body = path.read_bytes()
        require(admitted[path.relative_to(ROOT).as_posix()] == digest(body), "source differs: " + name)
        return body

    inputs = {name: (HERE / name).read_bytes() for name in (
        "assemble.hepta", "immediate.hia.inc", "keyword.hia.inc", "exec8.hia.inc",
        "exec9.hia.inc", "rebuild.sh", "input.sha256", "observe.py")}
    require(render_assembly(assemble_program(inputs["assemble.hepta"])).encode() ==
            inputs["assemble.hepta"], "author assembly round trip failed")
    out.mkdir(mode=0o700)
    seed, _ = compile_stage(out, "seed", b3, profile_source(source("selfhost"), "selfhost_exec"))
    build = out / "build"
    child = subprocess.run(["/bin/sh", HERE / "rebuild.sh", seed, BASE, build], env={"PATH": ""},
                           capture_output=True, timeout=600, cwd=out)
    require(child.returncode == 0 and not child.stderr, "standalone source rebuild failed")
    observed = {}
    for path in sorted((build / "first").iterdir()):
        if path.name == "request":
            continue
        reference = path.read_bytes()
        require((build / "replay" / path.name).read_bytes() == reference,
                "compiler replay differs: " + path.name)
        observed[path.name] = identity(reference)
    require(len(observed) == 17, "unexpected replay inventory")

    for name, artifact in (("selfhost_keyword_core", "semantic.flat"),
                           ("scalar_leaf_immediates_native", "immediate.flat"),
                           ("keyword_packer_cli", "pack")):
        original = source(name)
        require((build / "replay" / (name + ".hepta")).read_bytes() == original,
                "source differs: " + name)
        direct, _ = compile_stage(out, name, b3, original)
        require(direct.read_bytes() == (build / "replay" / artifact).read_bytes(),
                "direct B3 reference differs: " + name)
    origins = {
        "keyword": relation(source("selfhost"), source("selfhost_keyword_core"),
                            inputs["keyword.hia.inc"], [0, 30, 33]),
        "immediate": relation(source("scalar_leaf_native"), source("scalar_leaf_immediates_native"),
                              inputs["immediate.hia.inc"], [3, 4, 7, 21]),
        "packer": relation(source("selfhost_keyword_bundle_packer"), source("keyword_packer_cli"),
                           inputs["exec9.hia.inc"], []),
    }
    tests = controls(build / "replay/assemble", source("selfhost"), source("scalar_leaf_native"),
                     inputs["immediate.hia.inc"])
    behavior = leaf(out, build)
    require(all((HERE / key).read_bytes() == value for key, value in inputs.items()),
            "local inputs changed")
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw,
            "cold inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python generator module present")
    return {
        "schema": "hepta.hia.function-author-observation.v1",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
        "admitted_files": len(admitted), "classic_seed": identity(seed.read_bytes()),
        "inputs": {k: identity(v) for k, v in inputs.items()},
        "first_compiler": "classic_seed", "replay_compiler": "first/keyword.elf",
        "paired_products": observed, "function_origins": origins,
        "refused_exit_2_empty_stdout": tests, "leaf": behavior,
        "python_generator_modules_loaded_at_end": [], "default_changed": False,
        "native_author_part_of_cold_contract": False,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = observe(args.cold.resolve(strict=True), args.cold_pin, args.output.resolve())
    print(json.dumps(data, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
