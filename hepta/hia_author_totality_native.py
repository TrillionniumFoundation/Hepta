"""Explicit pure developer author AST totality plan; no default or admission."""
from __future__ import annotations
import ast, json, struct
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_totality_frame import frame,MAGIC
SOURCE=Path(__file__).with_name('hia_author_totality.hepta')
SCHEMA='hepta.hia.author-totality-native.v1'
SOURCE_SHA256='4414141615bdd5fdd721d132d5f9e79e8f74b54702b7a4fb608d62f041067685'
CORE_SHA256='8ef91939997253a64cd5ca51dd537fcf7902c2f84615eae6b325456c33d84e6c'
IMAGE_SHA256='6de78130630b745b6f1fa429f2b4d885f62506ec8b339dc722341cf0afe77753'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7'
IMAGE_NAME='native-author-totality.image.bin'
GUARD=bytes(range(32));INVALID=0xfffffffd

def _sha(raw):return sha256(raw).hexdigest()

def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):raise ValueError('exact author totality manifest SHA256 required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author totality manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    if type(value) is not dict or value!=expected or value['matching_current_cold'] is not False:raise ValueError('author totality manifest qualified tuple differs')
    if _sha(regular_bytes(SOURCE,1<<20))!=SOURCE_SHA256:raise ValueError('author totality package source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author totality executable differs')
    return raw,image

def _invoke(owner,image,packet,cap,workspace):
    import ctypes
    initial=(packet,b'\xa5'*cap,b'\x6b'*workspace);buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(b)+32 for b in buffers]
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author totality loaded bytes differ before entry')
    status=int(owner._entry(addr[0],len(packet),addr[1],cap,addr[2],workspace))
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author totality loaded bytes differ after entry')
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError('author totality buffer guard changed')
    source,out,work=(x[32:-32] for x in actual)
    if source!=packet:raise ValueError('author totality immutable input changed')
    return status,out,work

def plan_author_scalar_totality(module,*,manifest,manifest_sha256):
    """Explicit parsed author AST plan; not general arbitrary Python admission.

    Native owns expression, body/signature and call membership; the caller's
    authoring route must retain full Core verification after lowering. The
    parsed AST is retained and rechecked; no hosted totality fixed point.
    """
    packet,names,objects,binding,rows,refs=frame(module)
    before=ast.dump(module,include_attributes=False).encode();n,e,m,root=struct.unpack_from('<4Q',packet,8);size=32+n+m+1;work=n+m+1
    raw,image=_admit(manifest,manifest_sha256);owner=NativeHiaJsonImage(image,IMAGE_SHA256)
    try:
        owner._bind_manifest_source(SOURCE_SHA256);owner.admitted_manifest_sha256=_sha(raw)
        status,out,workspace=_invoke(owner,image,packet,size+17,work+24)
        if status==INVALID:
            if out!=b'\xa5'*(size+17) or workspace!=b'\x6b'*(work+24):raise ValueError('author totality nontransactional refusal')
            raise ValueError('selected author totality native refusal')
        if status!=size or out[size:]!=b'\xa5'*17 or workspace[work:]!=b'\x6b'*24:raise ValueError('selected author totality result geometry differs')
    finally:owner._mapping.close()
    actual=out[:size];magic,nn,mm,rounds=struct.unpack_from('<4Q',actual);flags=actual[32:32+n];members=actual[32+n:]
    if (magic,nn,mm)!=(MAGIC,n,m) or not 1<=rounds<=len(module.body)+1 or any(v not in (0,1,2,4,8,16) for v in flags) or any(v not in (0,1) for v in members) or members[0]!=0 or workspace[:work]!=flags+members:
        raise ValueError('author totality mask/round/workspace differs')
    total=frozenset(name for name,v in zip(names,members,strict=True) if v)
    if not total<={v.name for v in module.body if type(v) is ast.FunctionDef}:raise ValueError('author totality native membership outside top-level function domain')
    if ast.dump(module,include_attributes=False).encode()!=before or frame(module)[0]!=packet or _admit(manifest,manifest_sha256)!=(raw,image):raise ValueError('author totality admitted input changed')
    receipt={'schema':'hepta.hia.author-totality-plan.v1','status':'SCOPED_NATIVE_AUTHOR_TOTALITY','manifest_sha256':_sha(raw),'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'module_ast_sha256':_sha(before),'frame_sha256':_sha(packet),'frame_bytes':len(packet),'node_count':n,'child_refs':e,'identifier_count':m,'result_sha256':_sha(actual),'workspace_sha256':_sha(workspace),'native_return':status,'actual_membership':sorted(total),'actual_flags_counts':{str(k):flags.count(k) for k in (0,1,2,4,8,16)},'fixed_point_rounds':rounds,'native_entry_observed':True,'hosted_totality_recomputed':False,'matching_current_cold':False,'default_changed':False,'runtime_authority':False}
    # Binding values refer to this exact still-retained AST, not caller-chosen raw flags.
    return total,flags,binding,receipt
