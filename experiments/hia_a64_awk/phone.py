"""Only source files enter the cold-start directory on the bound physical Android device."""
import secrets
import subprocess
from time import monotonic_ns

from flow import need, pin

BASE = {"lower.awk", "machine.awk", "seed.sh", "cold.hepta"}
PRODUCTS = {"alignment.awk", "invalid.hia", "invalid.awk", "translated.awk", "exhausted", "refused", "request",
            "stage0", "steps"} | {k+str(i) for k in ("reply", "stage", "before", "after") for i in range(1, 4)}


def session(tools, device, features, tmp, files, doc, follow=None):
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    need(type(transport) is int and transport > 0 and set(files) == BASE, "bound sources")
    prefix = [adb, "-t", str(transport)]
    target = "/data/local/tmp/hia-source-"+secrets.token_hex(12)
    local = tmp/"source"
    local.mkdir(mode=0o700)
    for name, body in files.items():
        need(body.isascii() and b"\0" not in body, "plain source input")
        (local/name).write_bytes(body)
    doc.update(cleanup_confirmed=False, pin_rechecked=False, sources={k:pin(v) for k,v in files.items()})

    def invoke(*args, timeout=30, status=0):
        response = subprocess.run([*prefix, *args], stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        if response.returncode != status or args[:2] == ("shell", "-T") and response.stderr:
            doc["failure"] = dict(status=response.returncode, stdout_bytes=len(response.stdout),
                                  stderr_bytes=len(response.stderr), stderr_sha256=pin(response.stderr))
            raise ValueError("device command failed with status "+str(response.returncode))
        return response.stdout

    def bind():
        lines = subprocess.run([adb, "devices", "-l"], text=True, capture_output=True, stdin=subprocess.DEVNULL,
                               check=True, timeout=10).stdout.splitlines()
        online = [s.split() for s in lines[1:] if len(s.split()) >= 2 and s.split()[1] == "device"]
        need(len(online) == 1 and f"transport_id:{transport}" in online[0], "unique authorized device")
        boot = invoke("shell", "cat", "/proc/sys/kernel/random/boot_id").decode().strip()
        build = invoke("shell", "getprop", "ro.build.fingerprint").decode().strip()
        need(pin("\0".join((online[0][0], boot, build)).encode()) == device["binding_sha256"], "same boot")

    def check():
        paths = sorted(files)
        lines = invoke("shell", "sha256sum", *[target+"/source/"+k for k in paths]).splitlines()
        need([s.split()[0].decode() for s in lines] == [pin(files[k]) for k in paths], "source custody")

    def remove(folder, names):
        paths = sorted(folder+"/"+k for k in names)
        for i in range(0, len(paths), 20):
            invoke("shell", "rm", "-f", *paths[i:i+20])
        if invoke("shell", "if", "[", "-d", folder, "];", "then", "echo", "yes;", "fi").strip():
            invoke("shell", "rmdir", folder)

    bind()
    features(invoke("features").decode())
    api = invoke("shell", "getprop", "ro.build.version.sdk").decode().strip()
    abi = invoke("shell", "getprop", "ro.product.cpu.abi").decode().strip()
    need(api == "36" and abi == "arm64-v8a" and invoke("shell", "getprop", "ro.kernel.qemu").strip() != b"1",
         "physical Android")
    doc.update(api=int(api), abi=abi)
    doc["awk_sha256"] = invoke("shell", "sha256sum", "/system/bin/awk").split()[0].decode()
    doc["awk_version"] = invoke("shell", "awk", "--version").decode().strip()
    invoke("shell", "mkdir", "-m", "700", target)
    try:
        invoke("push", str(local), target+"/", timeout=60)
        check()
        bind()
        start = monotonic_ns()
        raw = invoke("shell", "-T", "cd", target+"/source", "&&", "sh", "seed.sh", timeout=240)
        doc.update(elapsed_ns=monotonic_ns()-start, stdout_bytes=len(raw), stdout_sha256=pin(raw))
        check()
        bind()
        if follow:
            follow(invoke, target, remove, bind, raw)
        return raw
    finally:
        bind()
        doc["pin_rechecked"] = True
        remove(target+"/source", BASE | PRODUCTS)
        invoke("shell", "rmdir", target)
        doc["cleanup_confirmed"] = True
