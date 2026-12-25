"""Explicit developer pure author join owner; never runtime/default selection."""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_environment_join_frame import neutral_environments,materialize,INVALID,NO_SPACE,LIMIT,MAX_KEYS
SOURCE=Path(__file__).with_name('hia_author_environment_join.hepta')
SCHEMA='hepta.hia.author-environment-join-native.v1'
SOURCE_SHA256='533f6b5852cd0b8cd5cf70687a56bfc63f1b0d66b7d4ac1423dfc747c675c532'
IMAGE_SHA256='3ca77b6f1887c10352672aa0f5bab496ad5b4bf36dd78bcc9524a5b292dfaba9'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
IMAGE_NAME='native-author-environment-join.image.bin'
GUARD=bytes(range(32))


def _sha(raw):return sha256(raw).hexdigest()


def _admit(manifest,manifest_sha256):
    if type(manifest_sha256) is not str or len(manifest_sha256)!=64 or any(c not in '0123456789abcdef' for c in manifest_sha256):
        raise ValueError('exact author environment join manifest digest required')
    path=Path(manifest);raw=regular_bytes(path,4096)
    if _sha(raw)!=manifest_sha256:raise ValueError('author environment join manifest digest differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256}
    if type(value) is not dict or value!=expected:raise ValueError('author environment join exact manifest tuple differs')
    if _sha(regular_bytes(SOURCE,LIMIT))!=SOURCE_SHA256:raise ValueError('author environment join exact source differs')
    image=regular_bytes(path.parent/IMAGE_NAME,LIMIT)
    if _sha(image)!=IMAGE_SHA256:raise ValueError('author environment join exact image differs')
    return raw,image


def _invoke(image,frame,cap,workspace,manifest_sha256):
    import ctypes
    if type(frame) is not bytes or len(frame)>LIMIT+1 or type(cap) is not int or type(workspace) is not int or not 0<=cap<=LIMIT+1 or not 0<=workspace<=LIMIT+1:
        raise ValueError('invalid bounded raw author join observation buffer')
    initial=(frame,b'\xa5'*cap,b'\x6b'*workspace)
    buffers=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial]
    addresses=[ctypes.addressof(x)+len(GUARD) for x in buffers]
    owner=NativeHiaJsonImage(image,IMAGE_SHA256)
    try:
        owner._bind_manifest_source(SOURCE_SHA256);owner.admitted_manifest_sha256=manifest_sha256
        if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author join loaded image before entry differs')
        status=int(owner._entry(addresses[0],len(initial[0]),addresses[1],len(initial[1]),addresses[2],len(initial[2])))
        if ctypes.string_at(owner._image_address,len(image))!=image:raise ValueError('author join loaded image after entry differs')
    finally:owner._mapping.close()
    actual=[bytes(b.raw[:-1]) for b in buffers]
    if any(x[:32]!=GUARD or x[-32:]!=GUARD for x in actual):raise ValueError('author join buffer guard changed')
    source,output,work=(x[32:-32] for x in actual)
    if source!=frame or work!=initial[2]:raise ValueError('author join immutable input or unused workspace changed')
    return status,output,work


def plan_author_environment_join(yes,no,*,yes_live,no_live,manifest,manifest_sha256):
    """The selected native image owns action/ordered identity selection."""
    raw_manifest,image=_admit(manifest,manifest_sha256)
    frame,binding=neutral_environments(yes,no,yes_live=yes_live,no_live=no_live)
    cap=32+MAX_KEYS*8+17;workspace=24
    status,output,work=_invoke(image,frame,cap,workspace,manifest_sha256)
    if status in (INVALID,NO_SPACE):
        if output!=b'\xa5'*cap:raise ValueError('native author join refusal mutated output')
        raise ValueError('selected author environment join native refusal: '+str(status))
    if not 32<=status<=32+MAX_KEYS*8 or output[status:]!=b'\xa5'*(cap-status):raise ValueError('native author join output extent/padding differs')
    action,keys=materialize(output[:status],binding)
    if _admit(manifest,manifest_sha256)!=(raw_manifest,image):raise ValueError('author environment join admission bytes changed during observation')
    receipt={'schema':'hepta.hia.author-environment-join-plan.v1','status':'SCOPED_NATIVE_AUTHOR_ENVIRONMENT_JOIN',
        'manifest_sha256':_sha(raw_manifest),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,
        'frame_sha256':_sha(frame),'result_sha256':_sha(output[:status]),'workspace_sha256':_sha(work),
        'yes_keys':len(yes),'no_keys':len(no),'opaque_identities':len(binding),'action':action,'result_keys':len(keys),
        'native_entry_observed':True,'hosted_intersection_recomputed':False,'default_changed':False,'runtime_authority':False}
    return action,keys,receipt


def _w83_plan_author_environment_join(yes,no,*,yes_live,no_live,manifest,manifest_sha256,obs):
    """The selected native image owns action/ordered identity selection."""
    raw_manifest,image=_admit(manifest,manifest_sha256)
    frame,binding=neutral_environments(yes,no,yes_live=yes_live,no_live=no_live)
    cap=32+MAX_KEYS*8+17;workspace=24
    obs.join_before(yes,no,yes_live,no_live,frame,binding,cap,workspace,manifest_sha256,SOURCE_SHA256,IMAGE_SHA256)
    try:status,output,work=_invoke(image,frame,cap,workspace,manifest_sha256)
    except BaseException:
        obs.join_exception();raise
    obs.join_returned(status,output,work)
    if status in (INVALID,NO_SPACE):
        if output!=b'\xa5'*cap:raise ValueError('native author join refusal mutated output')
        raise ValueError('selected author environment join native refusal: '+str(status))
    if not 32<=status<=32+MAX_KEYS*8 or output[status:]!=b'\xa5'*(cap-status):raise ValueError('native author join output extent/padding differs')
    action,keys=materialize(output[:status],binding)
    if _admit(manifest,manifest_sha256)!=(raw_manifest,image):raise ValueError('author environment join admission bytes changed during observation')
    receipt={'schema':'hepta.hia.author-environment-join-plan.v1','status':'SCOPED_NATIVE_AUTHOR_ENVIRONMENT_JOIN',
        'manifest_sha256':_sha(raw_manifest),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,
        'frame_sha256':_sha(frame),'result_sha256':_sha(output[:status]),'workspace_sha256':_sha(work),
        'yes_keys':len(yes),'no_keys':len(no),'opaque_identities':len(binding),'action':action,'result_keys':len(keys),
        'native_entry_observed':True,'hosted_intersection_recomputed':False,'default_changed':False,'runtime_authority':False}
    obs.join_materialized(action,keys,receipt)
    return action,keys,receipt
