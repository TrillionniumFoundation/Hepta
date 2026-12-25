"""Explicit developer composition of seven existing selected author owners.

No ordinary Builder changes, no runtime or admission route selection. The
caller supplies the exact seven existing native helper manifests and digests.
"""
import ast
from tools import generate_hia_selfhost as gen
from hepta.hia_author_totality_native import plan_author_scalar_totality, _admit as admit_totality
from hepta.hia_author_cache_native import AuthorMemoImage, make_memo_author_builder, _admit as admit_memo
from hepta.hia_author_expression_plan_native import AuthorExpressionImage, make_expression_author_builder, _admit as admit_expression
from hepta.hia_author_environment_join_native import plan_author_environment_join, _admit as admit_join
from hepta.hia_author_liveness_native import _admit as admit_liveness
from hepta.hia_author_forwarding_native import compact_authoring_cfg_native_forwarding, _admit as admit_forwarding
from hepta.hia_author_constant_fold_native import fold_authoring_constants_native, _admit as admit_fold
from hepta.hia_program import verify_program


def document_native_seven_owner(*, totality_manifest, totality_manifest_sha256,
        memo_manifest, memo_manifest_sha256, expression_manifest, expression_manifest_sha256,
        join_manifest, join_manifest_sha256, liveness_manifest, liveness_manifest_sha256,
        forward_manifest, forward_manifest_sha256, fold_manifest, fold_manifest_sha256):
    """Explicit selected author AST/memo/expression/join/Core composition.

    The seven original native implementations retain their existing checks.
    Only the developer composition is new; this does not change ordinary
    authoring, statement/guard traversal, or host relay semantics.
    """
    admit_totality(totality_manifest,totality_manifest_sha256)
    admit_memo(memo_manifest,memo_manifest_sha256)
    admit_expression(expression_manifest,expression_manifest_sha256)
    admit_join(join_manifest,join_manifest_sha256)
    admit_liveness(liveness_manifest,liveness_manifest_sha256)
    admit_forwarding(forward_manifest,forward_manifest_sha256)
    admit_fold(fold_manifest,fold_manifest_sha256)
    module=ast.parse(gen.source_program())
    native_total,flags,bindings,totality_receipt=plan_author_scalar_totality(
        module,manifest=totality_manifest,manifest_sha256=totality_manifest_sha256)
    queries=[]
    join_receipts=[]
    def expression_predicate(builder,expression):
        if builder.total_calls!=native_total or id(expression) not in bindings:
            raise ValueError("native author totality expression binding differs")
        index=bindings[id(expression)]
        decision=flags[index-1]==1
        queries.append({"node":index,"expression_total":decision})
        return decision
    def join_planner(yes,no,yl,nl):
        result=plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,
            manifest=join_manifest,manifest_sha256=join_manifest_sha256)
        join_receipts.append(result[2])
        return result
    nodes=module.body
    names=gen._source_function_names(nodes)
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    functions=[]
    memo=AuthorMemoImage(manifest=memo_manifest,manifest_sha256=memo_manifest_sha256)
    expression=AuthorExpressionImage(manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
    with memo,expression:
        NativeJoinBuilder=gen._make_native_environment_join_builder(gen.Builder,join_planner)
        NativeMemoBuilder=make_memo_author_builder(NativeJoinBuilder,memo,expression_predicate)
        NativeExpressionBuilder=make_expression_author_builder(NativeMemoBuilder,expression)
        for n in nodes:
            b=NativeExpressionBuilder(n,names,sigs,native_total)
            b.statements(n.body)
            functions.append({'name':names[n.name],'params':[b.param(x) for x in b.params],
                'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    memo_receipt=memo.receipt()
    expression_receipt=expression.receipt()
    raw={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':functions}
    checked_raw=verify_program(raw)
    compact,live_receipts,forward_receipt=compact_authoring_cfg_native_forwarding(raw,
        liveness_manifest=liveness_manifest,liveness_manifest_sha256=liveness_manifest_sha256,
        forward_manifest=forward_manifest,forward_manifest_sha256=forward_manifest_sha256)
    folded,fold_receipt=fold_authoring_constants_native(compact,manifest=fold_manifest,
        manifest_sha256=fold_manifest_sha256)
    verify_program(folded)
    return raw,folded,names,{**totality_receipt,'selected_builder_expression_queries':queries,
        'raw_author_core_sha256':checked_raw.sha256},memo_receipt,expression_receipt,tuple(join_receipts),live_receipts,forward_receipt,fold_receipt
