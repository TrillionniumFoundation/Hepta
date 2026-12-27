"""Replace the baseline in the frozen third plan kit. Keep the target bytes and workloads."""
from pathlib import Path
import io
import json
import sys
import zipfile

HERE = Path(__file__).resolve().parent
if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
    raise SystemExit("use Python -I -B")
sys.path.insert(0, str(HERE))
import run


def build():
    raw = (HERE.parent/"v5-arm-ccmp"/"arm-leaf-reg.zip").read_bytes()
    assert run.sha(raw) == "f52a1739dcea823fcb5d1d900520fa57a604c79f5d0ab73bfad9848e24f43bcd"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        run.LOCK = run.sha(z.read("manifest.json"))
    pins, files, _ = run.read_package(raw)
    del files["reference.cpp"]
    files["driver.c"] = files["driver.c"].replace(b"cpp_", b"rust_")
    files["reference.rs"] = (HERE/"reference.rs").read_bytes()
    pins["variant_of_archive"] = run.sha(raw)
    pins["files"] = {name:run.sha(data) for name,data in files.items()}
    files["manifest.json"] = run.wire(pins)
    run.LOCK = run.sha(files["manifest.json"])
    files["__main__.py"] = (HERE/"run.py").read_bytes().replace(b"LOCK_PLACEHOLDER",run.LOCK.encode())
    stream = io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    out = stream.getvalue()
    run.read_package(out)
    return out


if __name__ == "__main__":
    sys.stdout.buffer.write(build())
