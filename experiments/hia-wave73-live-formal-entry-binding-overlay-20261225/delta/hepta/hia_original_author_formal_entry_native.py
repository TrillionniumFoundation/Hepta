"""Private closed original compiler formal entry mode3; explicit developer route only."""
import ast,json,struct
from pathlib import Path
from hashlib import sha256
from collections import namedtuple
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from . import hia_original_author_signature_table_frame as sigwire
from . import hia_original_author_module_tape_frame as modwire

SOURCE='hia_original_author_formal_entry.hepta'
SOURCE_PIN='561b1e1f658322825e24611a7b73cd5c7ad349e18d484748b198fb4d4bc145cb'
CORE_PIN='25d3b317d525f2315380a87ee77786de26eba8bbcbccbd277bb46fd154056501'
IMAGE='native-original-author-formal-entry.image.bin'
IMAGE_PIN='a49b24240e6c82be362f2f9fb8bc4494c1d7c92293e673169af6dc833b5244bd'
IMAGE_BYTES=75507
COMPILER='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT='0c1fe84d5f274f3f18189fe3df3e7cfa04768f9e40c306609482a0737be28aa4'
TABLE_PIN='ac65d037d177f48b6abb992d0a968d2ca8f9512db51b321783257897052c90a8'
MODE0_PIN='9e3c3b29dbd6182d437b4dd85f337908bbbc97d716b0a08103ba661ffdaa8065'
PACKET_PIN='508182c66f7a3390fbc538ba505a0f8b853a9142419dac6ba0480b3842010b84'
OUT=274240;CAP=1048576;MAGIC=int.from_bytes(b'HIAFEN01','little')
TYPES=sigwire.TYPE_NAMES
Label=namedtuple('_NativeFormalEntryLabel','name')
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original formal entry: '+msg)
def _manifest():
    return {'schema':'hepta.hia.original-author-formal-entry.mode3','source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER,'historical_cold_sha256':COLD,'standalone_report_raw_sha256':REPORT,'matching_current_cold':False}
def _admit(path,digest):
    require(type(digest)is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(path);raw=regular_bytes(p,4096);require(sha(raw)==digest,'manifest digest differs')
    require(json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)==_manifest(),'fixed manifest tuple differs')
    require(sha(regular_bytes(Path(__file__).parent/SOURCE,CAP))==SOURCE_PIN,'fixed mode3 source differs')
    image=regular_bytes(p.parent/IMAGE,CAP)
    require(len(image)==IMAGE_BYTES and sha(image)==IMAGE_PIN,'fixed mode3 image differs')
    return raw,image
def frame(source,lex,header):
    p=sigwire.frame(source,lex,header)
    p=p[:16]+struct.pack('<Q',3)+p[24:]
    require(len(p)==200330 and sha(p)==PACKET_PIN,'complete original mode3 packet')
    return p
def _name(buf,n):
    require(type(n)is int and 1<=n<=64 and not any(buf[n:]),'native lexical name geometry')
    try:word=buf[:n].decode('ascii')
    except UnicodeError as e:raise ValueError('native original formal entry: lexical bytes')from e
    require(word.isidentifier(),'native lexical identifier')
    return word
def decode_row(raw,slot):
    require(type(raw)is bytes and len(raw)==OUT and type(slot)is int and 1<=slot<=126,'native row scope')
    require(struct.unpack_from('<8Q',raw)==(MAGIC,1,126,2176,128,400,0,0),'native output geometry')
    p=64+2176*(slot-1)
    k,nt,rt,ty,n,serial,ln,z,name=struct.unpack_from('<8Q64s',raw,p)
    require(k==slot and 1<=ty<=16 and 0<=n<=16 and serial==n and z==0,'native function row geometry')
    formals=[]
    for j in range(n):
        q=p+128+128*j
        idx,nn,tt,t,lo,hi,l,z,word=struct.unpack_from('<8Q64s',raw,q)
        require(idx==j and 0<=nn<tt<32495 and 1<=t<=16 and 0<=lo<hi<=109674 and hi-lo==l and z==0,'native formal row geometry')
        formals.append((idx,_name(word,l),TYPES[t-1],nn,tt,lo,hi))
    require(not any(raw[p+128+128*n:p+2176]) and len({x[1] for x in formals})==n,'native unused/local names')
    return (slot,_name(name,ln),TYPES[ty-1],nt,rt,serial,tuple(formals))
class _OriginalFormalEntry:
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest;self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False;self.origin=None;self.table=None;self.table_record=None
        self.bindings={};self.module=None;self.module_owner=None;self.typed=None;self.order=();self.mode0=None;self.order_raw=None
        self.entries=[];self.active=None
    def __enter__(self):
        require(not self.used,'one private invocation');self.used=True
        self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN)
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(self.active is None and len(self.entries)==len(self.order)==len(self.bindings)==126 and sum(len(x['actual_formals'])for x in self.entries)==400,'complete original entry inventory')
            require(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed pair changed')
            self.complete=True
    def capture(self,source,lex,header):
        require(self.owner is not None and self.origin is None and all(type(x)is bytes for x in (source,lex,header)),'fresh original raw header before AST materialization')
        p=frame(source,lex,header)
        status,out,w=_invoke(self.owner,self.image,p,OUT+17,16)
        if status==sigwire.FAIL:
            require(out==b'\xa5'*(OUT+17) and w==b'\x6b'*16,'transactional native formal refusal')
            raise ValueError('native original formal entry: fixed mode3 refused')
        require(status==OUT and out[status:]==b'\xa5'*17 and w==b'\x6b'*16,'native mode3 extent/guard/tail')
        table=out[:status];require(sha(table)==TABLE_PIN,'actual fixed original mode3 output')
        self.origin=(source,lex,header);self.table=table
        self.table_record={'packet_bytes':len(p),'packet_sha256':sha(p),'actual_output_hex':table.hex(),'actual_output_sha256':sha(table),'actual_full_output_sha256':sha(out),'actual_workspace_sha256':sha(w),'native_status':status,'output_capacity':len(out),'workspace_capacity':len(w),'native_before_formal_AST_materialization':True}
    def bind_function(self,slot,node,row):
        # Actual original parser constructs each object in native B1 row order.
        require(self.origin is not None and type(slot)is int and slot==len(self.bindings)+1 and 1<=slot<=126 and type(node)is ast.FunctionDef,'fresh native header row binding')
        require(type(row)is bytes and row==self.origin[2][64+384*(slot-1):64+384*slot] and all(node is not x[0]for x in self.bindings.values()),'exact unique original materializer object')
        self.bindings[slot]=(node,row)
    def bind_order(self,module,module_owner,typed):
        require(self.origin is not None and self.module is None and len(self.bindings)==126 and module_owner.bound_module is module and module_owner.origin is not None,'actual original module binding')
        require(all(a is b for a,b in zip(self.origin,module_owner.origin,strict=True)) and all(a is b for a,b in zip(self.origin,typed.origin,strict=True)),'same actual source/lexer/header identity')
        require(len(module_owner.passes)==2 and typed.table_witness and type(typed.table)is bytes and sha(typed.table)==MODE0_PIN,'actual module and native mode0 complete')
        raw=tuple(bytes.fromhex(x['module_raw_hex'])for x in module_owner.passes)
        require(raw[0]==raw[1],'two native module order outputs identical')
        order=tuple(slot for tag,slot,_,_ in modwire.decode(raw[0],0,0)if tag==7)
        require(order==tuple(range(1,127)) and len(module.body)==126 and all(self.bindings[i][0]is module.body[i-1]for i in order),'native function splice / strong parser object order')
        self.module,self.module_owner,self.typed=module,module_owner,typed;self.order=order;self.mode0=typed.table;self.order_raw=raw
    def _native_row(self,slot):
        require(type(self.table)is bytes and sha(self.table)==TABLE_PIN,'live native mode3 table changed')
        require(self.typed is not None and self.typed.table is self.mode0 and sha(self.mode0)==MODE0_PIN,'live native mode0 table changed')
        r=decode_row(self.table,slot)
        n=r[5];name=r[1].encode('ascii');types=[TYPES.index(f[2])+1 for f in r[6]]
        mode0=struct.unpack_from('<4Q64s16Q',self.mode0,64+224*(slot-1))
        require(mode0==(slot,len(name),n,TYPES.index(r[2])+1,name+bytes(64-len(name)),*types,*([0]*(16-n))),'same actual native mode0 formal type/order')
        return r
    def select(self,slot,node):
        # Only native order and exact parser object identity select the row,
        # never AST name, return or parameter metadata. Full pre-entry guards
        # must complete before any allocation, cache or active marker changes.
        require(self.owner is not None and self.active is None and self.module is not None and len(self.entries)<126,'active fresh next entry')
        require(type(self.order)is tuple and self.order==tuple(range(1,127)) and len(self.bindings)==126 and len(self.module.body)==126,'complete current native order / parser receiver')
        require(type(slot)is int and slot==self.order[len(self.entries)] and slot in self.bindings,'exact next native function slot')
        bound,row=self.bindings[slot]
        require(bound is node and self.module.body[slot-1] is node and type(row)is bytes and row==self.origin[2][64+384*(slot-1):64+384*slot],'current exact original parser row/object')
        require(self.module_owner.bound_module is self.module and type(self.module_owner.origin)is tuple and len(self.module_owner.origin)==3 and type(self.typed.origin)is tuple and len(self.typed.origin)==3 and all(a is b for a,b in zip(self.origin,self.module_owner.origin,strict=True)) and all(a is b for a,b in zip(self.origin,self.typed.origin,strict=True)),'same live module/source/headers')
        require(len(self.module_owner.passes)==2 and tuple(bytes.fromhex(x['module_raw_hex'])for x in self.module_owner.passes)==self.order_raw and tuple(i for tag,i,_,_ in modwire.decode(self.order_raw[0],0,0)if tag==7)==self.order,'actual native module order unchanged')
        r=self._native_row(slot)
        # Header token ordinal binding only, not selected lexical/type data.
        h=struct.unpack('<48Q',row)
        require((r[3],r[4],r[5])==(h[1],h[2],h[8]) and tuple((f[3],f[4])for f in r[6])==tuple(zip(h[16:16+2*h[8]:2],h[17:16+2*h[8]:2],strict=True)),'native formal row/header ordinal binding')
        return r
    def begin(self,slot,node):
        r=self.select(slot,node)
        self.active=(slot,node,r)
        return r
    def finish(self,b,node,native,values,params):
        slot,name,ret,nt,rt,n,formals=native
        require(self.active is not None and self.active[0]==slot and self.active[1] is node and self.active[2] is native,'one active native entry')
        require(b.serial==n and b.returns==ret and b.params==values and b.env=={f[1]:v for f,v in zip(formals,values,strict=True)} and list(b.env)==[f[1]for f in formals] and b.block=={'id':'b0','params':params,'ops':[]} and len(b.blocks)==1 and b.blocks[0] is b.block and not b.block_constants and not b.block_scalar_values,'exact native allocation/env/cache readback')
        # New binder's original AST/header witness ONLY after actual value
        # and param operations. Existing W69 module/mode0 witnesses retain
        # their original ordering and authority, not this entry selection.
        require(type(node)is ast.FunctionDef and node.name==name and type(node.returns)is ast.Name and node.returns.id==ret and len(node.args.args)==n,'independent original function name/return/arity')
        require(all(type(a)is ast.arg and type(a.annotation)is ast.Name and a.arg==f[1] and a.annotation.id==f[2]for a,f in zip(node.args.args,formals,strict=True)),'independent original AST formal fields')
        require(b.names[name]=='f'+str(slot-1) and b.signatures[name]==([f[2]for f in formals],ret),'independent old header signature')
        self.entries.append({'slot':slot,'native_function_name':name,'native_return_type':ret,'native_initial_serial':n,'actual_formals':[list(f)for f in formals],'actual_values':[list(v)for v in values],'actual_b0_params':params,'actual_ordered_env':[[k,list(v)]for k,v in b.env.items()],'actual_b0_id':b.block['id'],'actual_empty_caches':True,'actual_native_row_sha256':sha(self.table[64+2176*(slot-1):64+2176*slot]),'native_entry_before_old_AST_witness':True,'native_core_function':'f'+str(slot-1)})
        self.active=None
    def receipt(self):
        require(self.complete and self.owner is None,'completed native formal entry')
        return {'schema':'hepta.hia.original-author-formal-entry-live.v1','manifest_sha256':sha(self.raw),'source_sha256':SOURCE_PIN,'image_sha256':IMAGE_PIN,'standalone_report_raw_sha256':REPORT,'actual_mode3_table':self.table_record,'actual_native_mode0_sha256':sha(self.mode0),'actual_native_module_order_sha256':[sha(x)for x in self.order_raw],'actual_function_order':list(self.order),'actual_entries':self.entries,'actual_functions':len(self.entries),'actual_formals':sum(len(x['actual_formals'])for x in self.entries),'original_layout_allocation_retained':True,'independent_original_formal_AST_header_witness_retained':True,'original_hosted_entry_name_type_selection_remains':False,'other_hosted_AST_and_Builder_effect_materialization_remains':True,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
def make_native_formal_entry_builder(base,owner):
    class NativeFormalEntryBuilder(base):
        def __init__(self,node,names,signatures,total_calls=frozenset(),*,formal_slot):
            native=owner.begin(formal_slot,node)
            slot,name,ret,nt,rt,n,formals=native
            # The original layout value/param owner addresses function by
            # self.node.name. Before entry witness only native label exists;
            # original strong AST object is restored for unchanged effects.
            self.node,self.names,self.signatures=Label(name),names,signatures
            self.total_calls=frozenset(total_calls)
            self.block_constants={};self.block_scalar_values={}
            self.serial=0;self.blocks=[];self.env={};self.block=None
            self.returns=ret
            values=[]
            for idx,local,t,*_ in formals:
                v=self.value(t)
                require(v==('v'+str(idx),t) and self.serial==idx+1,'native layout entry value allocation exact')
                self.env[local]=v;values.append(v)
            self.params=values
            params=[]
            for v in values:
                p=self.param(v);require(p=={'name':v[0],'type':v[1]},'native layout entry param allocation exact');params.append(p)
            self.block={'id':'b0','params':params,'ops':[]};self.blocks.append(self.block)
            owner.finish(self,node,native,values,params)
            self.node=node
    return NativeFormalEntryBuilder
