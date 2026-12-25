from pathlib import Path
import hashlib,json
d=Path(__file__).parent;r=Path.cwd()/'hia-wave28-native-header-function-table-prep/overlay/hepta';p=r/'hia_original_author_source_layout_native.py';b=p.read_text()
start=b.index('def _document_original_source_layout(');f=b[start:]
f=f.replace('def _document_original_source_layout(gen,*,_branch_edges,source,','def document_original_source_layout_statement_action(gen,*,source,action_manifest,action_manifest_sha256,',1)
f=f.replace('    admit_layout(layout_manifest,layout_manifest_sha256);','    admit_action(action_manifest,action_manifest_sha256);admit_layout(layout_manifest,layout_manifest_sha256);',1)
f=f.replace('    objects={k:_Native(k,*p) for k,p in pairs.items()}','    captured={}\n    class CapturedNative(_Native):\n        def call(self,packet,cap):\n            result=super().call(packet,cap)\n            if self.key in (\'lexer\',\'header\'):\n                require(self.key not in captured,\'single actual parser descriptor capture\');captured[self.key]=result\n            return result\n    objects={k:CapturedNative(k,*p) for k,p in pairs.items()}',1)
f=f.replace('        header_tables=[] if _branch_edges else None\n        module,parse=_parse_source(source,native,header_tables=header_tables)','        module,parse=_parse_source(source,native)\n        require(set(captured)=={\'lexer\',\'header\'},\'actual original parser descriptor capture\')\n        names,sig,header_rows=project(source,captured[\'lexer\'],captured[\'header\'])',1)
a=f.index('        if _branch_edges:');z=f.index('        fs=[]',a);f=f[:a]+'''        descriptor_binding=DescriptorBinding(source,module,parse,captured['lexer'],captured['header'],flags,bindings)
'''+f[z:]
a=f.index('        # Selection belongs');z=f.index('            for n in module.body:',a)
f=f[:a]+'''        layout=AuthorBranchLayoutImage(manifest=layout_manifest,manifest_sha256=layout_manifest_sha256)
        action=AuthorStatementActionImage(manifest=action_manifest,manifest_sha256=action_manifest_sha256,descriptor_binding=descriptor_binding,queries=queries)
        with memo,expr,layout,action:
            LayoutBuilder=make_branch_layout_author_builder(gen.Builder,layout)
            NativeJoinBuilder=gen._make_native_environment_join_builder(LayoutBuilder,join_planner)
            Builder=make_statement_action_author_builder(make_expression_author_builder(make_memo_author_builder(NativeJoinBuilder,memo,predicate),expr),action)
'''+f[z:]
f=f.replace('    return (*original,layout.branch_receipt()) if _branch_edges else original','    return (*original,layout.branch_receipt(),action.receipt())',1)
assert '_branch_edges' not in f and '_source_function_names' not in f and 'project(source' in f and 'make_statement_action_author_builder(' in f
prefix='''"""Distinct explicit original closed source-and-statement native author composition; no default."""
from contextlib import ExitStack
from .hia_original_author_source_native import (SOURCE_SHA256,COMPILER_SHA256,_Native,_Expression,_parse_source,_canonical,sha,require)
from .hia_original_author_header_table import project
from .hia_author_statement_action_native import DescriptorBinding,AuthorStatementActionImage,make_statement_action_author_builder,_admit as admit_action
from .hia_author_cache_native import AuthorMemoImage,make_memo_author_builder
from .hia_author_expression_plan_native import make_expression_author_builder
from .hia_author_totality_native import plan_author_scalar_totality
from .hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from .hia_author_constant_fold_native import fold_authoring_constants_native
from .hia_author_environment_join_native import plan_author_environment_join,_admit as admit_join
from .hia_author_layout_native import AuthorBranchLayoutImage,make_branch_layout_author_builder,_admit as admit_layout
from .hia_program import verify_program

'''
(d/'delta/hepta/hia_original_author_source_statement_action_native.py').write_text(prefix+f)
m={'schema':'hepta.hia.original-author-statement-action-native.v1','source_sha256':'ef3caae8944377799261ab5865a9e953293a96932dda362147fac21195637896','core_sha256':'deed2d9aa6839af46d0bd379aa8168f41939f7dc02c3f5e9328204199b368d42','image_path':'native-author-statement-action.image.bin','image_sha256':'fce82d1894b5b9f905b80f667464bf300d74f1cfa10d39fb8baca385665b734d','compiler_sha256':'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','historical_cold_sha256':'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','matching_current_cold':False}
(d/'selection/manifest.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n')
