"""Author CPython-facing VerifiedProgram record decisions as native HIA.

The Value graph's closed-value records are not a substitute for arbitrary
PyObject fields. This owner selects object primitives without copying fields,
calling old dataclass bodies, or granting program-verification authority.
"""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools.generate_hia_verified_record_payload import source_program as payload_property_source
from tools.hia_verified_record_state_source import source_program as state_source_program
from tools.hia_verified_record_report_source import source_program as report_source_program
from tools.hia_verified_record_replace_source import source_program as replace_source_program
from tools.hia_verified_record_generator_source import source_program as generator_source_program

LITERALS = (
    'canonical_bytes', 'structured_bytes', '__class__', '__qualname__',
    '__setattr__', '__delattr__', 'cannot assign to field ', 'cannot delete field ',
    '(canonical_bytes=', ', structured_bytes=', ')', '...', 'decode', 'utf-8',
)
# carrier operations: getattr, generic-setattr, identity, equality, truth,
# consuming tuple, hash, repr, format, drop, return, constant, contains,
# real-type identity, super, call, prefix, raise-frozen, repr-enter, repr-join,
# add, decode. The carrier does not choose an operation's successor.
GET, SET, IS, EQ, TRUTH, TUPLE, HASH, REPR, FORMAT, DROP, RET, CONST = range(1, 13)
CONTAINS, TYPEIS, SUPER, CALL, PREFIX, RAISE, ENTER, JOIN, ADD, DECODE = range(13, 23)

def program(mode, version):
    nodes=[]
    def node(op,a=0,b=0,c=0,d=0,yes=None,no=None):
        nodes.append([op,a,b,c,d,yes,no]);return len(nodes)
    def terminal(op=CONST,a=0):return node(op,a,yes=0,no=0)
    def chain(*steps):
        first=len(nodes)+1
        for args in steps:node(*args)
        return first
    def drops(*slots):
        for slot in slots:node(DROP,slot)
    if mode==0:
        node(SET,0,1,0);node(SET,0,2,1);terminal()
    elif mode==1:
        node(GET,0,0,4);node(GET,0,1,5);node(TUPLE,4,5,6)
        node(HASH,6,0,7);drops(6);terminal(RET,7)
    elif mode==2:
        self_is = node(IS,0,1) if version==14 else None
        start=len(nodes)+1
        node(GET,1,2,4);node(GET,0,2,5);classes=node(IS,4,5)
        equal_start=len(nodes)+1;drops(5,4)
        if version==14:
            node(GET,0,0,4);node(GET,1,0,5);node(EQ,4,5,6);drops(5,4)
            truth=node(TRUTH,6)
            true_start=len(nodes)+1;drops(6)
            node(GET,0,1,4);node(GET,1,1,5);node(EQ,4,5,6);drops(5,4)
            returned=terminal(RET,6)
            nodes[truth-1][5:]=[true_start,returned]
        else:
            node(GET,0,0,4);node(GET,0,1,5);node(TUPLE,4,5,6)
            node(GET,1,0,4);node(GET,1,1,5);node(TUPLE,4,5,7)
            node(EQ,6,7,8);drops(7,6);terminal(RET,8)
        unequal_start=len(nodes)+1;drops(5,4);terminal(CONST,2)
        nodes[classes-1][5:]=[equal_start,unequal_start]
        if self_is:
            true_node=terminal(CONST,1);nodes[self_is-1][5:]=[true_node,start]
    elif mode in (3,4):
        actual=node(TYPEIS,0,3);contains=node(CONTAINS,1)
        rejected=len(nodes)+1
        node(REPR,1,0,4);node(PREFIX,4,6 if mode==3 else 7,5)
        drops(4);node(RAISE,5,yes=0,no=0)
        accepted=len(nodes)+1
        node(SUPER,3,0,4);node(GET,4,4 if mode==3 else 5,5);drops(4)
        node(CALL,5,1,6,2 if mode==3 else 1);drops(5,6);terminal()
        nodes[actual-1][5:]=[rejected,contains]
        nodes[contains-1][5:]=[rejected,accepted]
    elif mode==5:
        enter=node(ENTER,0)
        start=len(nodes)+1
        node(GET,0,2,4);node(GET,4,3,5);drops(4)
        if version==14:node(FORMAT,5,0,6);drops(5)
        node(GET,0,0,7);node(REPR,7,0,8);drops(7)
        node(FORMAT,8,0,9);drops(8)
        node(GET,0,1,7);node(REPR,7,0,8);drops(7)
        node(FORMAT,8,0,10);drops(8)
        node(JOIN,6 if version==14 else 0,9,11,10);drops(10,9)
        if version==14:drops(6);terminal(RET,11)
        else:node(ADD,5,11,12);drops(11,5);terminal(RET,12)
        recursive=terminal(CONST,3);nodes[enter-1][5:]=[recursive,start]
    elif mode==6:
        node(GET,0,0,4);node(DECODE,4,0,5);drops(4);terminal(RET,5)
    else:raise ValueError(mode)
    for i,row in enumerate(nodes):
        if row[5] is None:row[5]=i+2
        if row[6] is None:row[6]=row[5]
    return nodes

def source_program():
    req=int.from_bytes(b'HIAVPQ01','little');state=int.from_bytes(b'HIAVPW01','little')
    out=int.from_bytes(b'HIAVPE01','little');lit=int.from_bytes(b'HIAVPL01','little')
    src=f'''def record_policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)==48:
        if word_load(s,0)=={int.from_bytes(b'HIAVGQ01','little')}:
            return host_generator_policy(s,o,w)
        if word_load(s,0)==3544422320816867656:
            return report_policy(s,o,w)
        if word_load(s,0)=={int.from_bytes(b'HIAVXQ01','little')}:
            return replace_policy(s,o,w)
        if word_load(s,0)=={int.from_bytes(b'HIAVSQ01','little')}:
            return state_policy(s,o,w)
        if word_load(s,0)=={int.from_bytes(b'HIAVHQ01','little')}:
            return payload_property_policy(s,o,w)
    if length(s)!=48 or length(o)<64 or word_load(s,0)!={req}:
        return 4294967295
    mode=word_load(s,8)
    feedback=word_load(s,16)
    value=word_load(s,24)
    version=word_load(s,32)
    query=word_load(s,40)
    if mode==7:
        if feedback!=0 or value!=0 or version!=0 or query>={len(LITERALS)}:
            return 4294967295
        zero(o,64)
        word_store(o,0,{lit})
'''
    for i,text in enumerate(LITERALS):
        raw=text.encode();src+=f'        if query=={i}:\n            word_store(o,8,{len(raw)})\n'
        for off in range(0,len(raw),8):src+=f'            word_store(o,{16+off},{int.from_bytes(raw[off:off+8],"little")})\n'
    src+='''        return 3
    if mode>6 or (version!=12 and version!=14) or query!=0 or feedback>2 or value>1 or length(w)!=48:
        return 4294967295
    previous=word_load(w,8)
    node=1
    if word_load(w,0)==0:
        if previous!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or word_load(w,32)!=0 or word_load(w,40)!=0 or feedback!=0 or value!=0:
            return 4294967295
    else:
'''
    src+=f'''        if word_load(w,0)!={state} or word_load(w,16)!=mode or word_load(w,24)!=version or word_load(w,32)!=1 or word_load(w,40)!=0 or feedback==0:
            return 4294967295
        previous_row=lookup(version,mode,previous)
        if previous_row==0:
            return 4294967295
        node=(previous_row>>40)&255
        if value==0:
            node=(previous_row>>48)&255
'''
    src+='''        if feedback==2:
            word_store(w,32,3)
            return 2
    if node==0:
        word_store(w,32,2)
        return 0
    row=lookup(version,mode,node)
    if row==0:
        return 4294967295
    opcode=row&255
    a=(row>>8)&255
    b=(row>>16)&255
    c=(row>>24)&255
    d=(row>>32)&255
'''
    src+=f'''    if opcode==0:
        return 4294967295
    zero(o,64)
    word_store(o,0,{out})
    word_store(o,8,opcode)
    word_store(o,16,a)
    word_store(o,24,b)
    word_store(o,32,c)
    word_store(o,40,d)
    word_store(o,48,node)
    word_store(w,0,{state})
    word_store(w,8,node)
    word_store(w,16,mode)
    word_store(w,24,version)
    word_store(w,32,1)
    return 1
def zero(w:mutbuf,n:u64) -> u64:
    i=0
    while i<n:
        store(w,i,0)
        i=i+1
    return 0
'''
    src += 'def lookup(version:u64,mode:u64,node:u64) -> u64:\n'
    for version in (12,14):
        for mode in range(7):
            src+=f'    if version=={version} and mode=={mode}:\n        return table_{version}_{mode}(node)\n'
    src+='    return 0\n'
    for version in (12,14):
        for mode in range(7):
            src+=f'def table_{version}_{mode}(node:u64) -> u64:\n'
            for i,row in enumerate(program(mode,version),1):
                packed=sum(v<<(8*j) for j,v in enumerate(row))
                src+=f'    if node=={i}:\n        return {packed}\n'
            src+='    return 0\n'
    return src + payload_property_source() + state_source_program() + report_source_program() + replace_source_program() + generator_source_program()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(render_assembly(document(source_program(), 'verified_record')),encoding='utf-8')
