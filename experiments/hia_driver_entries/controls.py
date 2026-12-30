"""System-operation decisions only. All process and file observations are synthetic."""
from hashlib import sha256
from pathlib import PurePosixPath
import json
import struct
from drive import BOOT,MIB,need,word,q,record,digest


def descriptors(d):
    for mode in (0,1):
        wire=b'HIAFDI01'
        def step(label,event,prior,observed,done,status,error=0,pending=0):
            packet=wire+q(event,mode,7,4096,10,observed,0)+prior
            want=b'HIAFDS01'+q(1,mode,7,4096,10,done,status,error,pending)
            d.expect(f'{mode}-{label}',packet,want,out=80,work=16,denied=status in (3,4,5,6,8))
            d.facts(mode=mode,done=done,state=status,error=error,pending=pending)
            return d.prior[0]
        first=step('begin',0,bytes(80),0,0,1)
        active=step('advance',1,first,0,0,7,pending=10)
        short=step('partial',4,active,3,3,1)
        wait=step('more',1,short,0,3,7,pending=7)
        blocked=step('again',4,wait,-11,3,4,error=11)
        stop=step('pause',3,blocked,0,3,5)
        resumed=step('resume',2,stop,0,3,7,pending=7)
        step('interrupt',4,resumed,-4,3,1)
        step('failed',4,resumed,-9,3,6,error=9)
        step('zero',4,resumed,0,3,3 if mode==0 else 8)
        end=step('complete',4,resumed,7,10,2)
        step('repeat',1,end,0,10,2)
        d.expect(f'{mode}-overrun',wire+q(4,mode,7,4096,10,8,0)+resumed,bytes(80),out=80,work=16,
                 denied=True,code=0xffffffff)


def process(d):
    job=d.path.endswith('job_supervisor.hepta')
    args=b'fixture'
    payload=(b'HIAJOB01' if job else b'HIASUB01')+q(53,3000000,11,12,13,14,15,16,1,0,512,512,1000000,0,0)
    if job:
        payload+=q(17,5)+b'a'*32+q(0)+bytes(32)+b'job-1'
    payload+=record(args)+b'\0'
    if job:
        length=262144
        d.policy('owner',payload,length,1000,107)
        d.policy('directory',payload,length,1001,5,(17,131584),mask=12,resume=True,patch=((8,q(1000)),))
        d.policy('owner-mismatch',payload,length,None,None,resume=True,denied=True,
                 patch=((8,q(0)),(131608,struct.pack('<II',0o40700,1001))))
    else:
        length=131072
        d.policy('parent',payload,length,1,110)
        d.policy('identity',payload,length,2,107,resume=True,patch=((8,q(53)),))
        d.policy('stat',payload,length,3,5,(11,512),mask=12,resume=True,patch=((8,q(1000)),))
        d.policy('unavailable',payload,length,None,None,resume=True,denied=True,patch=((8,q(-9)),))


def controller(d):
    args=b'HIACTI01'+q(53,3000000,11,12,13,14,15,16,19)+bytes(48)+sha256(b'fixture').digest()*22
    need(len(args)==224+19*32,'install request size')
    length=4*MIB
    if d.path.endswith('controller_probe.hepta'):
        for size in (512,0):
            patches=((0,q(2000,0)),(1501000+15*64,q(31,size)))
            if size:
                state=d.policy('probe-stage',b'',length,201,17,(31,2097152,size),mask=12,patch=patches)
                need(state[808:848]==q(31,2097152,size,0,2001),'probe context')
            else:
                d.policy('empty-role',b'',length,99999,60,(65,),patch=patches,denied=True)
    else:
        d.policy('start',args,length,1,110)
        d.policy('watch-parent',args,length,2,157,(1,9),resume=True,patch=((8,q(53)),))
        d.policy('check-parent',args,length,3,110,resume=True,patch=((8,q(0)),))
        d.policy('changed-parent',args,length,99999,60,(65,),resume=True,patch=((8,q(99)),),denied=True)


def entry(d):
    body=record(b'fixture')+b'\0'
    data=b'HIAARG02'+q(1,0,32+len(body))+body
    d.policy('header',data,2*MIB,1,0,(0,8192,96),mask=12)
    d.policy('part',data,2*MIB,1,0,(0,8216,72),mask=12,resume=True,patch=((8,q(24)),))
    d.policy('interrupted',data,2*MIB,1,0,(0,8216,72),mask=12,resume=True,patch=((8,q(-4)),))
    d.policy('eof',data,2*MIB,None,None,resume=True,denied=True,patch=((8,q(0)),))


def owner(d):
    options=dict(out=8*MIB,work=65536,cap=(4096,0))
    for phase,bits,decision in [(0,9,6),(0,8,9),(0,21,2),(1,11,2),(2,104,7)]:
        d.expect(f'plan-{phase}-{bits}',b'HIAJLQ01'+q(phase,bits),b'HIAJLO01'+q(decision),**options)
    for allowed,uid,mode in [(1,1000,0o100600),(0,1001,0o100600),(0,1000,0o100640)]:
        d.expect(f'lock-{uid}-{mode}',b'HIAJLK01'+q(0,mode,1000,uid,1,0),b'HIAJLR01'+q(allowed),
                 denied=not allowed,**options)
    job=b'job-1'
    stamp=b'b'*32
    payload=b'{"exit_code":0}\n'
    expect=dict(exit_sha256=digest(payload),job_id='job-1',launch_nonce=stamp.decode(),
                terminal_publication_protocol=1)
    d.expect('receipt',b'HIAJWE01'+q(len(job))+stamp+job+payload,
             json.dumps(expect,sort_keys=True).encode()+b'\n',**options)
    cat=b'0123456789abcdef'*4
    profile=b'{"catalog_sha256":"'+cat+b'","host":"worker"}'
    original=b'{ "section":"manifest" }'
    args=b'{"section":"manifest"}'
    tool=b'"hia_describe"'
    fragments=(original,profile,args,tool,b'')
    packet=b'HIAWPR01'+q(*map(len,fragments))+cat+b''.join(fragments)
    def encode(value):
        return json.dumps(value,separators=(',',':'),sort_keys=True).encode()
    req=dict(arguments=json.loads(args),catalog_sha256=cat.decode(),profile_sha256=digest(profile),
             schema='hia-agent-worker-request-v1',tool='hia_describe')
    pin=digest(encode(req))
    key=encode(dict(readonly_request_sha256=pin,tool=req['tool']))
    response=b'HIAWPO01'+(digest(original)+digest(profile)+pin+digest(key)).encode()
    d.expect('describe',packet,response+encode(dict(req,request_sha256=pin))+b'\n',**options)


def publication(d):
    for label,left,right,cwd in [('relative',b'a/./b',b'./out',b'/fixture'),('absolute',b'//a///b',b'/else',b'/')]:
        args=[b'publish',left,right,cwd]
        packet=q(*map(len,args))+b''.join(args)
        code,out,w=d(label,packet,out=MIB,work=4096)
        normalized=[]
        for part,offset in ((left,0),(right,262160)):
            expected=str(PurePosixPath(cwd.decode())/part.decode())
            normalized.append(expected)
            need(code==1 and out[offset:].startswith(expected.encode()+b'\0'),'lexical path')
        d.facts(normalized=normalized)
    for label,actual,status in [('exact',b'abc',0),('different',b'abd',11),('trailing',b'abcd',11)]:
        code,out,w=d(label,b'abc',out=MIB,work=4096,initial=q(3,0,3,len(actual),0,0),
                     saved=actual,denied=status!=0)
        need(code==status,(label,code))
        d.facts(equal=not status)


def releases(d):
    path=b'/fixture'
    bound=sha256(b'example').digest()
    mark=bound.hex().encode()
    if d.path.endswith('release_selection_policy.hepta'):
        for mode,fields,want in [('status',[b'status',path,b'',b'',b''],b'0'*64),
                                 ('activate',[b'activate',path,b'0',b'-',mark],mark)]:
            packet=q(*map(len,fields))+b''.join(fields)
            expected=q(6,len(path),64)+b'verify'+path+want
            d.expect(mode,packet,expected,out=8192,work=8192)
    else:
        req=q(6,len(path),64)+b'verify'+path+mark
        code,out,state=d('target',req,out=8192,work=65536)
        need(code==2 and state[768:832]==mark and word(state,8)==2,('target',code))
        d.facts(checked_name='verify')
        for label,raw,expected in [('verify',bound,0),('mismatch',bytes(32),11)]:
            code,out,state=d(label,raw,out=8192,work=65536,resume=True,patch=((0,q(1)),),denied=expected!=0)
            need(code==expected,(label,code))
            d.facts(same=expected==0)


def tests():
    cases=dict(fd_transfer_policy=descriptors,subprocess=process,job_supervisor=process,job_entry=entry,
               controller_install=controller,controller_probe=controller,worker_prepare=owner,
               artifact_publication_policy=publication,release_install_policy=releases,
               release_selection_policy=releases)
    return {BOOT+name+'.hepta':f for name,f in cases.items()}
