"""Pinned rowid fixture production followed by per-call VM/native word filter comparisons."""
from struct import unpack_from
import drive
from drive import BOOT,Driver,source,digest,MIB,word,need
from bundle import pin

S=BOOT+'agent_store/'
COMPILER=BOOT+'agent_store_compiler_v95.hepta'
PLAN='1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d'


def fixed_production(path,elf_sha,payload,out,work):
    # Original inventory only. Caller still has to check the resulting bytes.
    e=drive.rs.e
    image=Driver(path)
    need(image.original==elf_sha,'producer ELF')
    adapter=drive.machine.Paired.prepare(image,out,work)
    child=e.limited_entry(adapter,bytes(out+work)+payload,False)
    need(child.returncode==0 and not child.stderr and len(child.stdout)==out+work+4,'fixture process')
    meta=dict(producer=path,elf=elf_sha,object=image.pair['sha256'],packet=digest(payload),
              adapter=digest(adapter.read_bytes()),work=digest(child.stdout[out:-4]))
    status=unpack_from('<I',child.stdout,out+work)[0]
    return child.stdout[:out],status,meta


def filter_rowid(d):
    spec=pin(S+'build-plan.json',PLAN)['units']['rowid']
    need(spec['source']=='rowid.hepta' and spec['image_bytes']==49429,'rowid profile')
    producer='74e80cf3f6ed7af9ff44e52531af0be7d5eb2b28caf69c63e6d17c7d3a259b26'
    raw,n,meta=fixed_production(COMPILER,producer,source(S+spec['source']),MIB,MIB)
    need(n==45109 and digest(raw[:n])==spec['raw_sha256'],'v95 raw')
    payload=bytes.fromhex(spec['input_prefix_hex'])+raw[:n]
    need(len(payload)==45415 and digest(payload)==spec['frame_sha256'],'pinned request')
    options=dict(out=spec['image_bytes'],work=16384)
    for i in range(80):
        code,out,w=d(str(i),payload,resume=i>0,**options)
        phase=word(w)
        need(phase in (1,2,3,4) and code in (0,len(out)),(i,phase,code))
        d.facts(phase=phase,cursor=word(w,8),blocks=word(w,40),
                **({'raw':spec['raw_sha256'],'fixture_production':meta} if i==0 else {}))
        if code:
            need(phase==4 and digest(out)==spec['image_sha256'],'final image')
            break
    else:
        raise ValueError('no terminal filter result')
    d.expect('bad-envelope',b'X'+payload[1:],b'',code=1,denied=True,**options)


def tests():
    return {S+'word_filter.hepta':filter_rowid}
