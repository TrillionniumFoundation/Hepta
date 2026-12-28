"""Generate the capture component's fixed HIA framing program."""
from pathlib import Path
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve()
author = runpy.run_path(str(ROOT / "experiments/hia_direct_bundle/author.py"))
# Each original template record carries a source digest, an object digest
# and a little-endian payload size. The driver pins complete replies too.
HEADERS = (
    (1, bytes.fromhex("14072c79f1892cafe5770a4f48b138b70ba0170c5ac2236c13a74b7aeed5c01be5efc03f776727ddccad6280bf3e41aa9759ad17efe2cb0aa1e55704e8938f029809000000000000")),
    (2529, bytes.fromhex("1af04ad83355fbbb3a5a8760b1c900e5d4b9b1f0d163ce8dea89a7e2cae7bf2a548643de107354e84de8ed78351c64a9692865df8c33ffb9b477d8bf8ecfc0609003000000000000")),
)

program = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 1 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
    if tag == 50 or tag == 51:
        if length(s) != 1:
            return 4294967295
        store_word(o,0,tag-48)
        return 8
    if tag == 69 and length(s) == 38768:
        store_word(o,0,@EMBED@)
        store_word(o,8,15)
        store_word(o,16,length(s)-1)
        store_word(o,24,0)
        store_word(o,32,@FIRST@)
        store_word(o,39,@SECOND@)
        return move(s,o,1,47,length(s)-1)
    if tag == 80 and length(s) == 138997:
        store_word(o,0,@PUBLISH@)
        store_word(o,8,106810)
        store_word(o,16,32186)
        return move(s,o,1,24,length(s)-1)
    if tag != 76 or length(s) != 43105:
        return 4294967295
"""
for at, header in HEADERS:
    for i in range(0, 72, 8):
        expected = int.from_bytes(header[i:i+8], "little")
        program += f"    if load_word(s,{at+i}) != {expected}:\n        return 4294967295\n"

program += """
    if load_word(s,73) != @ELF@ or load_word(s,2601) != @ELF@ or load_word(s,3513) != @ELF@:
        return 4294967295
    store_word(o,0,@LINK@)
    store_word(o,8,3)
    store_word(o,16,6)
    store_word(o,24,0)
    store_word(o,32,@ENTRY@)
    store_word(o,38,2456)
    p = move(s,o,73,46,2456)
    store_word(o,p,912)
    p = move(s,o,2601,p+8,912)
    store_word(o,p,39592)
    return move(s,o,3513,p+8,39592)
"""
for label, data in {"FIRST": b"componen", "SECOND": b"nt_image",
                    "EMBED": b"HIAEMB01", "LINK": b"HIALNK01", "PUBLISH": b"HIAPUB01", "ENTRY": b"_start",
                    "ELF": bytes.fromhex("7f454c4602010100")}.items():
    program = program.replace("@" + label + "@", str(int.from_bytes(data, "little")))
Path(sys.argv[2]).write_bytes(author["assembly"](program + author["COPY"], "selfhost_exec"))
