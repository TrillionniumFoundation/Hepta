"""One private fixed original closed author module neutral tape; explicit only."""
from pathlib import Path
from hashlib import sha256
from itertools import zip_longest
import json,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_original_author_source_native import SOURCE_SHA256,LEX_SHA256,HEADER_SHA256,_canonical_tokens
from . import hia_original_author_serializer_frame as sw
from . import hia_original_author_expression_frame as ex
from . import hia_original_author_statement_frame as st
from . import hia_original_author_module_tape_frame as wire
SOURCE=Path(__file__).with_name('hia_original_author_module_tape.hepta')
SCHEMA='hepta.hia.original-author-module-neutral-skeleton-tape.v1'
SOURCE_PIN='d8222d7af2f00620441a0e275db21acd5fc2b5d41a0fbcc2df1807565652f7d1'
CORE_PIN='fcdf9bfbb4528dd21d32c49d2846a3343f1a044ca0100d7281ae43a4c839c369'
IMAGE_PIN='b792aee29815a8188cb6f1d2310846414cdad120c708c3ff6cda267c5a45a8ed'
COMPILER_PIN='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_PIN='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT_PIN='6760745ce62f60d199c0f29c51d972dfd919b4280bc486a1ae90efc18e91498f'
IMAGE_NAME='native-original-author-module-tape.image.bin'
CAP=1048576;FAIL=0xfffffffd
def sha(b):return sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError('native original module tape: '+msg)
def _manifest():
    return {'schema':SCHEMA,'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE_NAME,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'matching_current_cold':False}
def _admit(manifest,digest):
    require(type(digest) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==digest,'manifest digest')
    actual=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    require(type(actual) is dict and actual==_manifest() and actual['matching_current_cold'] is False,'exact fixed manifest tuple')
    require(sha(regular_bytes(SOURCE,CAP))==SOURCE_PIN,'fixed package source')
    image=regular_bytes(p.parent/IMAGE_NAME,CAP);require(len(image)==228426 and sha(image)==IMAGE_PIN,'fixed image')
    return raw,image
class _OriginalModuleTape:
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest;self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False;self.origin=None;self.statements={};self.passes=[];self.bound_span=None;self.bound_module=None
    def __enter__(self):
        require(not self.used,'one fixed owner');self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN);self.used=True
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            require(self.origin is not None and len(self.statements)==126 and len(self.passes)==2,'complete original module tape inventory')
            require(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed pin changed')
            self.complete=True
    def capture_source(self,source,lex,header):
        require(self.owner is not None and self.origin is None and all(type(x)is bytes for x in (source,lex,header)),'one fresh original source descriptor capture')
        require((sha(source),sha(lex),sha(header))==(SOURCE_SHA256,LEX_SHA256,HEADER_SHA256) and (len(source),len(lex),len(header))==(109674,1039904,48448),'exact original source/header/lexer')
        self.origin=(source,lex,header)
    def observe_statement(self,slot,request,result):
        require(self.owner is not None and self.origin is not None and type(slot)is int and slot==len(self.statements)+1 and 1<=slot<=126 and all(type(x)is bytes for x in (request,result)),'fresh ordered original statement owner')
        source,lex,header=self.origin;m=struct.unpack_from('<48Q',header,64+384*(slot-1))
        first,last=m[4:6];require(m[0]<=first<=m[6]<=m[7]<last and last-m[0]+1<=2304,'bounded complete original lexical window through dedent')
        require(request==st.frame(lex[64+32*first:64+32*(last+1)],first,len(source)),'exact actual original statement request')
        require(len(result)>=64,'actual statement header')
        magic,n,tn,base,row,*z=struct.unpack_from('<8Q',result)
        require((magic,tn,base,row)==(st.MAGIC,last-first+1,first,128) and not any(z) and 1<=n<=512 and len(result)==64+128*n,'original statement result geometry')
        self.statements[slot]=(request,result)
    def _root_values(self,span):
        require(span.owner is not None and span.pending is None and len(span.tables)==len(span.records)==2782 and len(span.refs)==15575 and not span.events,'same invocation fresh actual span tables before Builder')
        source,lex,_=self.origin
        records={tuple(x['coordinate']):x for x in span.records}
        require(len(records)==2782 and set(records)==set(span.tables),'exact native span table coordinates')
        roots={}
        for coord,(decoded,result,rt,tape_sha) in span.tables.items():
            slot,i=coord;require(slot in self.statements,'native span slot')
            sr=self.statements[slot][1];n=struct.unpack_from('<Q',sr,8)[0]
            require(1<=i<=n,'native span statement row')
            r=struct.unpack_from('<16Q',sr,64+128*(i-1));x,y=r[3:5]
            require(1<=r[0]<=5 and 1<=x<=y and y-x<128,'actual expression bearing statement descriptor')
            request=ex.frame(lex[64+32*x:64+32*(y+1)],x,len(source));rec=records[coord]
            require(sha(request)==rec['actual_original_parser_request_sha256'] and sha(result)==rec['fresh_original_parser_result_sha256'] and rt==rec['root_ordinal'] and tape_sha==rec['actual_tape_sha256'],'fresh span request/result/output identity')
            m,nn,root,tn,base,size,stride,z=struct.unpack_from('<8Q',result)
            require((m,root,tn,base,size,stride,z)==(ex.MAGIC,rt,y-x+1,x,len(source),256,0) and 1<=rt<=nn<=128 and len(result)==64+256*nn,'native parser root geometry')
            tokens,spans=decoded;require(len(spans)==nn,'native span table size')
            lo,hi=spans[rt-1];require((lo,hi)==(2,len(tokens)-1),'actual native root value span')
            roots[coord]=(tokens,lo,hi)
        require(len(roots)==2782,'complete actual native root values');return roots
    def _entry(self,p,role,slot):
        require(self.owner is not None,'active fixed module owner')
        status,out,work=_invoke(self.owner,self.image,p,CAP,16)
        if status==FAIL:
            require(out==b'\xa5'*CAP and work==b'\x6b'*16,'nontransactional refusal')
            raise ValueError('native original module skeleton: selected refusal')
        require(64<=status<=CAP and out[status:]==b'\xa5'*(CAP-status) and work==b'\x6b'*16,'actual output/guard/tail/workspace extent')
        raw=out[:status];rows=wire.decode(raw,role,slot)
        receipt={'status':status,'input_sha256':sha(p),'full_output_sha256':sha(out),'workspace_sha256':sha(work),'cap':CAP,'workspace':16,'input_guards_tail_exact':True}
        return raw,rows,receipt
    def canonicalize(self,native,span,module,*,totality_projection=None):
        require(self.owner is not None and self.origin is not None and len(self.statements)==126 and len(self.passes)<2,'exact two original module canonical passes')
        if self.bound_span is None:self.bound_span=span;self.bound_module=module
        require(self.bound_span is span and self.bound_module is module,'same live original span and module identity')
        source,lex,header=self.origin;roots=self._root_values(span)
        raw,mrows,mrec=self._entry(wire.frame(0,header),0,0);functions={};records=[]
        for tag,slot,b,literal in mrows:
            if tag!=7:continue
            require(slot not in functions,'unique native module function splice')
            request,result=self.statements[slot];m=struct.unpack_from('<48Q',header,64+384*(slot-1));base,last=m[0],m[5]
            p=wire.frame(slot,header,result,base,lex[64+32*base:64+32*(last+1)],source)
            fraw,rows,receipt=self._entry(p,1,slot);functions[slot]=rows
            records.append({'slot':slot,'actual':receipt,'actual_raw_hex':fraw.hex()})
        wire.validate_refs(mrows,functions,roots)
        # Actual native literals/spans selected first; unchanged HIAJSN01
        # serializer consumes the stream, not the existing hosted AST.
        if totality_projection is not None:
            require(not self.passes,'explicit totality projection first module pass only')
            totality_projection.prepare(self,span,module,mrows,functions,roots)
            canonical,chunks=_canonical_tokens(native,wire.relay(mrows,functions,roots),chunk_observer=totality_projection.observe)
            totality_projection.seal()
        else:
            canonical,chunks=_canonical_tokens(native,wire.relay(mrows,functions,roots))
        # Independent old AST witness follows each actual selected output,
        # including original post-totality AST mutation check.
        missing=object()
        require(all(a is not missing and b is not missing and a==b for a,b in zip_longest(wire.relay(mrows,functions,roots),sw.neutral_ast_tokens(module),fillvalue=missing)),'independent original module neutral tape differs')
        require(len(canonical)==3703519 and len(chunks)==518 and sha(canonical)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6','exact original module canonical identity')
        self.passes.append({'pass_index':len(self.passes),'module_raw_hex':raw.hex(),'module_receipt':mrec,'functions':records,'canonical_sha256':sha(canonical),'canonical_bytes':len(canonical),'serializer_chunks':chunks,'independent_fresh_descriptor_AST_tape_exact':True})
        return canonical,chunks
    def receipt(self):
        require(self.complete and self.owner is None,'completed fixed module tape')
        source,lex,header=self.origin
        return {'schema':SCHEMA,'manifest_sha256':sha(self.raw),'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'actual_original_source_sha256':sha(source),'actual_original_lex_sha256':sha(lex),'actual_original_header_sha256':sha(header),'actual_original_statement_records':[{'slot':k,'request_sha256':sha(v[0]),'result_sha256':sha(v[1])}for k,v in self.statements.items()],'actual_native_module_passes':len(self.passes),'actual_native_function_splices_each':126,'actual_native_root_splices_each':2782,'passes':self.passes,'selected_module_neutral_tape_native':True,'original_independent_full_AST_module_witness_retained':True,'original_host_AST_semantic_builder_retained':True,'full_module_AST_materialization_removed':False,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
