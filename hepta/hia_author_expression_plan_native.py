"""Explicit developer native typed AST expression plan, never ordinary default."""
from __future__ import annotations
import ast,json
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_expression_plan_frame import frame,decode,OUTPUT
SOURCE=Path(__file__).with_name('hia_author_expression_plan.hepta')
SCHEMA='hepta.hia.author-expression-plan-native.v1'
SOURCE_SHA256='f70e8193880c9bdb6827722f852cb0cf026277785be68da284d7fa6770774cda'
CORE_SHA256='47f905669c6e90837b74ed1fa28d54aede9255aa88fcb4579e38bba6504c6153'
IMAGE_SHA256='d805a8e17d55fd541f7b0784f07b93996bfb22a3d42e42c3489f1082ae17daae'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-expression-plan.image.bin';INVALID=0xfffffffd
SELECTED_AST=(ast.BinOp,ast.Compare,ast.Call)
def _sha(raw):return sha256(raw).hexdigest()
def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):raise ValueError('exact author expression plan manifest SHA256 required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author expression plan manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    if type(value) is not dict or value!=expected or value['matching_current_cold'] is not False:raise ValueError('author expression plan manifest qualified tuple differs')
    if _sha(regular_bytes(SOURCE,1<<20))!=SOURCE_SHA256:raise ValueError('author expression plan package source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author expression plan executable differs')
    return raw,image
class AuthorExpressionImage:
    """One scoped owner, fixed raw transfer and actual native decisions. No hosted fallback."""
    def __init__(self,*,manifest,manifest_sha256):
        self.manifest=manifest;self.manifest_sha256=manifest_sha256;self._owner=None;self._used=False;self._completed=False;self._events=[]
    def __enter__(self):
        if self._used:raise ValueError('author expression plan owner cannot be reused')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256);self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:
            self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=_sha(self._raw)
        except BaseException:
            self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,traceback):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            if _admit(self.manifest,self.manifest_sha256)!=(self._raw,self._image):raise ValueError('author expression plan admission changed during execution')
            self._completed=True
    def plan(self,node,args,signatures,scope):
        if self._owner is None or type(scope) is not str or not scope:raise ValueError('author expression plan native scope required')
        packet=frame(node,args,signatures);status,out,w=_invoke(self._owner,self._image,packet,192,16)
        if status==INVALID:
            if out!=b'\xa5'*192 or w!=b'\x6b'*16:raise ValueError('author expression plan nontransactional refusal')
            raise ValueError('selected author expression plan native refusal')
        if status!=OUTPUT or out[OUTPUT:]!=b'\xa5'*8 or w!=b'\x6b'*16:raise ValueError('selected author expression plan extent differs')
        raw=out[:OUTPUT];result=decode(raw)
        if len(result[3])!=len(args):raise ValueError('author expression plan output arity differs')
        self._events.append({'scope':scope,'ast':ast.dump(node,include_attributes=True),'arg_ids_types':list(args),'frame_hex':packet.hex(),'receipt_hex':raw.hex(),'plan':result})
        return result
    def receipt(self):
        if not self._completed or self._owner is not None:raise ValueError('author expression plan receipt requires completed native owner')
        return {'schema':'hepta.hia.author-expression-plan.v1','status':'SCOPED_NATIVE_AUTHOR_EXPRESSION_PLAN','manifest_sha256':_sha(self._raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'actual_events':len(self._events),'actual_function_scopes':len(set(e['scope'] for e in self._events)),'events':self._events,'native_entry_observed':True,'hosted_opcode_cast_fallback':False,'matching_current_cold':False,'default_changed':False,'runtime_effect_execution':False}
def make_expression_author_builder(base,owner):
    """Pure mechanical plan relay; original BoolOp/statement/guard traversal unchanged."""
    class NativeExpressionBuilder(base):
        def expr(self,e):
            if isinstance(e,ast.BinOp):args=[self.expr(e.left),self.expr(e.right)]
            elif isinstance(e,ast.Compare):
                if len(e.ops)!=1 or len(e.comparators)!=1:raise ValueError('single original author comparison required')
                args=[self.expr(e.left),self.expr(e.comparators[0])]
            elif isinstance(e,ast.Call):
                if not isinstance(e.func,ast.Name) or e.keywords:raise ValueError('closed original author call syntax required')
                args=[self.expr(x) for x in e.args]
            else:return super().expr(e)
            op,t,post,casts=owner.plan(e,args,self.signatures,self.node.name)
            converted=[self.op('int.cast',[a],dest,mode='wrap') if dest is not None else a for a,dest in zip(args,casts)]
            attrs={'function':self.names[e.func.id]} if op=='call' else {}
            value=self.op(op,converted,t,**attrs)
            return self.op('int.cast',[value],post,mode='wrap') if post is not None else value
    return NativeExpressionBuilder
