"""Exercise the exact ELF from the selected writer's sealed compilation in private storage."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

WRITER = "606a80a2e5847be89afaa40300311d5fefe7af525336d63ce5859d45067c1d94"
SOURCE = "c2a4f502cf08c5255b06bc8b0e068ccb8a9284fec85da80782d953274c797299"
HEAD = "b1e193302cb4348afa4ed8053460bc6e3f680df2"
LABELS = (b"profile.json", b"manifest.json", b"machine-encoding.image.bin")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def u64(value):
    return value.to_bytes(8, "little")


def row(raw):
    return u64(len(raw)) + raw


def reference(parts):
    data = b"HIAREL01" + u64(len(parts)) + u64(0)
    for name, raw in zip(LABELS[:len(parts)], parts, strict=True):
        data += u64(len(name)) + u64(256) + u64(len(raw)) + name + raw
    return data


def cases():
    for tag, count in ((b"R", 1), (b"E", 3)):
        cap = 1048576 - len(reference([b''] * count))
        for size in (*range(1, 20), 255, 256, 257, 4095, 4096, 4097):
            parts = [bytes((i + j) % 256 for j in range(size+i)) for i in range(count)]
            yield tag + b"".join(map(row, parts)), reference(parts)
        for total in (cap - 1, cap, cap + 1):
            parts = [b"x"] * (count - 1) + [b"y" * (total - count + 1)]
            yield tag + b"".join(map(row, parts)), reference(parts) if total <= cap else None
        parts = [b"abcdefghi"] * count
        good = tag + b"".join(map(row, parts))
        for end in range(len(good)):
            yield good[:end], None
        for tail in (b"\0", row(b"x"), bytes(9)):
            yield good + tail, None
        for i in range(count):
            pos = 1 + i * len(row(parts[i]))
            for number in (0, 1, 8, 10, 1048576, 1 << 63, (1 << 64) - 1):
                yield good[:pos] + u64(number) + good[pos + 8:], None
    for c in range(256):
        if c not in b"RE":
            yield bytes([c]) + row(b"z"), None


def run(root, selected):
    sys.path.insert(0, str(root))
    from hepta.hia_program_selfhost import _sealed_executable
    from tools.hia_release_native_pack import _images
    need(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root).decode().strip() == HEAD
         and not subprocess.check_output(["git", "status", "--porcelain"], cwd=root), "clean source")
    source = (root / "examples/hia_bootstrap/encoder_package.hepta").read_bytes()
    stream = (selected / "packages/native-pack/cli/stdout.bin").read_bytes()
    need(digest(source) == SOURCE, "writer source")
    writer = _images(stream, {"cli": source})["cli"]
    need(digest(writer) == WRITER, "writer executable")
    fd, seals = _sealed_executable(writer)
    try:
        need(seals == 15, "kernel seals")
        results = []
        with TemporaryDirectory() as private:
            for request, expected in cases():
                child = subprocess.run(["/proc/self/fd/" + str(fd)], pass_fds=(fd,), cwd=private,
                                       input=request, capture_output=True, timeout=20, env={"PATH": ""})
                need(child.returncode == (2 if expected is None else 0)
                     and child.stderr == b"" and child.stdout == (expected or b""), len(results))
                results.append((digest(request), child.returncode, digest(child.stdout)))
            need(not list(Path(private).iterdir()), "unexpected output")
    finally:
        os.close(fd)
    unique = {item[0] for item in results}
    return dict(head=HEAD, executable=WRITER, source=SOURCE, compile_stdout=digest(stream), seals=seals,
                total=len(results), unique=len(unique), passed=sum(r[1] == 0 for r in results),
                refused=sum(r[1] == 2 for r in results), transcript=digest(json.dumps(results).encode()))


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), sort_keys=True, indent=2))
