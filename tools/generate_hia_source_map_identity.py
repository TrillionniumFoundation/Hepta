"""Author HIA display-name validation and source map fixed metadata."""
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SCHEMA = b'hepta.hia.assembly-source-map.v1'
COLUMNS = b'one-based Unicode code points; exclusive end'
OFFSETS = b'zero-based UTF-8; exclusive end; original CRLF preserved'
SOURCE = '''
def identity(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<8 or length(s)>8405000:
        return 4294967295
    n=load_word(s,0)
    if n==0 or n>16384 or (n&3)!=0 or n>length(s)-8:
        return 4294967295
    raw_size=length(s)-8-n
    if raw_size>8388608:
        return 4294967295
    i=8
    while i<8+n:
        cp=byte(s,i)+byte(s,i+1)*256+byte(s,i+2)*65536+byte(s,i+3)*16777216
        if cp<32 or cp>1114111:
            return 4294967295
        i=i+4
    if length(o)<OUTPUT_SIZE:
        return 4294967294
    store_word(o,0,raw_size)
    store_word(o,8,n>>2)
    store_word(o,16,0)
    store_word(o,24,SCHEMA_SIZE)
    store_word(o,32,COLUMNS_SIZE)
    store_word(o,40,OFFSETS_SIZE)
    write_metadata(o)
    return OUTPUT_SIZE
'''


def author_source():
    wire=SCHEMA+COLUMNS+OFFSETS
    source=SOURCE.replace('OUTPUT_SIZE',str(48+len(wire))).replace('SCHEMA_SIZE',str(len(SCHEMA))).replace('COLUMNS_SIZE',str(len(COLUMNS))).replace('OFFSETS_SIZE',str(len(OFFSETS)))
    source+='\ndef write_metadata(o:mutbuf)->u64:\n'
    for i in range(0,len(wire)//8*8,8):
        source+=f'    store_word(o,{48+i},{int.from_bytes(wire[i:i+8],"little")})\n'
    for i in range(len(wire)//8*8,len(wire)):
        source+=f'    store(o,{48+i},{wire[i]})\n'
    return source+'    return 0\n'


def document():
    nodes=ast.parse(author_source()).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params], 'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'source_map_identity','functions':functions})


def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    relative=Path('examples/hia_bootstrap/source_map_identity.hepta')
    paths=(root/relative,root/'hepta/_data'/relative)
    raw=render_assembly(document()).encode()
    for path in paths:
        if a.check:
            if path.read_bytes()!=raw:raise ValueError('source map identity generation drift')
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
    print(relative.name,len(raw))
if __name__=='__main__':main()
