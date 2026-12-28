"""Bulk-copy variant of the HIA record writer. The grammar is unchanged."""
import ast
from pathlib import Path
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve()
G = runpy.run_path(str(ROOT / "experiments/hia_workspace_frontend/generate.py"))


class Bulk(G["Builder"]):
    def expr(self, e):
        if not isinstance(e, ast.Call) or e.func.id != "transfer":
            return super().expr(e)
        dst, src, *ranges = [self.expr(x) for x in e.args]
        offsets = [self.cast(x, "usize") for x in ranges]
        if src[1] == "readbuf":
            return self.op("buffer.copy_range", [dst, src, *offsets])
        view = self.op("borrow.read", [src], "readbuf")
        self.op("buffer.copy_range", [dst, view, *offsets])
        return self.op("loan.end", [view])


PROGRAM = """
def batch(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > 900000 or length(o) < 1048576 or length(w) < 920000:
        return 4294967295
    at = header(s)
    if at == 0:
        return 4294967295
    begin = at
    transfer(o,s,0,begin,length(s)-begin)
    count = 0
    while at < length(s):
        if byte(s,at) != 123 or count >= 256:
            return 4294967295
        start = at
        at = object_stream(s,o,w,start,start-begin)
        if at == 0 or at >= length(s):
            return 4294967295
        store_word(w,910000+count*8,at-start)
        count = count+1
        if byte(s,at) == 93:
            if at+2 == length(s):
                if byte(s,at+1) == 125:
                    transfer(w,o,8192,0,at-begin)
                    return packet(o,w,count)
            return 4294967295
        if byte(s,at) != 44:
            return 4294967295
        at = at+1
    return 4294967295

def packet(o:mutbuf,w:mutbuf,count:u64) -> u32:
    i = 0
    out = 0
    at = 8192
    while i < count:
        n = load_word(w,910000+i*8)
        store_word(o,out,n)
        transfer(o,w,out+8,at,n)
        out = out+8+n
        at = at+1+n
        i = i+1
    return out

"""


def change(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def program():
    p = G["PROGRAM"]
    code = PROGRAM + p[p.index("def header"):p.index("def copyin")] + p[p.index("def compare"):]
    code = change(code, "    store_word(w,frame+16+n*8,end+1)",
                  "    ordered = 1\n    store_word(w,frame+16+n*8,end+1)")
    code = change(code, "                tail = i", "                ordered = 0\n                tail = i")
    code = change(code, "    begin = load_word(w,frame+16)",
                  "    if ordered == 1:\n        return 1\n    begin = load_word(w,frame+16)")
    code = change(code, "        copied = copybuf(o,w,first,stop,offset)",
                  "        transfer(w,o,offset,first,stop-first)")
    code = change(code, "    return copybuf(w,o,8192,offset,begin)",
                  "    transfer(o,w,begin,8192,offset-8192)\n    return 1")
    for line in ("                    copied = copyin(s,o,at,end+1,index+at-start)",
                 "                copied = copyin(s,o,at,end,index+at-start)",
                 "                store(o,index+at-start,c)",
                 "                    store(o,index+at-start,c+2)",
                 "            store(o,index+at-start,c)"):
        code = change(code, "\n"+line+"\n", "\n")
    return code


# The specialized recognizer accepts a subset of compact reader records.
# All mismatch exits discard the tentative ordering and reparse the same input.
START = """
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 64 or length(s) > 900000 or length(o) < 1048576 or length(w) < 920000:
        return 4294967295
    at = header(s)
    if at == 0:
        return 4294967295
    begin = at
    transfer(o,s,0,0,length(s))
    count = 0
    while at < length(s):
        if count >= 256:
            return 4294967295
        start = at
        at = function(s,o,w,start)
        if at == 0:
            return batch(s,o,w)
        if at >= length(s):
            return 4294967295
        store_word(w,910000+count*8,at-start)
        count = count+1
        if byte(s,at) == 93:
            if at+2 == length(s):
                if byte(s,at+1) == 125:
                    transfer(w,o,8192,begin,at-begin)
                    return packet(o,w,count)
            return 4294967295
        if byte(s,at) != 44:
            return 4294967295
        at = at+1
    return 4294967295

def token(s:readbuf,at:u64) -> u64:
    if at >= length(s):
        return 0
    if byte(s,at) != 34:
        return 0
    pos = at+1
    while pos+8 <= length(s):
        # Use independent seven-bit lanes. No addition below can carry across bytes.
        x = load_word(s,pos)
        low = x & 9187201950435737471
        small = (low+6872316419617283935) ^ 9259542123273814144
        high = x | (low+72340172838076673)
        slash = ((low ^ 6655295901103053916)+9187201950435737471) ^ 9259542123273814144
        quote = ((low ^ 2459565876494606882)+9187201950435737471) ^ 9259542123273814144
        marks = (small | high | slash | quote) & 9259542123273814144
        if marks != 0:
            first = (marks & (0-marks)) >> 7
            index = (first * 283686952306183) >> 56
            if byte(s,pos+index) == 34:
                return pos+index+1
            return 0
        pos = pos+8
    return string_stop(s,pos-1)

def atom(s:readbuf,at:u64) -> u64:
    if at >= length(s):
        return 0
    return primitive(s,at)

def attrs(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:
    if at+3 >= length(s):
        return 0
    if byte(s,at) != 123:
        return 0
    if byte(s,at+1) == 125:
        return at+2
    if byte(s,at+2) == 118:
        return literal_value(s,o,w,at)
    if byte(s,at+2) == 102:
        return callee(s,o,w,at)
    return mode(s,o,w,at)

def term(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:
    if at+7 >= length(s):
        return 0
    c = byte(s,at+7)
    if c == 98:
        return branch(s,o,w,at)
    if c == 106:
        return jump(s,o,w,at)
    return ret(s,o,w,at)
"""

TYPES = {
    "function": "name params returns effects entry blocks",
    "block": "id params ops term",
    "instruction": "out op args attrs",
    "pair": "name type",
    "literal_value": "value",
    "callee": "function",
    "mode": "mode",
    "branch": "op cond then else",
    "destination": "target args",
    "jump": "op target args",
    "ret": "op values",
}
FIELDS = {"params": "pairs", "returns": "tokens", "effects": "tokens", "blocks": "blocks",
          "ops": "instructions", "term": "term", "out": "pairs", "args": "tokens", "attrs": "attrs",
          "value": "atom", "then": "destination", "else": "destination", "values": "tokens"}


def sequence(name, kind):
    return f"""
def {name}(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:
    if at+1 >= length(s):
        return 0
    if byte(s,at) != 91:
        return 0
    if byte(s,at+1) == 93:
        return at+2
    pos = at
    while pos < length(s):
        pos = {kind}(s,o,w,pos+1)
        if pos == 0 or pos >= length(s):
            return 0
        if byte(s,pos) == 93:
            return pos+1
        if byte(s,pos) != 44:
            return 0
    return 0
"""


def constant(raw):
    # Leave the final short tail to the generic parser if a full load cannot fit.
    code = []
    for i in range(0, len(raw), 8):
        part = raw[i:i+8]
        mask = "" if len(part) == 8 else " & "+str(2**(8*len(part))-1)
        code += [f"    if pos+{i+8} > length(s):", "        return 0",
                 f"    if (load_word(s,pos+{i}){mask}) != {int.from_bytes(part,'little')}:",
                 "        return 0"]
    return code


def object_code(name, words):
    keys = words.split()
    code = [f"def {name}(s:readbuf,o:mutbuf,w:mutbuf,at:u64) -> u64:", "    pos = at"]
    for i, key in enumerate(keys):
        raw = (('{' if i == 0 else ',')+'"'+key+'":').encode()
        code.extend(constant(raw))
        code += [f"    p{i} = pos+1", f"    pos = {FIELDS.get(key,'token')}(s,o,w,pos+{len(raw)})",
                 "    if pos == 0:", "        return 0"]
    code += ["    if pos >= length(s):", "        return 0",
             "    if byte(s,pos) != 125:", "        return 0"]
    if keys != sorted(keys):
        # Child objects have already been reordered and preserve byte lengths.
        groups = []
        for key in sorted(keys):
            i = keys.index(key)
            if groups and i == groups[-1][1]+1:
                groups[-1][1] = i
            else:
                groups.append([i, i])
        # These four shapes have only scalar or already-ordered descendants.
        # Their original input ranges are immutable and can be copied directly.
        direct = name in ("instruction", "destination", "jump", "ret")
        dst, src, base = ("o", "s", "p0") if direct else ("w", "o", "8192")
        code.append("    cur = "+base)
        for k, (first, last) in enumerate(groups):
            stop = "pos" if last+1 == len(keys) else f"p{last+1}-1"
            if k:
                code.extend([f"    store({dst},cur,44)", "    cur = cur+1"])
            code.extend([f"    transfer({dst},{src},cur,p{first},{stop}-p{first})",
                         f"    cur = cur+{stop}-p{first}"])
        code += [f"    if cur-{base} != pos-p0:", "        return 0"]
        if not direct:
            code.append("    transfer(o,w,p0,8192,cur-8192)")
    return "\n".join(code)+"\n    return pos+1\n"


def specialized():
    chunks = [START]
    for kind in ("pair", "token", "block", "instruction"):
        chunks.append(sequence(kind+"s", kind))
    chunks.extend(object_code(k, spec) for k, spec in TYPES.items())
    return "\n".join(chunks).replace("token(s,o,w,", "token(s,").replace("atom(s,o,w,", "atom(s,")


if __name__ == "__main__":
    G["generate"].__globals__.update(PROGRAM=specialized()+program(), Builder=Bulk)
    sys.stdout.buffer.write(G["generate"]())
