"""Reproduce the Worker entry and build the HIA Store transport companion."""
from pathlib import Path
import runpy
import sys

root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2])
gen=runpy.run_path(str(root/"experiments/hia_direct_artifacts/generate.py"))
if gen["helper"]()!=(root/"experiments/hia_direct_artifacts/helper.hepta").read_bytes():
    raise ValueError("historical Worker authoring changed")
pins=[bytes.fromhex(x) for x in (
    "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9",
    "0ce9b620ae71bc0771323b6f17de7fa59e65885538a6b6d65980f307506375e7",
    "141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877")]
with (out/"codec.hepta").open("xb") as dst:
    dst.write(gen["manifest"](b"agent-store-transport",pins))
