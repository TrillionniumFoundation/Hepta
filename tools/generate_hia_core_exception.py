"""Author the native effect policy of HIAProgramRejected.__init__.

The carrier implements CPython object primitives.  This HIA owner chooses their
order, operands, literals and retirement.  It never executes a Python body.
"""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

SOURCE = '''def initialize(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=32 or length(o)<64:
        return 4294967295
    if word_load(s,0)!=REQUEST_MAGIC:
        return 4294967295
    operation=word_load(s,8)
    feedback=word_load(s,16)
    query=word_load(s,24)
    if operation==1:
        if feedback!=0 or query>4:
            return 4294967295
        i=0
        while i<64:
            store(o,i,0)
            i=i+1
        word_store(o,0,LITERAL_MAGIC)
        word_store(o,24,query)
        if query==0:
            word_store(o,8,4)
            word_store(o,16,1)
            word_store(o,32,LITERAL_CODE)
        if query==1:
            word_store(o,8,8)
            word_store(o,16,1)
            word_store(o,32,LITERAL_INIT)
        if query==2:
            word_store(o,8,2)
            word_store(o,32,LITERAL_SEPARATOR)
        if query==3:
            word_store(o,8,13)
            word_store(o,32,LITERAL_DEFAULT_FIRST)
            word_store(o,40,LITERAL_DEFAULT_LAST)
        if query==4:
            word_store(o,8,5)
            word_store(o,16,1)
            word_store(o,32,LITERAL_SUPER)
        return 3
    if operation!=0 or query!=0 or length(w)!=32:
        return 4294967295
    phase=word_load(w,8)
    if word_load(w,0)==0:
        if phase!=0 or word_load(w,16)!=0 or word_load(w,24)!=0 or feedback!=0:
            return 4294967295
    else:
        if word_load(w,0)!=STATE_MAGIC or phase<1 or phase>11 or word_load(w,16)!=phase or word_load(w,24)!=0:
            return 4294967295
        if feedback!=1 and feedback!=2:
            return 4294967295
    if feedback==2:
        word_store(w,8,13)
        word_store(w,24,phase)
        return 2
    if phase==11:
        word_store(w,8,12)
        return 0
    opcode=0
    a=0
    b=0
    destination=0
    literal=0
    if phase==0:
        opcode=1
        a=0
        b=2
    if phase==1:
        opcode=2
        a=3
        b=0
        destination=4
        literal=1
    if phase==2:
        opcode=3
        a=2
        destination=5
    if phase==3:
        opcode=3
        a=1
        destination=6
    if phase==4:
        opcode=4
        a=5
        b=6
        destination=7
        literal=2
    if phase==5:
        opcode=5
        a=6
    if phase==6:
        opcode=5
        a=5
    if phase==7:
        opcode=6
        a=4
        b=7
        destination=8
    if phase==8:
        opcode=5
        a=4
    if phase==9:
        opcode=5
        a=7
    if phase==10:
        opcode=5
        a=8
    word_store(o,0,EFFECT_MAGIC)
    word_store(o,8,opcode)
    word_store(o,16,a)
    word_store(o,24,b)
    word_store(o,32,destination)
    word_store(o,40,literal)
    word_store(o,48,0)
    word_store(o,56,phase)
    word_store(w,0,STATE_MAGIC)
    word_store(w,8,phase+1)
    word_store(w,16,phase+1)
    return 1
'''

LITERALS = {
    'REQUEST_MAGIC': b'HIAECQ01', 'LITERAL_MAGIC': b'HIAECL01',
    'STATE_MAGIC': b'HIAECS01', 'EFFECT_MAGIC': b'HIAECE01',
    'LITERAL_CODE': b'code', 'LITERAL_INIT': b'__init__',
    'LITERAL_SEPARATOR': b': ', 'LITERAL_DEFAULT_FIRST': b'E_HIA_PR',
    'LITERAL_DEFAULT_LAST': b'OGRAM', 'LITERAL_SUPER': b'super',
}

def source_program():
    source = SOURCE
    for token, raw in LITERALS.items():
        if token not in source:
            raise AssertionError(token)
        source = source.replace(token, str(int.from_bytes(raw, 'little')))
    return source

def main():
    path = Path(__file__).resolve().parents[1]/'examples/hia_bootstrap/core_exception.hepta'
    path.write_text(render_assembly(document(source_program(), 'core_exception')))
    print(path, path.stat().st_size, flush=True)

if __name__ == '__main__':
    main()
