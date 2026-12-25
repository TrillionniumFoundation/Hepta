"""Qualification-only closed four-owner W83 observer; no native invocation here."""
from __future__ import annotations
from contextvars import ContextVar
from contextlib import contextmanager
import json,os,hashlib,re,struct

ROW_CAP=131072; MODEL_CAP=115840; GLOBAL_CAP=256*1024*1024
MAX_EVENTS=17970; MAX_IDS=4*MAX_EVENTS+1024
TYPES=('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit')
_ACTIVE=ContextVar('w83_four_private_observer',default=None)
def req(x):
    if not x:raise ValueError('W83 bounded observation refusal')
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def num(v):
    req(type(v)is int and 0<=v<2**64);return v
def hx(v,n=64):
    req(type(v)is str and v.isascii() and len(v)<=n);return v.encode('ascii').hex()
def rawhex(v,n):
    req(type(v)is bytes and len(v)<=n);return v.hex()
def h64(v):
    req(type(v)is str and len(v)==64 and all(x in '0123456789abcdef' for x in v));return v
def label(v,p):
    h=hx(v,16);req(re.fullmatch(p+r'(0|[1-9][0-9]*)',v) is not None);return h,num(int(v[1:])+1)
def typed(v):
    req(type(v)is tuple and len(v)==2 and type(v[1])is str and v[1] in TYPES);h,n=label(v[0],'v');return [n,TYPES.index(v[1])+1,h]
def active_observer():return _ACTIVE.get()
@contextmanager
def observation_scope(path):
    req(_ACTIVE.get() is None);o=Observer(path);token=_ACTIVE.set(o)
    try:
        yield o
        o.finish()
    except BaseException:
        if not o.refused:
            try:o.refusal('scope_exception',o.pending)
            except BaseException:pass  # original failure/terminal remains authoritative
        raise
    finally:
        _ACTIVE.reset(token)
        o.file.close()

class Observer:
    def __init__(self,path):
        self.file=open(path,'xb')
        # Persist exclusive new ledger directory entry before any original
        # selected direct mutation can run. Later per-row file fsync unchanged.
        try:
            self.file.flush();os.fsync(self.file.fileno())
            fd=os.open(os.path.dirname(os.fspath(path)) or '.',os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        except BaseException:
            self.file.close();raise
        self.bytes=0;self.seq=0;self.events=0;self.pending=None
        self.ids={};self.objects=[];self.slot=0;self.builder=None;self.owners=None;self.suites={};self.statements={};self.resume=None
        self.fresh={};self.last_jump=None;self.join=None;self.join_count=0;self.open_count=0;self.closed_count=0;self.refused=False
    def reserve(self,n):req(self.bytes+(n+1)*ROW_CAP<=GLOBAL_CAP)
    def write(self,row,refusal=False):
        b=pack(row)+b'\n';req(len(b)<=MODEL_CAP and len(b)<=ROW_CAP and self.bytes+len(b)+(0 if refusal else ROW_CAP)<=GLOBAL_CAP)
        self.file.write(b);self.file.flush();os.fsync(self.file.fileno());self.bytes+=len(b)
    def refusal(self,phase,seq=None):
        # Original exception/stderr separate; numeric sequence and phase only.
        self.write({'k':'refusal','phase':phase,'seq':seq,'slot':self.slot,'actual_complete_terminal':False},True);self.refused=True
    def identity(self,v):
        x=id(v)
        if x not in self.ids:
            req(len(self.objects)<MAX_IDS);self.objects.append(v);self.ids[x]=len(self.objects)
        req(self.objects[self.ids[x]-1] is v);return self.ids[x]
    def rows(self,env):
        req(type(env)is dict and len(env)<=64)
        return [[hx(k),*typed(v)[:2],hx(k),typed(v)[2]] for k,v in env.items()]
    def snap(self,b,block,env):
        req(b is self.builder and type(block)is dict);h,n=label(block['id'],'b')
        return [self.identity(block),self.identity(env),h,n,num(b.serial),num(len(b.blocks)),self.rows(env)]
    def current(self,b):return self.snap(b,b.block,b.env)
    def bind_owners(self,layout,stmt,router,action,formal):
        req(self.owners is None and stmt.order==formal.order==tuple(range(1,127)))
        self.owners=(layout,stmt,router,action,formal)
    def open_function(self,b,slot):
        req(self.builder is None and slot==self.open_count+1 and self.owners is not None)
        _,st,rt,_,f=self.owners
        req(f.bindings[slot][0] is b.node and st.functions[slot]['function'] is b.node and not st.active and not rt.active)
        q=f.entries[-1];req(q['slot']==slot)
        self.builder=b;self.slot=slot;self.open_count+=1;self.reserve(1)
        self.write({'k':'open','slot':slot,'formal_row_sha256':h64(q['actual_native_row_sha256']),'formal_entry_sha256':sha(pack(q)),'state':self.current(b)})
    def close_function(self,b,slot):
        req(self.builder is b and self.slot==slot and self.pending is None and self.join is None)
        _,st,rt,_,_=self.owners;req(not st.active and not st.suite_stack and not rt.active)
        self.reserve(1);self.write({'k':'close','slot':slot,'state':self.current(b)})
        self.closed_count+=1;self.builder=None;self.slot=0;self.ids.clear();self.objects.clear();self.suites.clear();self.statements.clear();self.resume=None;self.fresh.clear();self.last_jump=None
    def suite(self,r):
        st=self.owners[1];req(st.suites[-1] is r and st.suite_stack[-1] is r and r['slot']==self.slot)
        k=id(r);req(k not in self.suites)
        self.suites[k]=(r,len(st.suites),num(r['parent']),num(r['branch']))
    def statement(self,slot,i,mode,z,plan):
        st=self.owners[1];a=self.owners[3];r=st.records[-1];old=a.records[-1]
        req(slot==self.slot and (r['slot'],r['statement'],r['old_action_mode'],r['native_action'])==(slot,i,mode,z[6]))
        req(old['statement']==i and old['mode']==mode and old['actual_output_sha256']==r['actual_old_action_output_sha256'])
        seq=len(st.records)
        if mode==1:
            active=st.active[-1];req(active['z']is z and active['i']==i and active['slot']==slot and active['mode']==1)
            k=id(active);req(k not in self.statements)
            self.statements[k]=(active,seq,i,z[6],num(plan['target_token']))
        else:
            req(mode==2 and st.active[-1]['i']==i and z[19]==z[6]);self.resume=(i,seq,z[19])
        self.reserve(1);self.write({'k':'statement_ref','slot':slot,'row':i,'mode':mode,'ordinal':seq,'native_action':z[6],'route_packet':h64(r['packet_sha256']),'route_output':h64(r['actual_output_sha256']),'old_header':h64(r['actual_old_action_header_sha256']),'old_output':h64(r['actual_old_action_output_sha256']),'target_token':num(plan['target_token'])})
    def ctx(self,b,visit=None,tail=0,join=False,resume=False,side=0):
        req(b is self.builder);_,st,router,_,_=self.owners;active=st.active[-1]
        a,ordinal,i,action,_=self.statements[id(active)];req(a is active and a['slot']==self.slot)
        suite=active['suite'];s,sord,parent,branch=self.suites[id(suite)];req(s is suite)
        if visit is not None: req(router.active and router.active[-1]==visit and router.records[visit]['native_kind']==5)
        else:req(not router.active)
        if resume:req(self.resume is not None and self.resume[0]==i)
        if join:req(self.join is not None)
        return [num(x) for x in (self.slot,i,ordinal,sord,parent,branch,action,0 if visit is None else visit+1,tail,self.join['id'] if join else 0,self.resume[1] if resume else 0,side)]
    @contextmanager
    def event(self,site,b,ctx,before,after,meta=(),returned_value=None):
        self.seq+=1;seq=self.seq
        try:
            req(self.pending is None and self.events<MAX_EVENTS and 1<=site<=17 and len(ctx)==12 and len(meta)<=16)
            self.reserve(2);s=before();req(type(s)is list and len(s)<=4);self.write({'k':'before','seq':seq,'slot':self.slot,'site':site,'ctx':ctx,'meta':list(meta),'snapshots':s});self.pending=seq
        except BaseException:
            self.refusal('before',seq);raise
        try:yield
        except BaseException:
            self.refusal('mutation_exception',seq);raise
        else:
            try:
                s=after();req(type(s)is list and len(s)<=4);v=None if returned_value is None else typed(returned_value())
                self.write({'k':'returned','seq':seq,'slot':self.slot,'site':site,'ctx':ctx,'snapshots':s,'value':v})
            except BaseException:
                self.refusal('terminal_geometry_or_io',seq);raise
            self.pending=None;self.events+=1
    def store_event(self,site,b,env,key,value,*,target_token=0,visit=None,tail=0):
        req(env is b.env);c=self.ctx(b,visit,tail);v=typed(value)
        if site in (1,2):
            active=self.owners[1].active[-1];req(self.statements[id(active)][4]==target_token)
        return self.event(site,b,c,lambda:[self.snap(b,b.block,env)],lambda:[self.snap(b,b.block,env)],(hx(key),*v,num(target_token)))
    def shadow_event(self,b,env,key,value,visit,tail):
        req(env is not b.env);c=self.ctx(b,visit,tail);v=typed(value)
        return self.event(8,b,c,lambda:[self.current(b),self.snap(b,b.block,env)],lambda:[self.current(b),self.snap(b,b.block,env)],(hx(key),*v))
    def pop_event(self,b,env,key,visit,tail,returned):
        req(env is b.env)
        return self.event(12,b,self.ctx(b,visit,tail),lambda:[self.snap(b,b.block,env)],lambda:[self.snap(b,b.block,env)],(hx(key),),returned)
    def switch_event(self,site,b,block,env,*,visit=None,tail=0,join=False,resume=False,side=0):
        c=self.ctx(b,visit,tail,join,resume,side)
        if site in (13,14,16):
            req(self.join is not None)
            side0=1 if site==13 else 2 if site==14 else side
            req(env is self.join['yes' if side0==1 else 'no']);link=0
        else:
            k=self.identity(env);rec=self.fresh[k];req(rec[0] is block and rec[1] is env);link=rec[2]
        return self.event(site,b,c,lambda:[self.current(b),self.snap(b,block,env)],lambda:[self.current(b)],(link,))
    def merge_event(self,b,yb,yes,nb,no,returned):
        req(self.join is not None and yes is self.join['yes'] and no is self.join['no'])
        return self.event(15,b,self.ctx(b,join=True),lambda:[self.current(b),self.snap(b,yb,yes),self.snap(b,nb,no)],lambda:[self.current(b),self.snap(b,b.block,returned())])
    def wrap_layout(self,cls,layout):
        # Local freshly generated class only. Existing original qualifier's
        # wrapper is already installed; invoke it EXACTLY once.
        fresh,jump=cls.fresh,cls.jump
        def f(b,env):
            self.reserve(1);before=self.current(b);e=[self.identity(env),self.rows(env)]
            block,out=fresh(b,env);self.layout_fresh(b,block,out,layout,before,e);return block,out
        def j(b,block,env,keys):
            self.reserve(1);before=self.current(b);e=[self.identity(env),self.rows(env)]
            result=jump(b,block,env,keys);self.layout_jump(b,block,env,keys,layout,before,e);return result
        cls.fresh=f;cls.jump=j
    def layout_ref(self,layout,b,op,raw):
        ev=layout._events[b.node.name][-1];req(ev['op']==op and ev['result_sha256']==sha(raw) and ev['return']==len(raw))
        return dict(event_index=len(layout._events[b.node.name]),frame_sha256=h64(ev['frame_sha256']),result_sha256=h64(ev['result_sha256']),workspace_sha256=h64(ev['workspace_sha256']),extent=num(ev['return']),reconstructed_output_hex=rawhex(raw,56+256*24),physical_buffer_captured=False)
    def layout_fresh(self,b,block,env,layout,before,edge_input):
        req(b is self.builder);self.reserve(1);raw=layout.collector.fresh[b.node.name][-1];r=self.layout_ref(layout,b,3,raw);state=self.snap(b,block,env);k=state[1];req(k not in self.fresh)
        self.fresh[k]=(block,env,r['event_index']);self.write({'k':'fresh','slot':self.slot,'target':state,'before':before,'input_env':edge_input,'layout':r})
    def layout_jump(self,b,block,env,keys,layout,before,edge_input):
        req(b is self.builder);self.reserve(1);source=label(b.block['id'],'b')[1];term=layout.collector.terms[(b.node.name,source)];req(term[0]=='jump')
        r=self.layout_ref(layout,b,4,term[1]);req(type(keys)in (list,tuple) and len(keys)<=64)
        req(self.current(b)==before and edge_input==[self.identity(env),self.rows(env)])
        self.last_jump=(b,block,env,r['event_index']);self.write({'k':'jump','slot':self.slot,'source':self.current(b),'before':before,'input_env':edge_input,'target_block_id':self.identity(block),'target_block_label':label(block['id'],'b')[0],'edge_env_id':self.identity(env),'edge_rows':self.rows(env),'keys':[hx(k) for k in keys],'layout':r})
    def join_before(self,yes,no,yl,nl,frame,binding,cap,work,manifest,source,image):
        req(self.join is None and type(binding)is tuple and len(binding)<=128 and type(yl)is bool and type(nl)is bool and cap==2097 and work==24)
        self.reserve(4);self.join_count+=1;j=self.join_count;self.join={'id':j,'yes':yes,'no':no}
        self.write({'k':'join_before','slot':self.slot,'join':j,'ctx':self.ctx(self.builder,join=True),'yes':[self.identity(yes),self.rows(yes)],'no':[self.identity(no),self.rows(no)],'live':[yl,nl],'frame':rawhex(frame,4144),'binding':[hx(x) for x in binding],'cap':cap,'workspace':work,'manifest':h64(manifest),'source':h64(source),'image':h64(image)})
    def join_returned(self,status,output,work):
        # Original _invoke internal image/guard/input/workspace checks already
        # returned. Capture precedes original outer status/padding/materialize.
        req(self.join is not None);self.write({'k':'join_returned','join':self.join['id'],'status':num(status),'output':rawhex(output,2097),'workspace':rawhex(work,24)})
    def join_exception(self):
        req(self.join is not None);self.write({'k':'join_unavailable','join':self.join['id'],'returned_buffers_available':False},True);self.refused=True
    def join_materialized(self,action,keys,receipt):
        req(self.join is not None and type(keys)is tuple and len(keys)<=128 and action in (0,1,2,3))
        fields=('manifest_sha256','source_sha256','image_sha256','compiler_sha256','frame_sha256','result_sha256','workspace_sha256')
        r={k:h64(receipt[k]) for k in fields};r.update(action=num(action),result_keys=num(receipt['result_keys']),yes_keys=num(receipt['yes_keys']),no_keys=num(receipt['no_keys']),opaque_identities=num(receipt['opaque_identities']))
        req(receipt['action']==action and len(keys)==r['result_keys']);self.join.update(action=action,keys=keys,receipt=receipt)
        self.write({'k':'join_materialized','join':self.join['id'],'action':action,'keys':[hx(k) for k in keys],'receipt':r})
    def join_edge(self,b,side):
        req(self.join is not None and self.last_jump is not None);x,block,env,i=self.last_jump
        req(x is b and env is self.join['yes' if side==1 else 'no']);self.reserve(1)
        self.write({'k':'join_edge','join':self.join['id'],'side':side,'layout_event_index':i,'edge_env_id':self.identity(env),'target_block_id':self.identity(block)})
    def make_join_builder(self,base,planner):
        from .hia_author_environment_join_frame import _w83_apply_plan
        obs=self
        class NativeJoinBuilder(base):
            def _join_if_environment(self,yb,yend,nb,nend):
                action,keys,receipt=planner(yend,nend,'term' not in yb,'term' not in nb)
                req(obs.join['receipt'] is receipt and obs.join['action']==action and obs.join['keys']is keys)
                _w83_apply_plan(self,yb,yend,nb,nend,action,keys,obs)
                obs.reserve(1);obs.write({'k':'join_complete','join':obs.join['id']});obs.join=None
        return NativeJoinBuilder
    def finish(self):
        req(self.builder is None and self.pending is None and self.join is None and self.open_count==self.closed_count==126)
        self.reserve(1);self.write({'k':'complete','events':self.events,'functions':self.closed_count,'joins':self.join_count,'layout_physical_capture':False})
