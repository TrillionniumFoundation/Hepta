"""Freeze synthetic bit-level patch tests; no private checkpoint is embedded."""
from pathlib import Path
import hashlib
import json
import struct

ROOT=Path(__file__).resolve().parent
def words(values):return struct.pack('<'+'I'*len(values),*values)
def pack(n,records):return b'P321'+struct.pack('<II',len(records),n)+b''.join(struct.pack('<III',*x) for x in records)
def apply(payload,records):
    out=bytearray(payload)
    for i,old,new in records:
        assert struct.unpack_from('<I',payload,4*i)[0]==old
        struct.pack_into('<I',out,4*i,new)
    return bytes(out)
cases=[]
def case(label,payload,records=(),status=0,raw=None,n=None):
    if n is None:n=len(payload)//4
    if raw is None:raw=pack(n,records)
    expected=apply(payload,records) if status==0 else payload
    cases.append({'label':label,'patch_hex':raw.hex(),'payload_hex':payload.hex(),
                  'expected_hex':expected.hex(),'status':status})

base=words([0,0x80000000,0x3f800000,0xbf800000]);zeros=bytes(16)
case('empty_patch',base)
case('first_and_last',base,[(0,0,0x3f800000),(3,0xbf800000,0xc0000000)])
case('negative_zero_to_positive',base,[(1,0x80000000,0)])
case('finite_bit_boundaries',zeros,[(0,0,1),(1,0,0x80000001),(2,0,0x7f7fffff),(3,0,0xff7fffff)])
case('identity_word',base,[(2,0x3f800000,0x3f800000)])
maximum=[(i,0,1 if i%2==0 else 0x80000001) for i in range(4096)]
case('maximum_records',bytes(4096*4),maximum)
case('last_word_of_maximum_payload',bytes(4096*4),[(4095,0,0x3f800000)])
case('short_header',base,status=10,raw=b'P321')
case('wrong_magic',base,status=10,raw=b'NOPE'+pack(4,[])[4:])
case('count_exceeds_words',bytes(4),status=10,raw=pack(1,[(0,0,1),(0,0,1)]))
case('zero_words',bytes(4),status=10,n=0)
case('excessive_words',bytes(4097*4),status=10,n=4097)
case('truncated_patch',base,status=10,raw=pack(4,[(0,0,1)])[:-1])
case('trailing_patch',base,status=10,raw=pack(4,[])+b'\x00')
case('wrong_payload_extent',bytes(15),status=10,raw=pack(4,[]))
case('duplicate_indices',zeros,[(0,0,1),(0,0,2)],12)
case('descending_indices',zeros,[(2,0,1),(1,0,2)],12)
case('late_out_of_range',zeros,[(0,0,1),(4,0,1)],12)
case('late_preimage_mismatch',zeros,[(0,0,1),(3,0x3f800000,1)],13)
case('zero_sign_preimage_mismatch',base,[(1,0,1)],13)
case('late_new_quiet_nan',zeros,[(0,0,1),(3,0,0x7fc00001)],11)
case('late_new_positive_inf',zeros,[(0,0,1),(3,0,0x7f800000)],11)
case('late_new_negative_inf',zeros,[(0,0,1),(3,0,0xff800000)],11)
case('new_signaling_nan',zeros,[(0,0,0x7f800001)],11)
case('unwritten_existing_quiet_nan',words([0,0,0,0x7fc00001]),[(0,0,1)],11)
case('unwritten_existing_positive_inf',words([0,0,0,0x7f800000]),[(0,0,1)],11)
case('unwritten_existing_negative_inf',words([0,0,0,0xff800000]),[],11)
case('unwritten_existing_signaling_nan',words([0,0,0,0x7f800001]),[],11)
late_bad=maximum[:-1]+[(4095,0x80000000,1)]
case('maximum_records_last_preimage_mismatch',bytes(4096*4),late_bad,13)
fixture={'schema':'hepta.native-f32-patch-synthetic-fixture.v1','private_checkpoint_embedded':False,
         'model_or_native_calls_at_preparation':0,'cases':cases,
         'scope':'Byte mutation/refusal semantics, including late-record failure atomicity. Not model-quality validation.'}
raw=(json.dumps(fixture,sort_keys=True,indent=2)+'\n').encode()
with (ROOT/'SYNTHETIC_FIXTURE.json').open('xb') as f:f.write(raw)
print(json.dumps({'cases':len(cases),'accepted':sum(c['status']==0 for c in cases),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}))
