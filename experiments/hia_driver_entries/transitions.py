"""Stateful protocols over fabricated, reproducible values, with no host actions."""
from hashlib import sha256
from struct import pack_into
from drive import BOOT,word,q,record,digest,need,component


def installed(d):
    # Independent model for just the named histories below.
    seed,manifest,evidence,receipt,owner,probed,gone,absent,handle,left,right=(
        sha256(bytes([i])).digest() for i in range(11))
    low,high=sorted((left,right))
    zero=bytes(32)
    def row(lease,state):
        return (lease+owner+(handle if state in (2,3,4) else zero)+
                (receipt if state in (3,5) else zero)+q(state,0))
    def frame(seq,phase,leases,refs=1):
        return (b'HIRJNL01'+q(1,seq,phase,len(leases),refs,0,0)+seed+manifest+evidence+receipt+
                (zero if refs else probed)+(zero if phase<2 else receipt)+
                (zero if phase<3 else gone)+(zero if phase<4 else absent)+b''.join(leases))
    def event(label,ev,seq,expected,a=zero,b=zero,c=zero,proof=zero,flags=0):
        nonlocal state
        packet=b'HIRJEV01'+q(1,ev,seq)+seed+a+b+c+proof+q(flags)+bytes(56)+state
        reject=isinstance(expected,int)
        d.expect(label,packet,b'' if reject else expected,code=expected if reject else None,
                 out=590144,work=16,denied=reject)
        if not reject:
            state=d.prior[0][:len(expected)]
        d.facts(event=ev,sequence=word(state,16),phase=word(state,24),leases=word(state,32),ledger=digest(state))
    state=b''
    fresh=frame(1,1,[])
    event('initialize',0,0,fresh,manifest,evidence,receipt)
    reserved=frame(2,1,[row(high,1)])
    event('acquire',1,1,reserved,high,owner)
    event('idempotent',1,2,reserved,high,owner)
    event('stale-sequence',1,1,4294967292,low,owner)
    event('different-owner',1,2,4294967292,high,manifest)
    event('sorted-acquire',1,2,frame(3,1,[row(low,1),row(high,1)]),low,owner)
    event('bind',2,3,frame(4,1,[row(low,1),row(high,2)]),high,owner,handle)
    pending=[row(low,1),row(high,4)]
    event('unknown',3,4,frame(5,1,pending),high,owner,handle)
    event('retire',7,5,frame(6,2,pending),proof=receipt)
    event('no-refs',6,6,frame(7,2,pending,0),proof=probed)
    event('held',8,7,4294967291,proof=gone,flags=7)
    event('unlaunched',5,7,frame(8,2,[row(low,5),row(high,4)],0),low,owner,proof=receipt,flags=7)
    event('unknown-holds',8,8,4294967291,proof=gone,flags=7)
    event('partial-proof',4,8,4294967293,high,owner,handle,receipt,3)
    done=[row(low,5),row(high,3)]
    event('release',4,8,frame(9,2,done,0),high,owner,handle,receipt,7)
    event('reclaim',8,9,frame(10,3,done,0),proof=gone,flags=7)
    final=frame(11,4,done,0)
    event('confirm-absent',9,10,final,proof=absent,flags=3)
    event('observe',10,11,final)


def graph(d):
    # app.run → use → lib.identity, exported run and exported identity.
    pool=b'applibrunidentityuse'
    modules=q(0,3,0,1,3,3,1,1)
    funcs=q(0,6,3,0,1,9,8,0)
    imports=q(0,17,3,3,3,9,8)
    edge=q(0,17,3)
    exports=q(0,6,3,1,9,8)
    def wire(entry=0,table=imports,exposes=exports):
        return (b'HIAMOD01'+q(2,2,len(table)//56,1,len(exposes)//24,len(pool),entry,3,0)+
                modules+funcs+table+edge+exposes+pool)
    d.expect('resolved',wire(),b'HIAMOR01'+q(2,2,1,1,2,0,0,1,0,1,1,0,-1))
    for label,data,status in [
        ('hidden',wire(exposes=exports[:24]),4294967285),
        ('duplicate',wire(table=imports*2),4294967291),
        ('missing-entry',wire(entry=6),4294967288),
        ('unresolved-call',wire(table=b''),4294967282),
        ('cycle',wire(table=imports+q(1,17,3,0,3,6,3)),4294967281),
    ]:
        d.expect(label,data,b'Z'*128,saved=b'Z'*128,code=status,denied=True)


def continuation(d):
    # Neutral policy header. No procedure at either virtual position is called.
    meta=b'HIACTN01'+q(2,1024,128,64,3,1,0,400,32,500,64,700,99,1,0)
    state=d.expect('prepare',meta,b'',work=65536,initial=q(0,0,1),code=1)
    need(word(state)==1 and state[136:160]==q(400,0,64),'pool request')
    pool=b'HIALIT01'+q(3)+bytes(48)
    msg=b'HIAIPC01'+q(3,64,0,0,0,0,0)
    d.expect('pool',pool,msg,work=65536,resume=True,patch=((8,q(64)),),code=3)
    d.expect('continue',b'',b'',work=65536,resume=True,code=2)
    low=b'HIALOW01'
    def call(label,prior,op,unit):
        payload=(low+q(0,op,unit)).ljust(128,b'\0')
        return d.expect(label,payload,b'',work=65536,resume=True,patch=((8,q(prior)),),code=1)
    state=call('invoke',0,0,1)
    need(state[136:168]==q(500,128,128,1024),'unit 0')
    state=call('handoff',2,19,1)
    need(state[136:168]==q(700,128,128,1024),'unit 1')
    d.expect('terminal',low.ljust(128,b'\0'),b'HIAIPC01'+q(0,128,2,1,1,0,0),
             work=65536,resume=True,patch=((8,q(0)),),code=3)
    state=d.expect('bad-mode',meta[:-16]+q(1,5),b'',work=65536,initial=q(0,0,1),code=16,denied=True)
    need(word(state)==255,'bad mode')


def keyword(d):
    # These fixed images only test the frame and packaging interface.
    import drive
    for name,sha in [('generate_hia_selfhost_keyword_modules','f3b8595229ce941fd41d853d04e85037e8b1304e89b3b26622c31fcc28a934a5'),
                     ('hia_selfhost_keyword_delivery','2c1daf5a81dc869e2898dc2425f4b2b32bcad7401032b39b35053f8634ef5605')]:
        drive.rs.pin(drive.rs.root/'tools'/(name+'.py'),sha)
    from tools.generate_hia_selfhost_keyword_modules import adapter_template
    from tools.hia_selfhost_keyword_delivery import executable_template
    first,second=component(BOOT+'bytesum.hepta'),component(BOOT+'mcp_resource_uri.hepta')
    body=first+second
    if 'keyword_frame' in d.path:
        keyword.frames=[]
        for mode in range(3):
            packet=bytes([mode])+record(first)+second
            expect=b'HIAKWB01'+q(len(first),len(second),1+(mode<<32))+body
            d.expect('mode-'+str(mode),packet,expect,out=16384)
            keyword.frames.append(d.prior[0][:len(expect)])
        d.expect('bad-mode',b'\3'+packet[1:],b'',out=16384,denied=True,code=0xffffffff)
        return
    adapter,sites=adapter_template()
    text=bytearray(adapter)+body
    for name,at in sites.items():
        target=len(adapter)+(len(first) if name=='semantic' else 0)
        pack_into('<I',text,at,target-at-4)
    start,location=executable_template()
    exe=bytearray(start)+text
    pack_into('<2Q',exe,96,len(exe),len(exe))
    at=location['bundle']
    pack_into('<I',exe,at,len(start)-at-4)
    d.expect('flat',keyword.frames[0],bytes(text),out=16384)
    n,raw,_=d('object',keyword.frames[1],out=16384)
    need(64<n<=16384 and raw[:4]==b'\x7fELF' and raw[16:20]==b'\x01\0\x3e\0'
         and word(raw,40)+384==n and raw[64:64+len(text)]==text,'ET_REL layout')
    d.facts(size=n,product=digest(raw[:n]),text=digest(text))
    d.expect('executable',keyword.frames[2],bytes(exe),out=16384)
    d.expect('truncated',keyword.frames[0][:-1],b'',out=16384,denied=True,code=0xffffffff)


def tests():
    cases=dict(installed_release_ledger=installed,core_module_graph=graph,continuation_policy=continuation,
               keyword_frame=keyword,keyword_packer_cli=keyword)
    return {BOOT+name+'.hepta':case for name,case in cases.items()}
