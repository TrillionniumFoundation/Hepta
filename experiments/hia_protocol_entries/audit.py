"""Restricted state-driven audit continuations. No descriptor action ever leaves memory."""
import json
from drive import BOOT,Driver,MIB,need,q,word,digest
from sql_cases import st
from tree import entry

NAME='mcp_request_audit_'
SESSION,FILES,RECORDS,ARCHIVE,LAYOUT,RETENTION,ROOT,SCAN,WRITE,RECOVERY=range(10)
LEASES,OPEN,RESPONSE,METADATA,INTENT,HISTORY,QUERY=range(10,17)
NAMES='session files records archive layout retention root scan write recovery leases open response metadata intent history archive_query'.split()
DRIVERS={}
F=65536
I=262144
A=F+4096
B=A+4096
C=B+4096
DIR=65536+131072+524288
STAMP=st(1,2,0,0o40700,2)
HOT=st(1,3,0,0o40700,2)
REG=st(1,4,0,0o100600,1)


class Sequence:
    def __init__(self,name,module,extra=(),*,depth=1,op=0,args=(),parent=(0,21),
                 phase=0,work=655360):
        self.work=work
        self.name=name
        self.module=module
        self.i=0
        self.phase=phase
        frame=F+4096*depth
        self.initial=((0,q(phase,0,module,1000,depth)),(128,q(6,7,8,9)),
                      (frame,q(*parent,op)),(frame+64,q(*args)))+extra
        self.initial=tuple((at,v) for at,v in self.initial if v)
        self.out=b''
        self.state=b''

    def step(self,phase,number=None,args=(),mask=0,*,to=None,result=None,patch=(),denied=False,ret=None):
        d=DRIVERS[self.module]
        label=f'{self.name}-{self.i}'
        overlay=self.initial if not self.i else ()
        if result is not None:
            overlay+=((8,q(result)),)
        overlay+=tuple(patch)
        status,out,state=d(label,b'',initial=self.state,saved=self.out,work=self.work,patch=overlay,denied=denied)
        target=to if to is not None else self.module
        need(word(state)==phase and word(state,16)==target,(label,'route',word(state),word(state,16)))
        if number is not None:
            need(status==1 and out[:64]==q(number,*args).ljust(56,b'\0')+q(mask),(label,status,out[:64]))
        else:
            need(status==6 and word(state,8)==0,(label,status,word(state,8)))
        if ret is not None:
            need(state[48:56]==q(ret),(label,'return',word(state,48)))
        d.facts(scenario=self.name,ordinal=self.i,source=self.module,phase=self.phase,target=target,
                next=phase,syscall=number,args=args,mask=mask,observation=result,depth=word(state,32),
                previous=digest(self.state) if self.i else None,result=ret)
        self.out,self.state=out,state
        self.module=target
        self.phase=phase
        self.i+=1
        return state


def history():
    # A previously opened root, a hot directory and a known expired cursor.
    args=((600000,STAMP),(I+32,q(6)),(I+80,q(7,4,64)),(I+128,b'b'*64+b'a'*64),(I+512,b'/tenant'))
    t=Sequence('history',HISTORY,args,depth=0)
    s=t.step
    s(0,to=OPEN)
    s(3)
    s(0,to=ROOT)
    w=s(1,257,(-100,B+1024,DIR+2097152),12)
    need(w[B+1024:B+1026]==b'/\0','root path')
    s(2,result=11)
    w=s(3,5,(11,B+512),12)
    need(w[B+1024:B+1031]==b'tenant\0','tenant path')
    s(4,257,(11,B+1024,DIR),12,result=0,patch=((B+512,STAMP),))
    s(5,3,(11,),result=12)
    s(2,result=0)
    s(7,5,(12,B+512),12)
    s(8,5,(6,B+656),12,result=0,patch=((B+512,STAMP),))
    s(9,3,(12,),result=0,patch=((B+656,STAMP),))
    s(4,to=OPEN,result=0,ret=6)
    w=s(0,to=FILES)
    need(w[A+1024:A+1038]==b'request-audit\0','hot name')
    s(1,258,(6,A+1024,448),12)
    s(3,result=-17)
    s(4,257,(6,A+1024,DIR),12)
    s(5,5,(7,B+512),12,result=7)
    w=s(5,to=OPEN,result=0,patch=((B+512,HOT),),ret=7)
    need(w[600144:600288]==HOT,'hot stamp')
    s(0,to=RETENTION)
    s(1,5,(7,B+512),12)
    s(0,to=SCAN,result=0,patch=((B+512,HOT),))
    s(1,257,(7,C+512,DIR),12)
    s(2,result=13)
    s(3,217,(13,3*MIB,65536),12)
    s(2,result=-4)
    s(3,217,(13,3*MIB,65536),12)
    s(8,3,(13,),result=0)
    s(2,to=RETENTION,result=0,ret=0)
    s(3)
    s(5)
    s(7,5,(7,B+656),12)
    s(7,to=OPEN,result=0,patch=((B+656,HOT),),ret=0)
    s(1,to=HISTORY,ret=0)
    w=s(0,to=RESPONSE,denied=True)
    need(word(w,96)==33,'unavailable cursor')
    s(1,3,(7,))
    w=s(2,result=0)
    need(w[136:144]==q(-1) and not word(w,376),'hot closed')


def publish():
    item=entry(3,1)[:256]
    name=item[:64]
    expected=json.dumps(dict(request_id=name.decode(),owner='b'*64,tool_name='hia_artifact',
                         state='completed',accepted_unix_ms=1003,elapsed_ms=None),separators=(',',':')).encode()
    t=Sequence('record',RECORDS,((278528,item),),args=(7,278528,278528,0),op=1,work=5*MIB+4096)
    s=t.step
    s(200)
    s(202)
    w=s(0,to=WRITE)
    need(w[5*MIB:5*MIB+len(expected)]==expected and word(w,B+96)==len(expected),
         ('record bytes',w[5*MIB:5*MIB+40]))
    need(w[A+1024:A+1094]==name+b'.json\0' and w[A+1152:A+1287]==b'.'+name+b'-'+name+b'.tmp\0','names')
    s(1,5,(7,B+512),12)
    s(2,257,(7,A+1152,1+64+128+131072+524288,384),12,result=0,patch=((B+512,HOT),))
    s(3,5,(14,B+512),12,result=14)
    s(4,result=0,patch=((B+512,REG),))
    emitted=b''
    for n in [-4,19,len(expected)-19]:
        at=5*MIB+len(emitted)
        w=s(5,1,(14,at,len(expected)-len(emitted)),12)
        if n>0:
            emitted+=w[at:at+n]
        s(4,result=n)
    need(emitted==expected,'short write')
    DRIVERS[WRITE].checks[-1]['facts']['rendered']=digest(emitted)
    s(6,74,(14,))
    s(7,3,(14,),result=0)
    s(8,265,(7,A+1152,7,A+1024),204,result=0)
    s(9,263,(7,A+1152),12,result=0)
    s(11,result=0)
    s(12,74,(7,))
    s(203,to=RECORDS,result=0,ret=0)
    s(21,to=SESSION,ret=0)


def bootstrap():
    t=Sequence('bootstrap',SESSION,depth=0)
    s=t.step
    w=s(1,107)
    need(w[524288:524288+2048]==bytes([255])*2048,'fd table')
    s(2,39,result=1000)
    s(3,110,result=2000)
    s(4,157,(1,9),result=1001)
    s(5,110,result=0)
    w=s(10,result=1001)
    need(word(w,24)==1000 and word(w,336)==2000 and word(w,264)==1001,'session identities')
    t=Sequence('parent',SESSION,((264,q(1001)),),phase=5,depth=0)
    t.step(9,60,(65,),result=2000,denied=True)
    # First ticket from the active set. Leave the rest for the coordinator.
    t=Sequence('ticket',LEASES,((256,q(19)),(7*MIB,q(1,2000))),work=7*MIB+32768)
    t.step(1)
    w=t.step(2,72,(19,5,A+512),48)
    need(word(w,A+520)==64,'ticket offset')


def archive():
    # The files module observes the absence of the initialization intent.
    t=Sequence('recovery',RECOVERY,op=0,args=(1,))
    s=t.step
    s(0,to=INTENT)
    w=s(0,to=FILES)
    label=b'.request-archive-v12-init.json\0'
    need(w[B+1024:B+1024+len(label)]==label,'intent label')
    s(100,257,(6,B+1024,524288+131072+2048),12)
    s(1,to=INTENT,result=-2,ret=-2)
    s(1,to=RECOVERY,ret=-2)
    s(0,to=ARCHIVE)
    s(1,5,(6,B+512),12)
    w=s(2,to=RECOVERY,patch=((B+512,STAMP),),result=0,ret=-1,denied=True)
    need(word(w,96)==7,'unbound stamp')
    s(21,to=SESSION,ret=-1,denied=True)
    t=Sequence('offline-layout',LAYOUT,op=1)
    s=t.step
    for step,at in enumerate((1024,1152,1280)):
        s(100+step,262,(6,A+at,A+512,256),60,result=-2 if step else None)
    s(21,to=SESSION,result=-2,ret=0)
    t=Sequence('metadata',METADATA,((600576,REG),),args=(12,1,600576,16000,0,17000))
    s=t.step
    s(1,5,(12,A+512),12)
    s(5,result=0,patch=((A+512,REG),))
    s(0,to=FILES)
    s(300,5,(12,B+512),12)
    s(301,result=0,patch=((B+512,REG),))
    s(302,17,(12,4*MIB,1),12)
    s(303,5,(12,B+656),12,result=0)
    s(304,262,(6,17000,B+800,256),60,result=0,patch=((B+656,REG),))
    s(6,to=METADATA,result=0,patch=((B+800,REG),),ret=0)
    s(21,to=SESSION,ret=0)
    for label,delta in (('budget',2),('expired',0)):
        t=Sequence(label,QUERY,((I+256,q(80+delta,0)),(A+392,q(0))),phase=900)
        w=t.step(980 if not delta else 0,to=QUERY if not delta else OPEN,result=0,
                 patch=((A+2048,q(80,0)),),denied=not delta)
        if not delta:
            need(word(w,96)==37,'deadline')


def run(d):
    first=not DRIVERS
    if first:
        for m,n in enumerate(NAMES):
            path=BOOT+NAME+n+'.hepta'
            target=d if d.path==path else Driver(path)
            target.helpers=[]
            target.loan_events=[]
            DRIVERS[m]=target
        for scenario in (history,publish,bootstrap,archive):
            scenario()
    else:
        target=DRIVERS[NAMES.index(d.path.split(NAME)[1][:-6])]
        need(target.path==d.path,'target')
        return target


def tests():
    return {BOOT+NAME+n+'.hepta':run for n in NAMES}
