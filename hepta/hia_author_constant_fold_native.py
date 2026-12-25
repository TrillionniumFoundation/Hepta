"""Explicit fixed developer-native author constant-fold owner, never default."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
import json,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_constant_fold_frame import frame,apply
SOURCE=Path(__file__).with_name('hia_author_constant_fold.hepta')
SCHEMA='hepta.hia.author-constant-fold-native.v1'
SOURCE_SHA256='d68990fc4031e8615d6dd7d520a65823583f4b7a437f2c804be84bb69b2ec43c'
IMAGE_SHA256='48fef5fd66feb77550b4c79e9185fefe992c42659ed3fd4fefc644c552b4597d'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b'
CORE_SHA256='d360a4088995af311bc66e089870e52dec0729e4045577d8c3225201e9add319'
IMAGE_NAME='native-author-constant-fold.image.bin'
GUARD=bytes(range(32))
INVALID=0xfffffffd

def _sha(raw):return sha256(raw).hexdigest()

def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):
        raise ValueError('exact author constant fold manifest SHA256 required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author constant fold manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    # Dict equality alone treats 0 == False. Require exact JSON boolean.
    if type(value) is not dict or value!=expected or value['matching_current_cold'] is not False:
        raise ValueError('author constant fold manifest qualified tuple differs')
    if _sha(regular_bytes(SOURCE,1<<20))!=SOURCE_SHA256:raise ValueError('author constant fold package source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author constant fold executable differs')
    return raw,image

def _invoke(owner,image,packet,cap,workspace):
    import ctypes
    initial=(packet,b'\xa5'*cap,b'\x6b'*workspace)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial]
    addresses=[ctypes.addressof(b)+len(GUARD) for b in buffers]
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author fold loaded bytes differ before entry')
    status=int(owner._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],workspace))
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author fold loaded bytes differ after entry')
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError('author fold buffer guard changed')
    source,output,work=(x[32:-32] for x in actual)
    if source!=packet:raise ValueError('author fold immutable input changed')
    return status,output,work

def _fold_authoring_constants_native(document,*,manifest,manifest_sha256,_observe=None):
    """Pure explicit developer author transformation, not an input optimizer.

    Original full verification before and after; no hosted fold or fallback.
    The pinned image was a historical B3 development build, not current admission.
    Caller receives the result and complete block decision receipt or an error.
    """
    from .hia_program import verify_program
    checked=verify_program(document)
    if checked.structured_bytes is not None:raise ValueError('author fold requires explicit primitive Core')
    result=checked.as_dict()
    if result['schema'] not in ('hepta.hia.program.v8','hepta.hia.program.v9'):raise ValueError('author fold primitive profile differs')
    raw,image=_admit(manifest,manifest_sha256)
    owner=NativeHiaJsonImage(image,IMAGE_SHA256)
    receipts=[]
    try:
        owner._bind_manifest_source(SOURCE_SHA256);owner.admitted_manifest_sha256=_sha(raw)
        for f in result['functions']:
            for i,b in enumerate(f['blocks']):
                packet,names,records=frame(b)
                p,r,n,refs,term=struct.unpack_from('<5Q',packet,8)
                size=32+16*r+8*(n+1);work=32*(n+1)
                status,output,workspace=_invoke(owner,image,packet,size+17,work+24)
                if status==INVALID:
                    if output!=b'\xa5'*(size+17) or workspace!=b'\x6b'*(work+24):raise ValueError('author fold nontransactional refusal')
                    raise ValueError('selected author fold native refusal')
                if status!=size or output[size:]!=b'\xa5'*17 or workspace[work:]!=b'\x6b'*24 or struct.unpack_from('<Q',output,24)[0]!=term:
                    raise ValueError('selected author fold result geometry differs')
                actual=output[:size];out,counts=apply(b,names,records,actual);f['blocks'][i]=out
                receipts.append({'function':f['name'],'block':b['id'],'frame_sha256':_sha(packet),'result_sha256':_sha(actual),'workspace_sha256':_sha(workspace),'native_return':status,'counts':counts})
                if _observe is not None:_observe(packet,actual,output,workspace,{**receipts[-1],'counts':dict(counts)})
    finally:owner._mapping.close()
    final=verify_program(result)
    if _admit(manifest,manifest_sha256)!=(raw,image):raise ValueError('author fold admission changed during execution')
    receipt={'schema':'hepta.hia.author-constant-fold-plan.v1','status':'SCOPED_NATIVE_AUTHOR_CONSTANT_FOLD','manifest_sha256':_sha(raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'input_program_sha256':checked.sha256,'output_program_sha256':final.sha256,'actual_native_blocks':len(receipts),'blocks':receipts,'native_entry_observed':True,'hosted_fold_recomputed':False,'matching_current_cold':False,'default_changed':False,'runtime_authority':False}
    return result,receipt

def fold_authoring_constants_native(document,*,manifest,manifest_sha256):
    """Pure explicit developer author transformation, not an input optimizer.

    Original full verification before and after; no hosted fold or fallback.
    The pinned image was a historical B3 development build, not current admission.
    Caller receives the result and complete block decision receipt or an error.
    """
    return _fold_authoring_constants_native(document,manifest=manifest,manifest_sha256=manifest_sha256)
