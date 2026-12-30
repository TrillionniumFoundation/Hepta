"""All descriptor responses are scalar observations. No operation is dispatched."""
from hashlib import sha256
import json
from drive import BOOT,component,digest,need,MIB,q,record,word
from scaled import probe

JOB=b'demo-3'
PATH=b'/demo/jobs/'+JOB
UNIT=b'synthetic-demo-3'
W=224*MIB


def args(*values):
    body=b''.join(record(raw)+b'\0' for raw in values)
    return b'HIAARG02'+q(len(values),0,len(body)+32)+body


def address():
    fields=(PATH,JOB,UNIT,b'd'*64)
    tail=q(*map(len,fields),0)+b''.join(fields)
    observe=b'HIAJOBQ1'+q(0,0,0,2048)+tail
    code=[component(BOOT+n+'.hepta') for n in ('job_terminal_receipt','job_receipt')]
    cancel=b'HIAJCQ02'+q(1000000,*map(len,code),0)+tail+b''.join(sha256(x).digest() for x in code)+b''.join(code)
    for name,packet in [('job_observation',observe),('job_cancel',cancel)]:
        n,out,w,obs=probe(name,'admit',packet,128,W)
        need(n==1 and word(w)==1 and out[:64]==q(107)+bytes(56) and word(w,48)==3 and
             word(w,56)==80+len(PATH) and word(w,64)==80+len(PATH)+len(JOB),('address',name,n))
        if name=='job_observation':
            need(word(w,80)==2048,'read limit')
            obs['facts']=dict(limit=2048)
        else:
            need(word(w,1032)==1000000 and w[1000:1032]==q(len(observe)+64,len(observe)+64+len(code[0]),
                                                              len(observe),len(observe)+32),'paired component offsets')
            obs['facts']=dict(components=list(map(digest,code)))
        obs['facts'].update(request=107,phase=1)
        k,target=(2,257) if name=='job_observation' else (5,39)
        n,out,w,obs=probe(name,'identity',packet,128,W,buffers=(out,w),seeds=((1,8,q(1000)),))
        need(n==1 and word(w)==k and word(w,16)==1000 and word(out)==target,'identity observation')
        obs['facts']=dict(phase=k,request=target,observation=1000)
        del w


def launch():
    body=b'{"job_id":"demo-3"}'
    packet=args(b'demo-launch',PATH,body)
    n,out,w,obs=probe('job_launch','arguments',packet,128,W)
    need(n==1 and out[:64]==q(107)+bytes(56) and word(w)==1 and word(w,48)==3 and
         word(w,344)==len(body) and word(w,320)==len(PATH),('launch',n))
    obs['facts']=dict(phase=1,request=107,metadata=digest(body))


def submit():
    packet=args(b'demo-submit')
    out=w=None
    for i,op in enumerate((107,102,39)):
        n,out,w,obs=probe('job_submit','step-'+str(i),packet,128,W,
                          buffers=(out,w) if i else None,seeds=((1,8,q(1000)),) if i else ())
        need(n==1 and out[:64]==q(op)+bytes(56) and word(w)==i+1,('submit',n,i))
        obs['facts']=dict(phase=i+1,request=op)
    need(word(w,16)==word(w,584)==1000,'paired identifiers')


def binding():
    packet=args(b'demo-submit')
    seeds=((1,0,q(200)),(1,208,q(7,41)),(1,328,q(len(JOB))),(1,584,q(1000)),(1,16384,JOB),
           (1,16544,b'f'*32),(1,16640,b'd'*64),(1,16800,b'a'*64+b'b'*64+b'c'*64))
    n,out,w,obs=probe('job_submit_launch','bound',packet,128,W,seeds=seeds)
    need(n==1 and word(w)==201 and out[:64]==q(257,-100,40960,524290,0,0,0,12) and
         w[40960:40970]==b'/dev/null\0',('binding',n,word(w),out[:64]))
    blob=w[2*MIB:2*MIB+word(w,632)]
    value=json.loads(blob)
    need(value['device']==7 and value['inode']==41 and value['job_id']==JOB.decode() and
         value['request_fingerprint']=='d'*64 and word(w,240)==2,'bound identity')
    obs['facts']=dict(phase=201,request=257,binding=digest(blob),env_rows=2)


def compat():
    # Only serialize read-only status and read descriptors. The worker never runs.
    slot=32768+37*16
    for mode in (1,2):
        seeds=((1,0,q(10)),(1,832,q(1)),(1,1904,q(mode)),(1,1936,q(3,7)),
               (1,slot,q(65536,len(JOB))),(1,65536,JOB))
        n,out,w,obs=probe('mcp_job_bridge_compat','mode-'+str(mode),b'',128,48*MIB,seeds=seeds)
        need(n==6 and w[:24]==q(0,0,4) and w[512:536]==q(3,203,11),'child request')
        frame=w[32*MIB:32*MIB+word(w,536)]
        expected=dict(op='read' if mode==2 else 'status',job_id=JOB.decode())
        if mode==2:
            expected.update(stdout_offset=3,stderr_offset=7,limit=16384)
        need(json.loads(frame)==expected and frame[-1]==10,('compat',frame[:156]))
        obs['facts']=dict(target=4,packet=digest(frame),op=expected['op'],offset=32*MIB)
