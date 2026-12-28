"""Authenticated private device directory with strict stream and caller checks."""
from contextlib import contextmanager
from dataclasses import dataclass
from struct import pack, unpack_from
import secrets
import subprocess
from packet import LIMIT, need, pin


@dataclass(frozen=True)
class Case:
    name: str
    src: bytes
    expected: bytes = b""
    rc: int | None = None
    cap: int = LIMIT
    area: int = LIMIT
    fill: int = 0
    full: bool = False
    trap: bool = False
    digest: str = ""

    def wire(self):
        need(len(self.src) <= LIMIT and 0 <= self.cap <= LIMIT and 0 <= self.area <= LIMIT and
             self.fill in range(256) and (not self.full or
             (self.area == 8 and len(self.expected) == self.cap + 8)), "bounded call")
        return pack("<5I", len(self.src), self.cap, self.area, self.fill, int(self.full))+self.src


def observe(cases, code, data, rc):
    need(data.startswith(code), "loaded code before")
    if len(cases) == 1 and cases[0].trap:
        need(rc == 86 and data == code, "expected bounds trap")
        c = cases[0]
        return [dict(name=c.name, input_sha256=pin(c.src), trap_status=rc)], {}
    need(not rc and data.endswith(code), "device status or loaded text after "+str(rc))
    rows, outputs = [], {}
    pos = len(code)
    for c in cases:
        value, ns, unchanged = unpack_from("<3Q", data, pos)
        pos += 24
        expected = c.rc if c.rc is not None else len(c.expected)
        need(value == expected and unchanged in (0, 1) and 0 < ns <= 20000000000,
             f"return mismatch {c.name} observed {value} expected {expected}")
        n = c.cap+8 if c.full else value if value <= c.cap else 0
        actual = data[pos:pos+n]
        need((n == len(c.expected) or (c.digest and not c.expected and n > 0)) and len(actual) == n,
             "payload capacity")
        if c.digest:
            need(pin(actual) == c.digest, "retained digest "+c.name)
        elif actual != c.expected:
            first = next(i for i in range(n) if actual[i] != c.expected[i])
            off = first & ~3
            raise ValueError(f"{c.name} first difference at {first} "
                             f"{actual[off:off+8].hex()} expected {c.expected[off:off+8].hex()}")
        need(c.name not in outputs, "duplicate request")
        outputs[c.name] = actual
        rows.append(dict(name=c.name, input_sha256=pin(c.src), input_bytes=len(c.src), cap=c.cap, area=c.area,
                         fill=c.fill, full=c.full, rc=value, elapsed_ns=ns, output_sha256=pin(actual),
                         output_bytes=n, output_unchanged=bool(unchanged)))
        pos += n
    need(pos+len(code) == len(data), "exact observer response")
    return rows, outputs


@contextmanager
def session(tools, device, features, tmp, report):
    adb = tools["adb"]["invocation_path"]
    transport = device["transport_id"]
    need(type(transport) is int and transport > 0, "pre-observed transport")
    prefix = [adb, "-t", str(transport)]

    def run(*args, timeout=20):
        p = subprocess.run([*prefix, *args], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
        need(not p.returncode, f"adb operation failed {p.returncode}")
        return p.stdout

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
    target = "/data/local/tmp/hia-a64-self-" + secrets.token_hex(12)
    report.update(abi=abi, api=int(api), runs=[], cleanup_confirmed=False, pin_rechecked=False)
    payload = tmp/"requests.bin"
    paths = [target+"/native", target+"/requests.bin"]

    def check(exe, expected):
        remote = run("shell", "sha256sum", *paths, timeout=60).splitlines()
        need(len(remote) == 2 and [r.split()[0].decode() for r in remote] == expected ==
             [pin(exe.read_bytes()), pin(payload.read_bytes())], "file identity")

    def batch(image, cases, scalar_check=None):
        exe, code, summary = image
        need(((1 <= len(cases) <= 128 and scalar_check is None) or
              (not cases and summary["key"] == "scalar" and scalar_check)) and
             pin(code) == summary["text_sha256"] and
             (len(cases) == 1 or not any(c.trap for c in cases)), "invocation mode")
        wire = pack("<I", len(cases))+b"".join(c.wire() for c in cases)
        payload.write_bytes(wire)
        expected = [summary["executable_sha256"], pin(wire)]
        bind()
        run("shell", "rm", "-f", *paths)
        run("push", str(exe), paths[0], timeout=60)
        run("push", str(payload), paths[1], timeout=60)
        run("shell", "chmod", "500", paths[0])
        run("shell", "chmod", "400", paths[1])
        check(exe, expected)
        p = subprocess.run([*prefix, "shell", "-T", paths[0], "<", paths[1]],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=65)
        need(not p.stderr, "empty device stderr")
        if scalar_check:
            need(p.returncode == 0, "scalar observer terminal")
            observed = scalar_check(p.stdout.decode("ascii"))
            check(exe, expected)
            print("checked scalar calls", observed["cases"], flush=True)
            report["scalar"] = dict(observer=observed, stdout_sha256=pin(p.stdout), stdout_bytes=len(p.stdout))
            return observed
        observed, outputs = observe(cases, code, p.stdout, p.returncode)
        check(exe, expected)
        report["runs"].append(dict(key=summary["key"], wire_bytes=len(wire), wire_sha256=pin(wire),
                                   loaded_before=pin(p.stdout[:len(code)]),
                                   loaded_after=None if p.returncode else pin(p.stdout[-len(code):]),
                                   stdout_sha256=pin(p.stdout), stdout_bytes=len(p.stdout), status=p.returncode,
                                   rows=observed))
        print("checked", summary["key"], len(cases), "calls", sum(x.get("elapsed_ns", 0) for x in observed),
              "ns", flush=True)
        return outputs

    run("shell", "mkdir", "-m", "700", target)
    try:
        yield batch
    finally:
        bind()
        report["pin_rechecked"] = True
        run("shell", "rm", "-f", *paths)
        run("shell", "rmdir", target)
        report["cleanup_confirmed"] = True
