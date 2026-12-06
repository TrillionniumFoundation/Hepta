"""Run either frozen production policy in the same admitted source observer.

The parent owns this process through the unchanged R7 command owner. This
worker has no MCP, model or adoption capability. Its stdout is one bounded
receipt; every original native observation is retained in its separate CAS.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys
import types

SCHEMA = "hepta.hia.agent.production-policy-worker.v1"
MAX_BYTES = 1 << 20


def require(value, message):
    if not value:
        raise ValueError("production policy worker: " + message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def ordinary(path, maximum=MAX_BYTES):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "absolute ordinary source parent required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and before.st_size <= maximum,
                "bounded owned single-link regular source required")
        blocks, size = [], 0
        while block := os.read(fd, min(65536, maximum + 1 - size)):
            blocks.append(block)
            size += len(block)
            require(size <= maximum, "source grew beyond original bound")
        after = os.fstat(fd)
        named = path.lstat()
        fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
        require(all(getattr(before, key) == getattr(after, key) == getattr(named, key) for key in fields),
                "source changed during descriptor read")
        return b"".join(blocks)
    finally:
        os.close(fd)


def run(request):
    require(type(request) is dict and set(request) == {"schema", "observer_root",
        "policy_source", "policy_sha256", "state", "arm", "output"}
        and request["schema"] == SCHEMA and request["arm"] in ("ordinary", "ndu"),
        "closed production observer request required")
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.platform == "linux" and os.uname().machine == "x86_64" and os.geteuid() != 0,
            "original isolated non-root native observer profile required")
    require(not any(name == "hepta" or name.startswith("hepta.") or name == "tools"
                    or name.startswith("tools.") for name in sys.modules),
            "source observer must be the first Hepta import")
    root = Path(request["observer_root"])
    require(root.is_absolute() and root.resolve(strict=True) == root, "ordinary observer root required")
    output = Path(request["output"])
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.exists() and not output.is_symlink()
            and output != root and root not in output.parents,
            "new CAS must be outside the unchanged source observer")
    source = Path(request["policy_source"])
    original = ordinary(source)
    require(type(request["policy_sha256"]) is str and len(request["policy_sha256"]) == 64
            and sha256(original).hexdigest() == request["policy_sha256"], "frozen complete policy source differs")
    sys.path.insert(0, str(root))
    module = types.ModuleType("hia_production_frozen_policy")
    module.__file__ = str(source)
    exec(compile(original, str(source), "exec", dont_inherit=True), module.__dict__)
    from tools.qualify_hia_macro_campaign import Evidence
    evidence = Evidence(output)
    raw = wire(request["state"])
    require(len(raw) <= MAX_BYTES, "original macro state byte bound")
    bridge = {"binary": str(root / "hepta/_hia_ndu_evaluator.elf"),
              "build_receipt": str(root / "hepta/_hia_ndu_evaluator_build.json")}
    result, error = None, None
    try:
        result = module.advise(raw, request["arm"], bridge=bridge, evidence=evidence)
        require(ordinary(source) == original, "policy source changed during actual observation")
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": str(exc)[:2048]}
    response = {"schema": SCHEMA, "arm": request["arm"],
        "state_sha256": sha256(raw).hexdigest(), "policy_sha256": request["policy_sha256"],
        "status": "completed" if error is None else "failed", "error": error,
        "result": result, "objects": evidence.inventory,
        "object_bytes": evidence.byte_size, "authority": "DENY_ALL"}
    evidence.named("WORKER.json", response)
    require(len(wire(response)) <= MAX_BYTES, "bounded complete worker response required")
    return response


def main():
    os.umask(0o077)
    raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    require(0 < len(raw) <= MAX_BYTES, "bounded original worker request required")
    response = run(decode(raw))
    sys.stdout.buffer.write(wire(response) + b"\n")
    sys.stdout.buffer.flush()
    return 0 if response["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
