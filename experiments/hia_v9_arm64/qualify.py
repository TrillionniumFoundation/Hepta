"""Run the pinned partition workload as a temporary Android AArch64 process."""
import argparse
import io
import json
from pathlib import Path
import secrets
from struct import pack, unpack_from
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import COPIES, HERE, PART, PROJECT, build, need, pin
from hepta.hia_program_aarch64_direct import _declared_source_identity
from native_partition import IMAGE, attempt
from controls import frame

COMMIT = "c462f377d6c8da77b61e2f1ede73a70ddd1b59a4"
TREE = "ac3e528a5cfebde9734bcad321f4b5207418461d"
RECORDS = "d6d43c4c01556a392b01f808973c2feef8c1bb3324cc250604f29c0f9c279859"


def cases(root, reference):
    data = (PART / "records.json").read_bytes()
    need(pin(data) == RECORDS and pin(reference.read_bytes()) == IMAGE, "x86-64 references")
    records = json.loads(data)
    roster = json.loads((root / "docs/evidence/hia-native-f94386a/roles.json").read_bytes())
    rows = []
    for item in sorted(roster["cases"], key=lambda row: -row["source_bytes"]):
        path = (root / item["path"]).resolve(strict=True)
        need(path.is_relative_to(root), "source location")
        source = path.read_bytes()
        record = records[path.stem]
        need(len(source) == record["bytes"] == item["source_bytes"] and
             pin(source) == record["source"] == item["source_sha256"], "input")
        request = b"\x04"+source
        output = attempt(reference, request)
        n = record["functions"]
        need(pin(output) == record["native"] and len(output) == 24+40*n+n*n and
             unpack_from("<3Q", output) == (n, record["components"], 4), "x86-64 output")
        rows.append((path.stem, request, output))
    need(len(rows) == len(records) == len({key for key, _, _ in rows}) == 62, "input domain")
    for n in (2, 4, 31, 64, 128, 255, 256):
        graph = [[j+1] if j+1 < n else [] for j in range(n)]
        request = frame(graph, [1]*n, min(64, n))
        rows.append(("chain-"+str(n), request, attempt(reference, request)))
    graph = [[1], [2], [3], [1], [5], [4], [1, 4]]
    payload = frame(graph, [len(x) for x in graph], 4)
    rows.append(("cycles", payload, attempt(reference, payload)))
    for i, request in enumerate((b"", payload[:-1], payload.replace(b"fn f1(", b"fn f01("),
                                 payload.replace(b'"f1"', b'"f0"'), bytes([65])+payload[1:],
                                 bytes([1])+payload[1:], bytes([5])+payload[1:],
                                 frame([[]]*257, [0]*257, 2))):
        need(attempt(reference, request, refused=True) == b"", "expected refusal")
        rows.append(("reject-"+str(i), request, None))
    return rows


def wire(rows):
    return pack("<2I", 0, len(rows)) + b"".join(pack("<I", len(q)) + q for _, q, _ in rows)


def parse(output, code, rows):
    need(output.startswith(code) and output.endswith(code), "actual linked text before and after")
    position = len(code)
    observed = []
    for key, request, expected in rows:
        value, ns = unpack_from("<QQ", output, position)
        position += 16
        size = 0 if expected is None else len(expected)
        need(value == (0xffffffff if expected is None else size) and 0 < ns <= 20000000000,
             f"return value or time {key} {value}")
        actual = output[position:position+size]
        need(actual == (expected or b""), "differential mismatch " + key)
        observed.append(dict(key=key, input_bytes=len(request), input_sha256=pin(request),
                             output_bytes=size, output_sha256=pin(actual), return_u64=value, elapsed_ns=ns))
        position += size
    need(position + len(code) == len(output), "exactly one complete response per request")
    return observed


def session(tools, device, features, inventory, code, rows):
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    need(type(transport) is int and transport > 0, "pre-observed transport")
    prefix = [adb, "-t", str(transport)]

    def run(*args, timeout=15):
        return subprocess.check_output([*prefix, *args], timeout=timeout)

    def bind():
        lines = subprocess.check_output([adb, "devices", "-l"], text=True, timeout=10).splitlines()
        online = [s.split() for s in lines if len(s.split()) >= 2 and s.split()[1] == "device"]
        need(len(online) == 1 and f"transport_id:{transport}" in online[0], "bound unique device")
        boot = run("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        build_id = run("shell", "getprop", "ro.build.fingerprint").decode().strip()
        need(pin("\0".join((online[0][0], boot, build_id)).encode()) == device["binding_sha256"],
             "same serial, boot and build")

    bind()
    features(run("features").decode())
    abi = run("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    api = run("shell", "getprop", "ro.build.version.sdk").decode().strip()
    need(abi == "arm64-v8a" and api.isdigit() and int(api) >= 26 and
         run("shell", "getprop", "ro.kernel.qemu").strip() != b"1", "physical arm64 Android")
    target = "/data/local/tmp/hia-v9-" + secrets.token_hex(12)
    observer = target + "/observer.elf"

    def check_files():
        for name, (host, expected) in inventory.items():
            actual = run("shell", "sha256sum", target+"/"+name, timeout=30).split()[0].decode()
            need(actual == expected == pin(host.read_bytes()), "device and host artifact identity")

    runs, traps = [], []
    run("shell", "mkdir", "-m", "700", target)
    try:
        for name, (host, _) in inventory.items():
            run("push", str(host), target+"/"+name, timeout=75)
            run("shell", "chmod", "500" if name == "observer.elf" else "400", target+"/"+name)
        run("shell", "chmod", "500", target)
        check_files()
        for mode in range(1, 7):
            result = subprocess.run([*prefix, "shell", "-T", observer], input=pack("<I", mode),
                                    capture_output=True, timeout=15)
            need(result.returncode == 87 and not result.stdout and not result.stderr,
                 f"word fault {mode} returned {result.returncode}")
            traps.append(result.returncode)
        for phase in range(2):
            result = subprocess.run([*prefix, "shell", "-T", observer, "<", target+"/requests.bin"],
                                    stdin=subprocess.DEVNULL, capture_output=True, timeout=65)
            need(not result.returncode and not result.stderr, f"observer status {result.returncode}")
            parsed = parse(result.stdout, code, rows)
            runs.append(dict(stdout_bytes=len(result.stdout), stdout_sha256=pin(result.stdout),
                             loaded_before_sha256=pin(result.stdout[:len(code)]),
                             loaded_after_sha256=pin(result.stdout[-len(code):]), rows=parsed))
            print("verified native run", phase+1, len(parsed), flush=True)
            check_files()
    finally:
        bind()
        run("shell", "chmod", "700", target)
        for name in inventory:
            run("shell", "rm", "-f", target+"/"+name)
        run("shell", "rmdir", target)
    return dict(api=int(api), abi=abi, pin_rechecked=True, cleanup_confirmed=True,
                trap_exits=traps, runs=runs, loaded_text_sha256=pin(code))


def inputs(root):
    def revision(what):
        return subprocess.check_output(["git", "-C", root, "rev-parse", what], text=True).strip()

    need(revision("HEAD") == COMMIT and revision("HEAD^{tree}") == TREE, "historical checkout")
    paths = [HERE / s for s in ("build.py", "qualify.py", "word.hepta", "observe.c")]
    paths += [PART / s for s in ("partition.hepta", "native_partition.py", "controls.py", "records.json")]
    paths.append(PROJECT / "hepta/hia_v9_aarch64.py")
    checked = {p.name: pin(p.read_bytes()) for p in paths}
    files = {"hepta/"+name for name, _ in _declared_source_identity()}
    files.update({"hepta/hia_agent_assembly.py", "hepta/hia_opcodes.py",
                  "tools/qualify_hia_android_arm64_scalar.py", "tools/qualify_hia_macos_arm64_scalar.py",
                  "docs/evidence/hia-native-f94386a/roles.json"})
    files.update("tools/"+name for name in COPIES.values())
    archive = subprocess.check_output(["git", "-C", root, "archive", COMMIT, "--", *sorted(files)], timeout=30)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        for path in sorted(files):
            actual = (root / path).read_bytes()
            need(tar.getmember(path).isfile() and actual == tar.extractfile(path).read(), "historical source "+path)
            if path.startswith("hepta/"):
                need((PROJECT / path).read_bytes() == actual, "active compiler source "+path)
            checked[path] = pin(actual)
    return checked


def qualify(root, reference, manifest, output):
    need(not output.exists() and not output.is_relative_to(root), "external fresh directory")
    output.mkdir(mode=0o700)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_android_arm64_scalar import elf_function, pinned_tools, require_shell_v2_feature
    source = inputs(root)
    raw = manifest.read_bytes()
    config = json.loads(raw)
    tools = pinned_tools(config)
    corpus = cases(root, reference)
    payload = wire(corpus)
    print("checked x86-64", len(corpus), "requests", len(payload), "bytes", flush=True)
    with tempfile.TemporaryDirectory(dir=output) as temporary:
        tmp = Path(temporary)
        code, receipt = build(root, tmp, tools, elf_function)
        print("checked direct HIA and complete linked text", len(code), flush=True)
        (tmp / "requests.bin").write_bytes(payload)
        inventory = {"requests.bin": (tmp / "requests.bin", pin(payload)),
                     "observer.elf": (tmp / "observer.elf", receipt["files"]["observer.elf"])}
        observed = session(tools, config["device"], require_shell_v2_feature, inventory, code, corpus)
        need(all(pin((tmp / name).read_bytes()) == digest for name, digest in receipt["files"].items()),
             "post-run artifact hashes")
        with tempfile.TemporaryDirectory(dir=output) as fresh:
            second = build(root, Path(fresh), tools, elf_function)
            need(second == (code, receipt), "recompile and relink every artifact")
    need(manifest.read_bytes() == raw and pinned_tools(config) == tools and source == inputs(root)
         and corpus == cases(root, reference), "producer, inputs and tools after execution")
    data = dict(schema="hepta.hia.aarch64.v9.partition.v1", commit=COMMIT, tree=TREE, sources=source,
                x86_sha256=IMAGE, requests_sha256=pin(payload), build=receipt, observations=observed,
                tools={k: v["sha256"] for k, v in tools.items()}, replay_verified=True)
    raw = (json.dumps(data, separators=(",", ":"), sort_keys=True)+"\n").encode()
    (output / "results.json").write_bytes(raw)
    print("verified results.json", len(raw), pin(raw), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "reference", "manifest", "output"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    qualify(*(p.resolve() for p in (args.root, args.reference, args.manifest, args.output)))
