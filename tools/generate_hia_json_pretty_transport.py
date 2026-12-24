"""Reproduce exact explicit bounded native pretty transport source."""
from pathlib import Path
from hashlib import sha256
import ast
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
ROOT=Path(__file__).resolve().parents[1]
SOURCE_PATH=ROOT/"hepta/_json_pretty/json-pretty.hepta"

SOURCE=r'''
def pretty_json(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 129:
        return 4294967293
    if length(s) == 0:
        return 4294967295
    if length(s) > 8388608:
        return 4294967294
    measured = scan(s, o, w, 0)
    if measured >= 4294967293:
        return measured
    if measured > length(o):
        return 4294967294
    result = scan(s, o, w, 1)
    if result != measured:
        return 4294967293
    return result

def emit_byte(o:mutbuf, at:u64, value:u64, writing:u64) -> u64:
    if writing == 1:
        store(o, at, value)
    return at + 1

def new_line(o:mutbuf, at:u64, depth:u64, writing:u64) -> u64:
    at = emit_byte(o, at, 10, writing)
    i = 0
    while i < depth * 2:
        at = emit_byte(o, at, 32, writing)
        i = i + 1
    return at

def hex_byte(ch:u64) -> u64:
    return choose((ch >= 48 and ch <= 57) or (ch >= 97 and ch <= 102) or (ch >= 65 and ch <= 70), 1, 0)

def scan(s:readbuf, o:mutbuf, w:mutbuf, writing:u64) -> u64:
    i = 0
    at = 0
    depth = 0
    inside = 0
    escaped = 0
    unicode = 0
    previous = 0
    while i < length(s):
        ch = byte(s, i)
        if inside == 1:
            if unicode != 0:
                if hex_byte(ch) == 0:
                    return 4294967295
                unicode = unicode - 1
            else:
                if escaped == 1:
                    escaped = 0
                    if ch == 117:
                        unicode = 4
                    else:
                        if ch != 34 and ch != 92 and ch != 47 and ch != 98 and ch != 102 and ch != 110 and ch != 114 and ch != 116:
                            return 4294967295
                else:
                    if ch < 32:
                        return 4294967295
                    if ch == 92:
                        escaped = 1
                    if ch == 34:
                        inside = 0
            at = emit_byte(o, at, ch, writing)
        else:
            if ch == 34:
                inside = 1
                at = emit_byte(o, at, ch, writing)
            else:
                if ch == 91 or ch == 123:
                    if depth >= 129:
                        return 4294967294
                    if i + 1 >= length(s):
                        return 4294967295
                    store(w, depth, ch)
                    depth = depth + 1
                    at = emit_byte(o, at, ch, writing)
                    next = byte(s, i + 1)
                    if (ch == 91 and next != 93) or (ch == 123 and next != 125):
                        at = new_line(o, at, depth, writing)
                else:
                    if ch == 93 or ch == 125:
                        if depth == 0:
                            return 4294967295
                        opening = byte(w, depth - 1)
                        if (ch == 93 and opening != 91) or (ch == 125 and opening != 123):
                            return 4294967295
                        depth = depth - 1
                        if previous != opening:
                            at = new_line(o, at, depth, writing)
                        at = emit_byte(o, at, ch, writing)
                    else:
                        if ch == 44:
                            if depth == 0:
                                return 4294967295
                            at = emit_byte(o, at, ch, writing)
                            at = new_line(o, at, depth, writing)
                        else:
                            if ch == 58:
                                if depth == 0 or byte(w, depth - 1) != 123:
                                    return 4294967295
                                at = emit_byte(o, at, ch, writing)
                                at = emit_byte(o, at, 32, writing)
                            else:
                                if (ch >= 48 and ch <= 57) or ch == 45 or ch == 116 or ch == 114 or ch == 117 or ch == 101 or ch == 102 or ch == 97 or ch == 108 or ch == 115 or ch == 110:
                                    at = emit_byte(o, at, ch, writing)
                                else:
                                    return 4294967295
        if at > 8388608:
            return 4294967294
        previous = ch
        i = i + 1
    if depth != 0 or inside != 0 or escaped != 0 or unicode != 0:
        return 4294967295
    return at
'''

def document():
    nodes=ast.parse(SOURCE).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes)
    functions=[]
    for node in nodes:
        builder=Builder(node,names,signatures,total)
        builder.statements(node.body)
        functions.append({'name':names[node.name],'params':[builder.param(p) for p in builder.params],
                          'returns':[builder.returns],'effects':['read','write','trap'],
                          'entry':'b0','blocks':builder.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'json_pretty_transport','functions':functions})

def generate_source():
    result=render_assembly(document()).encode()
    if sha256(result).hexdigest()!="b38bf88b37095acdfcd542f7465355296cdd5892f71f028131277fd9a73df0ff":
        raise ValueError("exact native pretty transport source differs")
    return result

if __name__=="__main__":
    if generate_source()!=SOURCE_PATH.read_bytes():
        raise ValueError("checked-in native pretty transport source differs")
    print("exact native pretty transport source reproduced")
