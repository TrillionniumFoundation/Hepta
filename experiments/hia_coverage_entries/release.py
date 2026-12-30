"""Serialize release inputs and simulate a worker/report callback protocol. No action dispatch."""
from struct import unpack_from
from drive import BOOT,source,q,word,record,MIB,need,digest,component
from bundle import BIG,E,reject,pack
from sql_cases import st


def agent(d):
    images=[]
    for name in ('bytesum','mcp_resource_uri','agent_transaction_stager_packer','release_directory_policy'):
        data=component(BOOT+name+'.hepta')
        d.expect(name,b'L'+data,record(data),**BIG)
        images.append(d.prior[0][:8+len(data)])
    joined=b''.join(images)
    body=b''.join(i[8:] for i in images)
    for i in range(3):
        head=b'HIAAGNT2'+q(*(len(i)-8 for i in images),i)
        d.expect('profile'+str(i),str(i).encode()+joined,head+body,**BIG)
        d.facts(tag=i,frame=digest(d.prior[0][:len(head)+len(body)]))
    reject(d,b'3'+joined,**BIG)


def release(d):
    for tag,name in ((b'I','release_install_packer'),(b'S','release_selection_packer')):
        data=source(BOOT+name+'.hepta')
        text=data.replace(b' '+name.encode()+b'\n',b' selfhost_exec\n',1)
        d.expect(name,tag+data,text,**BIG)
    for i,(tag,head,count) in enumerate(((b'R',b'HIAINS01',2),(b'T',b'HIASPK01',3))):
        items=[component(BOOT+x+'.hepta') for x in ('bytesum','mcp_resource_uri','release_directory_policy')][:count]
        payload=tag+b''.join(map(record,items))
        expected=head+q(*map(len,items))+b''.join(items)
        d.expect('package'+str(i),payload,expected,**BIG)
        reject(d,payload[:-1],'truncated'+str(i),**BIG)
    image=pack.blob[24+24+len('hia-compiler'):]
    image=image[:word(pack.blob,40)]
    d.expect('single-elf',b'B'+image,b'HIAREL01'+q(1,0,10,320,len(image))+b'hia-native'+image,**BIG)
    d.facts(member=digest(image),source=digest(pack.blob))


def worker(d):
    # Incoming handles represent plain values. Never call host callbacks.
    tag=b'HIAWKR02'
    opts=dict(out=8,work=262144)
    def start(manifest,request):
        return tag+q(0,0,manifest,request,10,11,12,13,14,15,16,17,0)
    def note(label,payload,seq,op,phase,handle=None):
        n,out,w=d(label,payload,resume=seq>1,**opts)
        need(n==1 and w[:32]==tag+q(op,seq,phase),(label,n,w[:32]))
        if handle is not None:
            need(word(w,200)==handle,(label,'handle',word(w,200)))
        d.facts(op=op,seq=seq,phase=phase,first_argument=word(w,200))
    def reply(i,op,a=0,b=0):
        return tag+q(i,op,0,a,b,0,0)
    note('manifest',start(1,0),1,13,91)
    note('no-format',reply(1,13,17),2,1,92,17)
    note('wire',reply(2,1),3,24,94,15)
    note('emit',reply(3,24,18),4,25,95,18)
    w=d.expect('finished',reply(4,25),b'',code=2,resume=True,**opts)
    need(word(w,24)==0xffffffff,'terminal')
    note('request',start(0,1),1,1,2,10)
    note('state-root',reply(1,1,4,8),2,1,4,12)
    for i in (3,4):
        note('skip-optional-'+str(i),reply(i-1,1),i,1,4,10+i)
    note('input-limit',reply(4,1),5,11,10,8388609)
    d.expect('stale',reply(4,11),b'',code=199,resume=True,denied=True,**opts)


def directory(d):
    options=dict(out=65536,work=65536)
    path=b'/fixtures'
    def enter(label,phase,payload=path,patch=(),code=0):
        return d.expect(label,payload,b'',code=code,denied=bool(code),resume=True,
                        patch=((0,q(phase)),)+tuple(patch),**options)
    w=d.expect('path',path,b'',code=0,**options)
    need(word(w,88)==len(path),'path extent')
    directory=st(1,3,0,0o40700,2)
    enter('root',1,patch=((64,q(1000)),(416,directory)))
    wire=b''
    for i,name in ((18,b'zz'),(9,b'aa')):
        wire+=q(i,0)+bytes([24,0,8])+name+b'\0'*3
    w=enter('entries',8,wire)
    need(word(w,24)==2,'directory count')
    w=enter('sort',9,wire)
    need(w[59392:59408]==q(1,0),'member order')
    w=enter('select',2,wire)
    need(word(w,104)==9 and word(w,112)==2 and w[2048:2051]==b'aa\0','member metadata')
    meta=st(1,9,3,0o100400,1)
    w=enter('header',3,wire,((416,meta),))
    need(word(w,48)==3 and d.prior[0][:8]==b'HIAREL01','release header')
    enter('stable',4,wire,((72,q(3)),))
    enter('changed',4,wire,((416,st(1,9,4,0o100400,1)),),12)
    d.expect('bad-path',b'/./fixtures',b'',code=16,denied=True,**options)


def tests():
    return {E+'agent_rebuild/agent_rebuild.hepta':agent,E+'agent_rebuild/release_rebuild.hepta':release,
            BOOT+'worker_report.hepta':worker,BOOT+'release_directory_policy.hepta':directory}
