"""Independently bind a portable HIA author kit to B3 and replay it after copying."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from struct import unpack_from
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

DONORS = ("source_build_policy", "selfhost", "source_build_packer", "source_build_bootstrap",
          "core_json_frontend", "scalar_leaf_native", "selfhost_keyword_bundle_packer", "keyword_frame")
GENERATED = ("assembly_renderer", "selfhost_keyword_table", "selfhost_keyword_core",
             "scalar_leaf_immediates_native", "keyword_packer_cli")
AUTHORS = {"renderer_author": HERE.parent / "hia_renderer_author/compose.hepta",
           "function_author": HERE.parent / "hia_function_author/assemble.hepta",
           "keyword_author": HERE.parent / "hia_keyword_author/author.hepta",
           "framer": HERE / "framer.hepta"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def identity(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def run(folder, command, data=b"", status=0, timeout=120):
    child = subprocess.run(command, input=data, cwd=folder, capture_output=True,
                           env={"PATH": ""}, timeout=timeout)
    require(child.returncode == status and not child.stderr and bool(child.stdout) == (status == 0),
            f"unexpected result for {Path(command[0]).name}: {child.returncode}")
    return child.stdout


def members(raw, count):
    require(24 <= len(raw) <= 64 << 20 and unpack_from("<8sQQ", raw) == (b"HIAREL01", count, 0),
            "incorrect bundle header")
    items = {}
    pos = 24
    for _ in range(count):
        n, mode, size = unpack_from("<QQQ", raw, pos)
        pos += 24
        require(mode == 0o400 and 1 <= n <= 127 and 1 <= size <= 1 << 20
                and pos + n + size <= len(raw), "incorrect member frame")
        name = raw[pos:pos+n].decode("ascii")
        require(name not in items, "duplicate member")
        pos += n
        items[name] = raw[pos:pos+size]
        pos += size
    require(pos == len(raw), "trailing bytes")
    return items


def controls(folder, framer, builder, bootstrap, pairs):
    refused = {"empty": b"", "bad_tag": b"Xname\n", "empty_name": b"H\n",
               "bad_name": b"M.f\nx", "no_lf": b"Hfirst", "blank_payload": b"Mname\n",
               "too_long": b"M" + b"a" * 128 + b"\nx", "too_many": b"H" + b"x\n" * 257}
    for data in refused.values():
        run(folder, [framer], data, 2)
    different = bootstrap[:-1] + bytes([bootstrap[-1] ^ 1])
    run(folder, [builder, "pack"], different, 19)
    run(folder, [builder, "pack"], pairs, 16)
    return {"framer_exit_2": sorted(refused), "image_mismatch_exit": 19,
            "other_roles_exit": 16, "all_empty_stdout": True}


def check_files(kit):
    sums = (kit / "SHA256SUMS").read_bytes()
    observed = {}
    for line in sums.decode("ascii").splitlines():
        h, name = line.split("  ")
        require(name not in observed and (kit / name).resolve().is_relative_to(kit),
                "unexpected kit entry")
        raw = (kit / name).read_bytes()
        require(h == digest(raw), "kit digest differs")
        observed[name] = raw
    require(set(observed) == {p.relative_to(kit).as_posix() for p in kit.rglob("*")
                              if p.is_file() and p != kit / "SHA256SUMS"}, "kit inventory differs")
    require(not any(name.endswith((".py", ".pyc")) for name in observed), "Python source in kit")
    return observed


def observe(cold, pin, out):
    require(not out.is_relative_to(ROOT) and not out.is_relative_to(HERE), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    outer = json.loads(raw)
    nested_path = Path(outer["nested_report"])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)
    originals = {}
    for name in (*DONORS, *GENERATED):
        path = BASE / (name + ".hepta")
        originals[name] = path.read_bytes()
        require(admitted[path.relative_to(ROOT).as_posix()] == digest(originals[name]),
                "source differs: " + name)
    for name, path in AUTHORS.items():
        data = path.read_bytes()
        require(render_assembly(assemble_program(data)).encode() == data, "author round trip failed")
        originals[name] = data
    out.mkdir(mode=0o700)
    seed, _ = compile_stage(out, "seed", b3, profile_source(originals["selfhost"], "selfhost_exec"))
    first, second = out / "first", out / "second"
    run(out, ["/bin/sh", HERE / "rebuild.sh", seed, BASE, first], timeout=600)
    portable = out / "copied"
    shutil.copytree(first / "kit", portable)
    files = check_files(portable)
    require(files["compiler"] == seed.read_bytes(), "classic compiler differs")
    inputs = portable / "inputs"
    donor_names = {p.name for p in (inputs / "hia_bootstrap").iterdir()}
    require(donor_names == {n + ".hepta" for n in DONORS}, "donor inventory differs")
    require(not any((inputs / "hia_bootstrap" / (n + ".hepta")).exists() for n in GENERATED),
            "generated target in copied inputs")
    run(out, ["/bin/sh", portable / "replay.sh", out / "replay"])
    run(out, ["/bin/sh", inputs / "hia_author_kit/rebuild.sh", portable / "compiler",
              inputs / "hia_bootstrap", second], timeout=600)
    require(check_files(second / "kit") == files == check_files(first / "kit")
            and (second / "kit/SHA256SUMS").read_bytes() == (portable / "SHA256SUMS").read_bytes(),
            "regenerated kit differs")
    source = members(files["sources.hiarel"], 17)
    paired = members(files["paired.hiarel"], 34)
    bootstrap = members(files["sourcekit.bin"], 6)
    names = [n + ".hepta" for n in (*DONORS, *AUTHORS, *GENERATED)]
    pairs = [x for name in names for x in (name, name + ".bin")]
    require(list(source) == names and list(paired) == pairs and list(bootstrap) == pairs[:6],
            "kit role order differs")
    checks = {}
    for name in names:
        body = originals[name[:-6]]
        direct, _ = compile_stage(out, name, b3, body)
        result = direct.read_bytes()
        require(body == source[name] == paired[name] and result == paired[name + ".bin"],
                "B3 comparison failed: " + name)
        if name in bootstrap:
            require(bootstrap[name] == body and bootstrap[name + ".bin"] == result,
                    "bootstrap pair differs")
        checks[name] = {"source": identity(body), "image": identity(result)}
    negatives = controls(out, first / "framer", portable / "hia-source-build",
                         files["sourcekit.bin"], files["paired.hiarel"])
    require(check_files(portable) == files and current_sources() == admitted and b3.read_bytes() == image
            and cold.read_bytes() == raw and nested_path.read_bytes() == nested, "inputs changed")
    require(not any(k.startswith("tools.generate_hia_") for k in sys.modules),
            "Python generator module present")
    return {"schema": "hepta.hia.author-kit-observation.v1",
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
            "admitted_files": len(admitted), "bootstrap_donors": list(DONORS),
            "generated": list(GENERATED), "kit_files_except_sums": len(files),
            "kit_manifest": identity((portable / "SHA256SUMS").read_bytes()),
            "kit": {k: identity(v) for k, v in files.items() if "/" not in k},
            "direct_B3_comparisons": checks, "controls": negatives,
            "copied_kit_repack_and_build": True, "copied_inputs_full_regeneration": True,
            "python_generator_modules_loaded_at_end": [], "syscall_trace": False,
            "default_release_changed": False, "native_authors_part_of_cold_contract": False,
            "observer": identity(Path(__file__).read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(observe(args.cold.resolve(strict=True), args.cold_pin, args.output.resolve()),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
