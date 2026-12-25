"""Distinct original closed-source selected native Core envelope byte composition; no default."""
from contextlib import ExitStack
from .hia_original_author_source_native import (SOURCE_SHA256,COMPILER_SHA256,_Native,_Expression,_parse_source,_canonical,sha,require)
from .hia_original_author_header_table import project
from .hia_author_statement_action_native import DescriptorBinding,AuthorStatementActionImage,make_statement_action_author_builder,_admit as admit_action
from .hia_author_residual_expression_native import AuthorResidualExpressionImage,make_residual_expression_author_builder,_admit as admit_residual
from .hia_author_cache_native import AuthorMemoImage,make_memo_author_builder
from .hia_author_expression_plan_native import make_expression_author_builder
from .hia_author_totality_native import plan_author_scalar_totality
from .hia_author_forwarding_native import compact_authoring_cfg_native_forwarding
from .hia_author_constant_fold_native import fold_authoring_constants_native
from .hia_author_environment_join_native import plan_author_environment_join,_admit as admit_join
from .hia_author_layout_native import AuthorBranchLayoutImage,make_branch_layout_author_builder,_admit as admit_layout
from .hia_program import verify_program

from .hia_author_envelope_native import AuthorEnvelopeImage,EnvelopeCollector,EnvelopeLayoutImage,EnvelopeOperationImage,make_envelope_layout_builder,_admit as admit_envelope,ordered
import json

def _document_original_source_layout_envelope(gen,*,source,envelope_manifest,envelope_manifest_sha256,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,operation_json_manifest=None,operation_json_manifest_sha256=None,verify_selected_bytes=False,polarity_manifest=None,polarity_manifest_sha256=None,return_adaptation_v2=False,lmr_manifest=None,lmr_manifest_sha256=None,fwm_manifest=None,fwm_manifest_sha256=None,fmr_manifest=None,fmr_manifest_sha256=None,root_tape_manifest=None,root_tape_manifest_sha256=None,span_tape_manifest=None,span_tape_manifest_sha256=None,module_tape_manifest=None,module_tape_manifest_sha256=None,expression_route_manifest=None,expression_route_manifest_sha256=None,signature_table_manifest=None,signature_table_manifest_sha256=None,typed_request_manifest=None,typed_request_manifest_sha256=None,formal_entry_manifest=None,formal_entry_manifest_sha256=None,totality_projection_manifest=None,totality_projection_manifest_sha256=None,statement_route_manifest=None,statement_route_manifest_sha256=None,name_environment_manifest=None,name_environment_manifest_sha256=None):
    """Exact original generated author source only. No hosted parse or fallback."""
    require(__debug__,'original author native route requires active assertions')
    from ._w83_four_observation import active_observer
    _w83=active_observer()
    if _w83 is not None:
        require(all(x is not None for x in (formal_entry_manifest,totality_projection_manifest,statement_route_manifest,typed_request_manifest,expression_route_manifest)),'W83 exact four-only selected observation')
    _w85=None
    if _w83 is not None:
        from ._w85_ordered_env_mutation_native import active_mutation
        _w85=active_mutation(_w83)
    require(type(source) is bytes and sha(source)==SOURCE_SHA256,'original closed author source SHA256 differs')
    from .hia_author_totality_native import _admit as admit_totality
    from .hia_author_cache_native import _admit as admit_memo
    require(type(return_adaptation_v2) is bool and (not return_adaptation_v2 or (verify_selected_bytes is True and operation_json_manifest is not None and operation_json_manifest_sha256 is not None)),'explicit selected19 immutable-byte return v2 scope')
    if return_adaptation_v2:
        from .hia_author_expression_plan_v2_native import OriginalExpressionV2 as ExpressionOwner,_admit as admit_expression
    else:
        from .hia_author_expression_plan_native import _admit as admit_expression
        ExpressionOwner=_Expression
    from .hia_author_liveness_native import _admit as admit_liveness
    from .hia_author_forwarding_native import _admit as admit_forward
    from .hia_author_constant_fold_native import _admit as admit_fold
    admit_residual(residual_manifest,residual_manifest_sha256);admit_action(action_manifest,action_manifest_sha256);admit_layout(layout_manifest,layout_manifest_sha256);admit_join(join_manifest,join_manifest_sha256);admit_totality(totality_manifest,totality_manifest_sha256);admit_memo(memo_manifest,memo_manifest_sha256);admit_expression(expression_manifest,expression_manifest_sha256);admit_liveness(liveness_manifest,liveness_manifest_sha256);admit_forward(forward_manifest,forward_manifest_sha256);admit_fold(fold_manifest,fold_manifest_sha256)
    from .hia_author_operation_record_native import make_operation_author_builder,_admit as admit_operation
    admit_operation(operation_manifest,operation_manifest_sha256);admit_envelope(envelope_manifest,envelope_manifest_sha256)
    json_selected=operation_json_manifest is not None or operation_json_manifest_sha256 is not None
    require(type(verify_selected_bytes) is bool and (not verify_selected_bytes or json_selected),'immutable byte verification requires selected native operation JSON')
    if json_selected:
        require(operation_json_manifest is not None and operation_json_manifest_sha256 is not None,'explicit native operation JSON manifest pair')
        from .hia_author_operation_json_native import AuthorOperationJsonImage,_admit as admit_opjson
        admit_opjson(operation_json_manifest,operation_json_manifest_sha256)
    polarity_selected=polarity_manifest is not None or polarity_manifest_sha256 is not None
    if polarity_selected:
        require(verify_selected_bytes and json_selected and polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit polarity requires selected immutable native bytes and exact manifest pair')
        from .hia_author_short_circuit_polarity_native import AuthorShortCircuitPolarityImage,make_residual_expression_polarity_author_builder,_admit as admit_polarity
        admit_polarity(polarity_manifest,polarity_manifest_sha256)
    materializer_values=(lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)
    graph_selected=any(v is not None for v in materializer_values)
    if graph_selected:
        require(return_adaptation_v2 and polarity_selected and verify_selected_bytes and json_selected and all(v is not None for v in materializer_values),'explicit flat v2 polarity graph profile requires all materializer manifest values')
        from .hia_author_graph_materialization_native import _admit_graph_materializer_set,_materialize_closed_original_graph
        materializer_pins={'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
        materializer_admitted=_admit_graph_materializer_set(**materializer_pins)
    root_tape_selected=root_tape_manifest is not None or root_tape_manifest_sha256 is not None
    root_tape_object=None
    if root_tape_selected:
        require(graph_selected and root_tape_manifest is not None and root_tape_manifest_sha256 is not None,'explicit graph root neutral tape requires exact pair')
        from .hia_original_author_root_tape_native import _OriginalRootTape
        root_tape_object=_OriginalRootTape(root_tape_manifest,root_tape_manifest_sha256)
    span_tape_selected=span_tape_manifest is not None or span_tape_manifest_sha256 is not None
    span_tape_object=None
    if span_tape_selected:
        require(graph_selected and not root_tape_selected and span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'exclusive explicit graph span neutral tape requires exact pair')
        from .hia_original_author_span_tape_native import _OriginalSpanTape,_OriginalExpressionV2Span
        span_tape_object=_OriginalSpanTape(span_tape_manifest,span_tape_manifest_sha256)
    module_tape_selected=module_tape_manifest is not None or module_tape_manifest_sha256 is not None
    module_tape_object=None
    if module_tape_selected:
        require(span_tape_selected and graph_selected and module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit native module tape requires exact span and module pairs')
        from .hia_original_author_module_tape_native import _OriginalModuleTape
        module_tape_object=_OriginalModuleTape(module_tape_manifest,module_tape_manifest_sha256)
    expression_route_selected=expression_route_manifest is not None or expression_route_manifest_sha256 is not None
    expression_route_object=None
    if expression_route_selected:
        require(module_tape_selected and span_tape_selected and polarity_selected and graph_selected and expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires exact module/span/polarity/graph and route pair')
        from .hia_original_author_expression_route_native import _OriginalExpressionRoute,make_routed_expression_builder
        expression_route_object=_OriginalExpressionRoute(expression_route_manifest,expression_route_manifest_sha256)
    typed_values=(signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)
    typed_request_selected=any(v is not None for v in typed_values)
    typed_request_object=None
    if typed_request_selected:
        require(expression_route_selected and module_tape_selected and span_tape_selected and return_adaptation_v2 and all(v is not None for v in typed_values),'explicit mode2 typed request requires exact mode0/mode1/member pairs')
        from .hia_original_author_typed_request_native import _OriginalTypedRequest,_OriginalExpressionV2SpanTyped,make_typed_request_builder
        typed_request_object=_OriginalTypedRequest(*typed_values)
    formal_entry_selected=formal_entry_manifest is not None or formal_entry_manifest_sha256 is not None
    formal_entry_object=None
    if formal_entry_selected:
        require(typed_request_selected and module_tape_selected and formal_entry_manifest is not None and formal_entry_manifest_sha256 is not None,'explicit formal entry requires exact mode0/1/2 and formal pair')
        from .hia_original_author_formal_entry_native import _OriginalFormalEntry,make_native_formal_entry_builder
        formal_entry_object=_OriginalFormalEntry(formal_entry_manifest,formal_entry_manifest_sha256)
    totality_projection_selected=totality_projection_manifest is not None or totality_projection_manifest_sha256 is not None
    totality_projection_object=None
    if totality_projection_selected:
        require(typed_request_selected and module_tape_selected and totality_projection_manifest is not None and totality_projection_manifest_sha256 is not None,'explicit totality projection requires exact mode0/1/2 and projector pair')
        from .hia_original_author_totality_projection_native import _OriginalTotalityProjection
        totality_projection_object=_OriginalTotalityProjection(totality_projection_manifest,totality_projection_manifest_sha256,totality_manifest,totality_manifest_sha256)
    statement_route_selected=statement_route_manifest is not None or statement_route_manifest_sha256 is not None
    statement_route_object=None
    if statement_route_selected:
        require(typed_request_selected and module_tape_selected and statement_route_manifest is not None and statement_route_manifest_sha256 is not None,'explicit statement route requires exact mode0/1/2 and statement pair')
        from .hia_original_author_statement_route_native import _OriginalStatementRoute,make_statement_route_builder
        statement_route_object=_OriginalStatementRoute(statement_route_manifest,statement_route_manifest_sha256)
    name_environment_selected=name_environment_manifest is not None or name_environment_manifest_sha256 is not None
    if _w83 is not None and name_environment_selected:
        require(_w85 is not None,'W88 combined observation requires explicit private lexical mutation scope')
    name_environment_object=None
    if name_environment_selected:
        require(typed_request_selected and name_environment_manifest is not None and name_environment_manifest_sha256 is not None,'explicit Name identity requires complete mode0/mode1/mode2 and exact pair')
        from .hia_original_author_name_environment_native import _OriginalNameEnvironment,_OriginalNameResidual
        name_environment_object=_OriginalNameEnvironment(name_environment_manifest,name_environment_manifest_sha256)
    pairs={'lexer':(lexer_manifest,lexer_manifest_sha256),'header':(header_manifest,header_manifest_sha256),'statement':(statement_manifest,statement_manifest_sha256),'parser':(parser_manifest,parser_manifest_sha256),'serializer':(serializer_manifest,serializer_manifest_sha256)}
    # All fixed tuples admitted before any mapping/native call.
    captured={}
    class CapturedNative(_Native):
        def call(self,packet,cap):
            result=super().call(packet,cap)
            if self.key in ('lexer','header'):
                require(self.key not in captured,'single actual parser descriptor capture');captured[self.key]=result
            return result
    objects={k:CapturedNative(k,*p) for k,p in pairs.items()}
    with ExitStack() as stack:
        if _w85 is not None:
            require(formal_entry_selected and totality_projection_selected and statement_route_selected and typed_request_selected and expression_route_selected and return_adaptation_v2 and graph_selected and polarity_selected and module_tape_selected,'W85 exact four-only selected owner profile')
            stack.enter_context(_w85)
        native={k:stack.enter_context(v) for k,v in objects.items()}
        residual_bindings={}
        if module_tape_selected:
            selected_span=stack.enter_context(span_tape_object)
            selected_module=stack.enter_context(module_tape_object)
            if totality_projection_selected:selected_totality_projection=stack.enter_context(totality_projection_object)
            parser_options={}
            if formal_entry_selected:
                selected_formal=stack.enter_context(formal_entry_object)
                parser_options['formal_entry']=selected_formal
            if statement_route_selected:
                selected_statement_route=stack.enter_context(statement_route_object)
                parser_options['statement_route']=selected_statement_route
            module,parse=_parse_source(source,native,residual_bindings=residual_bindings,span_tape=selected_span,module_tape=selected_module,**parser_options)
        elif span_tape_selected:
            selected_span=stack.enter_context(span_tape_object)
            module,parse=_parse_source(source,native,residual_bindings=residual_bindings,span_tape=selected_span)
        elif root_tape_selected:
            selected_root=stack.enter_context(root_tape_object)
            module,parse=_parse_source(source,native,residual_bindings=residual_bindings,root_tape=selected_root)
        else:
            module,parse=_parse_source(source,native,residual_bindings=residual_bindings)
        require(set(captured)=={'lexer','header'},'actual original parser descriptor capture')
        if typed_request_selected:
            selected_typed=stack.enter_context(typed_request_object)
            selected_typed.capture_table(source,captured['lexer'],captured['header'])
        names,sig,header_rows=project(source,captured['lexer'],captured['header'])
        if typed_request_selected:
            selected_typed.witness_table(names,sig,header_rows)
        if module_tape_selected:
            if totality_projection_selected:
                raw,chunks=selected_module.canonicalize(native['serializer'],selected_span,module,totality_projection=selected_totality_projection)
            else:
                raw,chunks=selected_module.canonicalize(native['serializer'],selected_span,module)
        else:
            raw,chunks=_canonical(native['serializer'],module)
        require(sha(raw)=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6','original native canonical module identity differs')
        if totality_projection_selected:
            members,flags,bindings,tr=selected_totality_projection.plan(module)
        else:
            members,flags,bindings,tr=plan_author_scalar_totality(module,manifest=totality_manifest,manifest_sha256=totality_manifest_sha256)
        if module_tape_selected:
            again,again_chunks=selected_module.canonicalize(native['serializer'],selected_span,module)
        else:
            again,again_chunks=_canonical(native['serializer'],module)
        require(raw==again and chunks==again_chunks,'original author totality module changed')
        if expression_route_selected:
            selected_route=stack.enter_context(expression_route_object)
            selected_route.bind(selected_span,selected_module,residual_bindings)
            if typed_request_selected:
                selected_typed.bind_router(selected_route)
                if formal_entry_selected:selected_formal.bind_order(module,selected_module,selected_typed)
            if name_environment_selected:
                selected_name_environment=stack.enter_context(name_environment_object)
                selected_name_environment.bind_router(selected_route)
        queries=[];join_receipts=[]
        def join_planner(yes,no,yl,nl):
            if _w83 is None:
                result=plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,manifest=join_manifest,manifest_sha256=join_manifest_sha256)
            else:
                from .hia_author_environment_join_native import _w83_plan_author_environment_join
                result=_w83_plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,manifest=join_manifest,manifest_sha256=join_manifest_sha256,obs=_w83)
            join_receipts.append(result[2]);return result
        def predicate(builder,e):
            require(builder.total_calls==members and id(e) in bindings,'native author totality expression binding differs');idx=bindings[id(e)];decision=flags[idx-1]==1;queries.append({'node':idx,'expression_total':decision});return decision
        descriptor_binding=DescriptorBinding(source,module,parse,captured['lexer'],captured['header'],flags,bindings)
        if statement_route_selected:selected_statement_route.bind_module(module,selected_module,descriptor_binding)
        if formal_entry_selected and statement_route_selected:
            require(selected_formal.order==selected_statement_route.order and selected_formal.order_raw==selected_statement_route.order_raw and all(selected_formal.bindings[i][0] is selected_statement_route.functions[i]['function'] for i in selected_formal.order),'combined exact native formal/statement function order and identity')
        fs=[]
        memo=AuthorMemoImage(manifest=memo_manifest,manifest_sha256=memo_manifest_sha256)
        if typed_request_selected:
            expr=_OriginalExpressionV2SpanTyped(native['serializer'],span_tape=selected_span,residual_bindings=residual_bindings,manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
        elif span_tape_selected:
            expr=_OriginalExpressionV2Span(native['serializer'],span_tape=selected_span,residual_bindings=residual_bindings,manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
        else:
            expr=ExpressionOwner(native['serializer'],manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)
        collector=EnvelopeCollector(source,captured['lexer'],captured['header'],header_rows)
        layout=EnvelopeLayoutImage(collector=collector,manifest=layout_manifest,manifest_sha256=layout_manifest_sha256)
        action=AuthorStatementActionImage(manifest=action_manifest,manifest_sha256=action_manifest_sha256,descriptor_binding=descriptor_binding,queries=queries)
        if name_environment_selected:
            residual=_OriginalNameResidual(name_owner=selected_name_environment,manifest=residual_manifest,manifest_sha256=residual_manifest_sha256,receiver=residual_bindings,totality_bindings=bindings,totality_flags=flags)
            selected_name_environment.bind_residual(residual)
        else:
            residual=AuthorResidualExpressionImage(manifest=residual_manifest,manifest_sha256=residual_manifest_sha256,receiver=residual_bindings,totality_bindings=bindings,totality_flags=flags)
        opjson=stack.enter_context(AuthorOperationJsonImage(manifest=operation_json_manifest,manifest_sha256=operation_json_manifest_sha256)) if json_selected else None
        operation=stack.enter_context(EnvelopeOperationImage(collector=collector,manifest=operation_manifest,manifest_sha256=operation_manifest_sha256,record_observer=opjson.observe if json_selected else None))
        envelope=stack.enter_context(AuthorEnvelopeImage(manifest=envelope_manifest,manifest_sha256=envelope_manifest_sha256))
        polarity=stack.enter_context(AuthorShortCircuitPolarityImage(manifest=polarity_manifest,manifest_sha256=polarity_manifest_sha256)) if polarity_selected else None
        with memo,expr,layout,action,residual:
            EntryBase=make_native_formal_entry_builder(gen.Builder,selected_formal) if formal_entry_selected else gen.Builder
            LayoutBuilder=make_envelope_layout_builder(EntryBase,layout)
            if _w83 is None:NativeJoinBuilder=gen._make_native_environment_join_builder(LayoutBuilder,join_planner)
            else:
                _w83.bind_owners(layout,selected_statement_route,selected_route,action,selected_formal)
                _w83.wrap_layout(LayoutBuilder,layout)
                NativeJoinBuilder=_w83.make_join_builder(LayoutBuilder,join_planner)
            MemoBuilder=make_operation_author_builder(NativeJoinBuilder,memo,operation,predicate)
            if typed_request_selected:
                if _w83 is None:ExpressionBuilder=make_typed_request_builder(MemoBuilder,expr,residual,polarity,selected_route,selected_typed)
                elif _w85 is not None:
                    from .hia_original_author_typed_request_native import _make_w85_typed_request_builder
                    ExpressionBuilder=_make_w85_typed_request_builder(MemoBuilder,expr,residual,polarity,selected_route,selected_typed,_w83,_w85)
                else:
                    from .hia_original_author_typed_request_native import _make_w83_typed_request_builder
                    ExpressionBuilder=_make_w83_typed_request_builder(MemoBuilder,expr,residual,polarity,selected_route,selected_typed,_w83)
            elif expression_route_selected:
                ExpressionBuilder=make_routed_expression_builder(MemoBuilder,expr,residual,polarity,selected_route)
            else:
                ResidualBuilder=(make_residual_expression_polarity_author_builder(MemoBuilder,residual,polarity)
                    if polarity_selected else make_residual_expression_author_builder(MemoBuilder,residual))
                ExpressionBuilder=make_expression_author_builder(ResidualBuilder,expr)
            def ret_relay(builder,s,plan,val):collector.ret(builder,s,plan,val,action)
            if statement_route_selected:
                if _w83 is None:Builder=make_statement_route_builder(ExpressionBuilder,action,selected_statement_route,ret_relay=ret_relay,return_adapt=expr.adapt_return if return_adaptation_v2 else None)
                elif _w85 is not None:
                    from .hia_original_author_statement_route_native import _make_w85_statement_route_builder
                    Builder=_make_w85_statement_route_builder(ExpressionBuilder,action,selected_statement_route,_w83,_w85,ret_relay=ret_relay,return_adapt=expr.adapt_return if return_adaptation_v2 else None)
                else:
                    from .hia_original_author_statement_route_native import _make_w83_statement_route_builder
                    Builder=_make_w83_statement_route_builder(ExpressionBuilder,action,selected_statement_route,_w83,ret_relay=ret_relay,return_adapt=expr.adapt_return if return_adaptation_v2 else None)
            else:
                Builder=make_statement_action_author_builder(ExpressionBuilder,action,ret_relay=ret_relay,return_adapt=expr.adapt_return if return_adaptation_v2 else None)
            if formal_entry_selected:
                for slot in selected_formal.order:
                    n=selected_formal.bindings[slot][0]
                    b=Builder(n,names,sig,members,formal_slot=slot)
                    if _w83 is not None:_w83.open_function(b,slot)
                    if statement_route_selected:b.route_function(slot,n.body)
                    else:b.statements(n.body)
                    fs.append({'name':'f'+str(slot-1),'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
                    if _w83 is not None:_w83.close_function(b,slot)
            elif statement_route_selected:
                for slot in selected_statement_route.order:
                    n=selected_statement_route.functions[slot]['function'];b=Builder(n,names,sig,members);b.route_function(slot,n.body)
                    fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
            else:
                for n in module.body:
                    b=Builder(n,names,sig,members);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
        # Selected raw Core is exclusively assembled from live native envelope
        # fragments and actual live operation-owner rows or native op JSON bytes.
        selected_bytes=collector.compose(envelope,opjson=opjson)
        if verify_selected_bytes:
            # Existing public immutable byte admission, including its original
            # limits, preflight, detached canonical decode and semantic checks.
            checked=verify_program(selected_bytes)
            # Mechanical relay retains the original ordered graph for later
            # author owners, not for implementing the selected verifier.
            rawdoc=json.loads(selected_bytes)
        else:
            rawdoc=json.loads(selected_bytes)
            checked=verify_program(rawdoc)
        independent_host_doc={'schema':gen.AUTHORING_SCHEMA,'module':'selfhost','functions':fs}
        require(rawdoc==independent_host_doc and ordered(independent_host_doc)==selected_bytes and verify_program(independent_host_doc).canonical_bytes==checked.canonical_bytes,'selected native envelope versus independent original Core differs')
        if graph_selected:
            require(_admit_graph_materializer_set(**materializer_pins)==materializer_admitted,'graph materializer pin changed before live graph')
            folded,lr,fr,cr,graph_materialization_receipt=_materialize_closed_original_graph(rawdoc,liveness_manifest=liveness_manifest,liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,forward_manifest_sha256=forward_manifest_sha256,fold_manifest=fold_manifest,fold_manifest_sha256=fold_manifest_sha256,**materializer_pins)
            require(_admit_graph_materializer_set(**materializer_pins)==materializer_admitted,'graph materializer pin changed after live graph')
        else:
            compact,lr,fr=compact_authoring_cfg_native_forwarding(rawdoc,liveness_manifest=liveness_manifest,liveness_manifest_sha256=liveness_manifest_sha256,forward_manifest=forward_manifest,forward_manifest_sha256=forward_manifest_sha256);folded,cr=fold_authoring_constants_native(compact,manifest=fold_manifest,manifest_sha256=fold_manifest_sha256)
        verify_program(folded)
        receipt={'schema':'hepta.hia.original-author-source-layout-native.v1','source_sha256':sha(source),'parse':parse,'canonical_module_sha256':sha(raw),'canonical_module_bytes':len(raw),'canonical_module_chunks':chunks,'canonical_expression_events':expr.native_records,'native_images':{k:{'manifest_sha256':sha(v.raw),'image_sha256':sha(v.image),'native_calls':v.calls} for k,v in native.items()},'historical_compiler_sha256':COMPILER_SHA256,'matching_current_cold':False,'default_changed':False,'hosted_parse_fallback':False}
    original=(rawdoc,folded,names,{**tr,'selected_builder_expression_queries':queries,'raw_author_core_sha256':checked.sha256},memo.receipt(),expr.receipt(),tuple(join_receipts),lr,fr,cr,layout.receipt(),receipt)
    old=(*original,layout.branch_receipt(),action.receipt(),residual.receipt())
    prior=(*old,operation.receipt(),envelope.receipt(selected_bytes))
    if not json_selected:return prior
    selected=(*prior,opjson.receipt())
    if return_adaptation_v2:selected=(*selected,expr.return_receipt())
    if polarity_selected:selected=(*selected,polarity.receipt())
    if graph_selected:selected=(*selected,graph_materialization_receipt)
    if root_tape_selected:selected=(*selected,root_tape_object.receipt())
    if span_tape_selected:selected=(*selected,span_tape_object.receipt())
    if module_tape_selected:selected=(*selected,module_tape_object.receipt())
    if expression_route_selected:selected=(*selected,expression_route_object.receipt())
    if typed_request_selected:selected=(*selected,typed_request_object.receipt())
    if formal_entry_selected:selected=(*selected,formal_entry_object.receipt())
    if totality_projection_selected:selected=(*selected,totality_projection_object.receipt())
    if statement_route_selected:selected=(*selected,statement_route_object.receipt())
    if name_environment_selected:selected=(*selected,name_environment_object.receipt())
    return selected


def document_original_source_layout_envelope(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256):
    """Explicit 18-owner original-source native envelope with live native-produced operation records."""
    return _document_original_source_layout_envelope(**locals())


def document_original_source_layout_envelope_operation_json(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256):
    """Explicit 19-owner original-source both native byte producers; no hosted row serialization."""
    return _document_original_source_layout_envelope(**locals())


def document_original_source_layout_envelope_operation_json_verify_bytes(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256):
    """Explicit 19-owner native byte producers with existing immutable byte verifier admission."""
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256):
    """Explicit additional HIA short-circuit role owner on immutable native bytes."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_return_v2(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256):
    """Explicit original-source selected19 with native typed expression owner v2 return adaptation."""
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_root_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,root_tape_manifest,root_tape_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(root_tape_manifest is not None and root_tape_manifest_sha256 is not None,'explicit root neutral tape requires both manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)



def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_formal_entry(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,formal_entry_manifest,formal_entry_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(formal_entry_manifest is not None and formal_entry_manifest_sha256 is not None,'explicit native formal entry exact pair required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_totality_projection(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,totality_projection_manifest,totality_projection_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(totality_projection_manifest is not None and totality_projection_manifest_sha256 is not None,'explicit native totality projection exact pair required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_statement_route(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,statement_route_manifest,statement_route_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(statement_route_manifest is not None and statement_route_manifest_sha256 is not None,'explicit native statement route exact pair required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_formal_entry_totality_projection_statement_route(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,formal_entry_manifest,formal_entry_manifest_sha256,totality_projection_manifest,totality_projection_manifest_sha256,statement_route_manifest,statement_route_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(formal_entry_manifest is not None and formal_entry_manifest_sha256 is not None,'explicit native formal entry exact pair required')
    require(all(v is not None for v in (totality_projection_manifest,totality_projection_manifest_sha256,statement_route_manifest,statement_route_manifest_sha256)),'explicit combined native totality and statement exact pairs required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_name_environment(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,name_environment_manifest,name_environment_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(name_environment_manifest is not None and name_environment_manifest_sha256 is not None,'explicit Name environment exact pair required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)


def document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route_typed_request_formal_entry_totality_projection_statement_route_name_environment(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256,signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256,formal_entry_manifest,formal_entry_manifest_sha256,totality_projection_manifest,totality_projection_manifest_sha256,statement_route_manifest,statement_route_manifest_sha256,name_environment_manifest,name_environment_manifest_sha256):
    """Explicit closed original flat v2 polarity with selected native graph materialization."""
    require(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit short-circuit polarity requires both manifest values')
    require(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materialization requires all manifest values')
    require(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit span neutral tape requires both manifest values')
    require(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit module neutral tape requires both manifest values')
    require(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit mode1 expression route requires both manifest values')
    require(all(v is not None for v in (signature_table_manifest,signature_table_manifest_sha256,typed_request_manifest,typed_request_manifest_sha256)),'explicit mode0 and mode2 exact pairs required')
    require(formal_entry_manifest is not None and formal_entry_manifest_sha256 is not None,'explicit native formal entry exact pair required')
    require(all(v is not None for v in (totality_projection_manifest,totality_projection_manifest_sha256,statement_route_manifest,statement_route_manifest_sha256)),'explicit combined native totality and statement exact pairs required')
    require(name_environment_manifest is not None and name_environment_manifest_sha256 is not None,'explicit Name environment exact pair required')
    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)
