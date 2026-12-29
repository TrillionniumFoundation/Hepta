"""Project one private gate and its actual build records to a path-free JSON file."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def project(directory, builder=None):
    if builder is None:
        builder = directory.parent / 'builder/build.json'
    raw = (directory / "report.json").read_bytes()
    report = json.loads(raw)
    for row in report["native_release_calls"]:
        path = Path(row["arguments"][1])
        if path.parent != directory or path.name not in ("releases", "refused-install"):
            raise ValueError("unexpected installation root")
        row["arguments"][1] = path.name
    for name, pin in report["build_records"].items():
        if name not in ("encoder", "installer", "selector"):
            raise ValueError(name)
        data = (directory / name / "build.json").read_bytes()
        build = json.loads(data)
        if sha256(data).hexdigest() != pin or build["cold_report_sha256"] != report["cold_report_sha256"]:
            raise ValueError("unbound member")
        extra = {key: build[key] for key in (
            "bootstrap_compile_transport", "python_compiler_children_started",
            "source_builder_image_sha256", "source_builder_manifest_sha256",
            "source_builder_receipt_sha256") if key in build}
        if extra and sha256(builder.read_bytes()).hexdigest() != extra[
                "source_builder_manifest_sha256"]:
            raise ValueError("wrong builder pin")
        report["build_records"][name] = dict(build_sha256=pin, **extra)
    return dict(private_sha256=sha256(raw).hexdigest(), report=report)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: project.py RELEASE_ROOT [BUILDER_MANIFEST]")
    print(json.dumps(project(*(Path(a).resolve(strict=True) for a in sys.argv[1:])), sort_keys=True, indent=2))
