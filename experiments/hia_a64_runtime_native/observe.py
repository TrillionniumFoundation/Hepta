"""Bounded linux-user execution of fixed, independently checked HIA programs."""

from dataclasses import dataclass
from hashlib import sha256
from struct import pack, unpack_from
import subprocess

from program import need

QEMU = "73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
COLD = "4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f"
COLD_TEXT = "168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5"
LIMIT = 1 << 20
TIMEOUT = 20
# (standalone cold caller, HIA runtime, optional external C observer).
IMAGES = {
    "start": ("931d1ebd9d56d5240b89f2e3bf71aab6b5e89575aeb2ee881a8cb8db26f1bee6",
              "b030f7c76bc5a19d10b7af282c826b64bc1fd5d6da7d0a0019222d2d20f660c0",
              "1511e93b0afc38a1d0d1f5edc094becd5d528d93d7dac56ce88c0d603f43d30a"),
    "runtime": ("7e84201b6696791f82ee90329036d8987f5017395fcd05d938d646ceafb1b89a",
                "7c7aea8d8735f09b4939766e81b5eab5aa829e4ef84fd8c5ce760fe41cc3bc1f",
                "4e4f49b54cd0f3f64316dd4ba63f18268ada41b7173200c46666c49d7271ca55"),
    "native": ("26166b09f1721356b3b03a3b798432f5f26003ee79f51fb73f98b4cf2ccddaa5",
               "05f012a849b698443dc178154309426d2c8db65874109267d726a5e236c9d73b",
               "cb3d940eb32cac8c45768108b7e923438edb3e4e0e8e31fda464806e1585152f"),
}


def digest(data):
    return sha256(data).hexdigest()


def checked(data, witness, name):
    need(digest(data) == witness, "unexpected digest for " + name)
    return data


def item(data):
    return {"bytes": len(data), "sha256": digest(data)}


def install(work, name, data, witness):
    path = work / name
    with path.open("xb") as stream:
        stream.write(checked(data, witness, name))
    path.chmod(0o500)
    need(path.read_bytes() == data, "command copy")
    return path


@dataclass(frozen=True)
class Case:
    name: str
    data: bytes
    expected: bytes
    cap: int = LIMIT
    area: int = LIMIT
    error: int = 0
    full: bool = False
    fill: int = 165

    def wire(self):
        need(len(self.data) <= LIMIT and self.cap <= LIMIT and self.area <= LIMIT, "batch capacity")
        if self.full:
            need(self.area == 8 and len(self.expected) == self.cap + 8, "full readback")
        return pack("<5I", len(self.data), self.cap, self.area, self.fill, int(self.full)) + self.data


class Runner:
    def __init__(self, work, qemu, cold_path):
        self.work = work
        self.prefix = work / "empty"
        self.prefix.mkdir(mode=0o700)
        self.qemu = install(work, "qemu-aarch64", qemu.read_bytes(), QEMU)
        self.seed = checked(cold_path.read_bytes(), COLD, "cold compiler")
        self.seed_text = checked(self.seed[8192:8192+272408], COLD_TEXT, "cold text")
        self.calls = 0
        self.frames = 0

    def invoke(self, image, key, profile, wire, status=0):
        witness = COLD if key == "seed" else IMAGES[key][profile]
        self.calls += 1
        path = install(self.work, f"guest-{self.calls}", image, witness)
        try:
            proc = subprocess.run([self.qemu, "-L", self.prefix, path], input=wire, cwd=self.work,
                                  env={"PATH": "", "LC_ALL": "C"}, timeout=TIMEOUT, capture_output=True)
        finally:
            path.unlink()
        need(proc.returncode == status and not proc.stderr,
             f"{key} guest status {proc.returncode} expected {status}, stderr bytes {len(proc.stderr)}")
        return proc.stdout

    def batch(self, image, key, profile, text, cases):
        need(1 <= len(cases) <= 128, "count")
        wire = pack("<I", len(cases)) + b"".join(c.wire() for c in cases)
        reply = self.invoke(image, key, profile, wire)
        need(reply.startswith(text) and reply.endswith(text), "loaded HIA text before and after")
        pos, values, observations = len(text), {}, {}
        for c in cases:
            rc, elapsed, same = unpack_from("<3Q", reply, pos)
            pos += 24
            need(rc == (c.error or len(c.expected)) and 0 < elapsed <= TIMEOUT*10**9 and same in (0, 1),
                 f"{key} {c.name} rc {rc}")
            n = c.cap+8 if c.full else rc if rc <= c.cap else 0
            data = reply[pos:pos+n]
            pos += n
            need(data == c.expected and c.name not in values, f"{key} payload {c.name}")
            if c.error:
                need(same == 1, "refused output changed")
            values[c.name] = data
            observations[c.name] = {"rc": rc, "unchanged": bool(same), **item(data)}
        need(pos + len(text) == len(reply), "unexpected observer bytes")
        self.frames += len(cases)
        return values, {"wire_sha256": digest(wire), "text_before_after": digest(text),
                        "rows": observations}

    def refuse(self, image, profile, text):
        # Full length errors occur after one checked invocation of the
        # runtime emitter on an empty request. The other errors occur earlier.
        def frame(n=0, cap=1, area=8, fill=0, full=0):
            return pack("<6I", 1, n, cap, area, fill, full)

        trials = (("empty_batch", pack("<I", 0), 69, b""),
                  ("large_batch", pack("<I", 129), 69, b""),
                  ("long_input", frame(n=LIMIT+1), 70, text),
                  ("long_output", frame(cap=LIMIT+1), 70, text),
                  ("long_scratch", frame(area=LIMIT+1), 70, text),
                  ("large_fill", frame(fill=256), 70, text),
                  ("full_mode", frame(full=2), 70, text),
                  ("full_length", frame(full=1, area=7), 75, text),
                  ("truncated_input", frame(n=1), 61, text))
        result = {}
        for name, wire, status, expected in trials:
            data = self.invoke(image, "runtime", profile, wire, status)
            result[name] = {"status": status, "stdout_bytes": len(data)}
            if name == "full_length":
                need(len(data) == len(text) + 24, "full-readback observation size")
                rc, ns, unchanged = unpack_from("<3Q", data, len(text))
                need(rc == 0xffffffff and 0 < ns <= TIMEOUT * 10**9 and unchanged == 1, "late refusal row")
                result[name].update(rc=rc, unchanged=True)
                self.frames += 1
                data = data[:-24]
            need(data == expected, "refusal stream " + name)
        return result
