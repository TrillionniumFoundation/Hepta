"""Read-only exact-revision codegen scalar-helper source eligibility inventory.

Do not import HIA, assemble, execute, transform, admit, or extract any helper.
Only digest allowlisted tracked source objects and count declared effects.
"""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
PINS={'1549':('50fa70272c8f5528172b644b21d3d5630890e451','7525e5bbc2edd81efe5c127950244954aa06df04'),
      '1911':('f8684599835bba0fbd4840ca707dbea90cfc4e6c','4ef2054d168f946ff775bd3121bd67805a097246')}
NAMES=re.compile(r'(?:arm64_encoding|arm64_scalar_lowering|arm64_scalar_packet|arm64_object_container|machine_encoding|machine_object_(?:[0-9]{3}|pool)|core_lowering_(?:[0-9]{3}|pool)|core_emitter_(?:[0-9]{3}|pool)|byte_wrapper_(?:[0-9]{3}|pool)|scalar_helper_module_(?:frontend|object)|scalar_leaf_(?:immediates_)?native|scalar_module_object)')
EXTRA=('examples/hia_bootstrap/components.hepta','examples/hia_bootstrap/selfhost.hepta',
       'tests/fixtures/hia_selfhost_original_afe63724.hepta',
       'tools/hia_compiler_scalar_helper_workspace.py','docs/HIA_REAL_COMPILER_HELPER_MODULES_V2.md',
       'docs/HIA_SCALAR_HELPER_NATIVE_FRONTEND_V3.md')
def sha(b):return hashlib.sha256(b).hexdigest()
def req(x,m):
 if not x:raise ValueError(m)
def declarations(b):
 lines=[x for x in b.decode().splitlines() if x.startswith('fn ')]
 req(bool(lines),'expected source declarations')
 effects=collections.Counter()
 for l in lines:
  m=re.search(r' effects\(([^)]*)\)',l)
  req(m is not None,'unexpected declaration syntax')
  effects[m.group(1)]+=1
 return lines,dict(sorted(effects.items()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);a=p.parse_args();repo=a.repo.resolve()
 def git(*args):return subprocess.check_output(['git','-C',str(repo),*args])
 refs={}
 for tag,(commit,tree) in PINS.items():
  req(git('rev-parse',commit+'^{tree}').decode().strip()==tree,'exact immutable tree')
  paths=git('ls-tree','-r','--name-only',commit,'--','examples/hia_bootstrap').decode().splitlines()
  rows=[]
  for n in paths:
   if not n.endswith('.hepta') or not NAMES.fullmatch(Path(n).stem):continue
   b=git('show',commit+':'+n);lines,effects=declarations(b)
   rows.append({'path':n,'bytes':len(b),'sha256':sha(b),'function_declarations':len(lines),'declaration_effect_counts':effects,'first_declared_signature':lines[0]})
  req(len(rows)==74 and sum(x['function_declarations'] for x in rows)==1255 and all(x['declaration_effect_counts']=={'read,write,trap':x['function_declarations']} for x in rows),'exact scoped nonempty effect source inventory')
  extra={}
  for n in EXTRA:
   b=git('show',commit+':'+n);x={'bytes':len(b),'sha256':sha(b)}
   if n.endswith('components.hepta'):
    lines,effects=declarations(b);pure=[x for x in lines if ' effects()' in x]
    req(len(lines)==30 and len(pure)==7,'exact mixed component source declaration inventory')
    x.update({'functions':len(lines),'declaration_effect_counts':effects,'empty_effect_predicate_declarations':pure,'entire_source_document_is_effect_zero':False})
   elif n.endswith('/selfhost.hepta') or n.endswith('hia_selfhost_original_afe63724.hepta'):
    spans=[]
    for name,h in [('f96','9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953'),('f98','5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0')]:
     m=re.findall(rb'(?ms)^fn '+name.encode()+rb'\([^\n]*\n.*?^end\n',b)
     req(len(m)==1 and sha(m[0])==h,'exact real helper source span')
     decl=m[0].splitlines()[0].decode();req(decl==f'fn {name}(v0:u64) -> (u64) effects(read,write,trap) entry(b0)','unaltered original declared effects')
     spans.append({'name':name,'span_sha256':h,'declaration':decl})
    x['real_helper_span_identity']=spans
   extra[n]=x
  refs[tag]={'commit':commit,'tree':tree,'scoped_codegen_sources':rows,'source_documents':74,'function_declarations':1255,'empty_effect_declarations':0,'whole_effect_zero_documents':0,'additional_source_declaration_metadata':extra}
 req(refs['1549']['scoped_codegen_sources']==refs['1911']['scoped_codegen_sources'] and refs['1549']['additional_source_declaration_metadata']==refs['1911']['additional_source_declaration_metadata'],'exact scoped tracked source bytes unchanged')
 result={'status':'READ_ONLY_SCOPED_PURE_COMPILER_HELPER_GRAPH_NOT_ELIGIBLE','refs':refs,'identical_scoped_source_docs':74,'original_stock_graph_invoked':False,'original_stock_refusal_claimed':False,'source_extraction':False,'source_or_effect_rewrite':False,'alternate_profile_invoked':False,'eligible_complete_effect_zero_codegen_source_graph_found':False,'scope':'closed explicit allowlist of current compiler codegen modules and documented real helper span declarations; no owner/admission/loan/install/security, no parse or execution; exact historical helper has conservative nonempty declarations, distinct effect-declared profile; mixed bootstrap component predicates are not standalone whole pure modules'}
 print(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
