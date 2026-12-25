from pathlib import Path
import json,hashlib,zipfile,stat
W=Path(__file__).resolve().parent;D=W.parent;R=D.parent;H=lambda b:hashlib.sha256(b).hexdigest()
p=W/'MANIFEST.json';m=json.loads(p.read_bytes());a=W/'PUBLIC-DIAGNOSTIC-FINAL-CONTENT-READERS.zip';b=a.read_bytes()
assert m['archive_sha256']==H(b) and m['archive_bytes']==len(b) and m['archive_git_blob']==hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
assert m['parent_commit']=='4880a67e0d10ec7a43e5b32d05518f8267da4dc2' and m['parent_tree']=='8c3ea15c8d3c71153f9a5b5e04dbaab1f5012132'
assert not m['original_acceptance'] and m['original_five_timeout_preserved'] and m['original_eight_acceptance_not_claimed']
mapping={b'<DOT_WORKSPACE>':str(R).encode(),b'<FIVE_SELECTED_STAGE>':b'/tmp/hia-wave79-five-combined-selected',b'<W69_TYPED_STAGE>':b'/tmp/hia-wave69-typed-review-r2',b'<DOT_HOME>':b'/home/agent'}
count=0
with zipfile.ZipFile(a)as z:
 assert z.testzip()is None and len(z.namelist())==len(m['rows'])==41 and set(z.namelist())=={x['member']for x in m['rows']}
 for row in m['rows']:
  pub=z.read(row['member']);assert len(pub)==row['public_bytes'] and H(pub)==row['public_sha256'] and (z.getinfo(row['member']).external_attr>>16)&0o777==int(row['mode'],8)
  recovered=pub
  for k,v in mapping.items():
   assert recovered.count(k)==row['replacement_counts'].get(k.decode(),0);recovered=recovered.replace(k,v)
  p=R/row['local_path'];assert recovered==p.read_bytes() and H(recovered)==row['original_sha256'] and len(recovered)==row['original_bytes']
  assert b'/workspace/scratch/'not in pub and b'/home/agent'not in pub
  count+=row['path_only_normalized']
assert count==m['public_normalized_count']==19
r={'status':'PASS_INDEPENDENT_LOCAL_EXACT_FINAL_DIAGNOSTIC_PACKET_NO_PUSH','manifest_sha256':H((W/'MANIFEST.json').read_bytes()),'zip_sha256':H(b),'members':41,'normalized_inverse_exact':count,'all_original_local_bytes_equal':True,'all_public_paths_normalized':True,'original_acceptance':False,'native_execution':False}
(W/'PUBLICATION-LOCAL-READBACK.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(H((W/'PUBLICATION-LOCAL-READBACK.json').read_bytes()))
