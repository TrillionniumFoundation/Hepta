"""Reproduce both objects, then use the existing bound-device deployment and cleanup."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from suite import (ANDROID, ARM, ARMS, MACOS, ROOT, base_driver, digest, lifecycle,
                   produce, require, sources)
from build_mobile import FILES, rust_source

NAMES = ("jni-first.stdout", "direct.stdout", "jni-second.stdout")


def verify_inputs(root, base, receipt, folder):
    for label, target in (("mac", MACOS), ("android", ANDROID)):
        with tempfile.TemporaryDirectory(dir=folder) as work:
            expected = produce(root, Path(work), target)
            require(all(value == receipt[label][key] for key, value in expected.items()), "object replay")
    for arm, original in (("rust", base.HERE / "scan.rs"), ("rust_neon", ARM / "simd.rs")):
        require(receipt["rust_sources"][arm] == digest(rust_source(original.read_text(), arm).encode()),
                "Rust comparison source")


def project(folder, output, observed):
    output.mkdir(mode=0o700, exist_ok=False)
    ids = []
    for index, name in enumerate(NAMES):
        raw = (folder / f"run-{index}.stdout").read_bytes()
        guards = (folder / f"run-{index}.stderr").read_bytes()
        summary = observed["runs"][index]
        require(summary["stdout_sha256"] == digest(raw) and summary["stderr_sha256"] == digest(guards),
                "unchanged raw logs")
        phases = 2 if index == 1 else 1
        lines = guards.decode("ascii").splitlines()
        require(len(lines) == phases and all(re.fullmatch("ASIMD (4096|16384|65536) 12 13788 16 14992", row)
                                             for row in lines), "native guard evidence")
        summary["guard_records"] = lines
        pids = re.findall(rb"(?m)^PROCESS ([0-9]+)$", raw)
        require(len(pids) == phases and len(set(pids)) == 1, "one process per command")
        ids.append(pids[0])
        projected = re.sub(rb"(?m)^PROCESS [0-9]+$", f"PROCESS {index+1}".encode(), raw)
        (output / name).write_bytes(projected)
        summary["projected_sha256"] = digest(projected)
    require(len(set(ids)) == 3, "three processes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "built", "tool-device-manifest", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--build-sha256", required=True)
    args = parser.parse_args()
    root, built, output = args.source.resolve(), args.built.resolve(), args.out.resolve()
    require(not output.is_relative_to(root) and not output.exists(), "external new output")
    base = base_driver(root)
    from tools.qualify_hia_android_arm64_scalar import pinned_tools, require_shell_v2_feature
    files, tree = base.snapshot(root, ROOT)
    manifest = json.loads(args.tool_device_manifest.read_bytes())
    tools = pinned_tools(manifest)
    raw = (built / "build.json").read_bytes()
    require(digest(raw) == args.build_sha256, "out-of-band build digest")
    receipt = json.loads(raw)
    require(receipt["sources"] == sources() and receipt["tree"] == tree and receipt["commit"] == ROOT,
            "matching build inputs")
    inventory = {n: (built / n, receipt["binaries"][n]) for n in FILES}
    for path, expected in inventory.values():
        require(digest(path.read_bytes()) == expected, "binary before deployment")
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        folder = Path(directory)
        verify_inputs(root, base, receipt, folder)
        corpus = folder / "corpus.bin"
        answers, corpora = lifecycle.payload(root, base, files, corpus)
        inventory["corpus.bin"] = (corpus, digest(corpus.read_bytes()))
        observed = lifecycle.observe(tools["adb"]["invocation_path"], manifest["device"], require_shell_v2_feature,
                                     inventory, folder, answers, corpora, receipt["android"]["objects"])
        require(base.snapshot(root, ROOT) == (files, tree) and pinned_tools(manifest) == tools
                and receipt["sources"] == sources(), "changed verification inputs")
        project(folder, output, observed)
    # Preserve every measured time once, in the projected stdout records.
    del observed["samples_ns"]
    report = dict(schema="hepta.scan.mobile.native.v1", build_sha256=digest(raw), arms=ARMS,
                  adb_sha256=tools["adb"]["sha256"], corpus_sha256=inventory["corpus.bin"][1],
                  chunks=answers, streams=corpora, observations=observed)
    (output / "build.json").write_bytes(raw)
    (output / "results.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print("verified and projected all four native guard and timing phases")


if __name__ == "__main__":
    main()
