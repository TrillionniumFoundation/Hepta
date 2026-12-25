"""Build the same restricted HIA scalar source for four distinct object targets.

No execution, transfer, automatic target substitutions, or release authority.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

SOURCE_PIN = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
ORDER = ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
         "arm64-apple-macos13", "aarch64-linux-android")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compact_json(document):
    return (json.dumps(document, sort_keys=True, indent=2) + "\n").encode()


def compile_set(raw):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
    from hepta.hia_arm64_object_validation import validate_arm64_scalar_object

    checked = assemble_program(raw)
    # Start with the narrow profiles. A refusal ends the entire request.
    images = {}
    for producer in (emit_android_arm64_scalar_object, emit_macos_arm64_scalar_object,
                     emit_program_machine, emit_program_aarch64_direct):
        image = producer(checked)
        require(image.core_sha256 == checked.sha256, "input identity drift")
        require(image.target in ORDER and image.target not in images, "unexpected target")
        images[image.target] = image
    require(set(images) == set(ORDER), "incomplete coverage")
    files = {"input.hepta": raw, "canonical.json": checked.canonical_bytes}
    rows = []
    for target in ORDER:
        obj = images[target]
        name = target + ".o"
        files[name] = obj.object_bytes
        row = {"target": target, "file": name, "sha256": sha256(files[name]).hexdigest(),
               "format": "Mach-O" if target == ORDER[2] else "ELF",
               "text_sha256": sha256(obj.text_bytes).hexdigest(), "object_bytes": len(files[name]),
               "text_bytes": len(obj.text_bytes), "supplied_object_validation": None}
        require(row["sha256"] == obj.sha256, "object mismatch")
        if target in ORDER[2:]:
            proof = validate_arm64_scalar_object(checked.canonical_bytes, files[name], target=target)
            require(proof["ok"] and proof["status"] == "smt_validated_not_executed"
                    and proof["core_sha256"] == checked.sha256 and proof["object_sha256"] == obj.sha256
                    and len(proof["obligations"]) == 5, "incomplete supplied-object check")
            row["supplied_object_validation"] = {"profile": proof["profile"], "claims": proof["claims"],
                "queries": [{k: q[k] for k in ("name", "result", "expected")}
                            for q in proof["obligations"]]}
        rows.append(row)
    report = {"hepta": SOURCE_PIN, "source_sha256": sha256(raw).hexdigest(),
              "core_sha256": checked.sha256, "objects": rows, "linked": False, "executed": False,
              "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest()}
    return report, files


def publish(folder, files, report):
    folder.mkdir(mode=0o700, exist_ok=False)
    for name, data in files.items():
        with (folder / name).open("xb") as stream:
            stream.write(data)
    for name, data in files.items():
        require((folder / name).read_bytes() == data, "output differs")
    with (folder / "manifest.json").open("xb") as stream:
        stream.write(compact_json(report))


def main(args):
    def git(*fields):
        return subprocess.check_output(["git", "-C", args.root, *fields])
    require(git("rev-parse", "HEAD").decode().strip() == SOURCE_PIN, "wrong source")
    require(not git("status", "--porcelain"), "source drift")
    sys.path.insert(0, str(args.root.resolve()))
    if args.fixtures:
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_program import verify_program
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        rows = []
        for example in fixtures():
            original = verify_program(example["document"])
            raw = render_assembly(original).encode().replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)
            record, _ = compile_set(raw)
            require(record["core_sha256"] == original.sha256, "assembly disagreement")
            rows.append({"name": example["name"], **record})
        require(len(rows) == 11, "fixture count")
        report = {"fixtures": rows, "target_count": len(ORDER)}
    else:
        report, files = compile_set(args.input.read_bytes())
    require(not git("status", "--porcelain"), "source changed")
    if args.output:
        publish(args.output, files, report)
    sys.stdout.buffer.write(compact_json(report))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, help="clean pinned Hepta source")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, help="one v1 or v2 assembly source")
    group.add_argument("--fixtures", action="store_true", help="audit all eleven portable examples")
    cli.add_argument("--output", type=Path, help="new output directory for a single source")
    parsed = cli.parse_args()
    if parsed.fixtures and parsed.output:
        cli.error("the fixture audit only writes to stdout")
    main(parsed)
