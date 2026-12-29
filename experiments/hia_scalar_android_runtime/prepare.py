"""Rebuild the frozen CLI modules from the independently checked scalar program corpus."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEAD = "c075072bad3ac3f5d8034fe82f4987a2dbe0c660"
TREE = "61d7f53ca49fe5ec27176ee6eb66f211fb6f5bfe"
SOURCES = ("HiaScalar.java", "scalar.c", "reopen.c", "build.sh")


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def inputs(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root).decode().strip()

    require(git("rev-parse", "HEAD") == HEAD and git("rev-parse", "HEAD^{tree}") == TREE
            and not git("status", "--porcelain"), "clean pinned producer checkout")
    sys.path.insert(0, str(root))
    from tools.qualify_hia_macos_arm64_scalar import canonical, fixture_files, fixtures
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_program import verify_program
    frozen = {name: digest(raw) for name, raw in fixture_files().items()}
    require(digest(canonical(frozen)) == "7daf9dff3dfe8728d45de51a3f2c89cf018c959606ebf46096a909ea25071e16",
            "frozen 22 inputs")
    workload = fixtures()
    images = [emit_android_arm64_scalar_object(verify_program(row["document"])) for row in workload]
    return workload, images


def prepare(root, folder):
    workload, images = inputs(root)
    from tools.qualify_hia_macos_arm64_scalar import _fixture_include
    from hepta.hia_agent_assembly import render_assembly
    from hepta.cli import hia_main
    folder.mkdir(mode=0o700)
    bundler = folder / "inputs"
    bundler.mkdir()
    for name in SOURCES:
        shutil.copyfile(HERE / name, bundler / name)
    shutil.copyfile(root / "tools/hia_linux_proc_maps.h", bundler / "hia_linux_proc_maps.h")
    (bundler / "fixture.inc").write_text(_fixture_include(workload, [i.text_bytes for i in images]))
    for row, image in zip(workload, images, strict=True):
        source = folder / (row["name"] + ".hepta")
        obj = bundler / (row["name"] + ".o")
        source.write_text(render_assembly(row["document"]))
        with redirect_stdout(io.StringIO()) as receipt:
            rv = hia_main(["build", str(source), "-o", str(obj), "--kind", "object",
                           "--backend", "android-arm64-scalar-object-hosted", "--target", "aarch64-linux-android"])
        require(rv == 0 and obj.read_bytes() == image.object_bytes, "CLI and Core objects")
        source.with_suffix(".json").write_text(receipt.getvalue())
    manifest = {p.name: digest(p.read_bytes()) for p in sorted(bundler.iterdir())}
    (folder / "inputs.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
