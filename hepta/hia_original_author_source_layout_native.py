"""Distinct explicit 13-owner original closed source route; no hosted parser/layout selection or default change."""
from contextlib import ExitStack,nullcontext
from .hia_original_author_source_native import (SOURCE_SHA256,COMPILER_SHA256,_Native,_Expression,_parse_source,_canonical,sha,require)
from .hia_author_cache_native import AuthorMemoImage,make_memo_author_builder
from .hia_author_expression_plan_native import make_expression_author_builder
from .hia_author_totality_native import plan_author_scalar_totality
from .hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from .hia_author_constant_fold_native import fold_authoring_constants_native
from .hia_author_environment_join_native import plan_author_environment_join,_admit as admit_join
from .hia_author_layout_native import AuthorLayoutImage,make_layout_author_builder,AuthorBranchLayoutImage,make_branch_layout_author_builder,_admit as admit_layout
from .hia_author_residual_expression_native import AuthorResidualExpressionImage,make_residual_expression_author_builder,_admit as admit_residual
from .hia_program import verify_program

def document_original_source_layout(gen,*,source,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Original explicit 13-owner API and receipt unchanged."""
    return _document_original_source_layout(_branch_edges=False,**locals())

def document_original_source_layout_branch_edges(gen,*,source,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit 14-owner original-source plus inline branch argument lookup."""
    return _document_original_source_layout(_branch_edges=True,**locals())

def document_original_source_layout_branch_residual(gen,*,residual_manifest,residual_manifest_sha256,source,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Explicit original-source branch and native residual expression composition."""
    return _document_original_source_layout(_branch_edges=True,**locals())


def _document_original_source_layout(gen,*,_branch_edges,residual_manifest=None,residual_manifest_sha256=None,source,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256):
    """Exact original generated author source only. No hosted parse or fallback."""
    require(__debug__,'original author native route requires active assertions')
    require(type(source) is bytes and sha(source)==SOURCE_SHA256,'original closed author source SHA256 differs')
    from .hia_author_totality_native import _admit as admit_totality
    from .hia_author_cache_native import _admit as admit_memo
    from .hia_author_expression_plan_native import _admit as admit_expression
    from .hia_author_liveness_native import _admit as admit_liveness
    from .hia_author_forwarding_native import _admit as admit_forward
    from .hia_author_constant_fold_native import _admit as admit_fold
    admit_layout(layout_manifest,layout_manifest_sha256);admit_join(join_manifest,join_manifest_sha256);admit_totality(totality_manifest,totality_manifest_sha256);admit_memo(memo_manifest,memo_manifest_sha256);admit_expression(expression_manifest,expression_manifest_sha256);admit_liveness(liveness_manifest,liveness_manifest_sha256);admit_forward(forward_manifest,forward_manifest_sha256);admit_fold(fold_manifest,fold_manifest_sha256)
    residual_selected=residual_manifest is not None or residual_manifest_sha256 is not None
    if residual_selected:
        require(_branch_edges and residual_manifest is not None and residual_manifest_sha256 is not None,'explicit residual branch owner pins')
        admit_residual(residual_manifest,residual_manifest_sha256)
    pairs={'lexer':(lexer_manifest,lexer_manifest_sha256),'header':(header_manifest,header_manifest_sha256),'statement':(statement_manifest,statement_manifest_sha256),'parser':(parser_manifest,parser_manifest_sha256),'serializer':(serializer_manifest,serializer_manifest_sha256)}
    # All fixed tuples admitted before any mapping/native call.
    objects={k:_Native(k,*p) for k,p in pairs.items()}
    with ExitStack() as stack:
        native={k:stack.enter_context(v) for k,v in objects.items()}
        header_tables=[] if _branch_edges else None
        residual_bindings={} if residual_selected else None
        module,parse=_parse_source(source,native,header_tables=header_tables,residual_bindings=residual_bindings)
        raw,chunks=_canonical(native['serializer'],module)
        require(sha(raw)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6','original native canonical module identity differs')
        members,flags,bindings,tr=plan_author_scalar_totality(module,manifest=totality_manifest,manifest_sha256=totality_manifest_sha256)
        again,again_chunks=_canonical(native['serializer'],module);require(raw==again and chunks==again_chunks,'original author totality module changed')
        queries=[];join_receipts=[]
        def join_planner(yes,no,yl,nl):
            result=plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,manifest=join_manifest,manifest_sha256=join_manifest_sha256)
            join_receipts.append(result[2]);return result
        def predicate(builder,e):
            require(builder.total_calls==members and id(e) in bindings,'native author totality expression binding differs');idx=bindings[id(e)];decision=flags[idx-1]==1;queries.append({'node':idx,'expression_total':decision});return decision
        if _branch_edges:
            require(len(header_tables)==1,'one native original function table required')
            names,sig,_=header_tables[0]
        else:
            names=gen._source_function_names(module.body);sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in module.body}
        fs=[]
        memo=AuthorMemoImage(manifest=memo_manifest,manifest_sha256=memo_manifest_sha256);expr=_Expression(native['serializer'],manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
        # Selection belongs to two explicit entrypoints, not default authoring.
        # Both retain the same source parser/serializer and seven other owners.
        layout_type=AuthorBranchLayoutImage if _branch_edges else AuthorLayoutImage
        layout_builder=make_branch_layout_author_builder if _branch_edges else make_layout_author_builder
        layout=layout_type(manifest=layout_manifest,manifest_sha256=layout_manifest_sha256)
        residual=AuthorResidualExpressionImage(manifest=residual_manifest,manifest_sha256=residual_manifest_sha256,
            receiver=residual_bindings,totality_bindings=bindings,totality_flags=flags) if residual_selected else None
        with memo,expr,layout,(residual if residual_selected else nullcontext()):
            LayoutBuilder=layout_builder(gen.Builder,layout)
            NativeJoinBuilder=gen._make_native_environment_join_builder(LayoutBuilder,join_planner)
            MemoBuilder=make_memo_author_builder(NativeJoinBuilder,memo,predicate)
            ResidualBuilder=make_residual_expression_author_builder(MemoBuilder,residual) if residual_selected else MemoBuilder
            Builder=make_expression_author_builder(ResidualBuilder,expr)
            for n in module.body:
                b=Builder(n,names,sig,members);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
        rawdoc={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':fs};checked=verify_program(rawdoc)
        compact,lr,fr=compact_authoring_cfg_native_forwarding(rawdoc,liveness_manifest=liveness_manifest,liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,forward_manifest_sha256=forward_manifest_sha256);folded,cr=fold_authoring_constants_native(compact,manifest=fold_manifest,manifest_sha256=fold_manifest_sha256)
        verify_program(folded)
        receipt={'schema':'hepta.hia.original-author-source-layout-native.v1','source_sha256':sha(source),'parse':parse,'canonical_module_sha256':sha(raw),'canonical_module_bytes':len(raw),'canonical_module_chunks':chunks,'canonical_expression_events':expr.native_records,'native_images':{k:{'manifest_sha256':sha(v.raw),'image_sha256':sha(v.image),'native_calls':v.calls} for k,v in native.items()},'historical_compiler_sha256':COMPILER_SHA256,'matching_current_cold':False,'default_changed':False,'hosted_parse_fallback':False}
    original=(rawdoc,folded,names,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),tuple(join_receipts),lr,fr,cr,layout.receipt(),receipt)
    if _branch_edges:original=(*original,layout.branch_receipt())
    return (*original,residual.receipt()) if residual_selected else original
