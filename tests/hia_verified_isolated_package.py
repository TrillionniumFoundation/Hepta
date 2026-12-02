"""Source custody for isolated copies of the final-machine verifier package.

The verified-kernel gate selects the real native x64 decoder and CNF images.
Copy their source resources into the wheel layout beside the isolated package,
so its normal source admission still checks the inherited manifest selections.
"""

from pathlib import Path
import shutil

VERIFIED_NATIVE_SOURCE_FILES = (
    "examples/hia_bootstrap/safe_core_x64_decode.hepta",
    "examples/hia_bootstrap/cnf.hepta",
)


def copy_verified_native_resources(source_root: Path, isolated_root: Path) -> None:
    for name in VERIFIED_NATIVE_SOURCE_FILES:
        target = isolated_root / "hepta" / "_data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_root / name, target)
