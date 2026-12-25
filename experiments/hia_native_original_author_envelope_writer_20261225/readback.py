"""Independent native envelope raw packet and actual output reassembly."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
d=Path(__file__).parent;w=d.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
p=d/'actual312/REPORT.json.gz';raw=gzip.decompress(p.read_bytes());r=json.loads(raw);summary=json.loads((d/'actual312/summary.json').read_bytes());assert sha(raw)==summary['raw_sha256'] and sha(p.read_bytes())==summary['gzip_sha256']
original=json.loads(gzip.decompress((w/'hia-wave31-native-author-envelope-observer-prep/actual-corrected312/REPORT.json.gz').read_bytes()))['actual_raw_core_ordered_json'].encode('ascii')
parts={}
for h,x in r['actual_packet_or_untouched_op_parts_hex_by_sha256'].items():
 b=bytes.fromhex(x);assert sha(b)==h;parts[h]=b
def materialize(ref):
 b=parts[ref['sha256']];assert len(b)==ref['bytes'];return b
def rawpacket(rec):
 b=b''.join(materialize(x) for x in rec['packet_parts']);assert sha(b)==rec['packet_sha256'];return b
count=Counter();assembled=[];max_packet=max_fragment=0;ops=0
for rec in r['actual_native_records']:
 p=rawpacket(rec);assert len(p)==rec['packet_bytes'];count[struct.unpack_from('<Q',p,8)[0]]+=1;max_packet=max(max_packet,len(p))
 x=bytes.fromhex(rec['actual_fragment_hex']);assert len(x)==rec['actual_fragment_bytes']==rec['native_return'] and sha(x)==rec['actual_fragment_sha256'] and rec['input_and_guards_unchanged'] and rec['workspace_sha256']==sha(b'\x6b'*16);max_fragment=max(max_fragment,len(x));assembled.append(x)
 if 'unchanged_existing_op_rows_part' in rec:
  b=materialize(rec['unchanged_existing_op_rows_part']);assembled.append(b);ops+=len(json.loads(b'['+b+b']'))
assert len(r['actual_native_records'])==5584 and count=={1:126,2:126,3:1651,4:404,5:693,6:680,7:1,8:1,9:126,10:1776} and ops==8227
actual=b''.join(assembled);assert actual==original==gzip.decompress((d/'actual312/ACTUAL-RECOMPOSED-RAW-CORE.json.gz').read_bytes());assert sha(actual)=='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
for rec in r['actual_positive_controls']:
 rawpacket(rec);x=bytes.fromhex(rec['actual_fragment_hex']);assert sha(x)==rec['actual_fragment_sha256'] and rec['input_and_guards_unchanged']
for rec in r['actual_raw_transactional_refusals']:
 rawpacket(rec);assert rec['return']==0xfffffffd and rec['input_and_guards_unchanged'] and rec['output_sha256']==sha(b'\xa5'*rec['cap']) and rec['workspace_sha256']==sha(b'\x6b'*rec['workspace'])
assert len(r['actual_positive_controls'])==6 and len(r['actual_raw_transactional_refusals'])==37
assert sha((d/'envelope-writer.hepta').read_bytes())==r['native_source_sha256'] and sha((d/'built/first.image.bin').read_bytes())==r['native_image_sha256'] and (d/'built/first.image.bin').read_bytes()==(d/'built/repeat.image.bin').read_bytes()
sys.path.insert(0,str(w/'hia-wave29-header-statement-live-joint/source'))
from hepta.hia_program import verify_program
assert verify_program(json.loads(actual)).sha256==r['actual_full_core_verifier_sha256']=='d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463'
print(json.dumps({'status':'PASS_INDEPENDENT_ACTUAL_NATIVE_ENVELOPE_RAW_FRAGMENT_RECOMPOSITION','actual_native_original_fragments':len(r['actual_native_records']),'actual_modes':dict(sorted(count.items())),'actual_untouched_original_operation_rows':ops,'actual_exact_raw_core_bytes':len(actual),'actual_ordered_raw_core_sha256':sha(actual),'actual_full_core_verifier_sha256':r['actual_full_core_verifier_sha256'],'actual_max_packet_bytes':max_packet,'actual_max_fragment_bytes':max_fragment,'actual_unique_raw_parts':len(parts),'actual_raw_refusals':37,'actual_positive_controls':6,'raw_sha256':sha(raw),'gzip_sha256':sha((d/'actual312/REPORT.json.gz').read_bytes()),'runtime_execution':False},sort_keys=True,indent=2))
