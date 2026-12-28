"""Use a pinned Android shell transport for a bounded sequence of native tools."""
from contextlib import contextmanager
from dataclasses import dataclass
import secrets
from struct import pack, unpack_from
import subprocess

from produce import LIMIT, need, pin


@dataclass(frozen=True)
class Request:
    key: str
    src: bytes
    cap: int = LIMIT
    size: int = LIMIT
    fill: int = 0
    error: int = 0
    profile: int = 0
    phase: int = 0
    route: int = 0

    def wire(self):
        need(0 <= len(self.src) <= LIMIT and 0 <= self.size <= LIMIT and 0 <= self.cap <= LIMIT and
             0 <= self.fill <= 255 and self.error in (0, *range(0xfffffffb, 1 << 32)) and
             self.phase in range(3) and self.profile in range(3) and self.route in range(6) and
             not (self.route and self.error), "request bounds")
        return pack("<6I", len(self.src), self.cap, self.size, self.fill, self.profile, self.phase) + self.src


def parse(data, code, rows):
    need(code and data.startswith(code) and data.endswith(code), "RX text before and after invocation")
    offset = len(code)
    observed, outputs = [], {}
    for r in rows:
        value, ns, unchanged = unpack_from("<QQQ", data, offset)
        offset += 24
        status = r.error or r.route
        need(unchanged in (0, 1) and 0 < ns <= 20000000000 and (value == status if status else 0 < value <= r.cap),
             f"{r.key} returned {value}")
        n = 0 if status else value
        actual = data[offset:offset+n]
        need(r.key not in outputs and len(actual) == n, "unambiguous response")
        observed.append(dict(key=r.key, input_bytes=len(r.src), input_sha256=pin(r.src), cap=r.cap,
                             workspace=r.size, fill=r.fill, return_u64=value, elapsed_ns=ns,
                             profile=r.profile, phase=r.phase, route=r.route, output_unchanged=bool(unchanged),
                             output_bytes=n, output_sha256=pin(actual)))
        outputs[r.key] = actual
        offset += n
    need(offset + len(code) == len(data), "observer response extent")
    return observed, outputs


@contextmanager
def session(tools, device, features, folder, codes, receipt, report):
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    need(type(transport) is int and transport > 0, "pre-observed transport")
    prefix = [adb, "-t", str(transport)]

    def run(*args, timeout=20):
        result = subprocess.run([*prefix, *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
        need(not result.returncode, f"adb operation failed {result.returncode}")
        return result.stdout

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
    target = "/data/local/tmp/hia-compiler-" + secrets.token_hex(12)
    report.update(abi=abi, api=int(api), runs=[], cleanup_confirmed=False, pin_rechecked=False)
    payload = folder.parent / "requests.bin"

    def check(host, expected):
        actual = run("shell", "sha256sum", target+"/"+host.name, timeout=30).split()[0].decode()
        need(actual == expected == pin(host.read_bytes()), "device and host file identity")

    def batch(key, rows):
        need(key in codes and 1 <= len(rows) <= 64 and all(key == "dispatch" or not r.route for r in rows),
             "batch")
        wire = pack("<I", len(rows)) + b"".join(r.wire() for r in rows)
        payload.write_bytes(wire)
        bind()
        run("push", str(payload), target+"/requests.bin", timeout=75)
        check(payload, pin(wire))
        check(folder/(key+".elf"), receipt["files"][key+".elf"])
        result = subprocess.run([*prefix, "shell", "-T", target+"/"+key+".elf", "<", target+"/requests.bin"],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=65)
        need(not result.returncode and not result.stderr, f"{key} status {result.returncode}")
        data = result.stdout
        code = codes[key]
        observed, outputs = parse(data, code, rows)
        check(payload, pin(wire))
        check(folder/(key+".elf"), receipt["files"][key+".elf"])
        report["runs"].append(dict(tool=key, wire_sha256=pin(wire), wire_bytes=len(wire),
                                   stdout_bytes=len(data), stdout_sha256=pin(data), rows=observed,
                                   loaded_before_sha256=pin(data[:len(code)]),
                                   loaded_after_sha256=pin(data[-len(code):])))
        print("checked", key, len(observed), "calls", sum(r["elapsed_ns"] for r in observed), "ns", flush=True)
        return outputs

    run("shell", "mkdir", "-m", "700", target)
    try:
        for key in codes:
            name = key+".elf"
            run("push", str(folder/name), target+"/"+name, timeout=75)
            run("shell", "chmod", "500", target+"/"+name)
            check(folder/name, receipt["files"][name])
        yield batch
        for key in codes:
            check(folder/(key+".elf"), receipt["files"][key+".elf"])
    finally:
        bind()
        report["pin_rechecked"] = True
        names = [target+"/"+key+".elf" for key in codes]
        run("shell", "rm", "-f", *names, target+"/requests.bin")
        run("shell", "rmdir", target)
        report["cleanup_confirmed"] = True
