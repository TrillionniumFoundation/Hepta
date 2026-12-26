"""Normalize already exposed exact row constraints before native qualification.

The normalization remains Python/Fraction. The HIA candidate must perform the
intersection, minimum-norm integer selection, IEEE encoding and 159-word write.
"""
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parents[1]
STUDY = WORK/'ndu_constrained_lp/risk_control_eta1_v1'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def frozen(path, expected):
    raw=path.read_bytes()
    if pin(raw)!=expected: raise ValueError('changed frozen source '+str(path))
    return raw


source_raw=frozen(STUDY/'SOURCE.py',{'bytes':19002,'sha256':'8f12720c613825088fee8a1a708f8fe8f1261cdc27acec47dd6af7e1a2dd5a5a'})
fixture_raw=frozen(STUDY/'native_fixture_v2/MANIFEST.private.json',{'bytes':69699,'sha256':'07d26ece9575f55165d4e37c9bc1fd6bbc01979c61d3d4d3cf2ad050bf4088fa'})
interval_raw=(STUDY/'results/BIAS_INTERVALS.json').read_bytes()
parameters=frozen(STUDY/'results/read_reserve.f64le',{'bytes':1272,'sha256':'d4e8466c8b8b0a56ddc75251adfc4c659410b9ca0af2de5d5ab22fefd9e54869'})
spec=importlib.util.spec_from_file_location('frozen_exact_bias',STUDY/'SOURCE.py')
exact=importlib.util.module_from_spec(spec);spec.loader.exec_module(exact)
fixture=json.loads(fixture_raw)
source_intervals=json.loads(interval_raw)
rows=[]
for entry in fixture['rows']:
    if entry['arm']!='eta1_selected_bias':continue
    rows.append({'node':entry['node'],'target':entry['target_action'],
                 'base':struct.unpack('<6d',bytes.fromhex(entry['base_f64le_hex'])),
                 'mask':[bool(entry['mask_u8']&(1<<i)) for i in range(6)]})
if len(rows)!=8:raise ValueError('support size')
radius=F(708199901541993,1125899906842624)
cases=[];normalization=[]


def pack(bounds):
    return b'B481'+len(bounds).to_bytes(4,'little')+b''.join(struct.pack('<qq',lo,hi) for lo,hi in bounds)


def expected(bounds):
    lo=max([-2**48]+[lo for lo,hi in bounds]);hi=min([2**48]+[hi for lo,hi in bounds])
    if lo>hi:return None
    k=max(lo,min(0,hi));params=bytearray(1272);struct.pack_into('<d',params,101*8,float(F(k,2**48)))
    return struct.pack('<qqq',k,lo,hi)+params


def case(label,bounds=None,raw=None,status=0,out_length=1296):
    raw=pack(bounds) if raw is None else raw
    answer=expected(bounds) if status==0 else b'\xa5'*out_length
    if answer is None:raise ValueError('missing expected output')
    cases.append({'label':label,'input_hex':raw.hex(),'output_length':out_length,'expected_status':status,
                  'expected_hex':answer.hex(),'input':pin(raw),'output':pin(answer)})


for label,reserve in [('read_reserve',F(1,2**32)),('read_minimum',F(0))]:
    bounds=[];details=[]
    for row in rows:
        _value,record=exact.scalar_read([row],radius,reserve)
        if record['fixed_failures'] or not record['feasible_on_Q48_grid_within_original_radius']:
            raise ValueError('normalization failed')
        bounds.append((int(record['Q48_k_min']),int(record['Q48_k_max'])))
        details.append({'node':row['node'],'interval':record})
    raw_expected=expected(bounds)
    k,lo,hi=struct.unpack('<qqq',raw_expected[:24])
    old=source_intervals[label]
    if [str(k),str(lo),str(hi)]!=[old['selected_k'],old['Q48_k_min'],old['Q48_k_max']]:
        raise ValueError('normalization differs from original simultaneous problem')
    if label=='read_reserve' and raw_expected[24:]!=parameters:raise ValueError('published parameter mismatch')
    case(label,bounds)
    normalization.append({'label':label,'bounds':[[str(lo),str(hi)] for lo,hi in bounds],'row_checks':details})

for label,bounds in [('zero_count',[]),('positive',[(3,11),(5,9)]),('negative',[(-11,-3),(-9,-5)]),
                     ('straddles_zero',[(-8,9),(-2,3)]),('zero_singleton',[(0,0)]),
                     ('positive_domain_endpoint',[(2**48,2**48)]),('negative_domain_endpoint',[(-2**48,-2**48)]),
                     ('smallest_positive_grid',[(1,1)]),('smallest_negative_grid',[(-1,-1)]),
                     ('maximum_rows',[(13987603566343,24272094861705)]*256)]:case(label,bounds)
case('short_header',raw=b'B481',status=10)
case('wrong_magic',raw=b'NOPE'+(0).to_bytes(4,'little'),status=10)
case('excessive_count',raw=b'B481'+(257).to_bytes(4,'little')+bytes(257*16),status=10)
case('trailing_input',raw=pack([])+b'\x00',status=10)
case('short_output',raw=pack([]),status=10,out_length=1295)
case('positive_out_of_domain',raw=pack([(2**48+1,2**48+1)]),status=11)
case('negative_out_of_domain',raw=pack([(-2**48-1,-2**48-1)]),status=11)
case('reversed_interval',raw=pack([(1,-1)]),status=12)
case('empty_intersection',raw=pack([(1,2),(3,4)]),status=12)
case('late_refusal_after_valid_rows',raw=pack([(-10,10)]*255+[(11,12)]),status=12)

result={'schema':'hepta.native-read-bias-fixture.v1','source_eta1':pin(source_raw),'source_fixture':pin(fixture_raw),
        'source_intervals':pin(interval_raw),'selected_parameters':pin(parameters),'radius':str(radius),
        'normalized_constraints_are_host_computed':True,'new_model_LP_DP_calls':0,'new_backward_calls':0,
        'native_qualification_runs_at_preparation':0,'normalization':normalization,'cases':cases,
        'scope':'Q48 closed integer intervals and exact F64 serialization; source eight exposed rows only; no native Fraction/F64 inversion'}
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
path=ROOT/'FIXTURE.private.json'
if path.exists():raise ValueError('fixture exists; do not silently replace')
path.write_bytes(raw)
print(json.dumps({'fixture':pin(raw),'cases':len(cases),'successful':sum(c['expected_status']==0 for c in cases)}))
