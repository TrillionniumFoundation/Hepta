"""Private explicit closed original compiler root neutral tape. No generic input route."""
import json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from . import hia_original_author_serializer_frame as sw
from . import hia_original_author_expression_frame as ex
from .hia_original_author_source_native import SOURCE_SHA256
SOURCE=Path(__file__).with_name('hia_original_author_root_tape.hepta')
SCHEMA='hepta.hia.original-author-root-neutral-tape.v1'
SOURCE_PIN='e327678a36e6a8bf92a974714b971d0e5feb974b9f6d352771d735edf4fe11dd'
CORE_PIN='e71cae514a7efe06b6b78d049958605880628ddf6a1738a162fe13eab95f972d'
IMAGE_PIN='f6ff725d76aae458ecbd62ee7f4e5890d8b3fa276f7fb37c58e368600cfc5989'
COMPILER_PIN='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_PIN='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT_PIN='7e79cc9e6952c08791ff5c6883357ec92bff21ee868188981d4bc9bdaf13b9d9'
IMAGE_NAME='native-original-author-root-tape.image.bin'
CAP=1048576
MAGIC=int.from_bytes(b'HIAEXT01','little')
def _sha(b):return sha256(b).hexdigest()
def _need(ok,message):
    if not ok:raise ValueError('native original root tape: '+message)
def _manifest():
    return {'schema':SCHEMA,'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE_NAME,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'matching_current_cold':False}
def _admit(manifest,digest):
    _need(type(digest) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096)
    _need(_sha(raw)==digest,'manifest digest')
    actual=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    _need(type(actual) is dict and actual==_manifest() and actual['matching_current_cold'] is False,'exact fixed manifest tuple')
    _need(_sha(regular_bytes(SOURCE,CAP))==SOURCE_PIN,'fixed package source')
    image=regular_bytes(p.parent/IMAGE_NAME,CAP)
    _need(len(image)==202129 and _sha(image)==IMAGE_PIN,'exact fixed native image')
    return raw,image
def _word(b,p):return struct.unpack_from('<Q',b,p)[0]
def _packet(request,result,source):
    # Private framing only: actual parser request/result already checked by
    # the original parse root. No field names, operator tags, expected bytes,
    # target dispatch or previous corpus are consulted.
    _need(type(request) is bytes and type(result) is bytes and type(source) is bytes and 96<=len(request)<=4160 and 320<=len(result)<=32832,'original parser packet geometry')
    tn=_word(request,8);n=_word(result,8);rt=_word(result,16)
    _need(_word(request,0)==_word(result,0)==ex.MAGIC and 1<=tn<=128 and len(request)==64+32*tn and 1<=rt<=n<=128 and len(result)==64+256*n,'original bounded parser shape')
    start=_word(request,72)&0xffffffff;end=_word(request,64+32*(tn-1)+8)>>32
    _need(0<=start<end<=len(source),'original lexical source slice')
    p=struct.pack('<8Q',MAGIC,1,len(request),len(result),start,end-start,0,0)+request+result+source[start:end]
    _need(len(p)<=CAP,'fixed frame capacity')
    return p,n,rt
def _tokens(raw,n,rt):
    _need(type(raw) is bytes and 64<=len(raw)<=CAP,'actual tape extent')
    magic,version,nn,root,count,length,z,z1=struct.unpack_from('<8Q',raw)
    _need((magic,version,nn,root,z,z1)==(MAGIC,1,n,rt,0,0) and length==len(raw)-64 and 1<=count<=length//24,'actual tape header')
    rows=[];p=64
    for _ in range(count):
        _need(p+24<=len(raw),'actual token header extent')
        tag,a,b=struct.unpack_from('<3Q',raw,p)
        if tag in (sw.START,sw.END):_need(a==b==0,'actual marker fields')
        elif tag==sw.TEXT:_need(a<=sw.MAX_STRING and b==0,'actual text extent')
        elif tag==sw.INTEGER_STRING:_need(a in (0,1) and (a==0 or b!=0),'actual integer encoding')
        elif tag==sw.BOOLEAN_NUMBER:_need(a==0 and b in (0,1),'actual boolean encoding')
        else:raise ValueError('native original root tape: unknown neutral token kind')
        size=24+(a if tag==sw.TEXT else 0)
        _need(p+size<=len(raw),'actual token extent')
        rows.append(raw[p:p+size]);p+=size
    _need(p==len(raw),'actual token tail')
    return tuple(rows)
class _OriginalRootTape:
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest
        self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False;self.records=[];self.pending=None;self.pending_tokens=None
    def __enter__(self):
        _need(not self.used,'fixed owner already used')
        self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN);self.used=True
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=_sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        self.owner._mapping.close();self.owner=None
        if kind is None:
            _need(self.pending is None and self.pending_tokens is None and len(self.records)==2782 and sum(r['actual_native_nodes'] for r in self.records)==15575,'complete original root tape inventory')
            _need(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed manifest changed during selected invocation')
            self.complete=True
    def from_parser(self,source,request,result,label):
        _need(self.owner is not None and self.pending is None and self.pending_tokens is None and len(self.records)<2782 and _sha(source)==SOURCE_SHA256,'live exact original source/root only')
        packet,n,rt=_packet(request,result,source)
        status,out,work=_invoke(self.owner,self.image,packet,CAP,16)
        if status==0xfffffffd:
            _need(out==b'\xa5'*CAP and work==b'\x6b'*16,'native refusal changed caller buffers')
            raise ValueError('native original root tape: fixed selected refusal')
        _need(64<=status<=CAP and out[status:]==b'\xa5'*(CAP-status) and work==b'\x6b'*16,'native extent or exact output tail differs')
        raw=out[:status];tokens=_tokens(raw,n,rt)
        self.pending={'label':label,'ordinal':len(self.records),'actual_native_nodes':n,'actual_original_parser_request_sha256':_sha(request),'fresh_original_parser_result_sha256':_sha(result),'actual_tape_frame_sha256':_sha(packet),'actual_tape_bytes':len(raw),'actual_tape_sha256':_sha(raw),'actual_tape_hex':raw.hex(),'actual_token_count':len(tokens),'actual_full_output_sha256':_sha(out),'actual_workspace_sha256':_sha(work),'guards_input_workspace_tail_exact':True,'output_capacity':CAP,'workspace_capacity':16,'status':status}
        self.pending_tokens=tokens
        return tokens
    def witness(self,tokens,node,canon,serializer_chunks):
        _need(self.owner is not None and self.pending is not None and tokens is self.pending_tokens,'live exact root result required')
        # This independent old AST tape follows selected native serialization.
        # Its bytes are compared only, never selected or returned.
        _need(tokens==tuple(sw.neutral_ast_tokens(node)),'independent original AST token witness differs')
        self.pending.update(independent_old_neutral_tape_exact=True,actual_serializer_canonical_bytes=len(canon),actual_serializer_canonical_sha256=_sha(canon),actual_serializer_chunks=serializer_chunks)
        self.records.append(self.pending);self.pending=None;self.pending_tokens=None
    def receipt(self):
        _need(self.complete and self.owner is None,'completed fixed root owner required')
        return {'schema':SCHEMA,'manifest_sha256':_sha(self.raw),'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'actual_original_expression_count':len(self.records),'actual_native_expression_node_count':sum(r['actual_native_nodes'] for r in self.records),'actual_original_function_count':len({r['label'].split(':')[1] for r in self.records}),'actual_rows':self.records,'actual_native_tape_and_unchanged_serializer_selected':True,'independent_old_AST_relay_retained':True,'full_module_AST_materialization_removed':False,'later_expression_event_tape_selected':False,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
