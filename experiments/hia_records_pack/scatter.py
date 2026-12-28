"""Emit validated compact records directly to their final positions."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
ORIGINAL = runpy.run_path(str(HERE / "generate.py"))
change = ORIGINAL["change"]


def writer(name, intro, fields):
    # Every pN points to the first quote of a validated key. The following
    # comma or closing brace is excluded from each span.
    by_key = fields.split()
    code = ["    dest = load_word(w,910040)", "    store(o,dest,123)", "    cur = dest+1"]
    if name == "instruction":
        code[0] = "    dest = load_word(w,910024)+at-load_word(w,910032)"
    items = []
    for key in sorted(by_key):
        i = by_key.index(key)
        if items and i == items[-1][1] + 1 and key not in ("then", "else") and by_key[i-1] not in ("then", "else"):
            items[-1][1] = i
        else:
            items.append([i, i])
    for j, (i, last) in enumerate(items):
        if j:
            code += ["    store(o,cur,44)", "    cur = cur+1"]
        end = "pos" if last + 1 == len(by_key) else f"p{last+1}-1"
        if by_key[i] in ("then", "else"):
            middle = "then_mid" if by_key[i] == "then" else "else_mid"
            # Copy the seven-byte field prefix and the opening brace. The
            # destination's two fields sort in reverse, args then target.
            code += [f"    transfer(o,s,cur,p{i},8)",
                     f"    transfer(o,s,cur+8,{middle},{end}-1-{middle})",
                     f"    store(o,cur+8+{end}-1-{middle},44)",
                     f"    transfer(o,s,cur+8+{end}-{middle},p{i}+8,{middle}-p{i}-9)",
                     f"    store(o,cur+{end}-p{i}-1,125)"]
        else:
            code += [f"    transfer(o,s,cur,p{i},{end}-p{i})"]
        code += [f"    cur = cur+{end}-p{i}"]
    code += ["    if cur-dest != pos-at:", "        return 0", "    store(o,cur,125)"]
    if name == "instruction":
        code += ["    store(o,cur+1,44)"]
    return intro + "\n".join(code) + "\n    return pos+1\n\n"


def scatter(author):
    source = author["specialized"]()
    parts = source.split("def ")
    for i in range(1, len(parts)):
        text = parts[i]
        name = text.partition("(")[0]
        if name == "main":
            text = change(text, "    begin = at\n    transfer(o,s,0,0,length(s))", "    out = 0")
            text = change(text, "        at = function(s,o,w,start)",
                          "        store_word(w,910000,out+9)\n        at = function(s,o,w,start)")
            text = change(text, "        store_word(w,910000+count*8,at-start)", """        store_word(o,out,at-start)
        store(o,out+8,123)
        out = out+8+at-start
        store(o,out-1,125)""")
            text = change(text, "                    transfer(w,o,8192,begin,at-begin)\n                    return packet(o,w,count)",
                          "                    return out")
        elif name in ("function", "block", "instruction", "branch", "destination", "jump", "ret"):
            valid = "    if byte(s,pos) != 125:\n        return 0\n"
            start, sep, old = text.partition(valid)
            if not sep or "return pos+1" not in old:
                raise ValueError(name)
            text = start + sep
            if name == "function":
                text = change(text, "    p5 = pos+1", "    p5 = pos+1\n    store_word(w,910008,p5)")
                text += """    cur = load_word(w,910000)
    transfer(o,s,cur,p5,10)
    store(o,cur+pos-p5-1,93)
    cur = cur+pos-p5
    store(o,cur,44)
    transfer(o,s,cur+1,p3,p5-1-p3)
    cur = cur+p5-p3
    store(o,cur,44)
    transfer(o,s,cur+1,p0,p3-1-p0)
    return pos+1

"""
            elif name == "block":
                text = change(text, "    p2 = pos+1", """    p2 = pos+1
    dest = load_word(w,910000)+at-load_word(w,910008)
    store_word(w,910024,dest+p1-at)
    store_word(w,910032,p2)""")
                text = change(text, "    p3 = pos+1", "    p3 = pos+1\n    store_word(w,910040,dest+p3-at+7)")
                text += """    transfer(o,s,dest,at,p1-at)
    transfer(o,s,dest+p1-at,p2,7)
    pivot = dest+p1-at+p3-p2
    store(o,pivot-2,93)
    store(o,pivot-1,44)
    transfer(o,s,pivot,p1,p2-p1)
    transfer(o,s,dest+p3-at,p3,7)
    store(o,dest+pos-at,125)
    store(o,dest+pos-at+1,44)
    return pos+1

"""
            elif name == "destination":
                text += "    store_word(w,910048,p1)\n    return pos+1\n\n"
            elif name == "ret":
                text += "    transfer(o,s,load_word(w,910040),at,pos+1-at)\n    return pos+1\n\n"
            else:
                if name == "branch":
                    text = change(text, "    p3 = pos+1", "    then_mid = load_word(w,910048)\n    p3 = pos+1")
                    text += "    else_mid = load_word(w,910048)\n"
                text = writer(name, text, author["TYPES"][name])
        parts[i] = text
    return "def ".join(parts)


def generate(root, path):
    if sha256(path.read_bytes()).hexdigest() != ORIGINAL["SOURCE"]:
        raise ValueError("word authoring source")
    sys.argv[1:] = [str(root)]
    author = runpy.run_path(str(path))
    emit = author["G"]["generate"]
    fallback = author["program"]()
    emit.__globals__.update(PROGRAM=author["specialized"]() + fallback, Builder=author["Bulk"])
    if sha256(emit()).hexdigest() != ORIGINAL["WORDS"]:
        raise ValueError("word baseline")
    emit.__globals__.update(PROGRAM=scatter(author) + fallback)
    return emit()


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]), Path(sys.argv[2])))
