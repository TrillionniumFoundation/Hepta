"""Variable-length explicit fixture diagnostic ELF catalog, not ordinary writer.

Full-range aliases are allowed only for exact already-proved complete bodies in
the separate qualified call-result-only scope. No relocation/loader/dispatch
authority. Function address distinctness is intentionally not promised.
"""
import struct,re
from collections import defaultdict
NAMES=('', '.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack')
def build_alias(text,rows,approved):
    assert type(approved)==set and all(type(b)==bytes and 4<=len(b)<=256 and len(b)%4==0 for b in approved)
    assert type(text)==bytes and 4<=len(text)<=16384 and len(text)%4==0
    assert 1<=len(rows)<=512
    names=set();ranges={};bodies={}
    for r in rows:
        assert set(r)=={'name','offset','body'};name,off,body=r['name'],r['offset'],r['body']
        assert type(name)==str and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,159}',name) and name not in names
        assert type(off)==int and off>=0 and off%4==0 and type(body)==bytes and body in approved and off+len(body)<=len(text) and text[off:off+len(body)]==body
        span=(off,off+len(body));assert not any(s!=span and span[0]<s[1] and s[0]<span[1] for s in ranges)
        assert body not in bodies or bodies[body]==span
        ranges[span]=body;bodies[body]=span;names.add(name)
    cursor=0
    for i,j in sorted(ranges):
        assert i==cursor;cursor=j
    assert cursor==len(text)
    # Separate hosted serializer, not a patch to the ordinary overlap policy.
    st=bytearray(b'\0');si={}
    for name in sorted(names|{'$x'}):
        si[name]=len(st);st.extend(name.encode('ascii')+b'\0')
    sym=bytearray(b'\0'*24)
    sym.extend(struct.pack('<IBBHQQ',0,3,0,1,0,0))
    sym.extend(struct.pack('<IBBHQQ',si['$x'],0,0,1,0,0))
    for r in sorted(rows,key=lambda r:r['name']):
        sym.extend(struct.pack('<IBBHQQ',si[r['name']],0x12,0,1,r['offset'],len(r['body'])))
    sn=bytearray(b'\0');sno={}
    for name in NAMES[1:]:
        sno[name]=len(sn);sn.extend(name.encode('ascii')+b'\0')
    content=[(1,6,16,0,0,0,text),(4,0,8,24,3,1,b''),(2,0,8,24,4,3,bytes(sym)),(3,0,1,0,0,0,bytes(st)),(3,0,1,0,0,0,bytes(sn)),(1,0,1,0,0,0,b'')]
    raw=bytearray(b'\0'*64);sh=[b'\0'*64]
    for name,(ty,fl,align,es,lk,info,data) in zip(NAMES[1:],content):
        raw.extend(b'\0'*(-len(raw)%align));off=len(raw);raw.extend(data)
        sh.append(struct.pack('<IIQQQQIIQQ',sno[name],ty,fl,0,off,len(data),lk,info,align,es))
    raw.extend(b'\0'*(-len(raw)%8));sho=len(raw);raw.extend(b''.join(sh))
    raw[0:64]=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,1,183,1,0,0,sho,0,64,0,0,64,7,5)
    return bytes(raw)

def verify_alias(raw,expected):
    """Independent actual byte/metadata parser and complete non-gap range check."""
    assert type(raw)==bytes and 64<=len(raw)<=262144
    h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);sho=h[6]
    assert h==(b'\x7fELF\x02\x01\x01'+b'\0'*9,1,183,1,0,0,sho,0,64,0,0,64,7,5) and sho%8==0 and sho+7*64==len(raw)
    headers=[struct.unpack_from('<IIQQQQIIQQ',raw,sho+64*i) for i in range(7)];assert headers[0]==(0,)*10
    raw_names=b'\0'+b''.join(n.encode()+b'\0' for n in NAMES[1:]);nidx=[raw_names.index(n.encode()+b'\0') for n in NAMES[1:]]
    meta=((1,6,16,0,0,0),(4,0,8,24,3,1),(2,0,8,24,4,3),(3,0,1,0,0,0),(3,0,1,0,0,0),(1,0,1,0,0,0))
    cursor=64;blobs=[]
    for i,(ty,fl,al,es,lk,inf) in enumerate(meta,1):
        name,t,f,ad,off,sz,l,k,a,e=headers[i];assert (name,t,f,ad,l,k,a,e)==(nidx[i-1],ty,fl,0,lk,inf,al,es)
        nextoff=(cursor+al-1)//al*al;assert off==nextoff and off+sz<=sho and raw[cursor:off]==b'\0'*(off-cursor)
        blobs.append(raw[off:off+sz]);cursor=off+sz
    assert sho==(cursor+7)//8*8 and raw[cursor:sho]==b'\0'*(sho-cursor)
    text,rels,sym,st,snames,stack=blobs;assert rels==b'' and stack==b'' and snames==raw_names and 4<=len(text)<=16384
    assert len(expected)==len(set(expected)) and 1<=len(expected)<=512
    want_st=b'\0'+b''.join(n.encode()+b'\0' for n in sorted(set(expected)|{'$x'}));assert st==want_st
    assert len(sym)==24*(len(expected)+3);s=list(struct.iter_unpack('<IBBHQQ',sym));assert s[:3]==[(0,0,0,0,0,0),(0,3,0,1,0,0),(st.index(b'$x\0'),0,0,1,0,0)]
    spans=defaultdict(list);result={}
    for name,(n,info,vis,si,off,sz) in zip(sorted(expected),s[3:]):
        body,offset=expected[name];assert st[n:n+len(name)+1]==name.encode()+b'\0' and n==st.index(name.encode()+b'\0') and (info,vis,si,off,sz)==(0x12,0,1,offset,len(body))
        assert off%4==0 and 4<=len(body)<=256 and len(body)%4==0 and text[off:off+sz]==body;spans[(off,sz)].append(name);result[name]=(off,sz)
    cursor=0;unique=[]
    for off,sz in sorted(spans):
        assert off==cursor;body=text[off:off+sz];cursor+=sz;assert body not in unique;unique.append(body)
    assert cursor==len(text)
    for a in expected:
        for b in expected:
            assert (expected[a][0]==expected[b][0])==(result[a]==result[b])
    return {'complete_text_bytes':len(text),'unique_body_ranges':len(spans),'symbol_count':len(expected),'zero_relocations':True,'full_exact_alias_pairs':sum(len(v)*(len(v)-1)//2 for v in spans.values()),'symbols':{k:list(v) for k,v in result.items()},'actual_sections':[list(x) for x in headers]}
