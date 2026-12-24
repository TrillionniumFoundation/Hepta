"""Native V2 exact bounded scope and old-status invariance; no hosted-policy fallback."""
import copy, os, json, ctypes, struct
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from contextlib import ExitStack
from hepta import hia_core_admission_native as ca, hia_program as hp
from hepta.hia_core_diagnostic_protocol import TRAILER_BYTES
from tests.test_hia_agent_entry import fixture
from tests.test_hia_core_admission_native import VALID, borrowed_owner, wire
from native_ssa_v2 import selected_development_image, NativeCoreAdmissionSSA2
root=Path(os.environ['HIA_SSA_NATIVE_BUILD']);out=Path(os.environ['HIA_SSA_NATIVE_REPORT'])
pin='a3069db6b72f45886fcf21ad4b0a008be5a0efe8ebcdb58b95e35ad867a05e2d'
manifest=root/'manifest.json'; source=root/'core-admission-ssa-v2.hepta'
new=selected_development_image(manifest,source,pin)
old=ca.installed_core_admission('/tmp/hia-core-admission-1888/old-build1844/manifest.json')
def require(cond,why):
    if not cond: raise AssertionError(why)
def exact(e):return None if e is None else [e.code,str(e),e.location,list(e.related_values)]
def refusal(call):
    try:call()
    except hp.HIAProgramRejected as e:return e
    return None
cases=[]
def add(label,d,scope=False):cases.append((label,wire(d),scope))
add('valid-empty',VALID);add('valid-two-functions',fixture())
for args in [['missing','one'],['x','missing'],['first','second'],['missing','missing'],['one','missing'],['x','caller_exist'],['x','x'],['x','x'*128]]:
    d=fixture();d['functions'][0]['blocks'][0]['ops'][1]['args']=args
    add('args-'+str(args),d,args!=['x','x'])
d=fixture();d['functions'][0]['blocks'][0]['ops'][0]={'op':'int.add.wrap','args':['x','sum'],'out':[{'name':'one','type':'u64'}],'attrs':{}}
add('first-instruction-future',d,True)
d=fixture();d['functions'][0]['blocks'][0]['term']['values']=['missing'];add('unknown-return',d)
d=fixture();d['functions'][0]['blocks'][0]['ops'][1]['out'][0]['name']='one';add('duplicate-definition',d)
d=fixture();d['schema']='bogus';add('schema-refusal',d)
add('resource-loan',borrowed_owner())
rows=[]
def forbid(*a,**k):raise AssertionError('host verifier/decode ran')
for label,raw,scope in cases:
    old_status=old.status(raw); new_status=new.status(raw)
    reference=refusal(lambda:hp.verify_program(raw))
    with ExitStack() as s:
        for name in ('_primitive_structure','_verify_function','_function_interfaces'):
            s.enter_context(patch.object(hp,name,side_effect=forbid))
        s.enter_context(patch('json.loads',side_effect=forbid))
        before=refusal(lambda:old.admit(raw));after=refusal(lambda:new.admit(raw))
    require(old_status==new_status,('status',label))
    packet=new._result_v2(raw)
    require(packet[3]==int(scope),('reason',label,packet))
    if scope:
        require(exact(reference)==exact(after),('presentation',label,exact(reference),exact(after)))
        require(after.native_location==before.location and after.native_related_values==reference.related_values,('witness',label))
    else:
        require(exact(before)==exact(after),('non-scope native preservation',label))
    rows.append({'label':label,'raw_sha256':sha256(raw).hexdigest(),'status':new_status,'native_reason':packet[3],'reference':exact(reference),'old':exact(before),'new':exact(after),'native_location':getattr(after,'native_location',None),'native_related':list(getattr(after,'native_related_values',()))})
# Native v2 marker controls from actual image, post-call mutation only.
bad=next(raw for _,raw,s in cases if s)
controls=[]
for label,where,value in (('bad-version',8,1),('unknown-reason',152,2),('wrong-status',16,0),('bad-index',128,2**64-1),('related-overflow',88,2**64-1)):
    original=new._entry
    def mutate(src,size,state,state_size,arena,arena_size):
        result=original(src,size,state,state_size,arena,arena_size)
        struct.pack_into('<Q',state,len(state)-TRAILER_BYTES+where,value)
        return result
    new._entry=mutate
    try:
        try:new.admit(bad)
        except RuntimeError:controls.append(label)
        else:raise AssertionError(label)
    finally:new._entry=original
bad_pin='0'*64
try:selected_development_image(manifest,source,bad_pin)
except ValueError:controls.append('wrong-manifest-pin')
else:raise AssertionError('wrong-manifest-pin')
# V1 decoding must refuse the distinct actual v2 image, not reinterpret.
try:ca.NativeCoreAdmission((root/'first.image.bin').read_bytes(),new.image_sha256).admit(bad)
except RuntimeError:controls.append('v1-rejects-v2')
else:raise AssertionError('v1-accepts-v2')
# Verify actual immutable live RX bytes via mapping and /proc/self/maps.
for img in (old,new):
    addr=img._image_address; image_size=img._image_size
    require(sha256(ctypes.string_at(addr,image_size)).hexdigest()==img.image_sha256,'loaded image bytes')
    found=[]
    for row in Path('/proc/self/maps').read_text().splitlines():
        a,b=row.split(' ')[0].split('-')
        if int(a,16)<=addr and addr+image_size<=int(b,16):found.append(row.split()[1])
    require(len(found)==1 and found[0].startswith('r-x'),'actual RX mapping')
out.write_text(json.dumps({'scope':'native v2 instruction undefined/nonlocal only','rows':rows,'controls':controls,'current_cold_qualified':False,'candidate_admitted':False,'default_changed':False,'host_json_or_verifier_called_by_native':False,'live_RX_checked':True},indent=2,sort_keys=True)+'\n')
print('cases',len(rows),'exact scoped',sum(r['native_reason'] for r in rows),'controls',len(controls))
