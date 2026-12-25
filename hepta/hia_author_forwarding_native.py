"""Explicit fixed native developer author CFG forwarding; no default authority."""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_forwarding_frame import frame,apply,edges
SOURCE=Path(__file__).with_name('hia_author_forwarding.hepta')
SCHEMA='hepta.hia.author-forwarding-native.v1'
SOURCE_SHA256='af2fbf8928666ce57971ed87f07cba3861ff90e1de7f0621b83e492a1db903b1'
CORE_SHA256='7f4ee0a763c74897734bb2a34f626538a2b4fd1c4d08c802a067d5f1adc3d905'
IMAGE_SHA256='cf6ec6d0ee80e5f0cb576538961494a9ceada7578a96da96efdc75ba1fddef5d'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7'
IMAGE_NAME='native-author-forwarding.image.bin'
INVALID=0xfffffffd
GUARD=bytes(range(32))
def _sha(raw):return sha256(raw).hexdigest()

def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):
        raise ValueError('exact author forwarding manifest SHA256 required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author forwarding manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    if type(value) is not dict or value!=expected or value['matching_current_cold'] is not False:raise ValueError('author forwarding manifest qualified tuple differs')
    if _sha(regular_bytes(SOURCE,1<<20))!=SOURCE_SHA256:raise ValueError('author forwarding package source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,1<<20)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author forwarding executable differs')
    return raw,image

def _invoke(owner,image,packet,cap,workspace):
    import ctypes
    initial=(packet,b'\xa5'*cap,b'\x6b'*workspace)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addresses=[ctypes.addressof(b)+len(GUARD) for b in buffers]
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author forwarding loaded bytes differ before entry')
    status=int(owner._entry(addresses[0],len(packet),addresses[1],cap,addresses[2],workspace))
    if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author forwarding loaded bytes differ after entry')
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError('author forwarding buffer guard changed')
    source,output,work=(x[32:-32] for x in actual)
    if source!=packet:raise ValueError('author forwarding immutable input changed')
    return status,output,work

def _primitive(document):
    from .hia_program import verify_program
    checked=verify_program(document)
    if checked.structured_bytes is not None:raise ValueError('author forwarding requires explicit primitive Core')
    result=checked.as_dict()
    if result['schema'] not in ('hepta.hia.program.v8','hepta.hia.program.v9'):raise ValueError('author forwarding primitive profile differs')
    return checked,result

def _forward_authoring_cfg_native(document,*,manifest,manifest_sha256,_observe=None):
    """Explicit pure author forwarding only, no ordinary user input optimizer.

    Original full verifier before/after; native owns candidate choice, cycle
    refusal, simultaneous edge substitutions and removals. Host relays actual
    result only and performs structural validation; no hosted graph fallback.
    """
    from .hia_program import verify_program
    checked,result=_primitive(document)
    raw,image=_admit(manifest,manifest_sha256)
    owner=NativeHiaJsonImage(image,IMAGE_SHA256);receipts=[]
    try:
        owner._bind_manifest_source(SOURCE_SHA256);owner.admitted_manifest_sha256=_sha(raw)
        for i,f in enumerate(result['functions']):
            packet,names,blocks,original=frame(f);n,e,entry=struct.unpack_from('<3Q',packet,8);size=32+8*n+152*e
            status,output,workspace=_invoke(owner,image,packet,size+17,152)
            if status==INVALID:
                if output!=b'\xa5'*(size+17) or workspace!=b'\x6b'*152:raise ValueError('author forwarding nontransactional refusal')
                raise ValueError('selected author forwarding native refusal')
            if status!=size or output[size:]!=b'\xa5'*17 or workspace[128:]!=b'\x6b'*24:raise ValueError('selected author forwarding result geometry differs')
            actual=output[:size];out,removed=apply(f,names,blocks,original,actual);result['functions'][i]=out
            receipts.append({'function':f['name'],'frame_sha256':_sha(packet),'result_sha256':_sha(actual),'workspace_sha256':_sha(workspace),'native_return':status,'blocks_before':n,'edges_before':e,'removed':removed,'blocks_after':len(out['blocks'])})
            if _observe is not None:_observe(packet,actual,output,workspace,dict(receipts[-1]))
    finally:owner._mapping.close()
    final=verify_program(result)
    if _admit(manifest,manifest_sha256)!=(raw,image):raise ValueError('author forwarding admission changed during execution')
    receipt={'schema':'hepta.hia.author-forwarding-plan.v1','status':'SCOPED_NATIVE_AUTHOR_FORWARDING','manifest_sha256':_sha(raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'input_program_sha256':checked.sha256,'output_program_sha256':final.sha256,'actual_native_functions':len(receipts),'functions':receipts,'native_entry_observed':True,'hosted_forwarding_recomputed':False,'matching_current_cold':False,'default_changed':False,'runtime_authority':False}
    return result,receipt

def forward_authoring_cfg_native(document,*,manifest,manifest_sha256):
    """Explicit pure author forwarding only, no ordinary user input optimizer.

    Original full verifier before/after; native owns candidate choice, cycle
    refusal, simultaneous edge substitutions and removals. Host relays actual
    result only and performs structural validation; no hosted graph fallback.
    """
    return _forward_authoring_cfg_native(document,manifest=manifest,manifest_sha256=manifest_sha256)

def compact_authoring_cfg_native_forwarding(document,*,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256):
    """Explicit compose exact prior native parameter liveness and new forwarding."""
    from .hia_author_liveness_native import _admit as admit_live,_plan_verified_function
    from .hia_program import verify_program
    checked,result=_primitive(document)
    admit_live(liveness_manifest,liveness_manifest_sha256);_admit(forward_manifest,forward_manifest_sha256)
    receipts=[]
    for f in result['functions']:
        keep,r=_plan_verified_function(f,manifest=liveness_manifest,manifest_sha256=liveness_manifest_sha256);receipts.append(r)
        for b in f['blocks']:
            for e in edges(b):e['args']=[e['args'][i] for i in keep[e['target']]]
            b['params']=[b['params'][i] for i in keep[b['id']]]
    verify_program(result)
    final,forward_receipt=forward_authoring_cfg_native(result,manifest=forward_manifest,manifest_sha256=forward_manifest_sha256)
    return final,tuple(receipts),forward_receipt
