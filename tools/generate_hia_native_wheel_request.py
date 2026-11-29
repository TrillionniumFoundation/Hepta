"""Author argv admission and the native wheel packer's exact request prefix."""
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document

SOURCE = '''def request(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=104 or length(o)<64:
        return 4294967295
    if word_load(s,0)!=2 or word_load(s,8)!=16 or word_load(s,16)!=64:
        return 4294967295
    if word_load(s,24)!=ARGUMENT_FIRST or word_load(s,32)!=ARGUMENT_LAST:
        return 4294967295
    i=0
    while i<64:
        if hex_value(byte(s,40+i))==256:
            return 4294967295
        i=i+1
    word_store(o,0,REQUEST_MAGIC)
    word_store(o,8,1)
    word_store(o,16,0)
    word_store(o,56,0)
    i=0
    while i<32:
        store(o,24+i,(hex_value(byte(s,40+i*2))<<4)|hex_value(byte(s,41+i*2)))
        i=i+1
    return 64

def hex_value(c:u64) -> u64:
    if c>=48 and c<=57:
        return c-48
    if c>=97 and c<=102:
        return c-87
    return 256
'''

def source_program():
    source=SOURCE
    for token,raw in [('ARGUMENT_FIRST',b'--packag'),('ARGUMENT_LAST',b'e-sha256'),('REQUEST_MAGIC',b'HIANWQ01')]:
        assert source.count(token)==1
        source=source.replace(token,str(int.from_bytes(raw,'little')))
    return source

def main():
    root=Path(__file__).resolve().parents[1];p=root/'examples/hia_bootstrap/native_wheel_request.hepta'
    p.write_text(render_assembly(document(source_program(),'native_wheel_request')))
    print(p,p.stat().st_size,flush=True)

if __name__=='__main__':main()
