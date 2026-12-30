"""Prepare pinned SDK test inputs on a trusted Linux x86-64 build host."""
from base64 import b64encode
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
import zlib

ARCHIVE = "5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba"
REPORT = "e7cc350fac284382f14dfb4ee75731ec9d73d8400c74dfa4699b56b8a73b02e8"
TARGETS = {"android": "aarch64-linux-android", "iphoneos": "arm64-apple-ios16.0"}
PROGRAMS = dict(scalar="shift", flow="flow_exchange", buffer="fold_bytes", mutable="copy_slice")


def sha(data):
    return sha256(data).hexdigest()


def need(value, reason):
    if not value:
        raise ValueError(reason)


HERE = Path(__file__).resolve().parent
SEED = "21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc"
SOURCE = "2639ccf0387df0ad673f10cdf9d67c16b564c262265c76fca4135e2aee1b1155"
IMAGE = "fe8244c9566aef64f57cddce8b59d8ebd57844f676af32b7bf82a0f8b7f3119f"


def emitter(seed, work):
    source = (HERE/"simulator.hepta").read_bytes()
    need(sha(seed.read_bytes()) == SEED and sha(source) == SOURCE, "HIA tool inputs")
    image = subprocess.check_output([seed], input=source, env={"PATH": ""}, timeout=30)
    need(sha(image) == IMAGE, "simulator tool digest")
    tool = work/"simulator"
    tool.write_bytes(image)
    tool.chmod(0o500)
    prefix = struct.pack("<8sQQ",b"HIASIM16",1,4)
    for packet in [b"", b"HIASIM16", b"badmagic"+prefix[8:]+b"x1234", prefix+b"x123",
                   prefix+b"01234", prefix+b"_1234", prefix+b"x12345",
                   struct.pack("<8sQQ", b"HIASIM16", 1, 3)+b"x123",
                   struct.pack("<8sQQ", b"HIASIM16", 1, 4100)+b"x"+bytes(4100)]:
        r = subprocess.run([tool], input=packet, env={"PATH": ""}, capture_output=True, timeout=10)
        need(r.returncode == 2 and not r.stdout and not r.stderr, "object writer negative control")
    return tool


def simulator(tool, name, device):
    # Verified, relocation-free ARM64 leaf from the frozen device object.
    section, = struct.unpack_from("<Q",device,144)
    offset, = struct.unpack_from("<I",device,152)
    need(section > 0 and offset == 320 and device[192:196] == b"\x02\0\0\0", "device envelope")
    frame = struct.pack("<8sQQ", b"HIASIM16",len(name),section) + name.encode() + device[offset:offset+section]
    raw = subprocess.check_output([tool], input=frame, env={"PATH": ""}, timeout=10)
    need(raw == device[:192]+b"\x07"+device[193:], "unexpected platform or body change")
    return raw


def prepare(archive, report, seed, work):
    command = emitter(seed, work)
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
                        "--target", TARGETS["android"], "--target", TARGETS["iphoneos"],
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
        device = bytes.fromhex(files["iphoneos-"+name+".o"])
        files["iphonesimulator-"+name+".o"] = simulator(command, name, device).hex()
    raw = json.dumps(files, sort_keys=True, separators=(",",":")).encode()
    info = dict(writer=dict(source=SOURCE, image=IMAGE, seed=SEED, refusals=9),
                archive_sha256=ARCHIVE, kit_report_sha256=REPORT, source=trace,
                input_sha256=sha(raw), inputs={k: sha(bytes.fromhex(v)) for k,v in sorted(files.items())})
    return b64encode(zlib.compress(raw, 9))+b"\n", info


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: prepare.py KIT_TAR_GZ KIT_OBSERVED_JSON HIA_ALL")
    with tempfile.TemporaryDirectory() as tmp:
        packet, report = prepare(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]).resolve(), Path(tmp))
        print(json.dumps(report, indent=2, sort_keys=True), file=sys.stderr)
        sys.stdout.buffer.write(packet)
