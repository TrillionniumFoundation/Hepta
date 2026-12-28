"""Author two guarded short-copy templates on an isolated descriptor-reuse checkout."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
PAYLOADS = {
    "pair": "fc4883f90872304883f920772a488b06488b540ef84889074889540ff84883f9107616488b4608488b540ef0488947084889540ff0eb02f3a4",
    "lanes": "fc4883f91072384883f940774af30f6f06f30f6f4c0ef0f30f7f07f30f7f4c0ff04883f9207632f30f6f4610f30f6f4c0ee0f30f7f4710f30f7f4c0fe0eb1a4883f9087212488b06488b540ef84889074889540ff8eb02f3a4",
}
BASE = "27675d52f165f1fc0a7706882aad0a11cff6b7fa881d75f553534999d7d3f0f5"


def payload(name):
    raw = bytes.fromhex(PAYLOADS[name])
    with TemporaryDirectory() as d:
        obj, binary = Path(d) / "copy.o", Path(d) / "copy.bin"
        subprocess.run(["as", "--64", HERE / (name + ".s"), "-o", obj], check=True, timeout=30)
        subprocess.run(["objcopy", "--only-section=.text", "-O", "binary", obj, binary], check=True, timeout=30)
        if binary.read_bytes() != raw:
            raise ValueError("different assembler output")
    return raw


def generate(root, name):
    path = root / "tools/generate_hia_selfhost.py"
    data = path.read_bytes()
    if sha256(data).hexdigest() != BASE:
        raise ValueError("use a fresh isolated descriptor-reuse checkout")
    source = data.decode()
    old = "            emit_bytes(o, w, 10810364, 3)"
    if source.count(old) != 1:
        raise ValueError("bulk copy selection")
    body = payload(name)
    lines = ["            # Disjoint, checked, nonempty input and output. Leave move_within unchanged."]
    for index in range(0, len(body), 8):
        part = body[index:index+8]
        lines.append(f"            emit_bytes(o, w, {hex(int.from_bytes(part, 'little'))}, {len(part)})")
    path.write_text(source.replace(old, "\n".join(lines)))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), sys.argv[2])
