"""Offline verify compact W79 negative actual evidence and its immutable positive archive reference."""
import argparse,hashlib,json,stat,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--negative-archive',type=Path,required=True);p.add_argument('--prior-positive-archive',type=Path,required=True);p.add_argument('--prior-positive-manifest',type=Path,required=True);a=p.parse_args();assert __debug__
H=lambda b:hashlib.sha256(b).hexdigest();J=lambda p:json.loads(p.read_bytes());m=J(a.manifest);old=J(a.prior_positive_manifest)
assert m['status']=='PASS_LOCAL_COMPACT_EXACT_W79_FIVE_CROSS_OWNER_FIRST_ACTUAL_EVIDENCE_READBACK_NOT_PUSHED' and m['parent_pr']==2319 and m['parent_commit']=='7f13d8b8c1793ca44cde3771e85c8f4fd99d8294' and m['parent_tree']=='87c58a454ae6a555b53baa0c712271ddd6009901'
assert H(a.prior_positive_manifest.read_bytes())==m['prior_current_positive_manifest_sha256'] and old['parts']==m['prior_current_positive_ordered_parts'] and a.prior_positive_archive.stat().st_size==old['archive_bytes']==m['prior_current_positive_archive_bytes'] and H(a.prior_positive_archive.read_bytes())==old['archive_sha256']==m['prior_current_positive_archive_sha256'];assert a.negative_archive.stat().st_size==m['archive_bytes'] and H(a.negative_archive.read_bytes())==m['archive_sha256']
prior={x['member']:x for x in old['rows']};archive={x['member']:x for x in m['rows']};alias={x['logical_current_path']:x for x in m['aliases']};assert len(archive)==m['archive_member_count']==72 and len(alias)==m['raw_case_alias_count']==250 and not set(alias)&set(archive)
with zipfile.ZipFile(a.prior_positive_archive)as pz,zipfile.ZipFile(a.negative_archive)as z:
 assert z.testzip()is None and set(z.namelist())==set(archive) and len(z.namelist())==len(archive)
 for name,row in archive.items():
  v=z.read(name);assert len(v)==row['public_bytes'] and H(v)==row['public_sha256'] and stat.S_IMODE(z.getinfo(name).external_attr>>16)==int(row['mode'],8),name
  if not row['path_only_normalized']:assert row['original_bytes']==row['public_bytes'] and row['original_sha256']==row['public_sha256']
  else:assert row['original_sha256']!=row['public_sha256']
 cc={'exact_full_file_bytes':0,'exact_ordered_first_jsonl_rows_only':0};cache={}
 for name,r in alias.items():
  q=r['prior_archive_member'];p=prior[q];assert not p['path_only_normalized'] and p['original_sha256']==r['prior_full_member_sha256']==p['public_sha256'] and p['original_bytes']==r['prior_full_member_bytes']==p['public_bytes'] and p['mode']==r['prior_mode']==r['actual_mode'] and r['prior_member_not_normalized'] and r['actual_current_file_physically_verified']
  if q not in cache:
   b=pz.read(q);assert H(b)==p['public_sha256'] and len(b)==p['public_bytes'] and stat.S_IMODE(pz.getinfo(q).external_attr>>16)==int(p['mode'],8);cache[q]=b
  b=cache[q];relation=r['relationship'];cc[relation]+=1
  if relation=='exact_ordered_first_jsonl_rows_only':b=b''.join(b.splitlines(keepends=True)[:r['prefix_rows']]);assert len(b.splitlines())==r['prefix_rows']
  assert H(b)==r['actual_sha256'] and len(b)==r['actual_bytes'],name
 assert cc=={'exact_full_file_bytes':230,'exact_ordered_first_jsonl_rows_only':20}
 cases={n.split('/')[0]for n in alias};assert len(cases)==5
 for c in cases:
  assert len([n for n in alias if n.startswith(c+'/')])==50 and len([n for n in archive if n.startswith(c+'/')])==10
  proc=json.loads(z.read(c+'/PROCESS.json'));res=json.loads(z.read(c+'/output/CROSS-OWNER-NEGATIVE-RESULT.json'));events=[json.loads(x)for x in z.read(c+'/output/CROSS-OWNER-CURRENT.jsonl').splitlines()]
  assert proc['status']=='returned' and proc['exit']==0 and proc['timeout']==480 and [x['stage']for x in events]==['mutation-before-intended-guard','actual-original-refusal','mutation-restored'] and events[-1]['actual_original_object_or_value_restored'] and res['actual_event_count']==3 and not res['combined_success_receipt']
  assert res['actual_same_counts_before_refusal_after']['source_native']==176 and res['actual_same_counts_before_refusal_after']['statement_topologies']==126 and res['actual_same_counts_before_refusal_after']['totality_projector']==518 and res['actual_same_counts_before_refusal_after']['totality_old_kernel']==1
  assert all(res['actual_same_counts_before_refusal_after'][k]==0 for k in ('effects','factory_attempts','formal_entries','formal_layout_calls','statement_actions','typed_mode2','old_semantic','selected_verifier_calls'))
 assert m['raw_current_case_file_count']==len(alias)+sum(n.split('/')[0]in cases for n in archive)==300
 r=z.read('qualification/INDEPENDENT-FIVE-CROSS-OWNER-READBACK.json');assert H(r)==m['independent_original_sha256'];d=json.loads(r);assert d['status']=='PASS_INDEPENDENT_FIVE_FIXED_CROSS_OWNER_REFUSALS_BEFORE_BUILDER' and len(d['actual_cases'])==5
print(json.dumps({'status':'PASS_COMPACT_PUBLICATION_AND_PRIOR_IMMUTABLE_RAW_REFERENCE_READBACK','archive_members':len(archive),'actual_case_paths':300,'whole_aliases':230,'prefix_aliases':20,'five_terminal_exit0':True,'no_native_execution':True},sort_keys=True))
