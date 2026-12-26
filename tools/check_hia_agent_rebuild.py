"""Independent readback checks for changes to the HIA compiler and its own successor."""
from __future__ import annotations

from hashlib import sha256
import json
import subprocess
import sys
from pathlib import Path
import tempfile

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.build_hia_agent_tools import ORDINARY, SLOTS, capture, inspect_layout
from tools.generate_hia_agent_tools import catalog, catalog_bytes
from tools.generate_hia_agent_rebuild import INPUTS
from tools.qualify_hia_selfhost import mutate_compiler


BEFORE = bytes.fromhex("554889e54883ec40")
AFTER = bytes.fromhex("554889e54883ec50")


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, why):
    if not condition:
        raise ValueError(why)


def source_stream(sources):
    return b"".join(sources[name] for name in INPUTS)


def call(image, args, data, work):
    p = subprocess.run([image.resolve(), *args], cwd=work, timeout=120, capture_output=True,
                       input=data, env={"PATH": "", "LANG": "C"})
    require(p.returncode == 0 and not p.stderr and p.stdout, "native " + args[0])
    return p.stdout


def compiler_change(exe, parts, sources, work):
    """Predict a wrapper change without using the rebuilt tool as its own oracle."""
    raw = source_stream(sources)
    changed_core = mutate_compiler(sources["selfhost"])
    changed = source_stream({**sources, "selfhost": changed_core})
    original = exe.read_bytes()
    modified = call(exe, ["flat", "assemble"], changed_core, work)
    # Independently known, cold-qualified compiler mutation. The wrapper
    # instruction reserves 80 bytes in place of 64, with equal code length.
    require(digest(modified) == "0b8ec16b9668d436df1e42ae665a229b72bc2763e44297bc1861837514f0b8a3",
            "mutated compiler identity")
    begin, size = parts["selfhost"]["offset"], parts["selfhost"]["bytes"]
    require(len(modified) == size and modified.startswith(BEFORE), "unchanged first wrapper")
    mutant = original[:begin] + modified + original[begin+size:]
    if mutant == original:
        raise ValueError("mutation did not reach the compiler")
    ordinary = sorted({"selfhost"} | (set(parts) & set(ORDINARY)))
    positions = sorted(parts[k]["offset"] for k in ordinary)

    def predicted(data):
        result = bytearray(data)
        for at in positions:
            require(data[at:at+8] == BEFORE, "wrapper precondition")
            result[at:at+8] = AFTER
        return bytes(result)

    fixed, reverting = predicted(mutant), predicted(original)
    require(digest(fixed[begin:begin+size]) == "68b6971e32c47a426aa895a2ee04f1ee69bdb4eb67a722d7f922ffeff2691bca",
            "mutated fixed compiler")
    reports = []
    previous = exe
    for label, stream, expected in (("M1", changed, mutant), ("M2", changed, fixed),
                                     ("M3", changed, fixed), ("R1", raw, reverting), ("R2", raw, original)):
        result = call(previous, ["rebuild"], stream, work)
        if result != expected:
            first = next((i for i, (a, b) in enumerate(zip(result, expected)) if a != b), None)
            raise ValueError(f"unexpected {label} length {len(result)}, first difference {first}")
        reports.append(dict(stage=label, image=digest(result), source=digest(stream),
                            compiler=digest(result[begin:begin+size])))
        print(label, len(result), digest(result), flush=True)
        if label != "R2":
            # Only a complete match of the predicted file can become the next assembler.
            previous = work / label
            previous.write_bytes(result)
            require(previous.read_bytes() == expected, "rebuild readback")
            previous.chmod(0o500)
    require(exe.read_bytes() == original, "baseline changed")
    return dict(stages=reports, changed_wrappers=ordinary, offsets=positions, rollback_matches=True)


def replay(exe, components, sources, directory):
    original = exe.read_bytes()
    stream = source_stream(sources)
    stages = []
    current = exe
    for number in range(1, 4):
        rebuilt = call(current, ["rebuild"], stream, directory)
        require(rebuilt == original, "native fixed point")
        current = directory / ("T" + str(number))
        current.write_bytes(rebuilt)
        require(current.read_bytes() == original, "stage readback")
        current.chmod(0o500)
        stages.append(dict(stage=current.name, image=digest(rebuilt)))
    require(call(current, ["tools"], b"", directory) == catalog_bytes(), "T3 catalog")
    samples = {
        "empty": b"",
        "truncated_header": stream[:7],
        "missing_first": stream[len(sources[INPUTS[0]]):],
        "wrong_first": sources[INPUTS[1]] + sources[INPUTS[0]],
        "duplicate": sources[INPUTS[0]] * 2,
        "first_body_rejected": stream.replace(b"fn f0(", b"fn -0(", 1),
        "missing_last": stream[:-len(sources[INPUTS[-1]])],
        "plus_one": b" " * (8 * (1 << 20) + 1),
    }
    rejected = {}
    for name, sample in samples.items():
        proc = subprocess.run([current, "rebuild"], input=sample, cwd=directory,
                              capture_output=True, env={"LANG": "C", "PATH": ""}, timeout=120)
        require(proc.returncode in (2, 3) and not proc.stdout and not proc.stderr, name)
        rejected[name] = dict(input=digest(sample), returncode=proc.returncode, stdout_bytes=0)
    edits = compiler_change(current, components, sources, directory)
    require(exe.read_bytes() == original, "source image")
    return dict(schema="hepta.hia.tools-rebuild.v1", input_sha256=digest(stream), input_bytes=len(stream),
                source_order=list(INPUTS), executable=digest(original), image_bytes=len(original),
                native_stages=stages, negative_controls=rejected, mutation=edits,
                hosted_seed_required=True, native_rebuild_requires_host_compiler=False,
                general_language_closure=False, production_activated=False)


def check(manifest, pin, output):
    meta = manifest.read_bytes()
    require(digest(meta) == pin, "caller manifest pin")
    build = json.loads(meta)
    sources = capture()
    require(build["catalog"] == catalog() and build["sources"] == {k: digest(v) for k, v in sources.items()},
            "source or catalog")
    exe = manifest.parent / "hia-tools"
    raw = exe.read_bytes()
    require(digest(raw) == build["executable"]["sha256"], "tool bytes")
    parts = {k: raw[x["offset"]:x["offset"]+x["bytes"]] for k, x in build["components"].items()}
    require(set(parts) == set(SLOTS) and all(digest(b) == build["components"][k]["sha256"]
                                              for k, b in parts.items()), "component identity")
    inspection, offsets = inspect_layout(raw, parts)
    require(inspection == build["executable"] and
            all(x == build["components"][k]["offset"] for k, x in offsets.items()), "layout")
    with tempfile.TemporaryDirectory() as name:
        directory = Path(name)
        seed = directory / "T0"
        seed.write_bytes(raw)
        require(seed.read_bytes() == raw, "private readback")
        seed.chmod(0o500)
        observed = replay(seed, build["components"], sources, directory)
    require(capture() == sources and manifest.read_bytes() == meta and exe.read_bytes() == raw, "drift")
    observed["manifest_sha256"] = pin
    with output.open("x") as f:
        json.dump(observed, f, indent=2, sort_keys=True)
        f.write("\n")
    return digest(output.read_bytes())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(check(args.manifest, args.manifest_sha256, args.output))
