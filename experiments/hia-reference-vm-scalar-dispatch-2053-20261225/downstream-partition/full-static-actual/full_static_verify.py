"""Full fresh original static verifier only, exact existing fixture program sources."""
import argparse,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from static_catalog_candidate import make_candidate
def sha(b):return hashlib.sha256(b).hexdigest()
def error(e):
 if e is None:return None
 fields={}
 for k in ('code','location','related_values','phase','source_name','source_sha256','diagnostic','span'):
  if hasattr(e,k):
   v=getattr(e,k)
   try:json.dumps(v)
   except TypeError:v=repr(v)
   fields[k]=v
 return {'class':type(e).__name__,'message':str(e),'fields':fields,'cause':error(e.__cause__)}
def main(a):
 sys.path.insert(0,str(a.root))
 from hepta import hia_opcodes,hia_program,hia_agent_assembly
 orig=hia_program.check_instruction;assert orig is hia_opcodes.check_instruction
 candidate=make_candidate(hia_opcodes);assert candidate is not orig
 inputs=a.inputs;exp=json.loads((inputs/'reference-exports.worker.json').read_bytes())['reference']
 fixtures=[]
 for label in ('original','modified'):
  s=(inputs/(label+'-selfhost.hepta')).read_bytes();fixtures.append((label+'-selfhost',s,None,True,None))
 for x in exp['programs']:
  s=x['source'].encode();assert sha(s)==x['source_sha256'];fixtures.append(('exports-'+x['name'],s,x['Core_sha256'],True,None))
 for x in exp['refusals']:
  s=x['source'].encode();assert sha(s)==x['source_sha256'];fixtures.append(('refusal-'+x['name'],s,x.get('Core_sha256'),x['Core_accepted'],x.get('Core_error')))
 for x in exp['compiler_words']:
  s=x['source'].encode();fixtures.append(('word-'+x['id'],s,x['Core_sha256'],True,None))
 assert len(fixtures)==61 and len({x[0] for x in fixtures})==61
 a.output.mkdir();cores=a.output/'canonical';cores.mkdir()
 rows=[]
 def arm(fn,s):
  calls=0
  def counted(*args):
   nonlocal calls
   calls+=1
   return fn(*args)
  hia_program.check_instruction=counted
  try:
   try:
    v=hia_agent_assembly.assemble_program(s)
   except hia_program.HIAProgramRejected as e:
    return {'accepted':False,'error':error(e),'static_local_calls':calls},None
   first_calls=calls
   # Reverify the actual complete canonical bytes once, using the unchanged
   # public verifier; a VerifiedProgram receipt is never an admission bypass.
   v2=hia_program.verify_program(v)
   assert v2.canonical_bytes==v.canonical_bytes and v2.structured_bytes==v.structured_bytes
   data=v.canonical_bytes
   return {'accepted':True,'canonical_sha256':sha(data),'Core_sha256':v.sha256,'input_sha256':v.input_sha256,'canonical_bytes':len(data),'static_local_calls':calls,'first_assembly_local_calls':first_calls,'fresh_reverify_local_calls':calls-first_calls},data
  finally:hia_program.check_instruction=orig
 for name,s,expected_hash,expected_accept,expected_error in fixtures:
  x,b=arm(orig,s);y,c=arm(candidate,s)
  assert x==y and b==c,(name,x,y)
  assert x['accepted']==expected_accept,(name,x,expected_accept)
  if expected_hash is not None:assert x['Core_sha256']==expected_hash,(name,x,expected_hash)
  if expected_error is not None:assert x['error']['message']==expected_error,(name,x,expected_error)
  if b is not None:(cores/(name+'.json')).write_bytes(b)
  rows.append({'name':name,'source_sha256':sha(s),'source_bytes':len(s),'static_original_and_candidate':x})
 assert hia_program.check_instruction is orig and hia_opcodes.check_instruction is orig
 report={'status':'PASS_FULL_STATIC_VERIFIER_EXACT_EXISTING_FIXTURES','fixture_count':len(rows),
  'accepted':sum(x['static_original_and_candidate']['accepted'] for x in rows),'refused':sum(not x['static_original_and_candidate']['accepted'] for x in rows),
  'static_local_calls_per_arm':sum(x['static_original_and_candidate']['static_local_calls'] for x in rows),
  'all_actual_canonical_bytes_and_error_diagnostics_equal':True,'all_archived_expected_export_core_results_equal':True,
  'all_source_inputs_sha256':{p.name:sha(p.read_bytes()) for p in inputs.iterdir()},'runtime_execution':False,'native_execution':False,'timing_evidence':False,'rows':rows}
 (a.output/'qualification.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
 print(report['status'],report['fixture_count'],report['accepted'],report['refused'],report['static_local_calls_per_arm'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--inputs',type=Path,required=True);p.add_argument('--output',type=Path,required=True);main(p.parse_args())
