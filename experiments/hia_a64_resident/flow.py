"""Device-only file handoffs with a single input tree and one bounded shell script."""
from hashlib import sha256
import json
from pathlib import Path
import secrets
import subprocess


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(data):
    return sha256(data).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def inspect(steps):
    """Accept data-only steps. The shell sees only generated file numbers, sizes and hashes."""
    initial = steps[0]["program"]
    known = {initial}
    used = set()
    for i, step in enumerate(steps):
        exe = step["program"]
        child = step["output"]
        need(exe in known and 0 < len(step["calls"]) <= 128 and step["status"] in (0, 86) and
             0 < step["text_bytes"] <= 786432 and 0 < step["response_bytes"] < 1 << 26,
             "closed execution order")
        used.add(exe)
        if child:
            n = step["output_bytes"]
            need(child not in known and not step["status"] and len(step["calls"]) == 1 and
                 step["response_bytes"] == 2*step["text_bytes"]+24+n and
                 0 < n <= 1048576 and not n % 65536, "complete generated file")
            known.add(child)
        elif step["status"]:
            need(len(step["calls"]) == 1 and step["response_bytes"] == step["text_bytes"], "isolated guard")
        for field in ("program_sha256", "wire_sha256", "output_sha256"):
            s = step[field]
            need((field == "output_sha256" and not child and not s) or
                 (len(s) == 64 and all(c in "0123456789abcdef" for c in s)), "checked hash")
    need(initial == "cold" and steps[0]["output"] == "generation1" and known == used, "all artifacts used")


def recipe(steps):
    inspect(steps)
    names = {"cold":"m000"}
    pins = {"cold":steps[0]["program_sha256"]}
    wires = {}
    saved = {i for s in steps for i, _, _ in s["segments"] if i >= 0}
    rows = [
        "set -eu",
        "umask 077",
        "check() {",
        '  mark=$(sha256sum "$1") || exit 80',
        '  [ "${mark%% *}" = "$2" ] || exit "$3"',
        "}",
        'case "$1" in',
        "  badseed|badchild|full) ;;",
        "  *) exit 81 ;;",
        "esac",
        "chmod 500 m000",
        'if [ "$1" = badseed ]; then',
        "  check m000 "+"0"*64+" 91",
        "  exit 82",
        "fi",
    ]
    for i, s in enumerate(steps):
        exe, child, request = s["program"], s["output"], s["wire_sha256"]
        code = names[exe]
        need(s["program_sha256"] == pins[exe], "same generated executable")
        static = s["static_sha256"]
        need(len(static) == 64 and all(c in "0123456789abcdef" for c in static), "static request hash")
        if static not in wires:
            wires[static] = f"w{len(wires):03d}"
            rows.append("chmod 400 "+wires[static])
        wire = wires[static]
        if s["segments"]:
            rows.extend([f"check {wire} {static} 94", ": > assembled"])
            for j, off, size in s["segments"]:
                need(-1 <= j < i and 0 <= off and 0 < size and
                     off+size <= (s["static_bytes"] if j == -1 else steps[j]["response_bytes"]), "response slice")
                source = wire if j == -1 else f"r{j:03d}"
                rows.append(f"tail -c +{off+1} {source} | head -c {size} >> assembled")
            wire = "assembled"
        else:
            need(request == static, "static request")
        rows.extend([
            f"check {code} {pins[exe]} 83",
            f"check {wire} {request} 84",
            "rc=0",
            f"./{code} < {wire} > response || rc=$?",
            f'[ "$rc" = {s["status"]} ] || exit 85',
            f'[ "$(wc -c < response)" -eq {s["response_bytes"]} ] || exit 87',
            f"check {code} {pins[exe]} 88",
            f"check {wire} {request} 89",
        ])
        if child:
            file = names[child] = f"m{len(names):03d}"
            digest = pins[child] = s["output_sha256"]
            n, first = s["output_bytes"], s["text_bytes"]+25
            rows.append(f"tail -c +{first} response | head -c {n} > {file}")
            if i == 0:
                rows.extend([
                    'if [ "$1" = badchild ]; then',
                    f"  check {file} "+"0"*64+" 92",
                    "  exit 90",
                    "fi",
                ])
            rows.extend([f"check {file} {digest} 93", "chmod 500 "+file])
        rows.append("cat response")
        if i in saved:
            rows.append(f"mv response r{i:03d}")
    rows.append("exit 0")
    return ("\n".join(rows)+"\n").encode(), names, wires


def run(tools, device, features, tmp, steps, seed, requests, result):
    driver, programs, wires = recipe(steps)
    need(pin(seed) == steps[0]["program_sha256"] and set(requests) == set(wires), "one seed and exact inputs")
    folder = tmp/"payload"
    folder.mkdir(mode=0o700)
    (folder/"driver").write_bytes(driver)
    (folder/"m000").write_bytes(seed)
    for digest, name in wires.items():
        data = requests[digest]
        need(pin(data) == digest and not data.startswith(b"\x7fELF"), "input data only")
        (folder/name).write_bytes(data)
    uploaded = {p.name:pin(p.read_bytes()) for p in folder.iterdir()}
    need(len(uploaded) == 2+len(wires) and len({v for k,v in uploaded.items() if k.startswith("m")}) == 1,
         "exact payload")
    result.update(uploaded=pin(canonical(uploaded)), upload_bytes=sum(p.stat().st_size for p in folder.iterdir()),
                  files=len(uploaded), driver_sha256=pin(driver), seed_sha256=pin(seed), controls={},
                  pin_rechecked=False, cleanup_confirmed=False)
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    need(type(transport) is int and transport > 0, "pre-observed transport")
    prefix = [adb, "-t", str(transport)]
    target = "/data/local/tmp/hia-resident-"+secrets.token_hex(12)
    working = target+"/payload"

    def invoke(*args, timeout=40, status=0):
        p = subprocess.run([*prefix, *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        need(p.returncode == status, "device operation "+args[0]+" exited "+str(p.returncode))
        if args[0] == "shell" and args[1] == "-T":
            need(not p.stderr, "unexpected shell diagnostics")
        return p.stdout

    def bind():
        observed = subprocess.run([adb, "devices", "-l"], stdin=subprocess.DEVNULL, text=True,
                                  capture_output=True, timeout=10, check=True)
        online = [s.split() for s in observed.stdout.splitlines()[1:] if len(s.split()) >= 2 and
                  s.split()[1] == "device"]
        need(len(online) == 1 and f"transport_id:{transport}" in online[0], "one bound device")
        boot = invoke("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        build = invoke("shell", "getprop", "ro.build.fingerprint").decode().strip()
        need(pin("\0".join((online[0][0], boot, build)).encode()) == device["binding_sha256"],
             "same device, boot and build")

    def contents():
        names = sorted(uploaded)
        for i in range(0, len(names), 24):
            group = names[i:i+24]
            lines = invoke("shell", "sha256sum", *[working+"/"+k for k in group]).splitlines()
            need([s.split()[0].decode() for s in lines] == [uploaded[k] for k in group], "input custody")

    bind()
    features(invoke("features").decode())
    abi = invoke("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    api = invoke("shell", "getprop", "ro.build.version.sdk").decode().strip()
    need(abi == "arm64-v8a" and api == "36" and
         invoke("shell", "getprop", "ro.kernel.qemu").strip() != b"1", "physical Android")
    result.update(api=int(api), abi=abi)
    invoke("shell", "mkdir", "-m", "700", target)
    try:
        # No other file or input is sent after this transfer.
        invoke("push", str(folder), target+"/", timeout=90)
        contents()
        for label, status in (("badseed", 91), ("badchild", 92), ("full", 0)):
            bind()
            data = invoke("shell", "-T", "cd", working, "&&", "sh", "driver", label, status=status, timeout=180)
            if status:
                need(not data, "no rejected output")
                result["controls"][label] = status
            else:
                need(len(data) == sum(s["response_bytes"] for s in steps), "entire chain")
                result.update(stream_sha256=pin(data), stream_bytes=len(data))
        contents()
        return data
    finally:
        bind()
        result["pin_rechecked"] = True
        known = sorted(set(uploaded) | set(programs.values()) | {"response", "assembled"} |
                       {f"r{j:03d}" for s in steps for j, _, _ in s["segments"] if j >= 0})
        for i in range(0, len(known), 24):
            invoke("shell", "rm", "-f", *[working+"/"+f for f in known[i:i+24]])
        if invoke("shell", "if", "[", "-d", working, "];", "then", "echo", "present;", "fi").strip():
            invoke("shell", "rmdir", working)
        invoke("shell", "rmdir", target)
        result["cleanup_confirmed"] = True
