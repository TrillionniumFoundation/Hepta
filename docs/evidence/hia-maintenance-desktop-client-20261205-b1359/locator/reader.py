"""Locate only explicit ordinary Codex entrypoints on the configured desktop."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import stat
import sys
import time

started = time.monotonic_ns()
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
paths = [shutil.which("codex"), str(Path.home() / ".local/bin/codex"),
         "/opt/codex/bin/codex", "/usr/local/bin/codex"]
observations, resolved = [], set()
for candidate in paths:
    if candidate is None:
        continue
    path = Path(candidate)
    row = {"candidate": str(path)}
    try:
        target = path.resolve(strict=True)
        info = target.lstat()
        row["target"] = str(target)
        if str(target) in resolved:
            row["already_observed_target"] = True
            observations.append(row)
            continue
        resolved.add(str(target))
        assert stat.S_ISREG(info.st_mode) and info.st_size <= 512 << 20
        fd = os.open(target, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            before = os.fstat(fd)
            identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
                                  s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            assert identity(before) == identity(info)
            digest, count, prefix = sha256(), 0, b""
            while True:
                raw = os.read(fd, 1 << 20)
                if not raw:
                    break
                if not prefix:
                    prefix = raw[:64]
                digest.update(raw)
                count += len(raw)
            assert count == info.st_size and identity(before) == identity(os.fstat(fd)) == identity(target.lstat())
            row.update(exists=True, bytes=count, sha256=digest.hexdigest(),
                       original_physical_identity=list(identity(before)),
                       executable=os.access(target, os.X_OK),
                       format="ELF" if prefix.startswith(b"\x7fELF") else "script-or-other",
                       first_64_bytes_hex=prefix.hex())
        finally:
            os.close(fd)
    except FileNotFoundError:
        row["exists"] = False
    observations.append(row)
print(json.dumps({"schema":"hepta.normal-codex-entrypoint-observation.v1","host":"desktop",
                  "platform":platform.system(),"machine":platform.machine(),
                  "python_version":platform.python_version(),"observations":observations,
                  "scope":"PATH lookup and three explicitly named locations only; no credential files.",
                  "client_processes":0,"model_requests":0,"filesystem_writes":0,
                  "wall_ns":str(time.monotonic_ns()-started)},sort_keys=True),flush=True)
