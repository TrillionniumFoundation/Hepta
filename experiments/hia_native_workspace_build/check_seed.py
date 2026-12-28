"""Independently exercise the HIA workspace compiler, frame writer and static linker."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_program import b, c, f, i, ret
from hepta.hia_agent_assembly import assemble_program
from tools.hia_workspace_native_build import PRODUCT
from tools.hia_filter_native_build import PROFILES


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def check(work):
    source = Path(__file__).with_name("link_start.hepta")
    assemble_program(source.read_bytes())
    pins = {
        "hia-workspace-compile": PRODUCT,
        "hia-elf-link": PROFILES["elf-linker"].executable,
        "link-start": "7b534b3ddf1901f8f82523450f45094b94c95c9667e6c394c9df9d4b8f68ebbf",
    }
    for key, expected in pins.items():
        need(digest((work / key).read_bytes()) == expected, key)
    output = work / "checks"
    output.mkdir(mode=0o700)

    def run(key, data, code=0):
        result = subprocess.run([work / key], input=data, cwd=output, capture_output=True,
                                timeout=20, env={"PATH": ""})
        need(result.returncode == code and not result.stderr and bool(result.stdout) == (code == 0),
             (key, code, result.returncode, len(result.stdout)))
        return result.stdout

    def packet(raw):
        return struct.pack("<8sQQQ5sQ", b"HIALNK01", 1, 5, 0, b"start", len(raw)) + raw

    extent = (1 << 20) - 45
    for n in (0, 1, 7, 8, 9, 255, 256, 257, 65535, 65536, extent - 1, extent, extent + 1, 1 << 20):
        data = (bytes(range(256)) * ((n + 255) // 256))[:n]
        if 0 < n <= extent:
            need(run("link-start", data) == packet(data), ("frame", n))
        else:
            run("link-start", data, 2)
    cases = []
    for increment, pin in ((1, "8be89a6bd61f8c130f3db3a7119921087e9370b4847f50a196381a4a28aad43e"),
                           (7, "e19d6d23cdf139868f8334447b23b3e0a4be4177d1c2d7be4e089e08bd058747")):
        doc = project(increment)
        app = doc["modules"][0]
        app["core"]["functions"].append(f("start", [], ["u32"], [], [
            b("entry", [], [c("a", "u32", 41), i("call", ["a"], [("v", "u32")], function="work")],
              ret("v"))]))
        app["exports"] = ["start"]
        wire = json.dumps(doc).encode()
        obj = run("hia-workspace-compile", wire)
        frame = run("link-start", obj)
        need(frame == packet(obj), "linker frame")
        elf = run("hia-elf-link", frame)
        need(digest(elf) == pin, "unexpected linked program")
        exe = output / f"project-{increment}"
        with exe.open("xb") as stream:
            stream.write(elf)
        exe.chmod(0o500)
        result = subprocess.run([exe], cwd=output, input=b"", capture_output=True,
                                env={"PATH": ""}, timeout=3)
        need((result.returncode, result.stdout, result.stderr) == (41 + increment, b"", b""), "execution")
        cases.append({"increment": increment, "exit": result.returncode, "object_sha256": digest(obj),
                      "object_bytes": len(obj), "elf_sha256": pin, "elf_bytes": len(elf)})
        run("hia-elf-link", frame[:-1], 2)
        run("hia-elf-link", frame + b"!", 2)
        run("hia-elf-link", packet(b"bad"), 2)
        app["imports"][0]["module"] = "missing"
        run("hia-workspace-compile", json.dumps(doc).encode(), 2)
    for key, expected in pins.items():
        need(digest((work / key).read_bytes()) == expected, key)
    print(json.dumps({"cases": cases, "programs": pins, "frame_boundaries": 14,
                      "negative_project_and_link_checks": 8, "production_activated": False},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True))
