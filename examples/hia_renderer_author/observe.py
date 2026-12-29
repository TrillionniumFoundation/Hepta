"""Cold-bound checks for the standalone HIA renderer author. Invoke with -I -S -B."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_selfhost_names import profile_source
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
from hepta.hia_assembly_renderer_native import NativeAssemblyRenderer


def require(condition, description):
    if not condition:
        raise ValueError(description)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def run(exe, data, code=0):
    result = subprocess.run([exe], input=data, capture_output=True, env={"PATH": ""}, timeout=20)
    require(result.returncode == code and not result.stderr, f"unexpected {exe.name} exit")
    require(bool(result.stdout) == (code == 0), "unexpected native output")
    return result.stdout


def controls(exe, entry, base, expected, compiler):
    refused = {
        "missing_entry": base,
        "wrong_base": entry + entry,
        "missing_final_newline": entry + base[:-1],
        "signature_mismatch": entry + base.replace(b"v0:readbuf", b"x0:readbuf", 1),
    }
    for data in refused.values():
        run(exe, data, 2)
    # Positive sensitivity tests. Change real constants in the entry and a
    # shared helper separately. Compile but never execute the modified images.
    split = base.index(b"\nfn f1(") + 1
    require(base[split:].count(b"\nend\n") == 39, "helper count changed")
    require(expected == entry + base[split:], "shared helper relation changed")
    original = run(compiler, expected)
    variants = {}
    for label, left, right in (
            ("entry", entry.replace(b'{"value":128}', b'{"value":129}', 1), base),
            ("helper", entry, base[:split] + base[split:].replace(b'{"value":16}', b'{"value":17}', 1))):
        changed = run(exe, left + right)
        require(changed != expected and changed == left + right[split:], "input change not propagated")
        image = run(compiler, changed)
        require(image != original, "image did not change")
        variants[label] = {"assembly": identity(changed), "flat": identity(image)}
    return {"refused_exit_2_empty_stdout": sorted(refused), "compiled_variants": variants}


def observe(cold, pin, out):
    require(not out.is_relative_to(ROOT) and not out.is_relative_to(HERE), "use a fresh external directory")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report pin differs")
    outer = json.loads(raw)
    nested = Path(outer["nested_report"]).read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)

    def source(name):
        key = "examples/hia_bootstrap/" + name + ".hepta"
        payload = (ROOT / key).read_bytes()
        require(digest(payload) == admitted[key], "compiler source changed: " + name)
        return payload

    inputs = {name: (HERE / name).read_bytes() for name in (
        "compose.hepta", "renderer_entry.hia.inc", "rebuild.sh", "observe.py")}
    out.mkdir(mode=0o700)
    compiler, _ = compile_stage(out, "standalone", b3, profile_source(source("selfhost"), "selfhost_exec"))
    compiler.chmod(0o500)
    dest = out / "rebuild"
    base = ROOT / "examples/hia_bootstrap/core_json_frontend.hepta"
    invocation = subprocess.run(
        ["/bin/sh", HERE / "rebuild.sh", compiler, base, dest], capture_output=True,
        cwd=out, env={"PATH": "/usr/bin:/bin"}, timeout=140)
    require(invocation.returncode == 0 and not invocation.stderr, "the independent shell rebuild failed")

    # The cold gate already checked the roster. Compare the target after both runs.
    reference = source("assembly_renderer")
    direct, _ = compile_stage(out, "direct", b3, reference)
    flat = direct.read_bytes()
    rounds = {}
    for label in ("first", "replay"):
        folder = dest / label
        require((folder / "assembly_renderer.hepta").read_bytes() == reference,
                "regenerated assembly differs")
        require((folder / "assembly_renderer.flat").read_bytes() == flat,
                "standalone and B3 compilation differ")
        rounds[label] = {name: identity((folder / name).read_bytes())
                         for name in ("compose", "assembly_renderer.hepta", "assembly_renderer.flat")}

    parser_image = run(compiler, source("assembly_core_frontend"))
    parser = NativeAssemblyCoreFrontend(parser_image, digest(parser_image))
    rebuilt = (dest / "replay/assembly_renderer.flat").read_bytes()
    renderer = NativeAssemblyRenderer(rebuilt, digest(rebuilt))
    samples = {"compose": inputs["compose.hepta"], "assembly_renderer": reference,
               "core_json_frontend": source("core_json_frontend"),
               "machine_encoding": source("machine_encoding")}
    rendered = {}
    for label, assembly in samples.items():
        core = parser.render(assembly)
        require(renderer.render(core) == assembly, "native parse/render differs: " + label)
        rendered[label] = {"assembly": identity(assembly), "native_core": identity(core)}

    tests = controls(dest / "first/compose", inputs["renderer_entry.hia.inc"],
                     samples["core_json_frontend"], reference, compiler)
    require(all((HERE / k).read_bytes() == value for k, value in inputs.items()), "local inputs changed")
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw,
            "cold inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python author module present")
    return {
        "schema": "hepta.hia.assembly-renderer-native-author-observation.v1",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
        "admitted_files": len(admitted), "compiler": identity(compiler.read_bytes()),
        "author_inputs": {k: identity(v) for k, v in inputs.items()},
        "shared_helper_count": 39, "rounds": rounds, "controls": tests,
        "native_assembly_frontend": identity(parser_image), "native_round_trips": rendered,
        "python_author_modules_loaded_at_end": [], "default_changed": False,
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
