"""Explicit bounded pure author parameter liveness. No default/native authority."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_liveness_frame import (build,verify_native_witness,
    native_keep,INVALID,NO_SPACE,LIMIT)
SOURCE=Path(__file__).with_name("hia_author_liveness_worklist.hepta")
SCHEMA="hepta.hia.author-liveness-native.v1"
SOURCE_SHA256="1f41f174e5a6da6f82c94c08d80cc0e504a8cbf36b694471cf71a8cb815d428b"
IMAGE_SHA256="77109bd417bc4a5f35edb3eeb36de71338a372ce7e1426e2ecff184ab6309ddd"
COMPILER_SHA256="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
IMAGE_NAME="native-author-liveness-worklist.image.bin"
GUARD=bytes(range(32))

def _sha(raw):return sha256(raw).hexdigest()

def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):
        raise ValueError("exact author liveness manifest SHA256 required")
    path=Path(manifest)
    raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:
        raise ValueError("author liveness manifest SHA256 differs")
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256}
    if type(value) is not dict or value!=expected:
        raise ValueError("author liveness manifest qualified tuple differs")
    source=regular_bytes(SOURCE,LIMIT)
    if _sha(source)!=SOURCE_SHA256:
        raise ValueError("author liveness package source differs")
    image=regular_bytes(path.parent/IMAGE_NAME,LIMIT)
    if _sha(image)!=IMAGE_SHA256:
        raise ValueError("author liveness executable differs")
    return raw,image

def _invoke(image,frame,cap,workspace,manifest_sha256):
    import ctypes
    initial=(frame,b'\xa5'*cap,b'\x6b'*workspace)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial]
    addresses=[ctypes.addressof(b)+len(GUARD) for b in buffers]
    owner=NativeHiaJsonImage(image,IMAGE_SHA256)
    try:
        owner._bind_manifest_source(SOURCE_SHA256)
        owner.admitted_manifest_sha256=manifest_sha256
        if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError("author liveness loaded bytes differ before entry")
        status=int(owner._entry(addresses[0],len(initial[0]),addresses[1],len(initial[1]),addresses[2],len(initial[2])))
        if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError("author liveness loaded bytes differ after entry")
    finally:owner._mapping.close()
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError("author liveness buffer guard changed")
    source,output,work=(x[32:-32] for x in actual)
    if source!=frame:raise ValueError("author liveness immutable input changed")
    return status,output,work

def _plan_verified_function(function,*,manifest,manifest_sha256,_observe=None):
    """Pure selected plan on an already verified built-in author function.
    Caller retains original complete verification before/after any application.
    No raw submitted source, runtime selection, verification or fallback.
    """
    raw_manifest,image=_admit(manifest,manifest_sha256)
    frame,binding=build(function)
    n,u,m=struct.unpack_from('<QQQ',frame,16);cap=32+n+17;workspace=(2*n+1)*8+24
    status,output,work=_invoke(image,frame,cap,workspace,manifest_sha256)
    if status in (INVALID,NO_SPACE):raise ValueError("selected author liveness native refusal: "+str(status))
    if status!=32+n or output[status:]!=b'\xa5'*(cap-status):
        raise ValueError("selected author liveness native result extent/padding differs")
    # Check actual native queue as a reachability witness, not a hosted
    # recomputation of its fixed point or BFS. The original exact reference
    # is retained separately in developer qualification.
    verify_native_witness(frame,output[:status],work)
    keep=native_keep(function,binding,output[:status])
    if _admit(manifest,manifest_sha256)!=(raw_manifest,image):
        raise ValueError("author liveness admission changed during execution")
    receipt={'schema':'hepta.hia.author-liveness-plan.v1','status':'SCOPED_NATIVE_AUTHOR_LIVENESS_PLAN','function':function['name'],
        'manifest_sha256':_sha(raw_manifest),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,
        'frame_sha256':_sha(frame),'result_sha256':_sha(output[:status]),'workspace_sha256':_sha(work),
        'parameter_slots':n,'direct_uses':u,'backward_arcs':m,'live_slots':sum(len(v) for v in keep.values()),
        'native_entry_observed':True,'independent_reachability_witness_checked':True,'hosted_fixed_point_recomputed':False,'default_changed':False,'runtime_authority':False}
    if _observe is not None:_observe(frame,output[:status],output,work,dict(receipt))
    return keep,receipt

def plan_author_liveness(program,*,function,manifest,manifest_sha256):
    """Explicit verified primitive Core pure liveness plan; does not modify Core."""
    from .hia_program import verify_program
    checked=verify_program(program);doc=checked.as_dict()
    if checked.structured_bytes is not None or type(function) is not str:raise ValueError("author liveness requires explicit primitive Core function")
    by_name={f['name']:f for f in doc['functions']}
    if function not in by_name:raise ValueError("author liveness selected missing function")
    keep,receipt=_plan_verified_function(by_name[function],manifest=manifest,manifest_sha256=manifest_sha256)
    return keep,{**receipt,'program_sha256':checked.sha256}
