"""Compose the existing ARM owner backend with the checked status startup."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
OWNER="f95d3d39c37d4943359ebe3884f400e91484fbb8134fe11c2c2f28ddf6b05992"
STATUS="9643db0fcc43864e05828031958a70c715c9be46dfa344e377b97e17db4344c6"
SOURCE="bbf0c95704275a61a1f3741c21e1c0a8c210e6c41422fd0e4ca11d6829949ed0"
ORIGINAL_START="9c6cc8a22e2a5292569dcff243c22d23411bcf66f8069c7775b7aee8b9115d5f"
NEW_START="a39a6199a87f97c50c87004044852bbd1860cf8c3b4f82099ee26ea7403a5ed9"


def digest(body):
    return sha256(body).hexdigest()


def checked(body,identity):
    if digest(body)!=identity:
        raise ValueError("unexpected input or output")
    return body


def assembly():
    def parts(directory,file,identity):
        data=checked((HERE.parent/directory/file).read_bytes(),identity)
        return re.split(rb"\n(?=fn )",data)
    owner=parts("hia_a64_owner","owner.hepta",OWNER)
    status=parts("hia_a64_status","status.hepta",STATUS)
    # The allocator helper shifts both consecutive function indices by one.
    def relocate(body):
        def bump(match):
            original=int(match[1])
            return f"f{original+1}(".encode("ascii")
        return re.sub(rb"\bf([0-9]+)\(",bump,body)
    if len(owner)!=93 or len(status)!=126 or owner[76]!=relocate(status[75]):
        raise ValueError("runtime emission helper must already match")
    checked(owner[77],ORIGINAL_START)
    owner[77]=checked(relocate(status[76]),NEW_START)
    return checked(b"\n".join(owner),SOURCE)


if __name__=="__main__":
    sys.stdout.buffer.write(assembly())
