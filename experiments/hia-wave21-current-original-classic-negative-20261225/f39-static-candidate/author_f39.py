"""Explicit isolated classic v9 f39-only generation; original authors untouched."""
import argparse,ast,json,re,sys
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guarded_header_read import explicit_classic_author_text
SOURCE_PIN='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
GENERATOR_PIN='2830c3ff7a19c40132b49b554d1abbbff8c41d7a566f956fc8967a1cd6172bb8'
def sha(b):return sha256(b).hexdigest()
def create(p,b):
 with p.open('xb') as f:f.write(b)
def fixture(raw):
 from hepta.hia_agent_assembly import assemble_program
 body=re.search(r'(?ms)^fn f39\(.*?^end\n',raw.decode())
 assert body and '"function":' not in body.group(0)
 body=body.group(0).replace('fn f39(','fn f1(',1)
 wrap='''hia-asm.v1 hepta.hia.program.v9 selfhost
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = call(v2,v4) {"function":"f1"}
  _ = buffer.store.u64.le(v1,v3,v5)
  v6:u32 = const() {"value":0}
  ret(v6)
end
'''
 result=(wrap+body).encode();assemble_program(result);return result
def generate(root,out):
 sys.path.insert(0,str(root))
 import tools.generate_hia_selfhost as base
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 from tools.hia_selfhost_limits import MAX_INSTRUCTIONS,MAX_BLOCKS
 assert sha((root/'tools/generate_hia_selfhost.py').read_bytes())==GENERATOR_PIN
 original=(root/'examples/hia_bootstrap/selfhost.hepta').read_bytes();assert sha(original)==SOURCE_PIN
 old,names=base.document();assert render_assembly(old).encode()==original and names['state_get32']=='f39'
 text=base.source_program();new_text=explicit_classic_author_text(text,byte_word_io=False)
 prev=ast.parse(text).body;new=ast.parse(new_text).body
 assert [x.name for x in prev]==[x.name for x in new] and [n.name for p,n in zip(prev,new) if ast.dump(p)!=ast.dump(n)]==['state_get32']
 node=next(n for n in new if n.name=='state_get32');sigs={n.name:([x.annotation.id for x in n.args.args],n.returns.id) for n in new}
 b=base.Builder(node,names,sigs,base.total_scalar_functions(new));b.statements(node.body)
 changed={'name':'f39','params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks}
 raw,n2=base.document(compact=False);assert n2==names;raw['functions'][39]=changed
 candidate=base.fold_authoring_constants(base.compact_authoring_cfg(raw))
 assert len(candidate['functions'])==len(old['functions'])==126 and [n['name'] for p,n in zip(old['functions'],candidate['functions']) if p!=n]==['f39']
 result=render_assembly(candidate).encode();checked=assemble_program(result)
 assert render_assembly(base.document()[0]).encode()==original
 blocks=lambda d:sum(len(f['blocks']) for f in d['functions'])
 instructions=lambda d:sum(len(b['ops']) for f in d['functions'] for b in f['blocks'])
 out.mkdir(mode=0o700)
 for name,data in (('candidate.hepta',result),('old-fixture.hepta',fixture(original)),('new-fixture.hepta',fixture(result))):create(out/name,data)
 counts={'original_blocks':blocks(old),'candidate_blocks':blocks(candidate),'original_instructions':instructions(old),'candidate_instructions':instructions(candidate),'max_blocks':MAX_BLOCKS,'max_instructions':MAX_INSTRUCTIONS}
 # A static capacity failure is preserved as actual result; no increased limits.
 report={'status':'PASS_STATIC_EXPLICIT_F39_ONLY_GENERATION' if counts['candidate_blocks']<=MAX_BLOCKS and counts['candidate_instructions']<=MAX_INSTRUCTIONS else 'REFUSED_ORIGINAL_STATIC_COMPILER_CAPACITY_NO_WIDEN','original_source_sha256':sha(original),'generator_sha256':GENERATOR_PIN,'candidate_source_sha256':sha(result),'candidate_core_sha256':checked.sha256,'source_functions':126,'only_changed_function':'f39','default_author_unchanged':True,'v8_keyword_unchanged':True,'counts':counts,'old_fixture_sha256':sha((out/'old-fixture.hepta').read_bytes()),'new_fixture_sha256':sha((out/'new-fixture.hepta').read_bytes())}
 create(out/'generation.json',(json.dumps(report,sort_keys=True,indent=2)+'\n').encode());print(report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();generate(a.root.resolve(),a.output.resolve())
