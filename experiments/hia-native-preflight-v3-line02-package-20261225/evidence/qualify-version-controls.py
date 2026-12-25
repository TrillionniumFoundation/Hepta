"""Independent actual selected CLI mismatch/owner controls; no source changes."""
import sys,os,json
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from contextlib import ExitStack
from hepta import hia_native_helpers as helpers
from hepta.hia_local_pure_display_cli import run_local_pure_mapped_display_cli,run_local_pure_pretty_display_cli
from hepta.hia_local_pure_graph_display_cli import run_local_pure_graph_display_cli
from hepta.hia_local_pure_graph_cli import _LOCAL_PURE_GRAPH_V1
from hepta.hia_producer_scope_state import LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1
from hepta.hia_assembly_eof_diagnostic_v2 import NativeAssemblyEofDiagnosticV2
from hepta.hia_assembly_preflight_diagnostic_v3 import NativeAssemblyPreflightDiagnosticV3
from hepta.hia_source_line_span_v2_explicit import ExplicitSourceLineSpanV2
from hepta.hia_source_line_span_explicit import ExplicitSourceLineSpan
H=lambda p:sha256(Path(p).read_bytes()).hexdigest()
W=Path(sys.argv[1]);out=Path(sys.argv[2]);art=json.loads((W/'package/artifacts-local.json').read_text());proof=W/'package/source-proof'
fixture=W/'prior-1993/fixtures/legacy-1-0.hia'
def manifest(n):path=str(proof/(n+'.json'));return path,H(path)
b,bp=manifest('assembly-only')
common=dict(helper_bundle=b,helper_sha256=bp,profile='assembly-only')
for k in ('cli','core','parser','identity','diagnostic'):
 common[k+'_manifest'],common[k+'_sha256']=art[k],H(art[k])
for k,stem in [('reason','reason'),('grammar','grammar')]:
 common[k+'_manifest'],common[k+'_sha256']=manifest(stem)
p3,p3sha=manifest('parser-v3');l2,l2sha=manifest('line02');l1,l1sha=manifest('line')
routes={'mapped':(run_local_pure_mapped_display_cli,common),'pretty':(run_local_pure_pretty_display_cli,dict(common,pretty_manifest=art['pretty'],pretty_sha256=H(art['pretty']),canonical_manifest=art['canonical'],canonical_sha256=H(art['canonical'])))}
routes['graph']=(run_local_pure_graph_display_cli,dict(routes['pretty'][1],graph_manifest=art['graph'],graph_sha256=H(art['graph'])))
rows=[]
def forbidden(*a,**k):raise AssertionError('unexpected parser or line native dispatch')
for route,(fn,kw) in routes.items():
 cases={
 'old_parser_new_version':dict(diagnostic_version=3,parser_manifest=art['parser'],parser_sha256=H(art['parser']),line_manifest=l2,line_sha256=l2sha),
 'new_parser_old_version':dict(diagnostic_version=2,parser_manifest=p3,parser_sha256=p3sha,line_manifest=l1,line_sha256=l1sha),
 'old_line_new_version':dict(diagnostic_version=3,parser_manifest=p3,parser_sha256=p3sha,line_manifest=l1,line_sha256=l1sha),
 'new_line_old_version':dict(diagnostic_version=2,parser_manifest=art['parser'],parser_sha256=H(art['parser']),line_manifest=l2,line_sha256=l2sha),
 'invalid_boolean_version':dict(diagnostic_version=True,parser_manifest=p3,parser_sha256=p3sha,line_manifest=l2,line_sha256=l2sha),
 'bad_parser_digest':dict(diagnostic_version=3,parser_manifest=p3,parser_sha256='0'*64,line_manifest=l2,line_sha256=l2sha),
 }
 for name,over in cases.items():
  with ExitStack() as stack:
   for cls,attr in [(NativeAssemblyEofDiagnosticV2,'_render'),(NativeAssemblyPreflightDiagnosticV3,'_render'),(ExplicitSourceLineSpanV2,'span'),(ExplicitSourceLineSpan,'span')]:
    stack.enter_context(patch.object(cls,attr,side_effect=forbidden))
   try:fn(['check-assembly',str(fixture)],**{**kw,**over})
   except ValueError as e:rows.append({'route':route,'case':name,'error':str(e),'no_native_dispatch':True})
   else:raise AssertionError((route,name,'unexpected accept'))
  assert not helpers.native_helpers_scope_active() and all(v.get() is None for v in (LOCAL_PURE_MAPPED_SOURCE_V1,LOCAL_PURE_PARSER_SSA_V2,LOCAL_PURE_PRETTY_JSON_V1,_LOCAL_PURE_GRAPH_V1))
assert len(rows)==18
out.write_text(json.dumps({'status':'PASS','rows':rows,'scope_restored':True},sort_keys=True,indent=2)+'\n')
print('18 actual mixed version/digest refusal controls PASS')
