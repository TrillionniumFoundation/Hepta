"""Prepare pinned SDK test inputs on a trusted Linux x86-64 build host."""
from base64 import b64encode
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zlib

ARCHIVE = "5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba"
REPORT = "e7cc350fac284382f14dfb4ee75731ec9d73d8400c74dfa4699b56b8a73b02e8"
TARGETS = {"macosx": "arm64-apple-macos13", "iphoneos": "arm64-apple-ios16.0"}
PROGRAMS = dict(scalar="shift", flow="flow_exchange", buffer="fold_bytes", mutable="copy_slice")


def sha(data):
    return sha256(data).hexdigest()


def need(value, reason):
    if not value:
        raise ValueError(reason)


def prepare(archive, report, work):
    blob, evidence = archive.read_bytes(), report.read_bytes()
    need(sha(blob) == ARCHIVE and sha(evidence) == REPORT, "unexpected kit or report")
    expected = json.loads(evidence)
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as source:
        source.extractall(path=work, filter="data")
    kit = work/"hia-portable-kit"
    need(sha((kit/"SHA256SUMS").read_bytes()) == expected["kit_manifest_sha256"], "kit inventory")
    subprocess.run(["sha256sum", "--check", "--quiet", "--strict", "SHA256SUMS"], check=True, cwd=kit)
    files = {"caller.c": (kit/"examples"/"caller.c").read_bytes().hex()}
    trace = {}
    for profile, name in PROGRAMS.items():
        row = expected["examples"][profile]
        source = (kit/"examples"/(profile+".hepta")).read_bytes()
        need(sha(source) == row["source_sha256"] and row["interface"]["name"] == name, "input identity")
        out = work/profile
        subprocess.run([kit/"hia-portable", "build", "--profile", profile,
                        "--target", TARGETS["macosx"], "--target", TARGETS["iphoneos"],
                        "--out", out, "-"], input=source, check=True, stdout=subprocess.PIPE)
        subprocess.run(["sha256sum", "--check", "--quiet", "--strict", "SHA256SUMS"], check=True, cwd=out)
        manifest = json.loads((out/"manifest.json").read_bytes())
        for field in ("interface", "source_sha256", "core_sha256", "profile"):
            need(manifest[field] == row[field], field)
        trace[profile] = dict(source_sha256=sha(source), core_sha256=manifest["core_sha256"])
        paths = {"include/"+name+".h": name+".h"}
        paths.update({target+"/"+name+".o": sdk+"-"+name+".o" for sdk, target in TARGETS.items()})
        for path, mapped in paths.items():
            raw = (out/path).read_bytes()
            need(sha(raw) == manifest["files"][path] == row["files"][path], path)
            files[mapped] = raw.hex()
    raw = json.dumps(files, sort_keys=True, separators=(",",":")).encode()
    info = dict(archive_sha256=ARCHIVE, kit_report_sha256=REPORT, source=trace,
                input_sha256=sha(raw), inputs={k: sha(bytes.fromhex(v)) for k,v in sorted(files.items())})
    return b64encode(zlib.compress(raw, 9))+b"\n", info


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: prepare.py KIT_TAR_GZ KIT_OBSERVED_JSON")
    with tempfile.TemporaryDirectory() as tmp:
        packet, report = prepare(Path(sys.argv[1]), Path(sys.argv[2]), Path(tmp))
        print(json.dumps(report, indent=2, sort_keys=True), file=sys.stderr)
        sys.stdout.buffer.write(packet)
