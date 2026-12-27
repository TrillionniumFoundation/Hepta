"""Run the same 52 reviewed commands against the corrected revision."""
from hashlib import sha256
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
source = here.parent / "source-regression" / "run.py"
raw = source.read_bytes()
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert sha256(raw).hexdigest() == "39e928bd632aaadaaf56f0cbba8e48d7d0418c09610c84e94a17b2797747f7b1"
body = raw.replace(b"7e09c66e6487a3f5052c2eaf01d6f25d282584a2", b"0785eef9cebb818efdf88cfb31617acaeb839466")
assert body.count(b"0785eef9cebb818efdf88cfb31617acaeb839466") == 1
if __name__ == "__main__":
    exec(compile(body, str(source), "exec"), {"__name__": "__main__", "__file__": str(source)})
