"""Freeze independent expected outputs and the already observed eight rows.

This performs integer/Fraction fixture construction only: no model, optimizer
training, new world, native call or new policy-quality calculation.
"""
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parents[1]
STUDY=WORK/'ndu_constrained_lp/eta1_maxmargin_v1'
OLD=WORK/'ndu_constrained_lp/risk_control_eta1_v1/native_fixture_v2/MANIFEST.private.json'
CODEC=ROOT.parent/'native_eta159/reference/codec.py'

def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def read(path):
    raw=path.read_bytes();return raw,json.loads(raw)
proof_raw,proof=read(STUDY/'results/MAXMARGIN_CERTIFICATE.json')
scores_raw,scores=read(STUDY/'results/SELECTED_SCORES.private.json')
result_raw,result=read(STUDY/'results/RESULT.json')
old_raw,old=read(OLD)
parameters=(STUDY/'results/maxmargin.f64le').read_bytes()
assert pin(parameters)=={k:v for k,v in result['selected']['parameters'].items() if k!='file'}
assert struct.unpack('<159d',parameters)[101]==float(F(result['selected']['bias']))
assert all(v==0 for i,v in enumerate(struct.unpack('<159Q',parameters)) if i!=101)

def q53(value):
    scaled=F(value)*2**53
    assert scaled.denominator==1
    return scaled.numerator

pairs=proof['all_legal_comparisons']
l=min(F(p['intercept']) for p in pairs if p['coefficient']==1)
u=min(F(p['intercept']) for p in pairs if p['coefficient']==-1)
c=min(F(p['intercept']) for p in pairs if p['coefficient']==0)
assert (str(l),str(u),str(c))==(proof['L'],proof['U'],proof['fixed_ceiling_C'])
fields=[q53(l),q53(u),q53(c),*map(int,proof['Q48_domain']),q53(proof['rounding_absolute_error_bound'])]
assert fields[-1]==1

def envelope(v,k):
    l,u,c,lo,hi,e=v
    return min(l+32*k,u-32*k,c)

def oracle(v):
    l,u,c,lo,hi,e=v
    if any(not -2**60<=a<=2**60 for a in (l,u,c)) or not 0<=e<=2**60 or not all(-2**48<=a<=2**48 for a in (lo,hi)):
        return 11,None
    if lo>hi:return 12,None
    if hi-lo<=256:
        # Full enumeration deliberately differs from the native crossing code.
        k=max(range(lo,hi+1),key=lambda x:(envelope(v,x),-x))
        m=envelope(v,k)
        competitors=[envelope(v,x) for x in range(lo,hi+1) if x!=k]
    else:
        a=(u-l)//64
        choices=sorted(set(min(hi,max(lo,x)) for x in (a,a+1)))
        k=max(choices,key=lambda x:(envelope(v,x),-x));m=envelope(v,k)
        competitors=[envelope(v,x) for x in (k-1,k+1) if lo<=x<=hi]
    lower=m-e
    if lower<=0:return 14,None
    competitor=max(competitors,default=-2**62)
    if lower<=competitor:return 13,None
    params=bytearray(1272);struct.pack_into('<d',params,101*8,k/2**48)
    return 0,struct.pack('<8q',k,m,lower,competitor,l,u,c,e)+params

cases=[]
def case(label,v=None,status=None,raw=None,out_length=1336):
    if raw is None:raw=b'M531'+bytes(4)+struct.pack('<6q',*v)
    if v is not None:
        expected_status,expected=oracle(v)
        if status is not None:assert status==expected_status,label
        status=expected_status
    else:expected=None
    if status:expected=b'\xa5'*out_length
    assert expected is not None
    cases.append({'label':label,'input_hex':raw.hex(),'output_length':out_length,
                  'expected_status':status,'expected_hex':bytes(expected).hex(),'fields':v})

case('source_maxmargin',fields,0)
case('reflected_source',[fields[1],fields[0],*fields[2:]],0)
case('integral_crossing',[100,100,200,-4,4,0],0)
case('positive_fractional',[0,100,1000,-4,4,1],0)
case('negative_fractional',[100,0,1000,-4,4,1],0)
case('negative_integral',[164,100,1000,-4,4,1],0)
case('clip_high',[200,2000,10000,0,4,1],0)
case('clip_low',[2000,200,10000,-4,0,1],0)
case('singleton_positive',[500,500,1000,7,7,2],0)
case('singleton_negative',[500,500,1000,-7,-7,2],0)
case('positive_endpoint',[0,2**54,2**54,2**48,2**48,1],0)
case('negative_endpoint',[2**54,0,2**54,-2**48,-2**48,1],0)
case('smallest_positive',[64,64,100,1,1,0],0)
case('smallest_negative',[64,64,100,-1,-1,0],0)
case('coefficient_endpoint',[2**60,2**60,2**60,2**48,2**48,0],0)
case('singleton_zero',[100,100,100,0,0,1],0)
case('strict_rounding_dominance',[0,100,1000,-4,4,3],0)
case('half_grid_tie',[0,96,1000,-4,4,0],13)
case('flat_ceiling',[100,100,10,-4,4,0],13)
case('rounding_bound_insufficient',[0,100,1000,-4,4,4],13)
case('zero_margin',[0,0,0,0,0,0],14)
case('negative_margin',[-1000,0,1000,0,1,0],14)
case('reversed_domain',[100,100,200,2,1,0],12)
case('coefficient_out_of_range',[2**60+1,0,1,0,0,0],11)
case('negative_error',[100,100,200,-4,4,-1],11)
case('positive_domain_out_of_range',[100,100,200,0,2**48+1,0],11)
case('negative_domain_out_of_range',[100,100,200,-2**48-1,0,0],11)
case('short_header',raw=b'M531',status=10)
valid=bytes.fromhex(cases[0]['input_hex'])
case('wrong_magic',raw=b'NOPE'+valid[4:],status=10)
case('nonzero_reserved',raw=valid[:4]+b'\x01'+valid[5:],status=10)
case('trailing_input',raw=valid+b'\x00',status=10)
case('short_output',raw=valid,status=10,out_length=1335)
assert bytes.fromhex(cases[0]['expected_hex'])[64:]==parameters
assert struct.unpack('<q',bytes.fromhex(cases[0]['expected_hex'])[:8])[0]==int(result['selected']['k'])

spec=importlib.util.spec_from_file_location('fixed_codec',CODEC)
codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
by_node={row['node']:row for row in old['rows'] if row['arm']=='eta1_selected_bias'}
rows=[]
for score in scores:
    row=by_node[score['node']]
    raw=codec.pack(parameters,bytes.fromhex(row['phi_f64le_hex']),bytes.fromhex(row['base_f64le_hex']),row['tick'],row['mask_u8'])
    nums=[]
    for value in score['exact_scores']:
        scaled=F(value)*2**192;assert scaled.denominator==1;nums.append(scaled.numerator)
    expected=bytes([score['exact_action'],score['exact_ties']])+bytes(6)+b''.join(v.to_bytes(32,'little',signed=True) for v in nums)
    assert len(raw)==3496 and len(expected)==200
    rows.append({'node':row['node'],'target':row['target_action'],'tick':row['tick'],'mask':row['mask_u8'],
                 'features_hex':row['phi_f64le_hex'],'base_hex':row['base_f64le_hex'],
                 'input_hex':raw.hex(),'expected_hex':expected.hex(),
                 'exact_scores':score['exact_scores'],'F64_action':score['F64_action'],'F64_ties':score['F64_ties']})
assert len(rows)==8
fixture={'schema':'hepta.native-maxmargin-fixture.v1','study_result':pin(result_raw),'proof':pin(proof_raw),
         'scores':pin(scores_raw),'old_rows':pin(old_raw),'parameters':pin(parameters),'codec':pin(CODEC.read_bytes()),
         'fields':[str(v) for v in fields],'new_model_native_backward_world_calls':0,
         'bound_and_envelope_derived_by_host':True,'chosen_k_not_passed_to_native':True,
         'cases':cases,'rows':rows}
raw=(json.dumps(fixture,sort_keys=True,indent=2)+'\n').encode()
with (ROOT/'FIXTURE.private.json').open('xb') as stream:stream.write(raw)
print(json.dumps({'fixture':pin(raw),'native_cases':len(cases),'valid':sum(x['expected_status']==0 for x in cases),'rows':len(rows)}))
