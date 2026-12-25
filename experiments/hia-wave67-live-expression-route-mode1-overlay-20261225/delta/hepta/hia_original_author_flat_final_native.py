"""Explicit installed-ready flat closed original author + native final presentation.

No fixed-linked checkout experiment/target loader. Existing exact selected
flat author and fixed historical leaf/renderer manifests only. Historical
reference corpus and synthetic controls remain detached qualification.
"""
import ctypes,json
from hashlib import sha256
from pathlib import Path
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import _unique_manifest_pairs
from .hia_original_author_source_native import SOURCE_SHA256
from .hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_polarity,document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph
from .hia_author_final_bytes_native import _admit_final_set,_emit_live_original_final_bytes
from .hia_program import verify_program
from .hia_agent_assembly import assemble_program
from .hia_assembly_renderer_native import installed_renderer,SOURCE as RENDERER_SOURCE

_RENDER_MANIFEST='15ff791a65268dbf6baa9ba3aacaa65c1db6e09a617fea344c05a6c3b7a96df9'
_RENDER_IMAGE='dc261f17f069b601fc0a4a70db21af641fdc193d8cabbffa571dda5661c88e90'
_RENDER_SOURCE='53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e'
_B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
_AUTHOR='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
_CORE='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
def _sha(b):return sha256(b).hexdigest()
def _need(ok,msg):
    if not ok:raise ValueError('fixed original flat final author: '+msg)
def _admit_renderer(manifest,manifest_sha256):
    _need(type(manifest_sha256) is str and manifest_sha256==_RENDER_MANIFEST,'exact fixed renderer manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096);_need(_sha(raw)==manifest_sha256,'renderer manifest bytes differ')
    expected={'schema':'hepta.hia.assembly-renderer-native.v1','source_sha256':_RENDER_SOURCE,'image_path':'assembly-renderer.image.bin','image_sha256':_RENDER_IMAGE,'compiler_sha256':_B3}
    _need(json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)==expected,'exact fixed renderer tuple')
    _need(_sha(regular_bytes(RENDERER_SOURCE,1<<20))==_RENDER_SOURCE,'exact renderer source')
    image=regular_bytes(p.parent/'assembly-renderer.image.bin',1<<20)
    _need(len(image)==221255 and _sha(image)==_RENDER_IMAGE,'exact renderer image')
    return raw,image
def document_original_flat_author_final_native(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256):
    """Named closed original source route. Return the prior flat author result,
    actual final native Core, actual assembly bytes and separate output receipt.
    No externally supplied graph, target entry, packet or arbitrary source.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    # Check all new fixed manifest pairs before starting the previous
    # exact author path. That path admits all original 19 pairs before entry.
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity(gen,source=source,**old_pins)
    _need(len(author)==19 and author[18]['native_calls']==111,'complete original closed flat polarity author result')
    return _finish_original_flat_final(author,final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=False)

def _finish_original_flat_final(author,final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,*,graph_selected):
    original=verify_program(author[1]).canonical_bytes
    _need(len(original)==1170914 and _sha(original)==_CORE,'exact original live folded graph')
    _need(_admit_final_set(**final_pins)==final_admitted,'final leaf pin changed before output')
    final,postfold=_emit_live_original_final_bytes(author[1],**final_pins)
    verified=verify_program(final)
    _need(verified.canonical_bytes==final==original,'full original actual-byte verifier and live folded reference')
    _need(_admit_renderer(renderer_manifest,renderer_manifest_sha256)==renderer_admitted,'renderer pin changed before output')
    renderer=installed_renderer(str(renderer_manifest))
    # installed_renderer returns an existing cache-owned mapping; never close or clear it here.
    _need(renderer.image_sha256==_RENDER_IMAGE and renderer.admitted_source_sha256==_RENDER_SOURCE and renderer._image_size==221255,'exact loaded renderer identity')
    _need(ctypes.string_at(renderer._image_address,renderer._image_size)==renderer_admitted[1],'exact loaded renderer bytes before output')
    actual=renderer.render(verified.canonical_bytes)
    again=renderer.render(verified.canonical_bytes)
    _need(actual==again and len(actual)==468872 and _sha(actual)==_AUTHOR,'exact independent original final assembly identity')
    _need(ctypes.string_at(renderer._image_address,renderer._image_size)==renderer_admitted[1],'exact loaded renderer bytes after output')
    _need(_admit_renderer(renderer_manifest,renderer_manifest_sha256)==renderer_admitted and _admit_final_set(**final_pins)==final_admitted,'fixed output pin changed')
    _need(assemble_program(actual).canonical_bytes==verified.canonical_bytes,'original independent assembly parser roundtrip')
    _need(verify_program(assemble_program(actual).canonical_bytes).canonical_bytes==final,'original full verifier after parser')
    receipt={'schema':('hepta.hia.original-author-flat-polarity-return-v2-graph-live-final-native.v1' if graph_selected else 'hepta.hia.original-author-flat-polarity-live-final-native.v1'),'actual_live_postfold_native_byte_receipt':postfold,'actual_renderer_receipt':{'manifest_sha256':_RENDER_MANIFEST,'image_sha256':_RENDER_IMAGE,'source_sha256':_RENDER_SOURCE,'actual_input_core_sha256':_sha(final),'actual_input_core_bytes':len(final),'actual_output_assembly_sha256':_sha(actual),'actual_output_assembly_bytes':len(actual),'two_actual_renders_byte_exact':True,'actual_loaded_image_before_after_exact':True,'original_full_verifier_before_and_after':True,'original_assembly_parser_roundtrip_exact':True,'actual_input_from_live_postfold_native_bytes':True,'renderer_mapping_lifecycle':'existing_cache_owned'},'ordinary_author_reference_comparison_deferred_to_detached_qualifier':True,'fixed_link_selected':False,'default_changed':False,'matching_current_cold':False,'runtime_execution':False,'postfold_graph_materialization_removed':False}
    if graph_selected:
        receipt['actual_selected_return_v2_receipt']=author[18]
        receipt['actual_selected_polarity_receipt']=author[19]
        receipt['actual_selected_graph_materialization_receipt']=author[20]
        receipt['new_common_graph_profile_selected']=True
    return author,final,actual,receipt


def document_original_flat_author_final_v2_graph_native(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256):
    """Explicit closed original flat author v2 polarity graph and final output.
    The selected graph is fresh native decision/materialization output; no
    previous frozen graph or HCL2 linked path is used.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    _need(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materializer pairs required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256,'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph(gen,source=source,**old_pins)
    _need(len(author)==21 and author[18]['actual_rows']==412 and author[19]['native_calls']==111,'complete actual selected flat v2 polarity graph author result')
    return _finish_original_flat_final(author,final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=True)


def document_original_flat_author_final_v2_graph_native_root_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256,root_tape_manifest,root_tape_manifest_sha256):
    """Explicit closed original flat author v2 polarity graph and final output.
    The selected graph is fresh native decision/materialization output; no
    previous frozen graph or HCL2 linked path is used.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    _need(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materializer pairs required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256,'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    _need(root_tape_manifest is not None and root_tape_manifest_sha256 is not None,'explicit fixed root neutral tape pair required')
    from .hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_root_tape
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_root_tape(gen,source=source,root_tape_manifest=root_tape_manifest,root_tape_manifest_sha256=root_tape_manifest_sha256,**old_pins)
    _need(len(author)==22 and author[18]['actual_rows']==412 and author[19]['native_calls']==111 and author[21]['actual_original_expression_count']==2782,'complete selected graph and root neutral tape result')
    old_author,core,assembly,receipt=_finish_original_flat_final(author[:21],final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=True)
    return old_author,core,assembly,{**receipt,'actual_selected_root_expression_tape_receipt':author[21],'selected_root_expression_tape_only':True}


def document_original_flat_author_final_v2_graph_native_span_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256):
    """Explicit closed original flat author v2 polarity graph and final output.
    The selected graph is fresh native decision/materialization output; no
    previous frozen graph or HCL2 linked path is used.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    _need(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materializer pairs required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256,'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    _need(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit fixed span neutral tape pair required')
    from .hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_tape
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_tape(gen,source=source,span_tape_manifest=span_tape_manifest,span_tape_manifest_sha256=span_tape_manifest_sha256,**old_pins)
    _need(len(author)==22 and author[18]['actual_rows']==412 and author[19]['native_calls']==111 and author[21]['actual_original_expression_count']==2782 and author[21]['actual_live_selected_event_count']==4068,'complete selected graph and span neutral tape result')
    old_author,core,assembly,receipt=_finish_original_flat_final(author[:21],final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=True)
    return old_author,core,assembly,{**receipt,'actual_selected_expression_span_tape_receipt':author[21],'selected_root_and_live_expression_event_tape':True}


def document_original_flat_author_final_v2_graph_native_span_module_tape(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256):
    """Explicit closed original flat author v2 polarity graph and final output.
    The selected graph is fresh native decision/materialization output; no
    previous frozen graph or HCL2 linked path is used.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    _need(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materializer pairs required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256,'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    _need(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit fixed span neutral tape pair required')
    _need(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit fixed module neutral tape pair required')
    from .hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape(gen,source=source,span_tape_manifest=span_tape_manifest,span_tape_manifest_sha256=span_tape_manifest_sha256,module_tape_manifest=module_tape_manifest,module_tape_manifest_sha256=module_tape_manifest_sha256,**old_pins)
    _need(len(author)==23 and author[18]['actual_rows']==412 and author[19]['native_calls']==111 and author[21]['actual_original_expression_count']==2782 and author[21]['actual_live_selected_event_count']==4068 and author[22]['actual_native_module_passes']==2,'complete selected graph and span neutral tape result')
    old_author,core,assembly,receipt=_finish_original_flat_final(author[:21],final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=True)
    return old_author,core,assembly,{**receipt,'actual_selected_expression_span_tape_receipt':author[21],'selected_root_and_live_expression_event_tape':True,'actual_selected_module_tape_receipt':author[22],'selected_module_neutral_tape_native':True}



def document_original_flat_author_final_v2_graph_native_span_module_tape_expression_route(gen,*,source,residual_manifest,residual_manifest_sha256,action_manifest,action_manifest_sha256,layout_manifest,layout_manifest_sha256,join_manifest,join_manifest_sha256,lexer_manifest,lexer_manifest_sha256,header_manifest,header_manifest_sha256,statement_manifest,statement_manifest_sha256,parser_manifest,parser_manifest_sha256,serializer_manifest,serializer_manifest_sha256,totality_manifest,totality_manifest_sha256,memo_manifest,memo_manifest_sha256,expression_manifest,expression_manifest_sha256,liveness_manifest,liveness_manifest_sha256,forward_manifest,forward_manifest_sha256,fold_manifest,fold_manifest_sha256,operation_manifest,operation_manifest_sha256,envelope_manifest,envelope_manifest_sha256,operation_json_manifest,operation_json_manifest_sha256,polarity_manifest,polarity_manifest_sha256,lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256,fbt_manifest,fbt_manifest_sha256,fop_manifest,fop_manifest_sha256,fen_manifest,fen_manifest_sha256,renderer_manifest,renderer_manifest_sha256,span_tape_manifest,span_tape_manifest_sha256,module_tape_manifest,module_tape_manifest_sha256,expression_route_manifest,expression_route_manifest_sha256):
    """Explicit closed original flat author v2 polarity graph and final output.
    The selected graph is fresh native decision/materialization output; no
    previous frozen graph or HCL2 linked path is used.
    """
    _need(__debug__,'active assertions required')
    _need(type(source) is bytes and _sha(source)==SOURCE_SHA256,'exact original closed author source')
    _need(polarity_manifest is not None and polarity_manifest_sha256 is not None,'explicit static polarity pair required')
    _need(all(v is not None for v in (lmr_manifest,lmr_manifest_sha256,fwm_manifest,fwm_manifest_sha256,fmr_manifest,fmr_manifest_sha256)),'explicit graph materializer pairs required')
    old_pins={'residual_manifest':residual_manifest,'residual_manifest_sha256':residual_manifest_sha256,'action_manifest':action_manifest,'action_manifest_sha256':action_manifest_sha256,'layout_manifest':layout_manifest,'layout_manifest_sha256':layout_manifest_sha256,'join_manifest':join_manifest,'join_manifest_sha256':join_manifest_sha256,'lexer_manifest':lexer_manifest,'lexer_manifest_sha256':lexer_manifest_sha256,'header_manifest':header_manifest,'header_manifest_sha256':header_manifest_sha256,'statement_manifest':statement_manifest,'statement_manifest_sha256':statement_manifest_sha256,'parser_manifest':parser_manifest,'parser_manifest_sha256':parser_manifest_sha256,'serializer_manifest':serializer_manifest,'serializer_manifest_sha256':serializer_manifest_sha256,'totality_manifest':totality_manifest,'totality_manifest_sha256':totality_manifest_sha256,'memo_manifest':memo_manifest,'memo_manifest_sha256':memo_manifest_sha256,'expression_manifest':expression_manifest,'expression_manifest_sha256':expression_manifest_sha256,'liveness_manifest':liveness_manifest,'liveness_manifest_sha256':liveness_manifest_sha256,'forward_manifest':forward_manifest,'forward_manifest_sha256':forward_manifest_sha256,'fold_manifest':fold_manifest,'fold_manifest_sha256':fold_manifest_sha256,'operation_manifest':operation_manifest,'operation_manifest_sha256':operation_manifest_sha256,'envelope_manifest':envelope_manifest,'envelope_manifest_sha256':envelope_manifest_sha256,'operation_json_manifest':operation_json_manifest,'operation_json_manifest_sha256':operation_json_manifest_sha256,'polarity_manifest':polarity_manifest,'polarity_manifest_sha256':polarity_manifest_sha256,'lmr_manifest':lmr_manifest,'lmr_manifest_sha256':lmr_manifest_sha256,'fwm_manifest':fwm_manifest,'fwm_manifest_sha256':fwm_manifest_sha256,'fmr_manifest':fmr_manifest,'fmr_manifest_sha256':fmr_manifest_sha256}
    final_pins={'fbt_manifest':fbt_manifest,'fbt_manifest_sha256':fbt_manifest_sha256,'fop_manifest':fop_manifest,'fop_manifest_sha256':fop_manifest_sha256,'fen_manifest':fen_manifest,'fen_manifest_sha256':fen_manifest_sha256}
    final_admitted=_admit_final_set(**final_pins)
    renderer_admitted=_admit_renderer(renderer_manifest,renderer_manifest_sha256)
    _need(span_tape_manifest is not None and span_tape_manifest_sha256 is not None,'explicit fixed span neutral tape pair required')
    _need(module_tape_manifest is not None and module_tape_manifest_sha256 is not None,'explicit fixed module neutral tape pair required')
    _need(expression_route_manifest is not None and expression_route_manifest_sha256 is not None,'explicit fixed mode1 expression route pair required')
    from .hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route
    author=document_original_source_layout_envelope_operation_json_verify_bytes_polarity_return_v2_graph_span_module_tape_expression_route(gen,source=source,span_tape_manifest=span_tape_manifest,span_tape_manifest_sha256=span_tape_manifest_sha256,module_tape_manifest=module_tape_manifest,module_tape_manifest_sha256=module_tape_manifest_sha256,expression_route_manifest=expression_route_manifest,expression_route_manifest_sha256=expression_route_manifest_sha256,**old_pins)
    _need(len(author)==24 and author[18]['actual_rows']==412 and author[19]['native_calls']==111 and author[21]['actual_original_expression_count']==2782 and author[21]['actual_live_selected_event_count']==4068 and author[22]['actual_native_module_passes']==2 and author[23]['actual_live_visits']==13410 and author[23]['actual_selected_semantic_postorder_count']==4068,'complete selected graph and span neutral tape result')
    old_author,core,assembly,receipt=_finish_original_flat_final(author[:21],final_pins,renderer_manifest,renderer_manifest_sha256,final_admitted,renderer_admitted,graph_selected=True)
    return old_author,core,assembly,{**receipt,'actual_selected_expression_span_tape_receipt':author[21],'selected_root_and_live_expression_event_tape':True,'actual_selected_module_tape_receipt':author[22],'selected_module_neutral_tape_native':True,'actual_selected_expression_route_mode1_receipt':author[23],'selected_expression_pre_recursion_native':True,'hosted_typed_HIAEXP01_frame_remains':True}
