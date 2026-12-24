#!/usr/bin/env python3
"""Source-only explicit review projection of original #1406 typed finite add.

The original parser, verifier, VM, physical adapter and receipt schema are
unmodified. This wrapper does not compile, execute, rebind physical images
or broaden admission. New raw hardware packet candidates are intentionally
incompatible with the original finite-status typed contract.
"""
import argparse,copy,hashlib,json,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
ORIG='5feb9013cd155f52ac0970856fc44760bbbd4eb3';ORIG_TREE='c78f79dc58fcb0c4e0516afb49b046f4360caa1f'
DIR='experiments/hia_typed_binary64_20261224/'
SOURCE_PINS={
 DIR+'typed.py':'99e3dd579c34f602e5d2da52c1ae6b480863053c3427f8658258391b6bd22579',
 DIR+'qualify_typed.py':'4f9f7a3b9ff19b0624ef30dddda7a064a297c0adf5a52056cda9bb481163fe2f',
 'experiments/hia_binary64_leaf_20261224/emit.py':'75459e5909f840a8429bfe8e33544df2b7e2503eb1ff1612f0e338e81fab658f',
 'experiments/hia_binary64_leaf_20261224/verify.py':'9e805f10fbe003c4eb2a84b806699de505753b63771336f720fa2dca0201ae15',
 'experiments/hia_binary64_leaf_20261224/qualify.py':'2f38991ec41e8e3c319f724d497b15f3c3e2539a389aa16191702c7405593b19',
 'experiments/hia_binary64_leaf_20261224/observer.c':'8557359245fd28824e8fbe839399bd674ab8c2a4e49617a5ce062a1ddd0b29a4',
 'hepta/hia_safe_core_leaf_elf.py':'57e177e703756efbe72d02f197c74625d28ac50347e04e29b90a5a59226ea657'}
REQUEST='hepta.hia.experimental.legacy-typed-map-review-request.v1';RESULT='hepta.hia.experimental.legacy-typed-map-review.v1'
PROFILE='hepta.hia.experimental.fp-scalar.finite-rne-add-status.v1';ADAPTER='hepta.hia.experimental.x86_64.binary64-add-finite-rne.v1'
SCHEMA='hepta.hia.experimental.fp-scalar-program.v1';MAP='hepta.hia.experimental.fp-scalar-source-map.v1'
CONTRACT={'operation':'f64.add.rne.finite.status','rounding':'rne','nonfinite_input':'status-1-zero-bits','overflow':'ieee-infinity','fp_environment':'private-masked-exceptions-restore-caller','argument_types':['f64','f64'],'result_types':['u64','f64'],'physical_abi':'rdi/rsi bits -> rax status,rdx result bits'}
FIELDS={'schema','profile','physical_adapter','target_scope','source_sha256','contract'}
TOKEN_KEYS={'schema','module','export','fn','a','b','atype','btype','retstatus','retfp','entry','block','status','statustype','result','resulttype','opcode','arg0','arg1','out0','out1'}
EDGES=[('fn','export','export-to-function'),('block','entry','entry-to-block'),('a','arg0','argument-definition-to-use'),('b','arg1','argument-definition-to-use'),('status','out0','result-definition-to-return'),('result','out1','result-definition-to-return')]
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def wire(v):return (json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def require(ok,why):
 if not ok:raise ValueError(why)
def git(root,*a):return subprocess.check_output(['git','-C',str(root),*a])
def verify_original(root,zroot):
 root=root.resolve(strict=True);zroot=zroot.resolve(strict=True)
 require(git(root,'rev-parse','HEAD').decode().strip()==CORE and git(root,'rev-parse','HEAD^{tree}').decode().strip()==TREE and git(root,'rev-parse',ORIG+'^{tree}').decode().strip()==ORIG_TREE and not git(root,'status','--short'),'exact clean stock and original experiment tree required')
 records={}
 for path,sha in SOURCE_PINS.items():
  old=git(root,'show',ORIG+':'+path);current=(root/path).read_bytes();require(old==current and pin(old)['sha256']==sha,'original unchanged source preimage differs '+path);records[path]=pin(old)
 sys.path[:0]=[str(root),str(zroot)];import z3;require(z3.get_version_string()=='4.15.4','exact existing solver dependency')
 from experiments.hia_typed_binary64_20261224 import typed
 require(typed.PROFILE==PROFILE and typed.MACHINE_PROFILE==ADAPTER and typed.SCHEMA==SCHEMA and typed.MAP_SCHEMA==MAP and typed.OP==CONTRACT['operation'],'original exact profile descriptor differs')
 require((typed.__file__ and Path(typed.__file__).resolve())==root/DIR/'typed.py','unexpected legacy parser module resolution')
 return typed,records
def refusal(code,detail):
 return {'schema':RESULT,'status':'refused','code':code,'detail':detail,'execution_authority':'none','ordinary_typed_FP':False,'installed_MCP_tool':False,'compiled_or_executed_by_wrapper':False}
def review(typed,records,source,request):
 if type(request) is not dict or set(request)!=FIELDS or request.get('schema')!=REQUEST:return refusal('E_REQUEST_SCHEMA','exact explicit legacy typed-map review request required')
 if request['profile']!=PROFILE:return refusal('E_PROFILE','only original #1406 finite-RNE-add-status experimental typed profile')
 if request['physical_adapter']!=ADAPTER:return refusal('E_ADAPTER_SCOPE','only original finite-add pair-return physical adapter; no raw hardware packet substitution')
 if request['target_scope'] not in ('source-only','linux-x86_64-legacy-diagnostic'):return refusal('E_TARGET_SCOPE','original typed physical adapter proved only x86-64 raw integer status/result ABI')
 if request['contract']!=CONTRACT:return refusal('E_CONTRACT','exact original finite-input status and two-result ABI contract required')
 if type(source) is not bytes or not 0<len(source)<=typed.MAX_SOURCE:return refusal('E_SOURCE_BOUND','bounded immutable original ASCII source required')
 if request['source_sha256']!=pin(source)['sha256']:return refusal('E_SOURCE_PIN','request source identity differs')
 try:checked,mapping=typed.assemble_typed(source,profile=PROFILE);again=typed.verify_typed(checked.canonical_bytes,profile=PROFILE)
 except typed.TypedRejected as e:return refusal('E_ORIGINAL_TYPED_REJECTION',str(e))
 require(again==checked,'original exact checked typed core re-admission differs')
 require(mapping['schema']==MAP and mapping['source_sha256']==pin(source)['sha256'] and mapping['core_sha256']==checked.sha256 and mapping['standard_source_map'] is False and set(mapping['spans'])==TOKEN_KEYS,'original map identity or token inventory differs')
 spans=mapping['spans'];ordered=sorted(spans.items(),key=lambda v:v[1]['byte_start']);previous=0
 for name,pos in ordered:
  a,b=pos['byte_start'],pos['byte_end'];require(type(a) is int and type(b) is int and previous<=a<b<=len(source),'non-overlapping source byte span required '+name);previous=b
  line=source.count(b'\n',0,a)+1;col=a-source.rfind(b'\n',0,a)
  require(pos['line']==line and pos['column']==col and source[a:b].decode('ascii')==pos['lexeme'],'independent exact line/column/lexeme mismatch '+name)
 bindings=[]
 for defining,use,role in EDGES:
  require(spans[defining]['lexeme']==spans[use]['lexeme'],'original typed binding differs '+role)
  bindings.append({'role':role,'definition_token':defining,'use_token':use,'lexeme':spans[defining]['lexeme'],'definition_span':spans[defining],'use_span':spans[use]})
 require(spans['atype']['lexeme']==spans['btype']['lexeme']==spans['resulttype']['lexeme']==spans['retfp']['lexeme']=='f64' and spans['retstatus']['lexeme']==spans['statustype']['lexeme']=='u64' and spans['opcode']['lexeme']==CONTRACT['operation'],'exact original types/op differ')
 return {'schema':RESULT,'status':'review_projection','source':pin(source),'original_profile':PROFILE,'original_physical_adapter':ADAPTER,'original_commit':ORIG,'original_tree':ORIG_TREE,'exact_original_source_preimages':records,'contract':CONTRACT,'requested_scope':request['target_scope'],'typed_core':json.loads(checked.canonical_bytes),'typed_core_identity':pin(checked.canonical_bytes),'original_source_map':mapping,'original_source_map_identity':pin(typed.wire(mapping)),'independent_original_span_count':len(spans),'source_map_bindings':bindings,'descriptor':typed.describe_profile(),'incompatible_distinct_profiles':['#1638 all-encoding raw-u64 one-result hardware packets','#1642 raw-u64 triple one-result mixed hardware packet','#1645 review-only contextual pure/mixed source selection'],'execution_authority':'none','ordinary_typed_FP':False,'installed_MCP_tool':False,'compiled_or_executed_by_wrapper':False}
def validate_projection(typed,records,source,request,raw):
 expected=review(typed,records,source,request);require(expected['status']=='review_projection' and wire(expected)==raw,'stale or forged legacy source/Core/map/contract/authority projection');return expected
def parse(raw):
 require(type(raw) is bytes and 0<len(raw)<=16384,'bounded explicit request JSON')
 def unique(rows):
  d={}
  for k,v in rows:require(k not in d,'duplicate JSON key');d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:require(False,'nonfinite JSON constant'))
def main():
 p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--z3-package',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--request',type=Path,required=True);a=p.parse_args();typed,records=verify_original(a.hepta,a.z3_package)
 require(a.source.stat().st_size<=4096 and a.request.stat().st_size<=16384,'bounded source/request file')
 result=review(typed,records,a.source.read_bytes(),parse(a.request.read_bytes()));require(not git(a.hepta,'status','--short'),'stock source changed');print(wire(result).decode(),end='')
if __name__=='__main__':main()
