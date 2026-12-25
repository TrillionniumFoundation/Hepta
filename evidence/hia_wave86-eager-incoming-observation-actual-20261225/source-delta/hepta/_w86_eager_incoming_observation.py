"""Private qualification-only direct eager lookup observation. Never selects an operand."""
from contextvars import ContextVar
from contextlib import contextmanager
import os,json,struct,hashlib
from ._w83_four_observation import req,typed,hx
_ACTIVE=ContextVar('w86_eager_observer',default=None)
def active_observer():return _ACTIVE.get()
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
@contextmanager
def observation_scope(path):
    req(_ACTIVE.get() is None);o=Observer(path);t=_ACTIVE.set(o)
    try:
        yield o
        o.finish()
    except BaseException as exc:
        try:o.write({'kind':'refusal','event':o.event,'phase':o.phase,'exception_type':type(exc).__name__,'complete':False})
        except BaseException:pass
        raise
    finally:
        _ACTIVE.reset(t);o.file.close()
class Observer:
    def __init__(self,path):
        self.file=open(path,'xb');self.event=0;self.phase='idle';self.bytes=0;self.pending=None
        try:
            self.file.flush();os.fsync(self.file.fileno());fd=os.open(os.path.dirname(os.fspath(path)),os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        except BaseException:self.file.close();raise
    def write(self,x):
        b=pack(x);req(len(b)<=131072 and self.bytes+len(b)<=32*1024*1024)
        self.file.write(b);self.file.flush();os.fsync(self.file.fileno());self.bytes+=len(b)
    def current(self,b,env,block):
        req(type(env)is dict and len(env)<=64 and b.env is env and b.block is block and type(block)is dict)
        return {'block':block['id'],'serial':b.serial,'block_count':len(b.blocks),'operation_count':len(block['ops']),'rows':[[hx(k),*typed(v)]for k,v in env.items()]}
    def before_lookup(self,b,slot,i,z,plan,s,route,owner,obs,env,block,target,condition):
        req(self.phase=='idle' and self.pending is None and self.event<31 and z[6]==6 and z[15]==0)
        req(obs.builder is b and obs.slot==slot and route.active[-1]['z']is z and route.active[-1]['slot']==slot and route.active[-1]['i']==i and route.functions[slot]['stmt'][i]is s and route.functions[slot]['function']is b.node)
        rr=route.records[-1];ar=owner.records[-1];req((rr['slot'],rr['statement'],rr['native_action'])==(slot,i,6) and rr['actual_old_action_output_sha256']==ar['actual_output_sha256'])
        req(owner.binding.stmt_refs[id(s)]==(b.node.name,i))
        token=plan['target_token'];raw=owner.binding.lex[64+32*token:64+32*(token+1)];req(len(raw)==32 and token>0)
        _,span,_,_=struct.unpack('<4Q',raw);lo=span&0xffffffff;hi=span>>32;req(0<=lo<hi<=len(owner.binding.source))
        # This is the existing source token, not a second spelling lookup.
        self.event+=1;self.phase='lookup';self.pending=(b,env,block,route.active[-1],target)
        self.write({'kind':'lookup_current','event':self.event,'slot':slot,'statement':i,'function':b.node.name,'action':6,'route':rr,'old_action_output_hex':ar['actual_output_hex'],'old_action_output_sha256':ar['actual_output_sha256'],'old_action_header_sha256':ar['packet_parts'][0]['sha256'],'target_token':token,'raw_token_hex':raw.hex(),'source_sha256':sha(owner.binding.source),'lex_sha256':sha(owner.binding.lex),'source_span':[lo,hi],'source_token_hex':owner.binding.source[lo:hi].hex(),'target_hex':hx(target),'condition':typed(condition),'state':self.current(b,env,block)})
    def lookup_returned(self,b,value):
        b0,env,block,active,target=self.pending
        # Persist the actual typed result before its independent comparisons.
        self.write({'kind':'lookup_returned','event':self.event,'typed_value':typed(value),'state':self.current(b,env,block)})
        req(b is b0 and b.env is env and b.block is block);self.phase='after_lookup';self.pending=(b,env,block,active,target,value)
    def before_select(self,b,route,memo,operation,args,typ):
        b0,env,block,active,target,value=self.pending
        req(self.phase=='after_lookup' and b is b0 and route.active[-1]is active and len(args)==3 and args[2]is value)
        events=memo._events[b.node.name];self.phase='select';self.select_state=(b.block,len(b.block['ops']),len(events),len(operation.records),args,typ)
        self.write({'kind':'select_current','event':self.event,'function':b.node.name,'state':self.current(b,b.env,b.block),'args':[typed(x)for x in args],'type':typ,'memo_ordinal':len(events),'operation_ordinal':len(operation.records)})
    def select_returned(self,b,memo,operation,value):
        block,n,m,o,args,typ=self.select_state;events=memo._events[b.node.name]
        # Original self.op already returned once; no additional native call.
        # Capture available actual receipt/row even if a later shape check refuses.
        ev=events[m] if len(events)>m else None;oprec=operation.records[o] if len(operation.records)>o else None
        row=block['ops'][n] if len(block['ops'])>n else None
        self.write({'kind':'select_returned','event':self.event,'typed_value':typed(value),'state':self.current(b,b.env,b.block),'memo_event':ev,'operation_receipt':oprec,'raw_operation':row,'memo_event_delta':len(events)-m,'operation_event_delta':len(operation.records)-o,'block_operation_delta':len(block['ops'])-n})
        req(self.phase=='select' and b.block is block and len(events)==m+1 and len(operation.records)==o+1 and len(block['ops'])==n+1-ev['reuse'])
        self.phase='mutation';self.select_value=value
    def mutation_returned(self,b,obs):
        req(self.phase=='mutation' and b is self.pending[0])
        self.write({'kind':'mutation_returned','event':self.event,'w83_site2_seq':obs.seq,'typed_rhs':typed(self.select_value),'state':self.current(b,b.env,b.block)})
        self.pending=None;self.select_state=None;self.select_value=None;self.phase='idle'
    def finish(self):
        req(self.phase=='idle' and self.pending is None and self.event==31)
        self.write({'kind':'complete','events':31,'no_extra_semantic_calls':True,'new_owner_count':0})
