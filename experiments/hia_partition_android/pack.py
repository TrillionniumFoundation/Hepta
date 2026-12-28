"""Assemble real, unmodified input assets and verify a newly signed package."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from verify import SOURCES, need, sha, verify_apk, verify_inputs
from struct import pack


def assets(folder, examples):
    binding = verify_inputs(folder)
    records = json.loads((folder / "records.json").read_bytes())
    frames = bytearray(pack(">I", len(records)))
    for name in binding["roster"]:
        raw = (examples / (name+".hepta")).read_bytes()
        need(sha(raw) == records[name]["source"], name)
        frames.extend(pack(">IB", len(raw)+1, 4) + raw)
    need(sha(frames) == binding["inputs_sha256"], "exact same request bytes")
    dest = Path("archive/assets")
    dest.mkdir()
    (dest / "requests.bin").write_bytes(frames)
    (dest / "answers.bin").write_bytes((folder / "answers.bin").read_bytes())


def receipt(folder):
    apk = Path("trial.apk").read_bytes()
    package, metadata = verify_apk(apk, folder)
    need(package == Path("package").read_text().strip(), "chosen package")
    need(not Path("test-signing.p12").exists(), "temporary key removed")
    need(not any("uses-permission" in line for line in Path("permissions").read_text().splitlines()),
         "permission inventory")
    signatures = Path("signatures").read_text()
    for k in (2, 3):
        need(any(line.startswith(f"Verified using v{k} scheme") and line.endswith(": true")
                 for line in signatures.splitlines()), "APKv"+str(k))
    metadata.update(sources={n: sha((HERE / n).read_bytes()) for n in SOURCES},
                    signature_schemes=[2, 3], signing_key_removed=True, requested_permissions=[],
                    sdk=34, ndk="28.2.13676358", build_tools="34.0.0")
    raw = (json.dumps(metadata, sort_keys=True, indent=2)+"\n").encode()
    Path("build.json").write_bytes(raw)
    print("apk", len(apk), sha(apk), "build", sha(raw))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) == 3:
        assets(folder, Path(sys.argv[2]))
    else:
        receipt(folder)
