"""Read back full fresh Git carrier and all 25 preserved members; no artifact execution."""
from pathlib import Path
import base64,gzip,hashlib,io,json,tarfile,time
BASE=Path('/tmp/hia-F29-verified-original-a0c846c577cc-v1/custody/fresh')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def main():
 started=time.monotonic_ns();carrier_raw=(BASE/'carrier.json').read_bytes();index_raw=(BASE/'INDEX.json').read_bytes()
 assert pin(carrier_raw)['git_blob']=='2b900c96dbae115ab1690203038ff904e1cb2c51'
 assert pin(index_raw)['git_blob']=='f3dbcb6ea7378f2deefe4e756220088bb45257d0'
 c=json.loads(carrier_raw);index=json.loads(index_raw);packet=base64.b64decode(c['data_base64'],validate=True)
 assert c['index']==0 and c['offset']==0 and pin(packet)==c['raw']==c['packet']==index['packet']
 raw_tar=gzip.decompress(packet);wanted={r['path']:r for r in index['members']};read={};raws={}
 with tarfile.open(fileobj=io.BytesIO(raw_tar),mode='r:') as archive:
  for member in archive:
   assert member.isfile() and member.name in wanted and member.name not in read
   raw=archive.extractfile(member).read();assert pin(raw)=={k:wanted[member.name][k] for k in ('bytes','sha256','git_blob')}
   read[member.name]=pin(raw);raws[member.name]=raw
 assert set(read)==set(wanted) and len(read)==25 and sum(x['bytes'] for x in read.values())==index['raw_bytes']==1108589
 full=json.loads(raws['full-readback.json']);members={r['path']:r for r in full['all_original_members']}
 for name,raw in raws.items():
  if name.startswith('selected/'):
   original=members[name[len('selected/'):]]
   assert pin(raw)=={k:original[k] for k in ('bytes','sha256','git_blob')}
 assert len([x for x in read if x.startswith('selected/')])==15
 summary=json.loads(raws['SUMMARY.json']);assert summary['original_gate_result']=='FAILURE'
 assert summary['head']==full['head']=='ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9'
 assert full['full_member_count']==2071 and full['full_decoded_bytes']==955048603
 report={'schema':'hepta.F29.original-minimum-fresh-Git-readback.v1','native_executed':False,'qualification_granted':False,'original_failure_unchanged':True,
  'all_25_retained_members_fresh_Git_bytes_sha_git_match':True,'all_15_selected_original_members_match_full_official_ZIP_inventory':True,
  'packet':pin(packet),'carrier':pin(carrier_raw),'index':pin(index_raw),'member_count':len(read),'raw_bytes':sum(x['bytes'] for x in read.values()),
  'members':read,'elapsed_ns':time.monotonic_ns()-started}
 raw=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode();(BASE/'FULL-READBACK.json').write_bytes(raw)
 print(json.dumps({'readback':pin(raw),'elapsed_ns':report['elapsed_ns'],'members':len(read),'bytes':report['raw_bytes']},sort_keys=True))
if __name__=='__main__':main()
