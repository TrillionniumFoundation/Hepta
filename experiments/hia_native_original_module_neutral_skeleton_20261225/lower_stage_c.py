"""Future isolated hosted source lowering only; no native build or execution.
Requires reviewed exact W57 pure author source and frozen new DSL.
"""
from pathlib import Path
import ast,hashlib,json,sys
from generate_stage_c import CONSTANTS
W=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def go():
 if not __debug__:raise SystemExit('active checks required')
 p=Path(sys.argv[1]).resolve();assert p.name=='REVIEWED-BUILD-PREREG.json';f=json.loads(p.read_bytes());assert f['status']=='EXACT_REVIEWED_STAGE_C_BUILD_NOT_STARTED'
 assert sha(Path(__file__).read_bytes())==f['lower_script_sha256'] and sha((W/'generate_stage_c.py').read_bytes())==f['author_source_generator_sha256'];dsl=(W/'topology.source.dsl').read_bytes();assert sha(dsl)==f['dsl_sha256']
 r=Path(f['lowering_source_root']).resolve();assert sha((r/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==f['lowering_source_support_sha256'];assert sha((r/'tools/generate_hia_selfhost.py').read_bytes())=='adde843b4fc56cfbfea99df5fc032e22d00b22689066898f8d6aa83a0c60524c'
 out=Path(sys.argv[2]).resolve();assert not out.exists();out.mkdir()
 sys.path.insert(0,str(r))
 from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
 from hepta.hia_agent_assembly import render_assembly,assemble_program
 class Expand(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(CONSTANTS[n.id]),n)if n.id in CONSTANTS else n
 nodes=ast.fix_missing_locations(Expand().visit(ast.parse(dsl.decode('ascii')))).body
 names={n.name:'f'+str(i)for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id)for n in nodes};assert len(nodes)==len(names)==101
 total=total_scalar_functions(nodes);fs=[]
 for n in nodes:
  b=Builder(n,names,sig,total);b.statements(n.body);fs.append(dict(name=names[n.name],params=[b.param(v)for v in b.params],returns=[b.returns],effects=['read','write','trap'],entry='b0',blocks=b.blocks))
 doc=compact_authoring_cfg(dict(schema='hepta.hia.program.v9',module='native_original_author_module_topology_splice',functions=fs))
 raw=render_assembly(doc).encode('ascii');(out/'topology.hepta').write_bytes(raw)
 core=assemble_program(raw)
 fns=doc['functions'];blocks=sum(len(f['blocks'])for f in fns);maxblocks=max(len(f['blocks'])for f in fns);maxarity=max(len(x['params'])for f in fns for x in f['blocks'])
 report=dict(schema='hepta.hia.closed-original-topology-lowering.v1',reviewed_prereg_sha256=sha(p.read_bytes()),dsl_sha256=sha(dsl),source_sha256=sha(raw),source_bytes=len(raw),core_sha256=core.sha256,functions=len(fns),blocks=blocks,max_blocks_per_function=maxblocks,max_block_parameters=maxarity,original_source_caps_unchanged=True,native_compilation_started=False,matching_current_cold=False)
 report['status']='ACTUAL_HOSTED_LOWERING_IN_ORIGINAL_STATIC_CAPS' if len(raw)<=1048576 and len(fns)<=128 and blocks<=1536 and maxblocks<=256 and maxarity<=16 and all(len(f['params'])<=16 for f in fns) else 'REFUSED_ACTUAL_ORIGINAL_STATIC_CAPS'
 (out/'LOWERING.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
 assert report['status']=='ACTUAL_HOSTED_LOWERING_IN_ORIGINAL_STATIC_CAPS'
if __name__=='__main__':go()
