"""Readback chains for the store. Every transport endpoint and observation is synthetic."""
from hashlib import sha256
from struct import pack
from drive import BOOT,Driver,need,q,word,digest
from bundle import store
from sql_cases import proposal,io,st

S=BOOT+'agent_store/'
FIELDS=('test-request','a'*64,'hia_artifact','running',None,'1234')
IDS=q(1000,0)
ANCHOR=b'HIAWAK01'+q(1,0,0,0,0,0,0,1,2)+sha256(b'').digest()+bytes(16)
DIR=st(3,5,0,0o40700,2)+q(65536)
CMD=b'HIATXC01'+q(1,1000,0,4)+b'case'
ZERO=bytes(32)


def current(d):
    # Terminal-only query result, containing the same anchor and an empty index.
    tail=bytes(96)+ANCHOR+b'HIAIXV01'+q(1,0,0)+bytes(136)
    query=b'HIAQRF01'+q(4,4,0,0,392,0,0)+tail
    updating=d.path.endswith('current_update.hepta')
    options=dict(out=320,work=4096)
    if updating:
        payload=b'HIAUPC01'+q(1,1,4,0,len(query),-1,0)+ANCHOR+query
        token=b'HIAUPCH1'
        result=b''
        sizes=[0]
    else:
        helper=Driver(S+'insert.hepta')
        insert,row=proposal(FIELDS)
        helper.expect('record',insert,b'HIAINR01'+q(1,6,4,0,len(row),0,6)+row,out=4096)
        current.row=helper.prior[0][64:64+len(row)]
        helper.facts(row=digest(current.row))
        d.helpers.append(helper.report())
        payload=b'HIAIPC02'+q(1,6,4,len(row),len(query),0,0)+ANCHOR+current.row+query
        token=b'HIAIPCH2'
        result=b'HIAICU02'+q(1,4,0,len(row),6,0,-1)+row
        sizes=[0,64,0,0,256,19,0,0,0,0]
    reconstructed=b''
    for i,n in enumerate(sizes+[8],1):
        pos=len(reconstructed)
        mode=3 if i>len(sizes) else int(n>0)
        body=bytes(8) if mode==3 else result[pos:pos+n]
        head=token+q(1,mode,i,pos,n,len(result),0)
        d.expect(str(i),payload,head+body,resume=i>1,**options)
        if mode==1:
            reconstructed+=d.prior[0][64:64+n]
        d.facts(mode=mode,sequence=i,body=digest(reconstructed),anchor=digest(ANCHOR))
    need(reconstructed==result,'query handoff')
    if not updating:
        helper=Driver(S+'unique.hepta')
        helper.expect('unique',reconstructed,b'HIAIUR01'+q(1,4,6,1,0,0,0),out=1024)
        d.helpers.append(helper.report())
    d.expect('truncated',payload[:-1],b'',code=16,denied=True,**options)


def assignments(d):
    row=current.row
    assignments.outputs=[]
    for key in (b'test-request',b'none'):
        result=b'done'
        raw=b'HIAUPB01'+q(1,1,0,2,3,88,4,3,92,len(key))+result+key
        packet=b'HIAUPW01'+q(1,1,len(row),len(raw),0,0,0)+row+raw
        target=b'HIAASG01'+q(1,1,len(row),2,0,0,0)+b'completed'.ljust(16,b'\0')+row
        start=len(target)+48
        encoded=target+q(3,start,4,3,start+4,len(key))+result+key
        d.expect(key.decode(),packet,encoded,out=2048)
        assignments.outputs.append(d.prior[0][:len(encoded)])
        d.facts(assignment=digest(assignments.outputs[-1]),row=digest(row))
    d.expect('truncated',packet[:-1],b'',code=16,denied=True,out=2048)


def apply(d):
    changed=proposal((*FIELDS[:3],'completed','done',FIELDS[-1]))[1]
    for i,packet in enumerate(assignments.outputs):
        row=current.row if i else changed
        expected=b'HIAUPL01'+q(1,int(not i),4,len(row))+row
        d.expect(str(i),packet,expected,out=2048)
        d.facts(match=not i,row=digest(d.prior[0][40:len(expected)]))


def floating(d):
    for i,number in enumerate((1.5,-2.25,12.5,0.0)):
        text=repr(number).encode()
        d.expect('parse'+str(i),text,pack('<d',number),out=64,work=8192,patch=((8184,q(3)),))
        actual=d.prior[0][:8]
        d.expect('format'+str(i),actual,text,out=128,work=16384,patch=((16376,q(4)),))
        d.facts(binary=digest(actual),roundtrip=digest(d.prior[0][:len(text)]))
    d.expect('bad-number',b'1e',b'',code=0xffffffff,denied=True,out=64,work=8192,patch=((8184,q(3)),))


class Steps:
    def __init__(self,d,start):
        self.d=d
        self.packet=start
        self.n=0

    def step(self,kind,fd,a=0,b=0,c=0,f=0,*,extra=b'',result=0,response=b'',denied=False):
        self.n+=1
        request=io(self.n,kind,fd,q(a,b,c,f)+extra)
        d=self.d
        d.expect(str(self.n),self.packet,request,resume=self.n>1,denied=denied,out=131072,work=196608)
        actual=d.prior[0][64:len(request)]
        d.facts(kind=kind,descriptor=fd,arguments=[a,b,c,f],payload=digest(actual),ordinal=self.n)
        self.packet=io(self.n,kind,result,response)
        return actual


def frontend(d):
    begin=Steps(d,CMD)
    frontend.command=begin.step(109,19,0,len(CMD),0,1,extra=CMD,result=-9)
    begin.step(9,74,denied=True)


def controller(d):
    s=Steps(d,frontend.command)
    for fd in [9,10,12,13,14,16,17,18,19]+list(range(21,35)):
        s.step(101,fd,result=-9)
    wire=b'HIAOPN01'+q(1,4,36)+b'caseHIASTO01'+q(1,4,0)+IDS
    controller.opener=s.step(109,0,0,len(wire),0,1,extra=wire)


def namespace(d):
    s=Steps(d,controller.opener)
    s.step(1,11,response=DIR)
    s.step(15,11,720896,14,0,5,extra=b'case\0')


def loader(d):
    s=Steps(d,store.wire+IDS)
    s.step(41,20,response=DIR)
    s.step(40,20,64,extra=b'module-0.bin'.ljust(64,b'\0'))


def artifact(d):
    label=b'a'*64
    s=Steps(d,b'HIAAGET1'+q(1)+IDS+label)
    s.step(1,36,response=DIR[:144])
    s.step(122,36,65,extra=label+b'\0',response=st(7,42,512,0o100400,1))
    s.step(121,36,65,extra=label+b'\0')


def binding(d):
    s=Steps(d,b'HIABCP01'+q(1)+IDS+q(0,64))
    s.step(22,35,response=st(7,41,64)+q(0,15))
    s.step(101,15,result=-9)


def collector(d):
    s=Steps(d,b'HIACOL01'+q(1)+IDS+q(1,0,0))
    s.step(22,12,response=st(7,41,96)+q(0,15))
    s.step(3,12,64,result=64,response=b'HIATXP01'+q(1,1,4,1,32,2,0))
    s.step(101,29,result=-9)
    s.step(101,32,result=-9)
    s.step(102,32)


def lookup(d):
    s=Steps(d,b'HIAQCP01'+q(1,0,5,1,0,0,0))
    s.step(22,15,response=st(7,41,60,uid=0)+q(0,15))
    s.step(3,15,32,result=32,response=b'HIAQPA01'+q(1,1,60))
    s.step(3,15,24,32,result=24,response=q(3,56,4))
    s.step(3,15,4,56,result=4,response=b'test')
    s.step(24,0)


def owner(d):
    s=Steps(d,b'HIACOB01'+q(4)+IDS+b'case')
    s.step(22,15,response=st(7,41,64)+q(0,15))
    s.step(110,15,40)


def view(d):
    s=Steps(d,b'HIAPVB01'+q(1)+IDS+ANCHOR)
    s.step(2,6)
    for fd,size in [(27,0),(28,128),(9,0)]:
        s.step(22,fd,response=st(7,fd,size)+q(0,15))
    s.step(9,73,denied=True)


def files(d):
    copy=d.path.endswith('copier.hepta')
    wire=b'HIACPY01'+q(1)+IDS+ANCHOR if copy else bytes(48)+ANCHOR+q(4,0)+IDS
    s=Steps(d,wire)
    if copy:
        s.step(2,6)
    s.step(1,3,response=st(7,41,0,0o100400,1)+q(0))
    s.step(1,4,response=st(7,41,0,0o100400,1)+q(0))
    s.step(9,73,denied=True)


def tests():
    entries=dict(current_insert_sequence=current,current_update=current,update_format=assignments,update_math=apply,
                 json_hub=floating,frontend=frontend,controller=controller,namespace_opener=namespace,loader=loader,
                 artifact_capture=artifact,binding_capture=binding,collector=collector,query_coprocessor=lookup,
                 owner=owner,view_builder=view,copier=files,current_and_cost_history=files)
    return {S+k+'.hepta':f for k,f in entries.items()}
