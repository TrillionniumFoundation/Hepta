"""Explicit original-author native statement action owner; no runtime execution/default."""
import ast,json,struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_statement_action_frame import structural,frame,receipt,require
from .hia_original_author_expression_frame import decode as expression_decode
SOURCE=Path(__file__).with_name('hia_author_statement_action.hepta')
SCHEMA='hepta.hia.original-author-statement-action-native.v1'
SOURCE_SHA256='ef3caae8944377799261ab5865a9e953293a96932dda362147fac21195637896'
CORE_SHA256='deed2d9aa6839af46d0bd379aa8168f41939f7dc02c3f5e9328204199b368d42'
IMAGE_SHA256='fce82d1894b5b9f905b80f667464bf300d74f1cfa10d39fb8baca385665b734d'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-statement-action.image.bin'
def sha(b):return sha256(b).hexdigest()
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact original author action manifest SHA256 required')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'original author action manifest SHA256 differs')
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    m=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    require(type(m) is dict and m==expected and m['matching_current_cold'] is False,'original author action tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'original author action source differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'original author action image differs')
    return raw,image

ST={ast.Assign:1,ast.Return:2,ast.Expr:3,ast.If:4,ast.While:5}
EX={ast.Name:1,ast.Constant:2,ast.BinOp:3,ast.Compare:4,ast.BoolOp:5,ast.Call:6}
def spans(n):return (n.lineno,n.col_offset,n.end_lineno,n.end_col_offset)

class DescriptorBinding:
    """Mechanically bind retained parser nodes to actual typed raw native descriptor coordinates."""
    def __init__(self,source,module,parse,lex,headers,flags,totality_bindings):
        require(sha(lex)==parse['lex_sha256'] and sha(headers)==parse['header_sha256'],'live statement native descriptor identity')
        self.source,self.lex,self.flags=source,lex,flags
        self.stmt_refs={};self.stmt_nodes={};self.expr_nodes={};self.functions={};self.structures={}
        def tspan(i,j):
            a=struct.unpack_from('<Q',lex,64+32*i+16)[0];b=struct.unpack_from('<Q',lex,64+32*j+16)[0];return (a&65535,(a>>16)&65535,(b>>32)&65535,b>>48)
        nr=iter(parse['expressions']);all_expr=0
        for fn_i,(fn,st) in enumerate(zip(module.body,parse['statements'],strict=True),1):
            h=struct.unpack_from('<48Q',headers,64+384*(fn_i-1))
            require(self.spelling(h[1])==fn.name and tspan(h[0],h[7])==spans(fn),'live function binding differs')
            self.functions[fn.name]=fn_i
            stmts={}
            for node in ast.walk(fn):
                if type(node) in ST:
                    key=(ST[type(node)],node.lineno,node.col_offset);require(key not in stmts,'duplicate statement span');stmts[key]=node
            raw=bytes.fromhex(st['actual_output_hex']);require(sha(raw)==st['actual_output_sha256'],'statement raw identity')
            n=struct.unpack_from('<Q',raw,8)[0];graphs={};roots={}
            for i in range(1,n+1):
                row=struct.unpack_from('<16Q',raw,64+128*(i-1));k,a,b=row[:3]
                if k==6:continue
                pos=tspan(a,b);node=stmts.pop((k,pos[0],pos[1]));require(type(node) in (ast.If,ast.While) or spans(node)==pos,'statement span differs')
                self.stmt_refs[id(node)]=(fn.name,i);self.stmt_nodes[(fn.name,i)]=node
                expr=node.test if type(node) in (ast.If,ast.While) else node.value
                rec=next(nr);require(rec['label']=='original:'+fn.name+':'+str(i),'expression graph binding differs')
                g=bytes.fromhex(rec['actual_output_hex']);require(sha(g)==rec['actual_output_sha256'],'expression graph identity')
                cnt,rt=struct.unpack_from('<2Q',g,8);ds=[expression_decode(g[p:p+256]) for p in range(64,len(g),256)];require(len(ds)==cnt and 1<=rt<=cnt,'expression graph bounds')
                by={}
                for e in ast.walk(expr):
                    if type(e) in EX:
                        key=(EX[type(e)],spans(e));require(key not in by,'duplicate expression span');by[key]=e
                for j,nd in enumerate(ds,1):
                    e=by.pop((nd['kind'],tspan(nd['start_token'],nd['end_token'])));self.expr_nodes[(fn.name,i,j)]=e
                    if j==rt:require(e is expr,'root expression binding differs');roots[(i,j)]=totality_bindings[id(e)]
                    all_expr+=1
                require(not by,'unbound expression descriptor');graphs[i]=rec
            require(not stmts,'unbound statement descriptor')
            self.structures[fn.name]=structural(source,lex,headers,raw,graphs,roots,flags)
        require(next(nr,None) is None and len(self.stmt_refs)==2782 and all_expr==15575 and len(self.functions)==126,'closed native statement/AST inventory')
    def spelling(self,i):
        _,span,_,_=struct.unpack_from('<4Q',self.lex,64+32*i);return self.source[span&0xffffffff:span>>32].decode('ascii')
    def stmt(self,f,i):return self.stmt_nodes[(f,i)]
    def expr(self,f,i,j):return self.expr_nodes[(f,i,j)]
    def packet(self,builder,statement,mode):
        f,i=self.stmt_refs[id(statement)];require(f==builder.node.name,'live statement function binding differs')
        return frame(self.structures[f],self.functions[f],i,'term' in builder.block,[(k,v) for k,v in builder.env.items()],mode)

class AuthorStatementActionImage:
    def __init__(self,*,manifest,manifest_sha256,descriptor_binding,queries):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self.binding=descriptor_binding;self.queries=queries
        self.records=[];self.parts={};self.complete=False
    def __enter__(self):
        self.raw,self.image=_admit(self.manifest,self.manifest_sha256);self.owner=NativeHiaJsonImage(self.image,IMAGE_SHA256)
        try:self.owner._bind_manifest_source(SOURCE_SHA256);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();raise
        return self
    def __exit__(self,kind,error,tb):
        self.owner._mapping.close()
        if kind is None:
            require(_admit(self.manifest,self.manifest_sha256)==(self.raw,self.image),'original author action admission changed');self.complete=True
    def _part(self,b):
        h=sha(b)
        if h in self.parts:require(self.parts[h]==b.hex(),'raw action packet part identity differs')
        else:self.parts[h]=b.hex()
        return {'sha256':h,'bytes':len(b)}
    def plan(self,builder,s,mode=1):
        p=self.binding.packet(builder,s,mode);status,out,w=_invoke(self.owner,self.image,p,145,16)
        require(status==128 and out[128:]==b'\xa5'*17 and w==b'\x6b'*16,'selected native action refusal or extent differs')
        raw=out[:128];v=receipt(raw);f,i=self.binding.stmt_refs[id(s)];require(v['statement']==i,'selected native statement coordinate differs')
        start=128;parts=[self._part(p[:start])]
        for b in self.binding.structures[f]:
            require(p[start:start+len(b)]==b,'selected raw action part differs');parts.append(self._part(p[start:start+len(b)]));start+=len(b)
        parts.append(self._part(p[start:]))
        for q,flag in v['queries']:
            require(1<=q<=len(self.binding.flags) and flag==int(self.binding.flags[q-1]==1),'selected native query flag differs')
            self.queries.append({'node':q,'expression_total':bool(flag)})
        self.records.append({'function':f,'statement':i,'mode':mode,'packet_parts':parts,'packet_sha256':sha(p),'actual_output_hex':raw.hex(),'actual_output_sha256':sha(raw),'action':v['action'],'native_queries':v['queries'],'input_and_guards_unchanged':True,'workspace_sha256':sha(w)})
        return v
    def receipt(self):
        require(self.complete,'action owner receipt requires terminal scope')
        return {'schema':'hepta.hia.original-author-statement-action.v1','manifest_sha256':sha(self.raw),'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_sha256':IMAGE_SHA256,'records':self.records,'actual_packet_parts_hex_by_sha256':self.parts,'native_statement_visits':sum(r['mode']==1 for r in self.records),'native_while_resume_visits':sum(r['mode']==2 for r in self.records),'native_direct_totality_queries':sum(len(r['native_queries']) for r in self.records),'hosted_action_fallback':False,'runtime_branch_execution':False,'default_changed':False,'matching_current_cold':False}

def make_statement_action_author_builder(base,owner,ret_relay=None,return_adapt=None):
    """Only selected native action labels choose original static effect materialization."""
    class ActionBuilder(base):
        def statements(self,statements):
            for s in statements:
                plan=owner.plan(self,s);a=plan['action'];f=self.node.name
                if a=='STOP':break
                if a=='ASSIGN':
                    self.env[owner.binding.spelling(plan['target_token'])]=self.expr(s.value)
                elif a=='EXPR':self.expr(s.value)
                elif a=='RETURN':
                    if return_adapt is None:val=self.cast(self.expr(s.value),self.returns)
                    else:val=return_adapt(self,s,plan,self.expr(s.value),1,owner)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a=='IF_GUARD_HELPER':
                    condition=self.expr(s.test);require(condition[1]=='bool','native guard condition type')
                    left,right=(owner.binding.expr(f,plan['arm'],j) for j in plan['guard_children'])
                    self.op('call',[condition,self.expr(left),self.expr(right)],'u64',function=self.names['guard_failure'])
                elif a=='IF_ASSIGN_SELECT':
                    target=owner.binding.spelling(plan['target_token']);condition=self.expr(s.test);before=self.env[target]
                    yes=self.expr(owner.binding.stmt(f,plan['arm']).value)
                    no=self.expr(owner.binding.stmt(f,plan['other']).value) if plan['other'] else before
                    require(yes[1]==no[1]==before[1],'native eager assignment exact type')
                    self.env[target]=self.op('select',[condition,yes,no],before[1])
                elif a=='IF_RETURN_SELECT':
                    condition=self.expr(s.test)
                    if return_adapt is None:
                        yes=self.cast(self.expr(owner.binding.stmt(f,plan['arm']).value),self.returns);no=self.cast(self.expr(owner.binding.stmt(f,plan['other']).value),self.returns)
                    else:
                        yes=return_adapt(self,s,plan,self.expr(owner.binding.stmt(f,plan['arm']).value),2,owner,condition)
                        no=return_adapt(self,s,plan,self.expr(owner.binding.stmt(f,plan['other']).value),3,owner,condition)
                    val=self.op('select',[condition,yes,no],self.returns)
                    if ret_relay is not None:ret_relay(self,s,plan,val)
                    self.block['term']={'op':'ret','values':[val[0]]}
                elif a=='IF_BRANCH':
                    cond=self.expr(s.test);base=dict(self.env);yes,ye=self.fresh(base);no,ne=self.fresh(base)
                    self.block['term']=self.branch_term(cond[0],yes,no,base)
                    self.block,self.env=yes,ye;self.statements(s.body);yb,yend=self.block,dict(self.env)
                    self.block,self.env=no,ne;self.statements(s.orelse);nb,nend=self.block,dict(self.env)
                    self._join_if_environment(yb,yend,nb,nend)
                elif a=='WHILE':
                    base=dict(self.env);keys=list(base);entry,ee=self.fresh(base);self.jump(entry,self.env,keys)
                    self.block,self.env=entry,ee;cond=self.expr(s.test);head=self.block;he=dict(self.env)
                    body,be=self.fresh(he);done,de=self.fresh(he);head['term']=self.branch_term(cond[0],body,done,he)
                    self.block,self.env=body,be;self.statements(s.body)
                    resume=owner.plan(self,s,2)['action']
                    if resume=='WHILE_BACKEDGE':self.jump(entry,self.env,keys)
                    else:require(resume=='WHILE_DONE','unknown native while continuation')
                    self.block,self.env=done,de
                else:raise ValueError('unknown selected native statement action')
    return ActionBuilder
