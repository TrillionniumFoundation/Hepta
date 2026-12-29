"""Materialize the checked fixture with one narrowly scoped import change."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
INPUTS = {
    "test.py": "f0c377d6e126119e66ca00ec8d81cb359f84acf3a9b9fe012b369c546db9e776",
    "owner.py": "e8ccfeb71eaca736f7f60175f2b21562d62ccc454787e07734cd5c3470c8b821",
    "plans.py": "37942809adcd512b3ae273da03b810521b3de006b656943ee5ec02ad6df290ab",
    "fixture.py": "24629611dab792ad892890cc680a741981fda4a370e3eb796e99f578d8c01d1d",
}
MODIFIED = "ffd59fe3aff623badbe5ed616e691ee939d697bd829eaac3fc24a3f1e2f6f43a"


def driver():
    for name, digest in INPUTS.items():
        path = HERE.parent / ("hia_store_current" if name == "fixture.py" else "hia_store_owners") / name
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError("input drift in " + name)
        if name == "test.py":
            data = data.replace(b"from owner import managed_store", b"from gate import guarded_store as managed_store")
            if sha256(data).hexdigest() != MODIFIED:
                raise ValueError("test import")
        yield name, data


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(mode=0o700)
    for name, data in driver():
        (out / name).write_bytes(data)
    for name in ("gate.py", "gate.hepta", "vectors.py", "rollback.py"):
        (out / name).write_bytes((HERE / name).read_bytes())
