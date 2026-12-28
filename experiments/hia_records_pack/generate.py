"""Generate two HIA record-packers using original compact-word parsing and fallback."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import sys


SOURCE = "c59785494b63f204fc999bc4cf279d09bc8318e3302517dd7d71dbeaaf810ce6"
WORDS = "093d447f7a7df4c6afcf206623e6de18c43fd50be6140c382d925d9ac233da79"


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def stream(code, direct):
    # w[0:900000] holds the working copy. The parser still reads immutable s.
    # o[0:out] is sealed internally, while o[out+9:] is tentative until success.
    code = change(code, "    begin = at\n    transfer(o,s,0,0,length(s))",
                  "    out = 0\n    transfer(w,s,0,0,length(s))")
    code = change(code, "        at = function(s,o,w,start)",
                  "        store_word(w,910000,out+9)\n        at = function(s,o,w,start)")
    code = change(code, "        store_word(w,910000+count*8,at-start)", """        store_word(o,out,at-start)
        store(o,out+8,123)
        out = out+8+at-start
        store(o,out-1,125)""")
    code = change(code, "                    transfer(w,o,8192,begin,at-begin)\n                    return packet(o,w,count)",
                  "                    return out")
    parts = code.split("def ")
    for i in range(1, len(parts)):
        text = parts[i]
        name = text.partition("(")[0]
        if name in ("instruction", "destination", "jump", "ret"):
            # Leaf groups can use their immutable source ranges directly.
            text = text.replace("transfer(o,s,", "transfer(w,s,").replace("store(o,cur,", "store(w,cur,")
        elif name in ("function", "block", "branch"):
            text = text.replace("transfer(w,o,", "transfer(o,w,").replace("store(w,cur,", "store(o,cur,")
            if name == "function" or (direct and name == "block"):
                text = change(text, "    transfer(o,w,p0,8192,cur-8192)\n", "")
            else:
                text = change(text, "    transfer(o,w,p0,8192,cur-8192)", "    transfer(w,o,p0,8192,cur-8192)")
            base = "load_word(w,910000)"
            if direct:
                if name == "function":
                    # The blocks array sorts first. Map its source key to the current output cursor.
                    text = change(text, "    p5 = pos+1", "    p5 = pos+1\n    store_word(w,910008,p5)")
                    text = change(text, "    transfer(o,w,cur,p5,pos-p5)", """    transfer(o,s,cur,p5,10)
    store(o,cur+pos-p5-1,93)""")
                elif name == "block":
                    text = change(text, "    pos = at", """    pos = at
    dest = load_word(w,910000)+at-load_word(w,910008)
    store_word(w,910016,dest+1)""")
                    base = "(dest+1)"
                    # A subsequent block keeps this comma. The final bracket replaces the last one.
                    text = change(text, "    return pos+1", """    store(o,dest,123)
    store(o,dest+pos-at,125)
    store(o,dest+pos-at+1,44)
    return pos+1""")
                else:
                    base = "load_word(w,910016)"
            text = text.replace("8192", base)
        parts[i] = text
    return "def ".join(parts)


def generate(root, parent, mode):
    if sha256(parent.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("word authoring source")
    sys.argv[1:] = [str(root)]
    author = runpy.run_path(str(parent))
    front = author["specialized"]()
    fallback = author["program"]()
    emit = author["G"]["generate"]
    emit.__globals__.update(PROGRAM=front + fallback, Builder=author["Bulk"])
    if sha256(emit()).hexdigest() != WORDS:
        raise ValueError("word baseline")
    emit.__globals__.update(PROGRAM=stream(front, mode == "blocks") + fallback)
    return emit()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("parent", type=Path)
    p.add_argument("mode", choices=("stream", "blocks"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
