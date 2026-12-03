"""Explicit host-binding source layer; never a production backend replacement.

Capture the complete physical backend before restoring the preceding native
default source. Both ends and the forward replay are fixed. The ordinary
backend continues to import and execute its actual current file.
"""
from hashlib import sha256
import json
from pathlib import Path
import stat

SOURCE = "tests/hia_native_default_host_binding_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
BACKEND = "tools/hia_wheel_backend.py"
CURRENT = {"bytes": 7681, "sha256": "7ba327fb309efe0cb20a1779789512e83b80dbf6abb48f9b9f06610814d37212"}
PRIOR = {"bytes": 5955, "sha256": "feb3d64a2dcb773afe383cd1b19036a080bd05c5b96ef18a0098e4dded0a3e5b"}
FIXTURE = "tests/fixtures/hia_native_default_host_binding_source_layer.json"
FIXTURE_PIN = {"bytes": 3790, "sha256": "61ff9b2c606d8d67d4997c686308af350ea39951cbb5ec19ffb8cd34a97ba2a0"}
HELPER = "tests/hia_reference_profile_history.py"
HELPER_PIN = {"bytes": 2472, "sha256": "afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3"}
DEFAULT_FIXTURE = "tests/fixtures/hia_native_default_source_predecessors.json"
DEFAULT_FIXTURE_SHA256 = "ff8981475efd85f0863a032a491831de689dc1c31237ad241fd4f4051b5c0184"


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("host-binding source layer requires immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def default_source(root, actual, *, take=Path.read_bytes):
    """Return a declared historical source value after complete physical custody."""
    from tests import hia_reference_profile_history as history
    root = Path(root)
    captured = {}
    def identity(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
                info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    def capture(name):
        path = root / name
        if any(not stat.S_ISDIR(parent.lstat().st_mode) for parent in path.parents):
            raise ValueError("host-binding source layer has a redirected ancestor")
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("host-binding source layer needs an ordinary single-link file")
        raw = take(path)
        pin(raw)
        after = path.lstat()
        if identity(before) != identity(after):
            raise ValueError("host-binding source changed during capture")
        row = (raw, identity(after))
        if name in captured and captured[name] != row:
            raise ValueError("host-binding source changed between captures")
        captured[name] = row
        return raw
    if capture(BACKEND) != actual or pin(actual) != CURRENT:
        raise ValueError("host-binding history does not name the complete physical current backend")
    try:
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError("host-binding history helper differs from its executed bytes")
        helper, fixture, old = capture(HELPER), capture(FIXTURE), capture(DEFAULT_FIXTURE)
        if (pin(helper) != HELPER_PIN or Path(history.__file__).read_bytes() != helper
                or pin(fixture) != FIXTURE_PIN or sha256(old).hexdigest() != DEFAULT_FIXTURE_SHA256):
            raise ValueError("host-binding historical authority differs")
        document = json.loads(fixture)
        if (document.get("schema") != "hepta.hia.native-default-host-binding-source-layer.v1"
                or document.get("path") != BACKEND
                or document.get("current_source_commit") != "ddb768c8a2bd627b8fc0fd7c25296d1bc13cd1ea"
                or document["record"]["current"] != CURRENT or document["record"]["original"] != PRIOR
                or json.loads(old)["files"][BACKEND]["current"] != PRIOR):
            raise ValueError("host-binding history has another complete source domain")
        prior = history.restore(actual, document["record"])
        if pin(prior) != PRIOR:
            raise ValueError("host-binding predecessor differs")
        return prior
    finally:
        for name in tuple(captured):
            capture(name)
