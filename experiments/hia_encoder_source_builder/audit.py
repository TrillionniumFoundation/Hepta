"""Observe the sealed image build and its rejection paths from a fresh source process."""
from __future__ import annotations

import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

ROOT = Path.cwd().resolve()
sys.path.insert(0, str(ROOT))

from hepta.artifact_publication import publish_verified
from tools.build_hia_machine_encoding import build, IMAGE, TRANSPORT


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("compiler", "cold-report", "source-builder-manifest", "reference", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--source-builder-manifest-sha256", required=True)
    args = parser.parse_args()
    compiler = args.compiler.resolve(strict=True)
    cold = args.cold_report.resolve(strict=True)
    manifest = args.source_builder_manifest.resolve(strict=True)
    executable = manifest.parent / "hia-source-build"
    pin = args.source_builder_manifest_sha256
    require(digest(manifest) == pin, "test source builder pin differs")
    expected = digest(executable)
    report = json.loads(manifest.read_bytes())
    require(report["executable_sha256"] == expected, "source builder image differs")
    d = args.output.absolute()
    d.mkdir(mode=0o700)
    opts = {"source_builder_manifest": manifest, "source_builder_manifest_sha256": pin}
    observed = []
    negatives = []

    def audit(event, args):
        if event != "subprocess.Popen":
            return
        path, argv, _, env = args
        require(argv == [path, "build"] and path.startswith("/proc/self/fd/")
                and env == {"PATH": ""}, "unexpected child")
        fd = int(path.rsplit("/", 1)[1])
        seals = fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034))
        require(seals & 15 == 15 and digest(Path(path)) == expected, "executable seal or identity differs")
        observed.append({"operation": "build", "seals": seals, "empty_path": True, "sha256": expected})

    sys.addaudithook(audit)
    with patch("tools.qualify_hia_selfhost.compile_stage", side_effect=AssertionError("compile fallback")), \
            patch("tools.build_hia_machine_encoding.build_candidate", side_effect=AssertionError("candidate fallback")):
        dest = d / "fresh"
        result = build(dest, compiler, cold, **opts)
        require(len(observed) == 1, "the successful build must start exactly one child")
        for filename in ("manifest.json", IMAGE):
            require((dest / filename).read_bytes() == (args.reference / filename).read_bytes(),
                    "ordinary and selected bytes differ")
        built = json.loads((dest / "build.json").read_bytes())
        require(built["bootstrap_compile_transport"] == TRANSPORT and built["python_compiler_children_started"] == 0,
                "transport differs")
        compile_proof = built["native_compile_receipt"]
        require(compile_proof["wall_limit_seconds"] == 20 and compile_proof["selected_inputs_unchanged"] is True,
                "limits or custody differ")

        def reject(label, compiler_input=compiler, cold_input=cold, *, children=0, **options):
            output = d / label
            start = len(observed)
            try:
                build(output, compiler_input, cold_input, **{**opts, **options})
            except ValueError as exc:
                reason = str(exc)
            else:
                raise ValueError("accepted " + label)
            require(len(observed) - start == children, "unexpected children for " + label)
            if children:
                require({p.name for p in output.iterdir()} == {"native-source-builder"},
                        "partial output after " + label)
            else:
                require(not output.exists(), "output before admission for " + label)
            negatives.append({"case": label, "children": children, "reason": reason})

        wrong = ("1" if pin[0] == "0" else "0") + pin[1:]
        reject("bad-pin", source_builder_manifest_sha256=wrong)
        reject("missing-pin", source_builder_manifest_sha256=None)
        reject("missing-manifest", source_builder_manifest=None)
        incompatible = d / "changed-compiler.bin"
        incompatible.write_bytes(compiler.read_bytes() + b"\0")
        reject("changed-compiler", compiler_input=incompatible)
        raw = json.loads(cold.read_bytes())
        for index, check in enumerate(raw["checks"]):
            value = {**raw, "checks": {**raw["checks"], check: False}}
            altered = d / ("check-" + str(index) + ".json")
            altered.write_text(json.dumps(value))
            reject("failed-" + check, cold_input=altered)
        alternate = d / "alternate-cold.json"
        alternate.write_bytes(cold.read_bytes() + b" ")
        reject("builder-cold-rebinding", cold_input=alternate)
        local = d / "builder-copy"
        local.mkdir()
        copied = local / "build.json"
        shutil.copyfile(manifest, copied)
        copy = local / "hia-source-build"
        copy.write_bytes(executable.read_bytes() + b"!")
        reject("changed-image", source_builder_manifest=copied)
        shutil.copyfile(executable, copy)
        run = subprocess.run

        def drift_after_child(*args, **kwargs):
            answer = run(*args, **kwargs)
            copied.write_bytes(manifest.read_bytes() + b" ")
            return answer

        with patch("subprocess.run", drift_after_child):
            reject("after-native-compilation", source_builder_manifest=copied, children=1)
        shutil.copyfile(manifest, copied)

        def drift_after_link(stage, destination, data):
            answer = publish_verified(stage, destination, data)
            if destination.name == "manifest.json":
                copied.write_bytes(manifest.read_bytes() + b" ")
            return answer

        with patch("hepta.artifact_publication.publish_verified", drift_after_link):
            reject("after-manifest-link", source_builder_manifest=copied, children=1)
    require(len(observed) == 3 and len(negatives) == 19, "wrong observation count")
    print(json.dumps({
        "schema": "hia.encoder.sealed-source-observations.v1", "status": "PASS",
        "compiler_sha256": digest(compiler), "source_builder_manifest_sha256": pin,
        "source_builder_image_sha256": expected, "observed_successful_build_child": observed[0],
        "observed_successful_build_python_children": 0,
        "machine_encoding_sha256": digest(dest / IMAGE), "manifest_sha256": digest(result),
        "matches_ordinary_bytes": True, "wall_limit_seconds": 20,
        "refusals": negatives, "hosted_admission_and_publication": True,
        "whole_toolchain_selfhost_claimed": False,
    }, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
