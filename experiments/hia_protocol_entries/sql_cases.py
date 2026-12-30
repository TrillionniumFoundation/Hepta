"""Synthetic insert → row → batch → WAL → stager, with simulated descriptor replies only."""
from hashlib import sha256
from drive import BOOT,q,word,digest,need

STORE='agent_store/'
TX='agent_transaction_'
ROWS=[]
STREAMS={}


def proposal(values):
    def cells(offset):
        head=b''
        buf=b''
        for value in values:
            blob=b'' if value is None else value.encode()
            head+=q(0 if value is None else 3,offset+len(values)*24+len(buf),len(blob))
            buf+=blob
        return head+buf
    insert=b'HIAINS01'+q(1,6,0,len(values))+cells(40)
    row=b'HIAROW01'+q(1,4,len(values))+cells(32)
    return insert,row


def insert(d):
    for label in ('test-request','other'):
        raw,expected=proposal((label,'a'*64,'hia_artifact','running',None,'1234'))
        d.expect(label,raw,b'HIAINR01'+q(1,6,4,0,len(expected),0,6)+expected,out=4096)
        row=d.prior[0][64:64+len(expected)]
        ROWS.append(row)
        d.facts(row=digest(row),length=len(row))


def constraints(d):
    unique=d.path.endswith('/unique.hepta')
    me,other=ROWS
    def wire(row):
        magic,mode,flag=(b'HIAICU02',6,0) if unique else (b'HIASET01',1,1)
        index=q(80+len(me),len(row)) if row else b''
        return magic+q(1,4,int(bool(row)),len(me),mode,flag,-1)+index+me+row
    if unique:
        d.expect('empty',wire(b''),b'HIAIUR01'+q(1,4,6,1,0,0,0),out=1024)
        d.expect('distinct',wire(other),b'HIAIUR01'+q(1,4,6,1,1,0,1),out=1024)
        d.expect('collision',wire(me),b'',code=22,denied=True,out=1024)
    else:
        d.expect('distinct',wire(other),b'HIASET01'+q(1,4,1,0,-1,1,1),out=1024)
        d.expect('match',wire(me),b'HIASET01'+q(1,4,1,1,0,1,1),out=1024)


def rid(table,n):
    return b'HIARID01'+q(1,table,n)


def rowid(d):
    def key(mode,n):
        return b'HIARIN01'+q(1,mode,5,4,n,0)
    magic=b'HIARDP01'
    d.expect('no-init',key(2,0),b'',out=1024,code=18,denied=True)
    d.expect('init',key(0,100)+q(*range(100)),magic+q(1,1,0,4,0,0,-1),out=1024)
    d.expect('scan',key(1,2)+rid(4,6)+rid(4,18),magic+q(1,1,0,4,0,2,-1),out=1024,resume=True)
    d.expect('next',key(2,0),magic+q(1,2,19,4,0,2,-1)+rid(4,19),out=1024,resume=True)


def frame(gen,kind,table=0,key=b'',row=b'',count=0):
    data=b'HIAWAL01'+q(96+len(key)+len(row),gen,kind,table,len(key),len(row),count)+key+row
    return data+sha256(data).digest()


def batch():
    return b'HIATXB01'+q(1,1,1,4,1,64,len(ROWS[0]))+ROWS[0]


def journal():
    return frame(1,1)+frame(1,2,4,rid(4,1),ROWS[0])+frame(1,4,count=1)


def producer(d):
    options=dict(out=131072,work=16384)
    produced=[]
    wal=journal()
    pos=0
    for number,size in enumerate([0]*6+[96,96,256,19,32,96,0],1):
        mode=2 if number==13 else int(size>0)
        chunk=b'HIATXCH2'+q(1,mode,number,pos,size,len(wal),1)+wal[pos:pos+size]
        d.expect(str(number),batch(),chunk,resume=number>1,**options)
        produced.append(d.prior[0][:len(chunk)])
        d.facts(frame=digest(produced[-1]),row=digest(ROWS[0]),wal=digest(wal),offset=pos,size=size)
        pos+=size
    need(pos==len(wal) and all(produced==prev for prev in STREAMS.values()),'producer parity')
    STREAMS[STORE in d.path]=produced
    d.expect('after-completion',batch(),b'',code=16,resume=True,denied=True,**options)


def io(seq,kind,rc=0,extra=b''):
    return b'HIAFDIO1'+q(seq,kind,rc)+extra


def st(dev,ino,size,mode=0o100400,links=0,uid=1000):
    return q(dev,ino,links,mode+uid*(1<<32),0,0,size)+bytes(88)


def stager(d):
    # Validate every request, including write bytes. No requests are dispatched.
    frames=STREAMS[STORE in d.path]
    payload=b'HIATXST2'+q(1,1000,1,-9)
    count=0
    sink=bytearray()
    options=dict(out=131072,work=8192)

    def request(kind,fd,b=0,c=0,*,write=b'',rc=0,response=b''):
        nonlocal count,payload
        count+=1
        expected=io(count,kind,fd,q(b,c,0,0)+write)
        d.expect(str(count),payload,expected,resume=count>1,**options)
        if write:
            need(c==len(sink),'WAL offset')
            sink.extend(d.prior[0][64:64+rc])
        d.facts(kind=kind,fd=fd,arg=b,offset=c,wal_bytes=len(sink),staged=digest(sink),
                producer_frame=digest(response) if kind==31 else None)
        payload=io(count,kind,rc,response)

    packet=batch()
    meta=st(7,41,len(packet))+q(0,15)
    request(22,12,response=meta)
    request(3,12,32,rc=32,response=packet[:32])
    request(43,9,rc=9)
    request(22,9,response=st(8,42,0)+q(2,0))
    request(30,12,len(packet),rc=831)
    for chunk in frames:
        request(31,0,rc=len(chunk),response=chunk)
        piece=chunk[64:]
        if piece:
            request(45,9,len(piece),len(sink),write=piece,rc=len(piece))
    need(bytes(sink)==journal(),'WAL readback')
    end=st(8,42,len(sink))
    request(22,9,response=end+q(2,0))
    request(46,9,15)
    request(22,9,response=end+q(2,15))
    request(22,12,response=meta)
    request(34,12,len(packet))
    request(50,9,len(sink))
    d.expect('wrong-protocol',packet,io(1,9,73,bytes(32)),denied=True,**options)


def cost(d):
    for n in (128,247):
        raw=b'HIASQH01'+q(1,2,0)+bytes((3,23,2))+b'costs'+n.to_bytes(2,'big')
        row=b'HIAROW01'+q(1,5,7,1,200,8,0,208,0)+q(3,208,0)*5+q(n)
        key=rid(5,n)
        expected=frame(2,1)+frame(2,2,5,key,row)+frame(2,3,5,key)+frame(2,4,count=2)
        d.expect(str(n),raw,expected,code=0,out=656)
        if n==128:
            cost.row=d.prior[0][192:400]
        d.facts(wal=digest(d.prior[0]),row=digest(row),sequence=n)


def sequence(d):
    options=dict(out=64,work=80)
    magic=b'HIASEQ01'
    for prior in (0,128):
        d.expect(str(prior),magic+q(1,0,prior,0,0,0,0),magic+q(1,prior+1,prior+1,prior,0,0,0),**options)
    d.expect('read-cost',magic+q(1,0,120,0,1,0,0,80,len(cost.row))+cost.row,
             magic+q(1,129,129,120,128,1,0),**options)
    d.facts(row=digest(cost.row),sequence=129)
    d.expect('limit',magic+q(1,0,2**63-1,0,0,0,0),b'',code=23,denied=True,**options)


def adapters(d):
    for tag,length in enumerate((2048,1064,2528,984,3776)):
        n,out,_=d(str(tag),q(tag),out=4096,work=2048)
        obj=out[72:n]
        need(n==length and word(out,64)==len(obj) and sha256(obj).digest()==out[32:64] and
             obj[:7]==b'\x7fELF\2\1\1' and obj[16:20]==b'\1\0\x3e\0',('adapter',n,obj[:20]))
        d.facts(product=digest(obj),identity=out[:32].hex(),size=len(obj))
    d.expect('unknown',q(5),b'',out=4096,work=2048,code=0,denied=True)


def namespace(d):
    opts=dict(out=8192,work=32768)
    label=b'case'
    nonce=q(1,2)
    start=b'HIAWNI01'+q(1,1,0,len(label))+label+q(1000,0)
    d.expect('start',start,io(1,1,11,bytes(32)),**opts)
    d.expect('directory',io(1,1,0,st(3,5,0,0o40700,2)+q(65536)),
             io(2,13,11,bytes(32)+label+b'\0'),resume=True,**opts)
    d.expect('absent',io(2,13,-2),io(3,3,0,q(16,0,0,0)),resume=True,**opts)
    state=d.expect('nonce',io(3,3,16,nonce),
                   io(4,4,11,q(0,448,0,0)+b'hia-new.'+nonce.hex().encode()+b'\0'),resume=True,**opts)
    namespace.anchor=state[1024:1152]
    need(namespace.anchor==b'HIAWAK01'+q(1,0,0,0,0,0,0)+nonce+sha256(b'').digest()+bytes(16),'anchor')
    d.facts(anchor=digest(namespace.anchor),writer_input=digest(namespace.anchor+q(1000,0)))


def writer(d):
    opt=dict(out=131072,work=32768)
    state=d.expect('start',namespace.anchor+q(1000,0),io(1,1,3,bytes(32)),**opt)
    need(word(state,16384)==10 and state[16424:16432]==b'HIAWTX01','writer transaction')
    d.expect('no-descriptor',io(1,1,-9),io(2,9,73,bytes(32)),resume=True,denied=True,**opt)


def tests():
    tests={STORE+'insert':insert,STORE+'rowset':constraints,STORE+'unique':constraints,STORE+'rowid':rowid,
           'sqlite_agent_cost_sequence':cost,STORE+'sequence':sequence,'sqlite_component_adapters':adapters,
           STORE+'namespace_init':namespace}
    for fn in (producer,stager,writer):
        for prefix in (STORE,TX):
            tests[prefix+fn.__name__]=fn
    return {BOOT+k+'.hepta':v for k,v in tests.items()}
