"""Run an already compared ARM64 assembler on the one pre-bound USB development device."""
from contextlib import contextmanager
from hashlib import sha256
import secrets
import subprocess

from tools.qualify_hia_android_arm64_scalar import require_shell_v2_feature


def pin(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def command(argv, *, timeout=20):
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    need(not p.returncode, "USB development command failed")
    return p.stdout


def bind(tools, binding):
    adb = tools["adb"]["invocation_path"]
    transport = binding["transport_id"]
    need(type(transport) is int and transport > 0, "prior transport required")
    rows = [r.split() for r in command([adb, "devices", "-l"]).decode().splitlines()
            if len(r.split()) > 1 and r.split()[1] == "device"]
    need(len(rows) == 1 and f"transport_id:{transport}" in rows[0]
         and any(part.startswith("usb:") for part in rows[0]), "one pre-bound USB device")
    prefix = [adb, "-t", str(transport)]

    def shell(*args):
        return command([*prefix, "shell", *args]).decode().strip()

    fields = (rows[0][0], shell("cat", "/proc/sys/kernel/random/boot_id"),
              shell("getprop", "ro.build.fingerprint"))
    need(pin("\0".join(fields).encode()) == binding["binding_sha256"], "previous device, boot and build")
    require_shell_v2_feature(command([*prefix, "features"]).decode())
    need(shell("getprop", "ro.product.cpu.abi") == "arm64-v8a"
         and shell("getprop", "ro.build.version.sdk") == "36"
         and shell("getprop", "ro.kernel.qemu") != "1", "physical Android API 36 arm64")
    return prefix


@contextmanager
def standalone(tools, binding, product, expected, directory, report):
    prefix = bind(tools, binding)
    remote = "/data/local/tmp/hia-as-test-" + secrets.token_hex(12)
    path, request = remote + "/native", remote + "/request"
    local = directory / "input.bin"
    need(pin(product.read_bytes()) == expected, "product changed")
    facts = report["standalone_session"] = {
        "api": 36, "abi": "arm64-v8a", "usb": True, "sha256_checks": 0,
        "cleanup_confirmed": False, "pin_rechecked": False,
    }

    def shell(*args):
        return command([*prefix, "shell", *args])

    def check(src):
        hashes = [line.split()[0].decode() for line in shell("sha256sum", path, request).splitlines()]
        need(hashes == [expected, pin(src)] == [pin(product.read_bytes()), pin(local.read_bytes())],
             "device product or input changed")
        facts["sha256_checks"] += 1

    def invoke(src, args):
        need(args in ((), ("extra",)), "fixed CLI controls")
        bind(tools, binding)
        local.write_bytes(src)
        shell("rm", "-f", request)
        command([*prefix, "push", str(local), request], timeout=60)
        shell("chmod", "400", request)
        check(src)
        p = subprocess.run([*prefix, "shell", "-T", path, *args, "<", request],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=65)
        check(src)
        return p

    shell("mkdir", "-m", "700", remote)
    try:
        command([*prefix, "push", str(product), path], timeout=60)
        shell("chmod", "500", path)
        yield invoke
    finally:
        bind(tools, binding)
        facts["pin_rechecked"] = True
        shell("rm", "-f", path, request)
        shell("rmdir", remote)
        shell("test", "!", "-e", remote)
        facts["cleanup_confirmed"] = True
