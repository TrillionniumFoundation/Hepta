"""Bind two direct seeds. Preserve device-produced objects for every successor."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent/"hia_compiler_android"
sys.path.insert(0, str(PRIOR))
import produce as prior
from packet import need, pin
from hepta.hia_machine_aarch64_elf import write_elf_object


def observer():
    raw = (PRIOR/"observer.c").read_bytes()
    prefix, rest = raw.split(b"int observer_main(void) {")
    need(rest and b"observe_leaf" in prefix and b"hia_proc_maps_rx_private" in prefix, "observer ABI")
    return prefix+(HERE/"observe.c").read_bytes()


def initialize(root, tmp, tools):
    for name, src in prior.COPIES.items():
        (tmp/name).write_bytes((root/"tools"/src).read_bytes())
    (tmp/"observe.c").write_bytes(observer())
    subprocess.run([tools["clang"]["invocation_path"], "--target=aarch64-linux-gnu",
                    "-c", "observer.S", "-o", "start.o"], cwd=tmp, check=True, timeout=30)


def build(root, tmp, tools, extract, key, raw, expected=None, device_object=None):
    # No device text is executed before comparison with an independent
    # traversal of the original verified Core.
    folder = tmp/key
    folder.mkdir(mode=0o700)
    obj = folder/"program.o"
    if expected is None:
        need(key in ("seed", "initial-writer", "initial-reader") and device_object is None, "hosted seeds")
        image, record, seed = prior.direct(raw, obj)
        wrappers = [s for s in record["symbols"] if s["global"]]
        seed["exports"] = [s["name"] for s in wrappers]
        need(seed["exports"] == (["f0", "f2", "f3"] if key == "initial-writer" else ["f0"]), "seed symbol")
        entry = wrappers[0]
        off = entry["offset"]
        size = len(image.text_bytes)
    else:
        need(raw == expected and 0 < len(raw) <= 1048576, "complete A64 text before wrapping")
        off, size = 0, len(raw)
        symbols = [{"name": "f0", "offset": 0, "size": size, "global": True}]
        data = write_elf_object(raw, symbols, [])
        need(device_object == data and extract(device_object, "f0", size) == raw, "successor object text")
        obj.write_bytes(device_object)
    exe = folder/"native"
    clang = [*prior.CFLAGS, "-DOFFSET="+str(off), "-DBYTES="+str(size), "-c", "observe.c",
             "-o", key+"/caller.o"]
    linker = [*prior.FLAGS, key+"/caller.o", "start.o", key+"/program.o", "-o", key+"/native"]
    for name, args in (("clang", clang), ("linker", linker)):
        subprocess.run([tools[name]["invocation_path"], *args], cwd=tmp, check=True, timeout=30)
    elf = exe.read_bytes()
    if expected is None:
        linked = []
        for wrapper in wrappers:
            symbols = [dict(s, **{"global": s is wrapper}) for s in record["symbols"]]
            linked.append(prior.relocated(elf, image, dict(record, symbols=symbols), extract))
        code = linked[0]
        need(all(k == code for k in linked), "all public address anchors")
    else:
        code = extract(elf, "f0", size, executable=True)
        need(code == raw, "linker preserved all device-emitted code")
    row = dict(key=key, text_bytes=size, text_sha256=pin(code), object_sha256=pin(obj.read_bytes()),
               observer_sha256=pin((folder/"caller.o").read_bytes()), executable_sha256=pin(elf),
               commands=[clang, linker])
    if expected is None:
        row["hosted_seed"] = seed
    return exe, code, row
