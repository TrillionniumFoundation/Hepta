"""Prepare an explicit private-header normal route without editing old routes."""
from pathlib import Path
import ast,difflib,hashlib,json
P=Path(__file__).resolve().parent
O=P/'original';C=P/'normal-integration-v1'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
changes=[]
def replace(text,old,new,count=1):
 assert text.count(old)==count,(old,text.count(old),count)
 changes.append({'old':old,'new':new,'occurrences':count})
 return text.replace(old,new)
sources={}
phase=(O/'tools/hia_current_core_build_phase.py').read_text()
assert pin(phase.encode())['git_blob']=='9552ce0b30c78a74a8f0c0f09d99ab1756525419'
phase=replace(phase,'"""One ordinary data or compiler-component phase; never execute the produced ELF."""',
'"""Explicit private-header compiler phase; never execute the produced ELF."""')
phase=replace(phase,'"hepta.current-budgeted-module-phase.v1"','"hepta.private-header-module-phase.v1"')
phase=replace(phase,'from hepta.hia_current_budgeted_core_contract import project_current_compiler_core',
'from hepta.hia_private_header_core_contract import project_private_header_compiler_core, CURRENT_PROFILE')
phase=replace(phase,'from tools.prepare_hia_current_budgeted_core_requests import main as requests_main',
'from tools.prepare_hia_private_header_core_requests import main as requests_main')
phase=replace(phase,'projection = project_current_compiler_core(source_raw)',
'''predecessor_path = source / config["predecessor_compiler_source"]
            predecessor_raw = read_bound("whole_predecessor_source",
                {"path": str(predecessor_path), **config["predecessor_compiler_source_pin"]})
            projection = project_private_header_compiler_core(source_raw, predecessor_raw)
            record["source_profile"] = CURRENT_PROFILE
            record["predecessor_source_pin"] = pin(predecessor_raw)''')
phase=replace(phase,'"complete-original.core.json"','"complete-private-header.core.json"')
phase=replace(phase,'if requests_main(["--source", str(source_path),',
'if requests_main(["--source", str(source_path),\n                              "--predecessor-source", str(predecessor_path),')
phase=replace(phase,'"hepta.hia.current-budgeted-core-requests.v1"','"hepta.hia.private-header-core-requests.v1"',2)
phase=replace(phase,'requests["all_127_current_functions_projected_once"]','requests["all_128_private_header_functions_projected_once"]')
phase=replace(phase,'len(requests["core_relations"]) != 127','len(requests["core_relations"]) != 128')
phase=replace(phase,'"hia_current_budgeted_core_contract.project_current_compiler_core"',
'"hia_private_header_core_contract.project_private_header_compiler_core"')
phase=replace(phase,'"prepare_hia_current_budgeted_core_requests.main"','"prepare_hia_private_header_core_requests.main"')
phase=replace(phase,'the complete 127-function current compiler requires exactly two produced objects',
'the complete 128-function private-header compiler requires exactly two produced objects')
sources['tools/hia_private_header_core_build_phase.py']=phase
phase_changes=list(changes);changes.clear()
builder=(O/'tools/build_hia_current_core_compiler.py').read_text()
assert pin(builder.encode())['git_blob']=='576fe9c99e5aebfc371542336fcfdafa2c22cb2b'
builder=replace(builder,'"""Construct the current compiler with its ordinary three batch-produced owners.',
'"""Construct the private-header compiler with ordinary batch-produced owners.')
builder=replace(builder,'"hepta.current-budgeted-module-process.v1"','"hepta.private-header-module-process.v1"')
builder=replace(builder,'"hia_current_core_build_phase.py"','"hia_private_header_core_build_phase.py"')
builder=replace(builder,'from hepta.hia_current_budgeted_core_contract import CURRENT_SOURCE',
'from hepta.hia_private_header_core_contract import CURRENT_SOURCE, PREDECESSOR_SOURCE, CURRENT_PROFILE')
builder=replace(builder,'from tools.hia_current_core_build_phase import no_ambient_selection',
'from tools.hia_private_header_core_build_phase import no_ambient_selection')
builder=replace(builder,'"hepta.current-budgeted-module-build-observation.v1"','"hepta.private-header-module-build-observation.v1"')
builder=replace(builder,'require_pin(source_raw, CURRENT_SOURCE)',
'''require_pin(source_raw, CURRENT_SOURCE)
        predecessor_path = source / PREDECESSOR_SOURCE["path"]
        predecessor_raw, _ = capture(predecessor_path)
        require_pin(predecessor_raw, PREDECESSOR_SOURCE)''')
builder=replace(builder,'"hepta.hia.current-core-normal-module-inputs.v1"','"hepta.hia.private-header-core-normal-module-inputs.v1"')
builder=replace(builder,'"actual_compiler_source_pin": pin(source_raw),',
'''"actual_compiler_source_pin": pin(source_raw),
            "predecessor_compiler_source": PREDECESSOR_SOURCE["path"],
            "predecessor_compiler_source_pin": pin(predecessor_raw),
            "source_profile": CURRENT_PROFILE,''')
builder=replace(builder,'"hepta.current-budgeted-module-phase-inputs.v1"','"hepta.private-header-module-phase-inputs.v1"')
builder=replace(builder,'"hepta.hia.current-core-compiler-build-publication.v1"','"hepta.hia.private-header-core-compiler-build-publication.v1"')
builder=replace(builder,'from hepta.hia_current_budgeted_core_compiler import prepare_compiler_manifest',
'from hepta.hia_private_header_core_compiler import prepare_compiler_manifest')
sources['tools/build_hia_private_header_core_compiler.py']=builder
builder_changes=list(changes);changes.clear()
consumer=(O/'hepta/hia_current_budgeted_core_compiler.py').read_text()
assert pin(consumer.encode())['git_blob']=='ed62853cd43facc6e0bd91061fe76a9a24414e5a'
consumer=replace(consumer,'"""Explicit ordinary compiler component for the current two-object Core build.',
'"""Explicit ordinary compiler component for the private-header two-object build.')
consumer=replace(consumer,'from .hia_current_budgeted_core_contract import (',
'from .hia_private_header_core_contract import (')
consumer=replace(consumer,'CURRENT_SOURCE, MAX_BYTES, CALL_BUDGET, PROFILE as OBJECT_PROFILE,',
'CURRENT_SOURCE, PREDECESSOR_SOURCE, CURRENT_PROFILE, MAX_BYTES, CALL_BUDGET, PROFILE as OBJECT_PROFILE,')
consumer=replace(consumer,'check_current_core_object_requests, project_current_compiler_core,',
'check_private_header_core_object_requests, project_private_header_compiler_core,')
consumer=replace(consumer,"PROFILE = 'hia.current-budgeted-core-compiler.v1-linux-x86_64'",
"PROFILE = 'hia.private-header-core-compiler.v1-linux-x86_64'")
consumer=replace(consumer,"SCHEMA = 'hepta.hia.current-budgeted-core-compiler-selection.v1'",
"SCHEMA = 'hepta.hia.private-header-core-compiler-selection.v1'")
consumer=replace(consumer,"SOURCE = _source_resource_path(CURRENT_SOURCE['path'])",
"SOURCE = _source_resource_path(CURRENT_SOURCE['path'])\nPREDECESSOR = _source_resource_path(PREDECESSOR_SOURCE['path'])")
consumer=replace(consumer,"'hepta.current-budgeted-module-build-observation.v1'","'hepta.private-header-module-build-observation.v1'")
consumer=replace(consumer,"'hepta.current-budgeted-module-phase.v1'","'hepta.private-header-module-phase.v1'")
consumer=replace(consumer,'def _admit(source, raws):','def _admit(source, predecessor_source, raws):')
consumer=replace(consumer,'projection = project_current_compiler_core(source)',
'projection = project_private_header_compiler_core(source, predecessor_source)')
consumer=replace(consumer,"requests = check_current_core_object_requests(source, raws['projection'], raws['requests'])",
"requests = check_private_header_core_object_requests(source, predecessor_source, raws['projection'], raws['requests'])")
consumer=replace(consumer,"requests['all_127_current_functions_projected_once']","requests['all_128_private_header_functions_projected_once']")
consumer=replace(consumer,"snapshots = {'source': (source, INPUT_LIMIT)}",
"predecessor_source = _read(PREDECESSOR, INPUT_LIMIT)\n    snapshots = {'source': (source, INPUT_LIMIT), 'predecessor_source': (predecessor_source, INPUT_LIMIT)}")
consumer=replace(consumer,'image, descriptor, entry, signature = _admit(source.raw, raws)',
'image, descriptor, entry, signature = _admit(source.raw, predecessor_source.raw, raws)')
consumer=replace(consumer,"'build_root': str(root), 'source': _pin(source.raw),",
"'build_root': str(root), 'source': _pin(source.raw),\n             'predecessor_source': _pin(predecessor_source.raw), 'source_profile': CURRENT_PROFILE,")
consumer=replace(consumer,"self._snapshots = [(manifest, MAX_MANIFEST_BYTES), (selected_source, INPUT_LIMIT)]",
"""selected_predecessor = _read(PREDECESSOR, INPUT_LIMIT)
        _require(_pin(selected_predecessor.raw) == value['predecessor_source'], 'selected predecessor source changed')
        self._snapshots = [(manifest, MAX_MANIFEST_BYTES), (selected_source, INPUT_LIMIT),
                           (selected_predecessor, INPUT_LIMIT)]""")
consumer=replace(consumer,"'source': value['source'], 'image': value['image'], 'descriptor': value['descriptor'],",
"'source': value['source'], 'predecessor_source': value['predecessor_source'],\n                         'source_profile': CURRENT_PROFILE, 'image': value['image'], 'descriptor': value['descriptor'],")
sources['hepta/hia_private_header_core_compiler.py']=consumer
consumer_changes=list(changes);changes.clear()
# Normal author is an independent entry, preserving the existing base author.
base=Path('/tmp/hia-native-frame-opt-001/render-source/tools/generate_hia_selfhost.py').read_text()
assert pin(base.encode())['git_blob']=='a44802ed7a96e21f4efa031980aaf12bec6ffdee'
tree=ast.parse(base);node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='document')
lines=base.splitlines(keepends=True);body=''.join(lines[node.lineno-1:node.end_lineno])
body=replace(body,'nodes=ast.parse(source_program()).body','nodes=ast.parse(specialize_private_header_reads(source_program())).body')
author='''"""Generate only the explicit private-header compiler source; old source stays unchanged."""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
import sys
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.generate_hia_selfhost import (
    ROOT, Builder, source_program, strip_redundant_store_masks, fold_authoring_literals,
    _source_function_names, total_scalar_functions, fold_single_use_authoring_casts,
    compact_authoring_cfg, render_assembly,
)
from tools.hia_selfhost_private_header_words import specialize_private_header_reads
from hepta.hia_private_header_core_contract import CURRENT_SOURCE
from hepta.hia_admitted_core_projection import _pin


'''+body+'''

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    doc, names = document()
    raw = render_assembly(doc).encode()
    if _pin(raw) != {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")}:
        raise ValueError("normal private-header author differs from its explicit fixed profile")
    output = ROOT / CURRENT_SOURCE["path"]
    if args.check:
        if output.read_bytes() != raw:
            raise ValueError("private-header output differs from its normal author")
    else:
        output.write_bytes(raw)
    print(json.dumps({"source_profile": "hepta.hia.private-header-compiler-complete-modules.v1",
        "output": CURRENT_SOURCE["path"], "pin": _pin(raw), "functions": len(names),
        "blocks": sum(len(f["blocks"]) for f in doc["functions"]),
        "operations": sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]),
        "default_source_changed": False, "native_calls": 0}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
'''
sources['tools/generate_hia_private_header_compiler.py']=author
sources['tools/hia_selfhost_private_header_words.py']=Path('/tmp/hia-native-frame-opt-001/private-state/candidate-v2/tools/hia_selfhost_private_header_words.py').read_text()
# The three already executed source-profile inputs are copied unchanged.
for rel in ('hepta/hia_private_header_core_contract.py','tools/prepare_hia_private_header_core_requests.py',
            'examples/hia_bootstrap/selfhost_private_header_word.hepta'):
 sources[rel]=(P/'candidate-v2'/rel).read_text()
for path,text in sources.items():
 target=C/path;target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as stream:stream.write(text)
 if path.endswith('.py'):ast.parse(text)
replacements={'phase':phase_changes,'builder':builder_changes,'consumer':consumer_changes}
(D:=C/'review').mkdir()
(D/'REPLACEMENTS.json').write_text(json.dumps(replacements,sort_keys=True,indent=2)+'\n')
for oldpath,newpath,name in [
 ('tools/hia_current_core_build_phase.py','tools/hia_private_header_core_build_phase.py','PHASE.diff'),
 ('tools/build_hia_current_core_compiler.py','tools/build_hia_private_header_core_compiler.py','BUILDER.diff'),
 ('hepta/hia_current_budgeted_core_compiler.py','hepta/hia_private_header_core_compiler.py','CONSUMER.diff')]:
 prior=(O/oldpath).read_text();actual=sources[newpath]
 (D/name).write_text(''.join(difflib.unified_diff(prior.splitlines(keepends=True),actual.splitlines(keepends=True),fromfile=oldpath,tofile=newpath)))
# Exact inverse for all three original whole files.
for label,oldpath,newpath in [
 ('phase','tools/hia_current_core_build_phase.py','tools/hia_private_header_core_build_phase.py'),
 ('builder','tools/build_hia_current_core_compiler.py','tools/build_hia_private_header_core_compiler.py'),
 ('consumer','hepta/hia_current_budgeted_core_compiler.py','hepta/hia_private_header_core_compiler.py')]:
 inverse=sources[newpath]
 for row in reversed(replacements[label]):
  assert inverse.count(row['new'])==row['occurrences'],(label,row['new'])
  inverse=inverse.replace(row['new'],row['old'])
 assert inverse==(O/oldpath).read_text(),label
def segments(text):
 lines=text.splitlines(keepends=True);t=ast.parse(text)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
checks={}
for label,oldpath,newpath in [
 ('phase','tools/hia_current_core_build_phase.py','tools/hia_private_header_core_build_phase.py'),
 ('builder','tools/build_hia_current_core_compiler.py','tools/build_hia_private_header_core_compiler.py'),
 ('consumer','hepta/hia_current_budgeted_core_compiler.py','hepta/hia_private_header_core_compiler.py')]:
 oldtext=(O/oldpath).read_text();newtext=sources[newpath]
 oldseg,newseg=segments(oldtext),segments(newtext)
 same=[name for name in oldseg if newseg.get(name)==oldseg[name]]
 checks[label]={'same_complete_definitions':same,'changed_definitions':[name for name in oldseg if newseg.get(name)!=oldseg[name]],'full_inverse_equal':True}
 if label=='consumer':
  assert all(name in same for name in ('CurrentCoreCompilation','NativeCurrentCoreCompiler','frame_bytes_from_maximum_index','_full_signature'))
 if label=='phase':
  tail=oldtext[oldtext.index('    except BaseException as error:\n        record["first_exception"]'):]
  assert newtext.endswith(tail)
  checks[label]['complete_except_finally_tail']=pin(tail.encode())
 if label=='builder':
  start=oldtext.index('        with (out / "stdout").open("xb")')
  end=oldtext.index('    return row\n',start)+len('    return row\n')
  owner=oldtext[start:end]
  assert owner in newtext
  checks[label]['complete_popen_cleanup_finally_block']=pin(owner.encode())
  oldt,newt=ast.parse(oldtext),ast.parse(newtext)
  for name in ('PHASES','LIMITS'):
   get=lambda t:next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(z,ast.Name) and z.id==name for z in n.targets))
   assert get(oldt)==get(newt)
summary={'schema':'hepta.audit.private-header-normal-route-static.v1','status':'SOURCE_PREPARED_UNEXECUTED',
 'source_base':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f','files':{p:pin(x.encode()) for p,x in sources.items()},
 'checks':checks,'old_files_modified':[],'native_calls':0,'project_imports':0,'actual_native_128_objects_or_manifest':False,
 'unbound_actual_component_production':True,
 'normal_author_document_relation':'only explicit source_program specialization; original Builder and transformations reused',
 'original_component_role_classes_and_abi_used':True,'default_127_untouched':True,'runtime_1918_untouched':True}
(D/'STATIC_REVIEW.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
print(json.dumps(summary,sort_keys=True))
