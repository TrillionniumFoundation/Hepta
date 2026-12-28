"""Refine the common key scanner. Every failed probe has a full parser fallback."""
from pathlib import Path
import runpy
import sys
from hashlib import sha256


HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "direct.py"))


def variable():
    code = ["    if at+8 <= length(s):", "        v = load_word(s,at)"]
    # A whole high nibble of 3 allows only the printable token bytes 48..63.
    for n in (3, 2, 4, 1):
        pattern = D["number"](b'"v' + n*b'0' + b'"')
        mask = D["number"](b'\xff\xff' + n*b'\xf0' + b'\xff')
        code.extend([f"        if (v & {mask}) == {pattern}:", f"            return at+{3+n}"])
    return "\n".join(code)+"\n"


def refactor(main, profile, change):
    # Avoid a wrapper call for every instruction and avoid writing an unused
    # generic frame for the common case.
    main = change(main, "    quick = single(s,o,w,at)\n    if quick != 0:\n        return quick\n", "")
    main = change(main, "        pos = instruction(s,o,w,pos+1)",
                  "        start = pos+1\n        pos = single(s,o,w,start)\n"
                  "        if pos == 0:\n            pos = instruction(s,o,w,start)")
    sig = "def token(s:readbuf,at:u64) -> u64:\n"
    main = change(main, sig, sig + variable())
    if profile in ("short", "aggr"):
        # A successful probe needs a literal opening quote and v, then
        # zero to five 0x3? bytes followed immediately by a closing quote.
        # The lowest differing bit must be the 0x10 bit in a lane 2..7.
        # The multiplier turns that bit into the lane index. A mismatch in
        # the prefix or any other bit position falls back to token().
        prev = "        pos = token(s,pos+1)"
        main = change(main, prev, """        first = pos+1
        if first+8 <= length(s):
            v = load_word(s,first)
            probe = (v ^ 3472328296227698210) & 17361641481138405375
            diff = (probe & (0-probe)) & 1157442765409226768
            offset = (diff*283686952306183) >> 60
            if offset >= 2 and byte(s,first+offset) == 34:
                pos = first+offset+1
            else:
                pos = token(s,first)
        else:
            pos = token(s,first)""")
    return main


def generate(root, words, pack, profile):
    if profile not in ("loads", "short", "aggr"):
        raise ValueError("profile")
    if sha256(words.read_bytes()).hexdigest() != D["SOURCE"]:
        raise ValueError("word generator")
    quick = runpy.run_path(str(pack / "quick.py"))
    sys.argv[1:] = [str(root)]
    author = runpy.run_path(str(words))
    emit = author["G"]["generate"]
    fallback = author["program"]()
    main = quick["shrink"](quick["SCATTER"]["scatter"](author))
    sig = "def instruction(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:\n"
    change = quick["change"]
    main = change(main, sig, sig + "    quick = single(s,o,w,at)\n    if quick != 0:\n        return quick\n")
    emit.__globals__.update(PROGRAM=main + "\n" + quick["fast_path"](author) + fallback, Builder=author["Bulk"])
    if sha256(emit()).hexdigest() != D["SINGLE"]:
        raise ValueError("single baseline")
    main = refactor(main, profile, change)
    new = D["optimized"](quick, author)
    new = change(new, "        pos = attrs(s,pos+9)", """        if pos+12 > length(s):
            return 0
        if (load_word(s,pos+4) >> 40) == MASK:
            pos = pos+11
        else:
            pos = attrs(s,pos+9)""".replace("MASK", str(D["number"](b'{}}'))))
    if profile == "aggr":
        new = change(new, "    pos = token(s,pos+16)", """    if pos+24 > length(s):
        return 0
    v = load_word(s,pos+16)
    probe = (v ^ 3472328296227698210) & 17361641481138405375
    diff = (probe & (0-probe)) & 1157442765409226768
    offset = (diff*283686952306183) >> 60
    if offset >= 2 and byte(s,pos+16+offset) == 34:
        pos = pos+17+offset
    else:
        pos = token(s,pos+16)""")
    emit.__globals__.update(PROGRAM=main + "\n" + new + fallback)
    return emit()


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]))
