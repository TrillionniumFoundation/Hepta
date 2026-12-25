from pathlib import Path
d=Path(__file__).parent;r=Path.cwd()/'hia-wave21-native-ingress-layout-joint/source';p=r/'hepta/hia_original_author_source_native.py';b=p.read_text();f=b[b.index('def document_original_source('):]
f=f.replace('def document_original_source(gen,*,source,','def document_original_source_layout(gen,*,source,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,',1)
f=f.replace('    admit_totality(totality_manifest,totality_manifest_sha256);','    admit_layout(layout_manifest,layout_manifest_sha256);admit_join(join_manifest,join_manifest_sha256);admit_totality(totality_manifest,totality_manifest_sha256);',1)
f=f.replace('        queries=[]','        queries=[];join_receipts=[]\n        def join_planner(yes,no,yl,nl):\n            result=plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,manifest=join_manifest,manifest_sha256=join_manifest_sha256)\n            join_receipts.append(result[2]);return result',1)
f=f.replace('        with memo,expr:\n            Builder=make_expression_author_builder(make_memo_author_builder(gen.Builder,memo,predicate),expr)','        layout=AuthorLayoutImage(manifest=layout_manifest,manifest_sha256=layout_manifest_sha256)\n        with memo,expr,layout:\n            LayoutBuilder=make_layout_author_builder(gen.Builder,layout)\n            NativeJoinBuilder=gen._make_native_environment_join_builder(LayoutBuilder,join_planner)\n            Builder=make_expression_author_builder(make_memo_author_builder(NativeJoinBuilder,memo,predicate),expr)',1)
f=f.replace("        receipt={'schema':'hepta.hia.original-author-source-native.v1'","        verify_program(folded)\n        receipt={'schema':'hepta.hia.original-author-source-layout-native.v1'",1)
f=f.replace("return folded,names,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),lr,fr,cr,receipt","return rawdoc,folded,names,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),tuple(join_receipts),lr,fr,cr,layout.receipt(),receipt",1)
assert 'NativeJoinBuilder=gen._make_native_environment_join_builder(LayoutBuilder,join_planner)' in f and 'admit_layout(layout_manifest' in f and 'verify_program(folded)' in f and 'layout.receipt(),receipt' in f
prefix='''"""Distinct explicit 13-owner original closed source route; no hosted parser/layout selection or default change."""
from contextlib import ExitStack
from .hia_original_author_source_native import (SOURCE_SHA256,COMPILER_SHA256,_Native,_Expression,_parse_source,_canonical,sha,require)
from .hia_author_cache_native import AuthorMemoImage,make_memo_author_builder
from .hia_author_expression_plan_native import make_expression_author_builder
from .hia_author_totality_native import plan_author_scalar_totality
from .hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from .hia_author_constant_fold_native import fold_authoring_constants_native
from .hia_author_environment_join_native import plan_author_environment_join,_admit as admit_join
from .hia_author_layout_native import AuthorLayoutImage,make_layout_author_builder,_admit as admit_layout
from .hia_program import verify_program

'''
(d/'delta/hepta/hia_original_author_source_layout_native.py').write_text(prefix+f)
