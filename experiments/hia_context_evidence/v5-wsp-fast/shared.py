"""Only the checked comparison inputs and code from the adjacent immutable WSP package."""

from pathlib import Path
import hashlib
import sys

HERE = Path(__file__).resolve().parent
W = HERE.parent / "v5-wsp-timing"
manifest = (W / "SHA256SUMS").read_bytes()
if (
    hashlib.sha256(manifest).hexdigest()
    != "560240e7c1f6139649e1bae4864dd4665cc4f79761e925363a687c049b32973b"
):
    raise ValueError("comparison manifest")
need = {
    "measure.py",
    "inputs.py",
    "assemble.py",
    "recertify.py",
    "reference/semantics.py",
    "bundle.json.gz",
    "INPUTS.sha256",
}
for line in manifest.decode().splitlines():
    digest, name = line.split("  ")
    if name in need:
        if hashlib.sha256((W / name).read_bytes()).hexdigest() != digest:
            raise ValueError("comparison dependency")
        need.remove(name)
if need:
    raise ValueError("missing comparison dependency")
sys.path.insert(0, str(W))
import measure as old  # noqa: E402,F401
