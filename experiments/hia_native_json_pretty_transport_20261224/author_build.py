"""Author explicit bounded pretty JSON byte transport, no object graph or CLI route."""
from pathlib import Path
from hashlib import sha256
import ast,json,os
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.build_hia_json_preflight import admit_cold_build,build as original_builder
from tools.qualify_hia_selfhost import compile_stage

# The represented input is independently admitted, sorted compact native JSON.
# The raw transport checks structure/bounds only; it is not a JSON policy owner.
# All output stores occur only after a successful measure pass and exact capacity.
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

def sha(raw):return sha256(raw).hexdigest()
def req(x,m):
    if not x:raise ValueError(m)
def main():
    root=Path.cwd();base=Path(os.environ['HIA_PRETTY_BASE']);out=base/'build';out.mkdir()
    cold=Path('/tmp/hia24d-current/1953-cold.json');b3=Path('/tmp/hia24d-current/1953-cold.cold/qualification.evidence/B3.image.bin')
    raw=cold.read_bytes();compiler=b3.read_bytes()
    req(sha(raw)=='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b' and sha(compiler)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact #1953 current input')
    source_manifest=admit_cold_build(compiler,raw);req(len(source_manifest)==5365,'exact admitted source closure')
    canon=original_builder(out/'canonical',b3,cold,candidate='canonical')
    cm=json.loads(canon.read_bytes())
    req(sha(canon.read_bytes())=='b1617da3773c511378258747f971cb87c27a7259bff594e493cded4291954cb2','actual original canonical source/image manifest matches previous')
    source=render_assembly(document()).encode();req(sha(source) not in source_manifest.values(),'distinct developer native source')
    (out/'json-pretty.hepta').write_bytes(source)
    images=[]
    for label in ('first','second'):
        image,receipt=compile_stage(out,label,b3,source);images.append(image.read_bytes())
    req(images[0]==images[1] and len(images[0])<=1<<20,'actual deterministic development build')
    manifest={'schema':'hepta.hia.json-pretty-transport-development.v1','source_sha256':sha(source),
              'image_path':'first.image.bin','image_sha256':sha(images[0]),'compiler_sha256':sha(compiler)}
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True)+'\n')
    req(b3.read_bytes()==compiler and cold.read_bytes()==raw and admit_cold_build(compiler,raw)==source_manifest,'original source/cold custody after')
    result={'historical_base_cold_sha256':sha(raw),'exact_original_canonical_manifest_sha256':sha(canon.read_bytes()),
            'current_base_source_members':len(source_manifest),'actual_original_admit_cold_build':True,
            'new_source_admitted':False,'actual_source_bytes':len(source),'manifest':manifest,
            'actual_native_repeat_equal':True,'default_changed':False}
    (out/'report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
