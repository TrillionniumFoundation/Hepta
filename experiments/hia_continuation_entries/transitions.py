"""Small object-free projections of the repository protocol witnesses."""
from hashlib import sha256
import json
import struct
from replay_states import need

NAMES=('candidate_budget','execution_budget','owned_lease_transition','retirement_state','slot_ledger',
       'agent_snapshot_json','worker_request')
CTX=b'ctx-'+b'1'*32
OWNER=b'a'*64


def candidate():
    from samples import Case,q
    state=[]
    outline=[(0,4096,0,CTX),(1,1,0,b''),(2,1,4095,CTX),(3,1,0,b''),(2,1,4096,CTX),(4,1,0,b'')]
    for i,((event,a,c,payload),action) in enumerate(zip(outline,[1,2,3,2,4,0],strict=True)):
        packet=b'HIACBRQ1'+q(event,i,a,0,c,11,17,31,37,len(payload),0)+payload
        def check(status,data,work):
            header=struct.unpack_from('<10Q',data)
            need(status==80+len(CTX) and data[:48]==b'HIACBRS1'+q(0,action,i+1,i+1,4096) and
                 data[80:status]==CTX,'candidate receipt')
            need(i<2 or header[6:8]==(4095,4096),'candidate count')
            state.append(work)
            return dict(event=event,sequence=i+1,action=action)
        yield Case('candidate-'+str(i),'attempt',packet,272,384,state[-1] if state else b'',272,384),check


def execution():
    from samples import Case,q
    state=[]
    def row(used,owner=b''):
        return (2,(1,int(bool(owner)),len(CTX),len(used),len(owner)),CTX+used+owner,0)
    steps=[
        (0,(1,5,1000000,len(CTX),len(OWNER)),CTX+OWNER,0),(1,(1,),b'',0),row(b'999999'),
        (3,(1,),b'',0),row(b'999999',OWNER),(4,(1,),b'',0),(5,(10,),b'',2000000),
        (6,(1,7),b'1234567',0),(5,(1,),b'',3000000),(6,(1,7),b'7654321',0),
        (10,(),b'',0),(1,(1,),b'',0),row(b'999999',OWNER),(3,(1,),b'',0),row(b'9888887'),(4,(1,),b'',0)]
    actions=[1,2,4,2,6,0,7,None,7,None,1,2,5,2,6,0]
    for i,((event,values,payload,now),action) in enumerate(zip(steps,actions,strict=True)):
        packet=b'HIAEBRQ1'+q(event,i,now,*values).ljust(88,b'\0')+q(11,17,31,37)+payload
        def check(status,data,work):
            header=struct.unpack_from('<16Q',data)
            need(data[:16]==b'HIAEBRS1'+q(0) and 128<=status<=len(data) and
                 header[3]==i+1 and (action is None or header[2]==action),('execution receipt',i,header))
            fields=[]
            pos=128
            for length in header[8:13]:
                fields.append(data[pos:pos+length])
                pos+=length
            need(pos==status,'receipt length')
            if i in (2,6,8):
                need(header[4]=={2:5,6:4,8:1}[i],'budget extent')
            if i in (5,15):
                need(header[5]==(7 if i==5 else 8),'budget phase')
            if i in (7,9,10):
                need(fields[3 if i==10 else 4]=={7:b'1234567',9:b'8888888',10:b'9888887'}[i],
                     'accumulated decimal cost')
            state.append(work)
            return dict(event=event,sequence=header[3],action=header[2],phase=header[5])
        yield Case('execute-'+str(i),'budget',packet,13312,13568,state[-1] if state else b'',13312,13568),check


def lease():
    from samples import Case,q
    def frame(owners=(),leases=(),calls=(),official=(),schema=1):
        groups=official,owners,leases,calls
        header=q(schema,*map(len,groups))
        body=b''
        for group in groups:
            for state,parent,link,binding,result in group:
                header+=q(state,parent,link,len(binding),len(result))
                body+=binding+result
        return header+body
    owner=(1,0,0,b'owner:example',b'')
    official=(1,0,0,b'ordinary-lease',b'')
    request=(1,1,1,b'lease:fixture',b'')
    pending=(1,1,0,b'call:fixture',b'')
    complete=(2,1,0,pending[3],b'confirmed')
    released=(2,1,1,request[3],b'released')
    chain=[frame(schema=0),frame((owner,)),frame((owner,),(request,),official=(official,)),
           frame((owner,),(request,),(pending,),(official,)),frame((owner,),(request,),(complete,),(official,)),
           frame((owner,),(released,),(complete,),(official,)),
           frame(((2,*owner[1:]),),(released,),(complete,),(official,)),
           frame(((3,*owner[1:]),),(released,),(complete,),(official,))]
    for op,old,new in zip((1,4,5,6,7,8,9),chain[:-1],chain[1:],strict=True):
        packet=b'HIAOWN01'+q(16+len(old))+old+new
        yield Case('lease-'+str(op),'lease',packet,8,0,a=8,expected=q(op),code=8),None


def slot():
    from samples import Case,q
    snapshot=(b'S9',b'S3',b'Sctx',b'Sartifact')
    for label,op,fields,flags,a,err,action,returned in [
        ('current',2,snapshot,1,7,0,1,snapshot),
        ('same',3,(b'S9',b'S3',b'S9',b'S3'),1,0,0,0,()),
        ('changed',3,(b'S9',b'S3',b'S8',b'S3'),1,0,3,0,())]:
        packet=(b'HIASLRQ1'+q(op,len(fields),flags,a,0,0,0,0,0,0,0,0,0,0,0,*map(len,fields))+b''.join(fields))
        reply=b'HIASLRS1'+q(err,action,len(returned),a,0,sum(map(len,returned)),op,*map(len,returned))+b''.join(returned)
        out=max(256,len(packet)+128)
        yield Case(label,'negative' if err else 'slot',packet,out,128,a=out,b=128,
                   expected=reply,code=len(reply)),None


def retirement():
    from samples import Case,q
    state=[]
    receipts=[]
    steps=[
        (0,None,(0,),{5:1,6:1}),
        (2,None,(1,7,9),{2:1,3:2}),(3,1,(0,),{2:3,4:0,5:0}),(4,1,(7,9,0o100400,7,9),{5:2}),
        (9,None,(0,7,9,0o100400),{2:3}),(10,4,(0,7,9),{7:2}),
        (20,None,(1,7,9,1,1,8,41),{}),(21,None,(),{2:7,4:3}),
        (22,7,(1,1),{5:2}),(22,7,(2,0),{5:2}),(23,7,(),{5:2}),
        (26,None,(),{}),(9,None,(0,7,9,0o100400),{}),(10,12,(0,7,9),{}),
        (24,13,None,{2:0,4:2}),(26,None,(),{}),(9,None,(1,),{}),(24,16,None,{2:8,4:1}),
        (8,None,(),{}),(6,None,(),{2:4,4:0}),(7,19,(0,),{5:0}),(6,None,(),{2:0}),
        (21,None,(),{2:0}),(1,None,(),{5:0})]
    for i,(event,prior,values,fields) in enumerate(steps):
        identity=0 if prior is None else receipts[prior][3]
        if values is None:
            values=(receipts[11 if i==14 else 15][3],)
        # The path is opaque input to a decision function. No descriptor is opened.
        suffix=b'/tmp/pin' if event in (0,20) else b''
        packet=b'HIARREQ1'+q(event,identity,73,*values).ljust(104,b'\0')+q(11,17)+suffix
        def check(status,data,work):
            header=struct.unpack('<8Q',data)
            need(status==64 and data[:8]==b'HIARRES1' and header[1]==0 and
                 all(header[k]==v for k,v in fields.items()),(event,i,header))
            receipts.append(header)
            state.append(work)
            return dict(event=event,action=header[2],phase=header[5],serial=header[3])
        yield Case('retire-'+str(i),'retire',packet,64,4608,state[-1] if state else b'',64,4608),check


def worker():
    from samples import Case,CATALOG,wire,q
    from hepta.hia_worker_request_native import buffer_sizes
    request=dict(schema='hia-agent-worker-request-v1',tool='hia_describe',
                 arguments={'section':'manifest'},profile_sha256='1'*64,catalog_sha256=CATALOG)
    expected=wire(request)
    for same in (True,False):
        req=dict(request,request_sha256=sha256(expected).hexdigest() if same else '0'*64)
        packet=json.dumps(req).encode()
        _,scratch=buffer_sizes(len(packet))
        state=bytearray(scratch)
        state[:16]=q(1,4300)
        state[scratch-16384+64:scratch-16384+128]=CATALOG.encode()
        yield Case('describe' if same else 'mismatch','worker' if same else 'negative',packet,8192,scratch,
                   bytes(state),8192,0,expected if same else None,len(expected) if same else 0xffffffe9),None


def cases(name):
    from samples import Case
    if name=='agent_snapshot_json':
        for label,data,answer in [('numeric',b'{"byte_length":8,"fill_byte":217}',b'\xd9'*8),
                                  ('bytes',b'{"bytes_hex":"41ff00"}',b'A\xff\0')]:
            yield Case(label,'snapshot-json',data,8192,8192,a=8192,expected=answer,code=len(answer)),None
    else:
        yield from dict(candidate_budget=candidate,execution_budget=execution,slot_ledger=slot,
                        retirement_state=retirement,owned_lease_transition=lease,worker_request=worker)[name]()
