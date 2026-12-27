"""Recreate the six integrated runtime driver sources without executing them."""
import json
from hashlib import sha256
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sibling=here.parent/"single-runtime"
modes={2:"limited",6:"resume",9:"cancel",11:"abrupt",12:"wide",13:"duplicate"}


def reconstruct(mode):
    if mode=="duplicate":
        return (sibling/"duplicate.py").read_bytes()
    spec=json.loads((sibling/"drivers.json").read_bytes())[mode]
    src=reconstruct(spec["base"]) if spec["base"] else (sibling/"limited.py").read_bytes()
    parts=src.splitlines(keepends=True)
    for left,right,text in reversed(spec["edits"]):
        parts[left:right]=[text.encode("ascii")]
    raw=b"".join(parts)
    assert sha256(raw).hexdigest()==spec["sha256"]
    return raw


def integrated(index):
    source=reconstruct(modes[index]).replace(b"9628db1b819d5b7c1d2ea5fdb2836c347795802a",b"7e09c66e6487a3f5052c2eaf01d6f25d282584a2")
    for rev in (b"dab7c2f4d615133fbb17995a52e2c8f86f85060f",b"8e7c3fc43bfe36c10a6e00a2216d83a548a6f4f4",b"4334fd2a23041b5e565cfdca1a8bd82b140b857b"):
        source=source.replace(rev,b"04aae3c3c79bcf401ad5a22300fe865955fb88a7")
    return source


if __name__=="__main__":
    assert __debug__
    sys.stdout.buffer.write(integrated(int(sys.argv[1])))
