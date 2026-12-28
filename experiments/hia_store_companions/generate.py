"""Author the pinned v95 Store companion wire programs. No binary inputs."""
from pathlib import Path
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
author = runpy.run_path(str(ROOT / "experiments/hia_direct_bundle/author.py"))

# Lengths refer to the frozen source set and original ABI. Both the driver
# and the independent replay check the contents of each segment by digest.
PROGRAM = """
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 1 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
    if tag == 48 or tag == 49:
        if length(s) != 1:
            return 4294967295
        store_word(o,0,tag-48)
        return 8
    if tag == 73 and length(s) == 145431:
        store_word(o,0,@INIT@)
        store_word(o,8,length(s)-1)
        return move(s,o,1,16,length(s)-1)
    if tag == 66 and length(s) == 656291:
        store_word(o,0,@BATCH@)
        store_word(o,8,311772)
        store_word(o,16,146474)
        store_word(o,24,198044)
        return move(s,o,1,32,length(s)-1)
    if tag == 69 and length(s) == 46527:
        store_word(o,0,@EMBED@)
        store_word(o,8,15)
        store_word(o,16,length(s)-1)
        store_word(o,24,0)
        store_word(o,32,@FIRST@)
        store_word(o,39,@SECOND@)
        return move(s,o,1,47,length(s)-1)
    if tag != 76 or length(s) != 50465:
        return 4294967295
    if load_word(s,65) != 1976 or load_word(s,2113) != 992:
        return 4294967295
    if load_word(s,73) != @ELF@ or load_word(s,2121) != @ELF@ or load_word(s,3113) != @ELF@:
        return 4294967295
    store_word(o,0,@LINK@)
    store_word(o,8,3)
    store_word(o,16,6)
    store_word(o,24,0)
    store_word(o,32,@ENTRY@)
    store_word(o,38,1976)
    p = move(s,o,73,46,1976)
    store_word(o,p,992)
    p = move(s,o,2121,p+8,992)
    store_word(o,p,47352)
    return move(s,o,3113,p+8,47352)
"""
for key, raw in {
    "INIT": b"HIALPK01", "BATCH": b"HIA3PK01", "EMBED": b"HIAEMB01",
    "FIRST": b"componen", "SECOND": b"nt_image", "LINK": b"HIALNK01",
    "ELF": bytes.fromhex("7f454c4602010100"), "ENTRY": b"_start",
}.items():
    PROGRAM = PROGRAM.replace("@" + key + "@", str(int.from_bytes(raw, "little")))

(OUT / "companion_frame.hepta").write_bytes(author["assembly"](PROGRAM + author["COPY"], "selfhost_exec"))
author["BUDGETS"]["link"] = (8 << 20, 16 << 20)
(OUT / "link_filter.hepta").write_bytes(author["filter_program"]("link"))
