"""Project the private syscall traces and installation pins without exporting paths."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def need(value, name):
    if not value:
        raise ValueError(name)


def digest(p):
    need(p.is_file() and not p.is_symlink(), "ordinary file")
    return sha256(p.read_bytes()).hexdigest()


def census(root, filename):
    host, local = Counter(), Counter()
    allowed = set("bash cat chmod cmp cp dd dirname echo find head install mkdir od realpath sha256sum "
                  "stat tail timeout tr wc xargs".split())
    path = root / filename
    for row in path.read_text().splitlines():
        need("connect(" not in row and "execveat(" not in row, "unexpected system call")
        if "execve(" not in row:
            continue
        m = re.match(r'^\s*\d+\s+execve\("([^"]+)",', row)
        need(m, "unparsed exec")
        program = m[1]
        name = Path(program).name
        if program in ("/bin/" + name, "/usr/bin/" + name):
            need(name in allowed, "host program " + name)
            host[name] += 1
        else:
            need(".." not in Path(program).parts and program.startswith(
                ("./", "control/native/store/", str(root / "cold") + "/")), "unexpected executable")
            local[name] += 1
    need(host and local, "empty census")
    return dict(host=host, local=local, trace_sha256=digest(path), connect=0, execveat=0)


def project(root, m3):
    files = {"service_flat": "cold/base/service/flat.pack", "service_exec": "cold/base/service/exec.pack",
             "controller": "cold/base/control/package", "store": "cold/package", "compatibility": "legacy/package"}
    for label, other in (("controller", "cold/base/repacked"), ("store", "cold/again"),
                         ("compatibility", "legacy/again")):
        need((root / files[label]).read_bytes() == (root / other).read_bytes(), "repack")
    for err in ("err", "legacy.err", "transport.err"):
        need(not (root / err).read_bytes(), err)
    selected = m3 / "rebuilt/native/compiler-3"
    need(digest(selected) == digest(root / "cold/base/service/seed")
         == digest(root / "cold/base/service/bootstrap/compiler-3"), "rebuilt compiler")
    return dict(seed=digest(selected), m3_report=digest(m3 / "rebuilt/report.json"),
                cold=digest(m3 / "chain/cold.json"),
                trace={k: census(root, k + ".log") for k in ("processes", "compat", "codec")},
                packages={k: dict(sha256=digest(root / v), size=(root / v).stat().st_size)
                          for k, v in files.items()},
                log={k: digest(root / k) for k in ("cold.log", "legacy.log", "transport.log")})


if __name__ == "__main__":
    print(json.dumps(project(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), sort_keys=True, indent=2))
