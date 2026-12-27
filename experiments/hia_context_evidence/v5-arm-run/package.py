"""Pack only the six already-reviewed HIA AArch64 plans for macOS/iOS."""

import base64
import gzip
import io
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run  # noqa: E402

A = HERE.parent / "v5-arm-leaf"
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode


def build():
    manifest = (A / "SHA256SUMS").read_bytes()
    assert (
        run.sha(manifest)
        == "32626d15334937a0d5abaae739987966fe09f8dbeeeb3f49e6d8dc5752993bd8"
    )
    prior = dict()
    for line in manifest.decode().splitlines():
        h, path = line.split("  ")
        raw = (A / path).read_bytes()
        assert run.sha(raw) == h
        prior[path] = raw
    old = json.loads(prior["observed.json"])
    objects = json.loads(gzip.decompress(prior["objects.json.gz"]))["objects"]
    files = {
        name: (HERE / name).read_bytes()
        for name in ("driver.c", "reference.cpp", "ios_probe.c")
    }
    files.update(
        {
            name: b
            for name, b in prior.items()
            if name == "cases.json.gz" or name.startswith("samples/")
        }
    )
    pins = {
        "hepta": old["hepta"],
        "previous_manifest_sha256": run.sha(manifest),
        "previous_observed_sha256": run.sha(prior["observed.json"]),
        "plans": {},
        "targets": run.TARGETS,
    }
    for key, rule in old["rules"].items():
        desc = {
            k: rule[k]
            for k in (
                "name",
                "source_sha256",
                "canonical_sha256",
                "core_sha256",
                "plan_sha256",
                "text_sha256",
                "text_bytes",
                "concrete_model",
                "proof",
            )
        }
        desc.update(objects=[])
        for i, target in enumerate(run.TARGETS):
            raw = base64.b64decode(objects[key][target], validate=True)
            assert run.sha(raw) == rule["object_bindings"][target]["object_sha256"]
            files["objects/%d/%s.o" % (i, key)] = raw
            desc["objects"].append(run.sha(raw))
        pins["plans"][key] = desc
    pins["inputs"] = [run.stream(pins, files, i)[2] for i in range(2)]
    pins["files"] = {p: run.sha(raw) for p, raw in files.items()}
    files["manifest.json"] = run.wire(pins)
    h = run.sha(files["manifest.json"])
    files["__main__.py"] = (
        (HERE / "run.py")
        .read_text()
        .replace('"LOCK_PLACEHOLDER"', '"' + h + '"')
        .encode()
    )
    out = io.BytesIO()
    with zipfile.ZipFile(
        out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as z:
        for key, raw in sorted(files.items()):
            info = zipfile.ZipInfo(key, date_time=(2020, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    blob = out.getvalue()
    run.LOCK = h
    run.read_package(blob)
    assert len(blob) < 60000
    return blob


if __name__ == "__main__":
    sys.stdout.buffer.write(build())
