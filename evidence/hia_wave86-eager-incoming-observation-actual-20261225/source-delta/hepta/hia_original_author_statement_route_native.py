"""Private closed original compiler statement traversal owner; explicit development only."""
import ast,json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_statement_action_frame import ACTIONS
from . import hia_original_author_module_tape_frame as modwire
MAGIC=int.from_bytes(b'HIASTI01','little');CAP=1048576;FAIL=0xfffffffd
SOURCE='hia_original_author_statement_route.hepta'
SOURCE_PIN='9b85cd9ec5b3981fb39de327b199ae02317b0814866f5f55447e4b15e4737c60'
CORE='471eefed59ca4e51c3c69965dee9338ce0d68741a3b35caebc436e6e68bc53d5'
IMAGE='native-original-author-statement-route.image.bin'
IMAGE_PIN='72e37f91f28454078aff88aa105828d568729f411f20242e40bd18dd46a4b005'
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT='5c0edfebc3add3cad0b678a6f6e7a4bc26d8deb25c8ef1ae7ad4fa35f5f1ddfa'
PINS=('42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71','66b7fe2a0f2947f85d86967208260360882a6a81c53f1f8756f453ca9dd2be5e','58b1918130c916d6dd5ddb94a00321865e2e61b90702f678820d0004e636876b')
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original statement route: '+msg)
def _manifest():
    return {'schema':'hepta.hia.original-author-statement-route.v1','source_sha256':SOURCE_PIN,'core_sha256':CORE,'image_path':IMAGE,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'standalone_report_raw_sha256':REPORT,'matching_current_cold':False}
def _admit(manifest,digest):
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==digest and json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)==_manifest(),'fixed manifest tuple/digest')
    require(sha(regular_bytes(Path(__file__).parent/SOURCE,CAP))==SOURCE_PIN,'fixed source')
    image=regular_bytes(p.parent/IMAGE,CAP);require(len(image)==135762 and sha(image)==IMAGE_PIN,'fixed image')
    return raw,image
def frame(slot,row,stmt,graphs,ah=b'',ar=b''):
    require(type(slot)is int and 1<=slot<=126 and all(type(x)is bytes for x in (row,stmt,ah,ar)) and len(row)==384 and 192<=len(stmt)<=65600 and type(graphs)is tuple and 1<=len(graphs)<=512,'fixed original packet geometry')
    require(all(type(x)is bytes and 320<=len(x)<=32832 for x in graphs) and len(ah)==len(ar) and len(ah)in(0,128),'raw graph/action extent')
    g=b''.join(graphs);p=struct.pack('<16Q',MAGIC,1,int(bool(ah)),slot,384,len(stmt),len(graphs),len(g),len(ah),len(ar),109674,0,0,0,0,0)+row+stmt+g+ah+ar
    require(len(p)<=CAP,'original cap')
    return p
def decode_top(raw,slot,n):
    require(type(raw)is bytes and len(raw)==64+128*n and 1<=n<=512,'native topology extent')
    magic,v,mode,k,count,tc,tf,stride=struct.unpack_from('<8Q',raw)
    require((magic,v,mode,k,count,stride)==(MAGIC,1,0,slot,n,128) and 1<=tc<=n and 1<=tf<=n,'native topology header')
    rows=tuple(struct.unpack_from('<16Q',raw,64+128*j)for j in range(n))
    for j,r in enumerate(rows,1):
        require(r[0]==j and 1<=r[1]<=6 and r[15]==0 and all(0<=r[k]<=n for k in (2,5,7,8,9,10,11,12,13,14)),'native topology row extent')
        if r[1]==6:require(not any(r[6:]),'Else pseudo not selected')
        else:require(1<=r[6]<=128 and r[7]>0 and 1<=r[8]<=r[9],'native root/sibling extent')
    return tc,tf,rows
def decode_action(raw,slot,i,mode):
    require(type(raw)is bytes and len(raw)==192,'native action output extent')
    z=struct.unpack('<24Q',raw)
    require(z[:6]==(MAGIC,1,1,slot,i,mode) and 1<=z[6]<=11 and not any(z[20:]),'native action coordinate')
    return z
class _OriginalStatementRoute:
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest;self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False;self.origin=None
        self.functions={};self.pending={};self.top={};self.top_records=[];self.records=[];self.module=None;self.module_owner=None;self.order=();self.order_raw=None
        self.binding=None;self.suites=[];self.suite_stack=[];self.active=[];self.seen=set();self.resumes=set()
    def __enter__(self):
        require(not self.used,'one explicit owner');self.used=True
        self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN)
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(len(self.top_records)==len(self.top)==len(self.functions)==126 and len(self.records)==2768 and len(self.seen)==2700 and len(self.resumes)==68 and not self.suite_stack and not self.active,'complete actual original traversal counts')
            observed={(x['slot'],x['parent'],x['branch'])for x in self.suites if x['count']}
            static={(slot,r[2],r[3]):r[0]for slot,v in self.top.items()for r in v[2]if r[1]!=6 and r[0]==r[7]}
            require(len(observed)==764 and len(static)==846 and observed<=set(static) and sum(r['native_action']==1 for r in self.records)==8,'complete observed/static suites/STOP counts')
            unused=set(static)-observed;arms={(r['slot'],r['statement'],1):r['native_action']for r in self.records if r['old_action_mode']==1 and r['native_action']in(5,6,7)}
            require(unused==set(arms) and [sum(a==k for a in arms.values())for k in (5,6,7)]==[43,31,8],'82 original unused special one-row suites')
            require(all(self.row(slot,static[slot,parent,branch])[9]==1 for slot,parent,branch in unused),'original unused suite extent')
            require(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed pair changed')
            self.complete=True
    def capture_source(self,source,lex,header):
        require(self.owner is not None and self.origin is None and all(type(x)is bytes for x in (source,lex,header)) and tuple(map(sha,(source,lex,header)))==PINS,'exact fresh native source/lexer/header')
        self.origin=(source,lex,header)
    def capture_statement_rows(self,slot,raw):
        require(self.origin is not None and type(slot)is int and slot==len(self.functions)+1 and not self.pending and type(raw)is bytes and len(raw)>=192,'one ordered actual statement frame')
        n=struct.unpack_from('<Q',raw,8)[0]
        require(1<=n<=512 and len(raw)==64+128*n,'actual B2a extent')
        row=self.origin[2][64+384*(slot-1):64+384*slot]
        self.pending={'slot':slot,'header':row,'raw':raw,'graphs':{},'stmt':{},'expr':{}}
    def capture_graph(self,slot,i,raw,statement,root,local,span):
        p=self.pending
        require(p and type(slot)is int and slot==p['slot'] and type(i)is int and 1<=i<=struct.unpack_from('<Q',p['raw'],8)[0] and i not in p['graphs'] and type(raw)is bytes,'one actual parser graph/statement object')
        cnt,rt=struct.unpack_from('<2Q',raw,8)
        require(1<=rt<=cnt<=128 and len(raw)==64+256*cnt and type(local)is dict and len(local)==cnt and set(local.values())==set(range(1,cnt+1)),'actual strong parser graph binding')
        expr={ordinal:span.objects[oid]for oid,ordinal in local.items()}
        require(expr[rt]is root and all(id(obj)==oid for oid,ordinal in local.items()for obj in (expr[ordinal],)),'actual original parser root identity')
        p['graphs'][i]=raw;p['stmt'][i]=statement;p['expr'][i]=expr
    def _call(self,p,cap):
        require(self.owner is not None,'active original native owner')
        status,out,w=_invoke(self.owner,self.image,p,cap,16)
        if status==FAIL:
            require(out==b'\xa5'*cap and w==b'\x6b'*16,'transactional route refusal')
            raise ValueError('native original statement route: fixed packet refused')
        require(0<=status<=cap and out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16,'actual native output/tail/workspace')
        raw=out[:status]
        return raw,{'packet_bytes':len(p),'packet_sha256':sha(p),'native_status':status,'actual_output_hex':raw.hex(),'actual_output_sha256':sha(raw),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'output_capacity':cap,'workspace_capacity':16}
    def finish_function(self,slot,node):
        p=self.pending;require(p and slot==p['slot'] and slot==len(self.functions)+1 and type(node)is ast.FunctionDef,'actual original function binding')
        n=struct.unpack_from('<Q',p['raw'],8)[0]
        ids=tuple(i for i in range(1,n+1)if struct.unpack_from('<Q',p['raw'],64+128*(i-1))[0]!=6)
        require(tuple(p['graphs'])==ids and tuple(p['stmt'])==ids and tuple(p['expr'])==ids,'actual native graph order')
        gs=tuple(p['graphs'][i]for i in ids);payload=frame(slot,p['header'],p['raw'],gs)
        raw,event=self._call(payload,64+128*n+17)
        top=decode_top(raw,slot,n)
        # Only original raw native rows witness selected numeric references;
        # never construct selected suite from host AST fields.
        require(all(top[2][i-1][6]==struct.unpack_from('<Q',p['graphs'][i],16)[0]for i in ids),'native topology parser root identity')
        self.functions[slot]={**p,'function':node,'graph_tuple':gs}
        self.top[slot]=top
        self.top_records.append({'slot':slot,**event});self.pending={}
    def bind_module(self,module,module_owner,binding):
        require(self.module is None and len(self.functions)==126 and module_owner.bound_module is module and len(module_owner.passes)==2,'complete actual module splices')
        require(all(a is b for a,b in zip(self.origin,module_owner.origin,strict=True)),'same current captured native source')
        raws=tuple(bytes.fromhex(x['module_raw_hex'])for x in module_owner.passes);require(raws[0]==raws[1],'two native module order outputs equal')
        order=tuple(i for tag,i,_,_ in modwire.decode(raws[0],0,0)if tag==7);require(order==tuple(range(1,127)),'exact native module function order')
        require(len(module.body)==126 and all(module.body[i-1]is self.functions[i]['function']for i in order),'strong parser function relay')
        # Existing HIAACT01 descriptor binder remains independent action
        # authority; compare its old strong mappings after native topology.
        for slot,p in self.functions.items():
            f=p['function'].name;require(binding.functions[f]==slot,'old action function witness')
            for i,s in p['stmt'].items():
                require(binding.stmt(f,i)is s,'old action statement witness')
                require(all(binding.expr(f,i,j)is e for j,e in p['expr'][i].items()),'old action graph object witness')
        self.module,self.module_owner,self.binding,self.order,self.order_raw=module,module_owner,binding,order,raws
    def row(self,slot,i):
        require(type(slot)is int and slot in self.top and type(i)is int and 1<=i<=len(self.top[slot][2]),'native topology coordinate')
        return self.top[slot][2][i-1]
    def expr(self,slot,i,j):
        require(type(j)is int and i in self.functions[slot]['expr'] and j in self.functions[slot]['expr'][i],'native expression coordinate')
        return self.functions[slot]['expr'][i][j]
    def root(self,slot,i,j):
        require(j==self.row(slot,i)[6] and j>0,'native selected statement root')
        return self.expr(slot,i,j)
    def _current_function(self,b,slot):
        require(self.owner is not None and self.module is not None and type(slot)is int and slot in self.functions,'live native function scope')
        require(self.functions[slot]['function']is b.node and self.module.body[slot-1]is b.node and self.module_owner.bound_module is self.module,'strong original current function')
        require(len(self.module_owner.passes)==2 and self.module_owner.origin is not None and all(a is b0 for a,b0 in zip(self.origin,self.module_owner.origin,strict=True)) and tuple(bytes.fromhex(x['module_raw_hex'])for x in self.module_owner.passes)==self.order_raw,'actual native module order and origin unchanged')
    def begin_suite(self,b,slot,parent,branch,first,count,witness):
        self._current_function(b,slot)
        require(type(parent)is int and type(branch)is int and type(first)is int and type(count)is int and 0<=count<=512,'native suite bounds')
        if parent==0:
            require(branch==0 and (count,first)==self.top[slot][:2] and not self.suite_stack and not self.active,'native top suite')
        else:
            require(self.active and self.active[-1]['slot']==slot and self.active[-1]['i']==parent and self.active[-1]['mode']==1,'active native statement suite parent')
            z=self.active[-1]['z']
            require((z[6]==8 and branch==1 and (first,count)==(z[9],z[10]))or(z[6]==9 and branch==3 and (first,count)==(z[9],z[10]))or(z[6]==8 and branch==2 and (first,count)==(z[11],z[12])),'actual native mode1 suite selection')
        nodes=[];ids=[];i=first
        while i:
            require(len(ids)<count,'bounded native sibling vector')
            r=self.row(slot,i)
            require(r[1]!=6 and r[2:4]==(parent,branch) and r[7]==first and r[8]==len(ids)+1 and r[9]==count,'actual native suite row')
            ids.append(i);nodes.append(self.functions[slot]['stmt'][i]);i=r[10]
        require(len(ids)==count and (first==0)==(count==0),'complete native suite vector')
        # Only after native-selected ordered object vector: old AST suite witness.
        require(type(witness)is list and len(witness)==len(nodes) and all(a is b0 for a,b0 in zip(witness,nodes,strict=True)),'independent old AST suite differs')
        rec={'slot':slot,'parent':parent,'branch':branch,'first':first,'count':count,'native_ids':ids,'visited':[],'cursor':first}
        self.suites.append(rec);self.suite_stack.append(rec)
        return rec
    def visit(self,b,slot,i,mode,action):
        self._current_function(b,slot)
        require(type(mode)is int and mode in (1,2) and action.binding is self.binding,'exact actual action owner/profile')
        require(type(i)is int and i in self.functions[slot]['stmt'],'current native statement object')
        s=self.functions[slot]['stmt'][i];key=(slot,i)
        if mode==1:
            require(self.suite_stack and self.suite_stack[-1]['slot']==slot and self.suite_stack[-1]['cursor']==i and key not in self.seen,'actual next native sibling before action')
        else:
            require(self.active and self.active[-1]['slot']==slot and self.active[-1]['i']==i and self.active[-1]['z'][6]==9 and self.active[-1]['suite']is self.suite_stack[-1] and key not in self.resumes,'actual native while resume before action')
        f=b.node.name
        require(action.binding.stmt_refs.get(id(s))==(f,i) and action.binding.stmt(f,i)is s,'current old action strong coordinate witness')
        before=len(action.records);old=action.plan(b,s,mode)
        require(len(action.records)==before+1,'one actual original HIAACT01 result')
        a=action.records[-1];ref=a['packet_parts'][0];ah=bytes.fromhex(action.parts[ref['sha256']]);ar=bytes.fromhex(a['actual_output_hex'])
        require(len(ah)==ref['bytes']==128 and sha(ah)==ref['sha256'] and len(ar)==128 and sha(ar)==a['actual_output_sha256'],'actual unchanged action raw header/result')
        q=self.functions[slot];p=frame(slot,q['header'],q['raw'],q['graph_tuple'],ah,ar)
        raw,event=self._call(p,209);z=decode_action(raw,slot,i,mode)
        require(z[6]==struct.unpack_from('<Q',ar,8)[0] and ACTIONS[z[6]]==old['action'],'native route versus actual old action witness')
        r=self.row(slot,i)
        require(z[13]==old['arm'] and z[15]==old['other'] and tuple(z[17:19])==tuple(old['guard_children']),'native arm/guard versus unchanged old action witness')
        for j,k in ((z[13],z[14]),(z[15],z[16])):
            require((j==k==0)or(j in q['stmt'] and k==self.row(slot,j)[6]),'actual native arm root geometry')
        if mode==1:
            a=z[6];require(z[19]==0,'no resume in ordinary action')
            expected=(r[11],r[12],r[13],r[14]) if a==8 else (r[11],r[12],0,0) if a==9 else (0,0,0,0)
            require(z[9:13]==expected,'actual native mode1 body/else topology')
            if a==5:
                require(z[13]>0 and z[15]==0 and all(j>0 and j in q['expr'][z[13]]for j in z[17:19]),'native selected guard children')
            else:require(not any(z[17:19]),'no guard child outside guard helper')
            if a in (6,7):require(z[13]>0 and (a!=7 or z[15]>0),'native selected eager arms')
            elif a!=5:require(not any(z[13:17]),'no direct arm outside existing special semantics')
            require((z[7:9]==(0,0))if z[6]==1 else z[7:9]==(r[6],r[10]),'native route root/next witness')
            self.seen.add(key);self.suite_stack[-1]['visited'].append(i)
            self.active.append({'slot':slot,'i':i,'mode':1,'z':z,'suite':self.suite_stack[-1]})
        else:
            require(z[6] in (10,11) and z[19]==z[6] and not any(z[7:19]),'native while resume witness')
            self.resumes.add(key)
        self.records.append({'slot':slot,'statement':i,'old_action_mode':mode,'native_action':z[6],'actual_old_action_header_sha256':sha(ah),'actual_old_action_output_sha256':sha(ar),**event})
        return z,old,s
    def finish_visit(self,slot,i,z):
        require(self.active and self.active[-1]['slot']==slot and self.active[-1]['i']==i and self.active[-1]['z']is z and self.active[-1]['suite']is self.suite_stack[-1],'actual native sibling completion')
        self.suite_stack[-1]['cursor']=z[8];self.active.pop()
    def finish_suite(self,rec):
        require(self.suite_stack and self.suite_stack[-1]is rec and rec['cursor']==0 and rec['visited']==rec['native_ids'],'complete original visited suite')
        self.suite_stack.pop()
    def receipt(self):
        require(self.complete and self.owner is None,'completed native statement route')
        return {'schema':'hepta.hia.original-author-statement-route-live.v1','manifest_sha256':sha(self.raw),'source_sha256':SOURCE_PIN,'image_sha256':IMAGE_PIN,'standalone_report_raw_sha256':REPORT,'actual_topologies':self.top_records,'actual_routes':self.records,'actual_suites':self.suites,'actual_native_module_order_sha256':[sha(x)for x in self.order_raw],'actual_original_visits':len(self.seen),'actual_original_resumes':len(self.resumes),'actual_static_topology_rows':sum(len(v[2])for v in self.top.values()),'actual_static_nonempty_suites':846,'actual_observed_nonempty_suites':764,'actual_unused_special_suites':82,'actual_native_selected_suite_and_root_order':True,'original_action_semantics_retained':True,'hosted_effect_materialization_retained':True,'full_parser_semantic_reauthentication':False,'default_changed':False,'matching_current_cold':False,'runtime_execution':False}


def make_statement_route_builder(base,owner,route,ret_relay=None,return_adapt=None):
    """Native numeric traversal only; original effects and independent AST witnesses retained."""
    class StatementRouteBuilder(base):
        def route_function(self,slot,witness):
            count,first,_=route.top[slot]
            self._route_suite(slot,0,0,first,count,witness)
        def _route_suite(self,slot,parent,branch,first,count,witness):
            rec=route.begin_suite(self,slot,parent,branch,first,count,witness)
            while rec['cursor']:
                i=rec['cursor'];z,plan,s=route.visit(self,slot,i,1,owner);a=z[6]
                if a==1:
                    route.finish_visit(slot,i,z);break
                root=route.root(slot,i,z[7])
                # Old AST root identity only after numeric native route output.
                require(root is (s.test if type(s) in (ast.If,ast.While) else s.value),'independent original statement root witness')
                def arm(j,k):
                    e=route.root(slot,j,k);require(e is owner.binding.stmt(self.node.name,j).value,'independent old direct arm root witness');return e
                if a==2:self.env[owner.binding.spelling(plan['target_token'])]=self.expr(root)
                elif a==3:self.expr(root)
                elif a==4:
                    if return_adapt is None:val=self.cast(self.expr(root),self.returns)
                    else:val=return_adapt(self,s,plan,self.expr(root),1,owner)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==5:
                    condition=self.expr(root);require(condition[1]=='bool','native guard condition type')
                    left,right=(route.expr(slot,z[13],j)for j in z[17:19])
                    require(all(a is b for a,b in zip((left,right),(owner.binding.expr(self.node.name,plan['arm'],j)for j in plan['guard_children']),strict=True)),'independent old guard child witness')
                    self.op('call',[condition,self.expr(left),self.expr(right)],'u64',function=self.names['guard_failure'])
                elif a==6:
                    target=owner.binding.spelling(plan['target_token']);condition=self.expr(root);before=self.env[target]
                    yes=self.expr(arm(z[13],z[14]));no=self.expr(arm(z[15],z[16])) if z[15] else before
                    require(yes[1]==no[1]==before[1],'native eager assignment exact type')
                    self.env[target]=self.op('select',[condition,yes,no],before[1])
                elif a==7:
                    condition=self.expr(root)
                    if return_adapt is None:
                        yes=self.cast(self.expr(arm(z[13],z[14])),self.returns);no=self.cast(self.expr(arm(z[15],z[16])),self.returns)
                    else:
                        yes=return_adapt(self,s,plan,self.expr(arm(z[13],z[14])),2,owner,condition)
                        no=return_adapt(self,s,plan,self.expr(arm(z[15],z[16])),3,owner,condition)
                    val=self.op('select',[condition,yes,no],self.returns)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==8:
                    cond=self.expr(root);base=dict(self.env);yes,ye=self.fresh(base);no,ne=self.fresh(base)
                    self.block['term']=self.branch_term(cond[0],yes,no,base)
                    self.block,self.env=yes,ye;self._route_suite(slot,i,1,z[9],z[10],s.body);yb,yend=self.block,dict(self.env)
                    self.block,self.env=no,ne;self._route_suite(slot,i,2,z[11],z[12],s.orelse);nb,nend=self.block,dict(self.env)
                    self._join_if_environment(yb,yend,nb,nend)
                elif a==9:
                    base=dict(self.env);keys=list(base);entry,ee=self.fresh(base);self.jump(entry,self.env,keys)
                    self.block,self.env=entry,ee;cond=self.expr(root);head=self.block;he=dict(self.env)
                    body,be=self.fresh(he);done,de=self.fresh(he);head['term']=self.branch_term(cond[0],body,done,he)
                    self.block,self.env=body,be;self._route_suite(slot,i,3,z[9],z[10],s.body)
                    resume,oldresume,actual_s=route.visit(self,slot,i,2,owner)
                    require(actual_s is s and ACTIONS[resume[19]]==oldresume['action'],'independent old native resume action')
                    if resume[19]==10:self.jump(entry,self.env,keys)
                    else:require(resume[19]==11,'unknown native while continuation')
                    self.block,self.env=done,de
                else:raise ValueError('unknown selected native statement route action')
                route.finish_visit(slot,i,z)
            route.finish_suite(rec)
    return StatementRouteBuilder


def _make_w83_statement_route_builder(base,owner,route,obs,ret_relay=None,return_adapt=None):
    """Native numeric traversal only; original effects and independent AST witnesses retained."""
    class StatementRouteBuilder(base):
        def route_function(self,slot,witness):
            count,first,_=route.top[slot]
            self._route_suite(slot,0,0,first,count,witness)
        def _route_suite(self,slot,parent,branch,first,count,witness):
            rec=route.begin_suite(self,slot,parent,branch,first,count,witness);obs.suite(rec)
            while rec['cursor']:
                i=rec['cursor'];z,plan,s=route.visit(self,slot,i,1,owner);a=z[6];obs.statement(slot,i,1,z,plan)
                if a==1:
                    route.finish_visit(slot,i,z);break
                root=route.root(slot,i,z[7])
                # Old AST root identity only after numeric native route output.
                require(root is (s.test if type(s) in (ast.If,ast.While) else s.value),'independent original statement root witness')
                def arm(j,k):
                    e=route.root(slot,j,k);require(e is owner.binding.stmt(self.node.name,j).value,'independent old direct arm root witness');return e
                if a==2:
                    _rhs=self.expr(root);_env=self.env;_key=owner.binding.spelling(plan['target_token'])
                    with obs.store_event(1,self,_env,_key,_rhs,target_token=plan['target_token']):
                        _env[_key]=_rhs
                elif a==3:self.expr(root)
                elif a==4:
                    if return_adapt is None:val=self.cast(self.expr(root),self.returns)
                    else:val=return_adapt(self,s,plan,self.expr(root),1,owner)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==5:
                    condition=self.expr(root);require(condition[1]=='bool','native guard condition type')
                    left,right=(route.expr(slot,z[13],j)for j in z[17:19])
                    require(all(a is b for a,b in zip((left,right),(owner.binding.expr(self.node.name,plan['arm'],j)for j in plan['guard_children']),strict=True)),'independent old guard child witness')
                    self.op('call',[condition,self.expr(left),self.expr(right)],'u64',function=self.names['guard_failure'])
                elif a==6:
                    target=owner.binding.spelling(plan['target_token']);condition=self.expr(root);before=self.env[target]
                    yes=self.expr(arm(z[13],z[14]));no=self.expr(arm(z[15],z[16])) if z[15] else before
                    require(yes[1]==no[1]==before[1],'native eager assignment exact type')
                    _rhs=self.op('select',[condition,yes,no],before[1]);_env=self.env
                    with obs.store_event(2,self,_env,target,_rhs,target_token=plan['target_token']):
                        _env[target]=_rhs
                elif a==7:
                    condition=self.expr(root)
                    if return_adapt is None:
                        yes=self.cast(self.expr(arm(z[13],z[14])),self.returns);no=self.cast(self.expr(arm(z[15],z[16])),self.returns)
                    else:
                        yes=return_adapt(self,s,plan,self.expr(arm(z[13],z[14])),2,owner,condition)
                        no=return_adapt(self,s,plan,self.expr(arm(z[15],z[16])),3,owner,condition)
                    val=self.op('select',[condition,yes,no],self.returns)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==8:
                    cond=self.expr(root);base=dict(self.env);yes,ye=self.fresh(base);no,ne=self.fresh(base)
                    self.block['term']=self.branch_term(cond[0],yes,no,base)
                    with obs.switch_event(3,self,yes,ye):
                        self.block,self.env=yes,ye
                    self._route_suite(slot,i,1,z[9],z[10],s.body);yb,yend=self.block,dict(self.env)
                    with obs.switch_event(4,self,no,ne):
                        self.block,self.env=no,ne
                    self._route_suite(slot,i,2,z[11],z[12],s.orelse);nb,nend=self.block,dict(self.env)
                    self._join_if_environment(yb,yend,nb,nend)
                elif a==9:
                    base=dict(self.env);keys=list(base);entry,ee=self.fresh(base);self.jump(entry,self.env,keys)
                    with obs.switch_event(5,self,entry,ee):
                        self.block,self.env=entry,ee
                    cond=self.expr(root);head=self.block;he=dict(self.env)
                    body,be=self.fresh(he);done,de=self.fresh(he);head['term']=self.branch_term(cond[0],body,done,he)
                    with obs.switch_event(6,self,body,be):
                        self.block,self.env=body,be
                    self._route_suite(slot,i,3,z[9],z[10],s.body)
                    resume,oldresume,actual_s=route.visit(self,slot,i,2,owner);obs.statement(slot,i,2,resume,oldresume)
                    require(actual_s is s and ACTIONS[resume[19]]==oldresume['action'],'independent old native resume action')
                    if resume[19]==10:self.jump(entry,self.env,keys)
                    else:require(resume[19]==11,'unknown native while continuation')
                    with obs.switch_event(7,self,done,de,resume=True):
                        self.block,self.env=done,de
                else:raise ValueError('unknown selected native statement route action')
                route.finish_visit(slot,i,z)
            route.finish_suite(rec)
    return StatementRouteBuilder


def _make_w86_statement_route_builder(base,owner,route,obs,eager,memo,operation,ret_relay=None,return_adapt=None):
    """Native numeric traversal only; original effects and independent AST witnesses retained."""
    class StatementRouteBuilder(base):
        def route_function(self,slot,witness):
            count,first,_=route.top[slot]
            self._route_suite(slot,0,0,first,count,witness)
        def _route_suite(self,slot,parent,branch,first,count,witness):
            rec=route.begin_suite(self,slot,parent,branch,first,count,witness);obs.suite(rec)
            while rec['cursor']:
                i=rec['cursor'];z,plan,s=route.visit(self,slot,i,1,owner);a=z[6];obs.statement(slot,i,1,z,plan)
                if a==1:
                    route.finish_visit(slot,i,z);break
                root=route.root(slot,i,z[7])
                # Old AST root identity only after numeric native route output.
                require(root is (s.test if type(s) in (ast.If,ast.While) else s.value),'independent original statement root witness')
                def arm(j,k):
                    e=route.root(slot,j,k);require(e is owner.binding.stmt(self.node.name,j).value,'independent old direct arm root witness');return e
                if a==2:
                    _rhs=self.expr(root);_env=self.env;_key=owner.binding.spelling(plan['target_token'])
                    with obs.store_event(1,self,_env,_key,_rhs,target_token=plan['target_token']):
                        _env[_key]=_rhs
                elif a==3:self.expr(root)
                elif a==4:
                    if return_adapt is None:val=self.cast(self.expr(root),self.returns)
                    else:val=return_adapt(self,s,plan,self.expr(root),1,owner)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==5:
                    condition=self.expr(root);require(condition[1]=='bool','native guard condition type')
                    left,right=(route.expr(slot,z[13],j)for j in z[17:19])
                    require(all(a is b for a,b in zip((left,right),(owner.binding.expr(self.node.name,plan['arm'],j)for j in plan['guard_children']),strict=True)),'independent old guard child witness')
                    self.op('call',[condition,self.expr(left),self.expr(right)],'u64',function=self.names['guard_failure'])
                elif a==6:
                    target=owner.binding.spelling(plan['target_token']);condition=self.expr(root)
                    _lookup_env=self.env;_lookup_block=self.block
                    eager.before_lookup(self,slot,i,z,plan,s,route,owner,obs,_lookup_env,_lookup_block,target,condition)
                    before=_lookup_env[target]
                    eager.lookup_returned(self,before)
                    yes=self.expr(arm(z[13],z[14]));no=self.expr(arm(z[15],z[16])) if z[15] else before
                    require(yes[1]==no[1]==before[1],'native eager assignment exact type')
                    _select_op=self.op;_select_args=[condition,yes,no];_select_type=before[1]
                    eager.before_select(self,route,memo,operation,_select_args,_select_type)
                    _rhs=_select_op('select',_select_args,_select_type)
                    eager.select_returned(self,memo,operation,_rhs)
                    _env=self.env
                    with obs.store_event(2,self,_env,target,_rhs,target_token=plan['target_token']):
                        _env[target]=_rhs
                    eager.mutation_returned(self,obs)
                elif a==7:
                    condition=self.expr(root)
                    if return_adapt is None:
                        yes=self.cast(self.expr(arm(z[13],z[14])),self.returns);no=self.cast(self.expr(arm(z[15],z[16])),self.returns)
                    else:
                        yes=return_adapt(self,s,plan,self.expr(arm(z[13],z[14])),2,owner,condition)
                        no=return_adapt(self,s,plan,self.expr(arm(z[15],z[16])),3,owner,condition)
                    val=self.op('select',[condition,yes,no],self.returns)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a==8:
                    cond=self.expr(root);base=dict(self.env);yes,ye=self.fresh(base);no,ne=self.fresh(base)
                    self.block['term']=self.branch_term(cond[0],yes,no,base)
                    with obs.switch_event(3,self,yes,ye):
                        self.block,self.env=yes,ye
                    self._route_suite(slot,i,1,z[9],z[10],s.body);yb,yend=self.block,dict(self.env)
                    with obs.switch_event(4,self,no,ne):
                        self.block,self.env=no,ne
                    self._route_suite(slot,i,2,z[11],z[12],s.orelse);nb,nend=self.block,dict(self.env)
                    self._join_if_environment(yb,yend,nb,nend)
                elif a==9:
                    base=dict(self.env);keys=list(base);entry,ee=self.fresh(base);self.jump(entry,self.env,keys)
                    with obs.switch_event(5,self,entry,ee):
                        self.block,self.env=entry,ee
                    cond=self.expr(root);head=self.block;he=dict(self.env)
                    body,be=self.fresh(he);done,de=self.fresh(he);head['term']=self.branch_term(cond[0],body,done,he)
                    with obs.switch_event(6,self,body,be):
                        self.block,self.env=body,be
                    self._route_suite(slot,i,3,z[9],z[10],s.body)
                    resume,oldresume,actual_s=route.visit(self,slot,i,2,owner);obs.statement(slot,i,2,resume,oldresume)
                    require(actual_s is s and ACTIONS[resume[19]]==oldresume['action'],'independent old native resume action')
                    if resume[19]==10:self.jump(entry,self.env,keys)
                    else:require(resume[19]==11,'unknown native while continuation')
                    with obs.switch_event(7,self,done,de,resume=True):
                        self.block,self.env=done,de
                else:raise ValueError('unknown selected native statement route action')
                route.finish_visit(slot,i,z)
            route.finish_suite(rec)
    return StatementRouteBuilder
