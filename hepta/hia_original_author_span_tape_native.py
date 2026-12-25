"""Private fixed closed compiler author expression span selection (HIAEXT02)."""
from __future__ import annotations
import ast,json,struct
from pathlib import Path
from hashlib import sha256
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_expression_plan_native import AuthorExpressionImage
from .hia_author_expression_plan_v2_native import OriginalExpressionV2
from .hia_original_author_source_native import SOURCE_SHA256,_canonical_tokens
from . import hia_original_author_serializer_frame as sw
from . import hia_original_author_span_tape_frame as wire
SOURCE=Path(__file__).with_name('hia_original_author_span_tape.hepta')
SCHEMA='hepta.hia.original-author-expression-span-neutral-tape.v2'
SOURCE_PIN='2d2f04c3da2a39767a1c2d060e78193cc82284c03618e2b1dd54a7236438f737'
CORE_PIN='8e8bf4f4185ec3ac22da3ac0af9da3f4fbb474b888bc4f0f57efece159d9adaa'
IMAGE_PIN='fda64242e7ba47e302e1690a713a9d6c578d974d689fef043eac78f01edb8084'
COMPILER_PIN='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD_PIN='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
REPORT_PIN='0571827d7b30e08e62e3545215c450df9f92cc4bd19962597bd7376843ef5693'
IMAGE_NAME='native-original-author-span-tape.image.bin'
CAP=1048576;FAIL=0xfffffffd
def _sha(b):return sha256(b).hexdigest()
def _need(ok,message):
    if not ok:raise ValueError('native original span tape: '+message)
def _manifest():
    return {'schema':SCHEMA,'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_path':IMAGE_NAME,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'matching_current_cold':False}
def _admit(manifest,digest):
    _need(type(digest) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'exact manifest digest')
    p=Path(manifest);raw=regular_bytes(p,4096)
    _need(_sha(raw)==digest,'manifest digest')
    actual=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    _need(type(actual) is dict and actual==_manifest() and actual['matching_current_cold'] is False,'exact fixed manifest tuple')
    _need(_sha(regular_bytes(SOURCE,CAP))==SOURCE_PIN,'fixed package source')
    image=regular_bytes(p.parent/IMAGE_NAME,CAP)
    _need(len(image)==206275 and _sha(image)==IMAGE_PIN,'exact fixed native image')
    return raw,image
def _word(b,p):return struct.unpack_from('<Q',b,p)[0]
class _OriginalSpanTape:
    """One exact invocation-local root table set; no detached/general dispatch."""
    def __init__(self,manifest,digest):
        self.manifest,self.digest=manifest,digest
        self.raw,self.image=_admit(manifest,digest)
        self.owner=None;self.used=False;self.complete=False
        self.records=[];self.events=[];self.tables={};self.refs={};self.objects={};self.seen=set()
        self.pending=None;self.pending_tokens=None;self.pending_table=None
    def __enter__(self):
        _need(not self.used,'fixed owner already used')
        self.owner=NativeHiaJsonImage(self.image,IMAGE_PIN);self.used=True
        try:self.owner._bind_manifest_source(SOURCE_PIN);self.owner.admitted_manifest_sha256=_sha(self.raw)
        except BaseException:self.owner._mapping.close();self.owner=None;raise
        return self
    def __exit__(self,kind,error,tb):
        if self.owner is not None:self.owner._mapping.close();self.owner=None
        if kind is None:
            _need(self.pending is None and self.pending_tokens is None and self.pending_table is None,'pending root table')
            _need(len(self.records)==len(self.tables)==2782 and len(self.refs)==len(self.objects)==15575 and sum(r['actual_native_nodes'] for r in self.records)==15575,'complete original native descriptor inventory')
            _need(len(self.events)==len(self.seen)==4068 and sum(e['descriptor_ordinal']==e['root_ordinal'] for e in self.events)==2097 and sum(len(e['before_serializer_chunks'])+len(e['after_serializer_chunks']) for e in self.events)==8136,'complete original selected event inventory')
            _need(_admit(self.manifest,self.digest)==(self.raw,self.image),'fixed manifest changed during selected invocation')
            self.complete=True
    def from_parser(self,source,request,result,function_slot,statement_row,label):
        _need(self.owner is not None and self.pending is None and self.pending_tokens is None and self.pending_table is None and len(self.records)<2782 and _sha(source)==SOURCE_SHA256,'live exact original source/root only')
        _need(type(function_slot) is int and 1<=function_slot<=126 and type(statement_row) is int and 1<=statement_row<=512,'exact numeric original parser coordinate')
        coord=(function_slot,statement_row)
        _need(coord not in self.tables and (not self.records or coord>tuple(self.records[-1]['coordinate'])),'ordered distinct original parser coordinate')
        packet=wire.frame(request,result,source);n=_word(result,8);rt=_word(result,16)
        status,out,work=_invoke(self.owner,self.image,packet,CAP,16)
        if status==FAIL:
            _need(out==b'\xa5'*CAP and work==b'\x6b'*16,'native refusal changed caller buffers')
            raise ValueError('native original span tape: fixed selected refusal')
        _need(64<=status<=CAP and out[status:]==b'\xa5'*(CAP-status) and work==b'\x6b'*16,'native extent or exact output tail differs')
        raw=out[:status];decoded=wire.decode(raw,result);tokens=wire.relay(decoded,rt)
        self.pending={'label':label,'coordinate':list(coord),'ordinal':len(self.records),'actual_native_nodes':n,'root_ordinal':rt,'actual_original_parser_request_sha256':_sha(request),'fresh_original_parser_result_sha256':_sha(result),'actual_tape_frame_sha256':_sha(packet),'actual_tape_bytes':len(raw),'actual_tape_sha256':_sha(raw),'actual_tape_hex':raw.hex(),'actual_token_count':len(decoded[0]),'actual_native_table_bytes':32*n,'actual_full_output_sha256':_sha(out),'actual_workspace_sha256':_sha(work),'guards_input_workspace_tail_exact':True,'output_capacity':CAP,'workspace_capacity':16,'status':status}
        self.pending_tokens=tokens
        self.pending_table=(decoded,result,rt,_sha(raw))
        return tokens
    def witness(self,tokens,node,canon,serializer_chunks,bindings):
        _need(self.owner is not None and self.pending is not None and tokens is self.pending_tokens and self.pending_table is not None,'live exact root result required')
        # Independent original AST tape follows selected serialization.
        _need(tokens==tuple(sw.neutral_ast_tokens(node)),'independent original AST root witness differs')
        decoded,result,rt,_=self.pending_table;n=self.pending['actual_native_nodes'];coord=tuple(self.pending['coordinate'])
        _need(type(bindings) is dict and len(bindings)==n and set(bindings.values())==set(range(1,n+1)) and bindings.get(id(node))==rt,'complete exact original materializer object/ordinal bindings')
        # Object identity custody only, never a syntax/tag/span choice. The
        # binding dict was filled by the existing raw-native materializer.
        objects={id(v):v for v in ast.walk(node) if id(v) in bindings}
        _need(set(objects)==set(bindings),'same invocation original object custody')
        for oid,ordinal in bindings.items():
            _need(oid not in self.refs and oid not in self.objects,'unique descriptor object across roots')
            obj=objects[oid];selected=wire.relay(decoded,ordinal)
            _need(selected==tuple(sw.neutral_ast_tokens(obj)),'independent original per-descriptor token witness differs')
            desc=result[64+256*(ordinal-1):64+256*ordinal]
            self.refs[oid]=(coord,ordinal,_sha(desc));self.objects[oid]=obj
        self.tables[coord]=self.pending_table
        self.pending.update(independent_old_neutral_tape_exact=True,independent_all_descriptor_span_tapes_exact=True,actual_serializer_canonical_bytes=len(canon),actual_serializer_canonical_sha256=_sha(canon),actual_serializer_chunks=serializer_chunks)
        self.records.append(self.pending);self.pending=None;self.pending_tokens=None;self.pending_table=None
    def selected_event(self,node,scope,residual_bindings):
        _need(self.owner is not None and self.pending is None and len(self.records)==2782 and len(self.refs)==15575,'completed exact root tables required')
        oid=id(node);_need(oid in self.refs and self.objects.get(oid) is node and oid not in self.seen,'actual unvisited original descriptor object only')
        coord,ordinal,desc_sha=self.refs[oid];decoded,result,rt,tape_sha=self.tables[coord]
        _need(type(residual_bindings) is dict and oid in residual_bindings['refs'],'existing original residual binding required')
        f,stmt,ord2,n,desc,_=residual_bindings['refs'][oid]
        actual_desc=result[64+256*(ordinal-1):64+256*ordinal]
        _need(f==scope and stmt==coord[1] and ord2==ordinal and n==len(decoded[1]) and desc==actual_desc and _sha(desc)==desc_sha,'same actual selected descriptor coordinates and bytes')
        lo,hi=decoded[1][ordinal-1];tokens=wire.relay(decoded,ordinal)
        return tokens,{'event_index':len(self.events),'function_slot':coord[0],'statement_row':coord[1],'scope':scope,'descriptor_ordinal':ordinal,'root_ordinal':rt,'raw_descriptor_sha256':desc_sha,'native_span_tape_sha256':tape_sha,'native_token_start':lo,'native_token_end':hi,'actual_selected_native_tape_token_count':len(tokens),'selected_native_tokens_sha256':_sha(b''.join(tokens))}
    def record_event(self,node,record,before,after,before_chunks,after_chunks):
        oid=id(node);_need(self.objects.get(oid) is node and oid not in self.seen and record['event_index']==len(self.events),'exact once selected event')
        _need(before==after and before_chunks==after_chunks,'selected original expression canonical changed')
        self.seen.add(oid);self.events.append({**record,'actual_canonical_bytes':len(before),'actual_canonical_sha256':_sha(before),'before_serializer_chunks':before_chunks,'after_serializer_chunks':after_chunks,'independent_old_neutral_tape_before_after_exact':True})
    def receipt(self):
        _need(self.complete and self.owner is None,'completed fixed span owner required')
        return {'schema':SCHEMA,'manifest_sha256':_sha(self.raw),'source_sha256':SOURCE_PIN,'core_sha256':CORE_PIN,'image_sha256':IMAGE_PIN,'compiler_sha256':COMPILER_PIN,'historical_cold_sha256':COLD_PIN,'standalone_report_raw_sha256':REPORT_PIN,'actual_original_expression_count':len(self.records),'actual_native_expression_node_count':len(self.refs),'actual_original_function_count':len({r['coordinate'][0] for r in self.records}),'actual_rows':self.records,'actual_live_selected_event_count':len(self.events),'actual_live_root_events':sum(e['descriptor_ordinal']==e['root_ordinal'] for e in self.events),'actual_live_interior_events':sum(e['descriptor_ordinal']!=e['root_ordinal'] for e in self.events),'actual_live_events':self.events,'actual_native_tape_and_unchanged_serializer_selected':True,'independent_old_AST_relay_retained':True,'full_module_AST_materialization_removed':False,'later_expression_event_tape_selected':True,'matching_current_cold':False,'default_changed':False,'runtime_execution':False}
class _OriginalExpressionV2Span(OriginalExpressionV2):
    """Same existing V2 semantic expression owner and return adaptation."""
    def __init__(self,native,*,span_tape,residual_bindings,**kw):
        super().__init__(native,**kw);self.span_tape=span_tape;self.residual_bindings=residual_bindings
    def plan(self,node,args,signatures,scope):
        tokens,event=self.span_tape.selected_event(node,scope,self.residual_bindings)
        raw,before=_canonical_tokens(self.native,tokens)
        _need(tokens==tuple(sw.neutral_ast_tokens(node)),'independent original event-before AST witness differs')
        # Bypass only the inherited hosted canonical token selection, not
        # any original native expression semantic decision or receipt.
        result=AuthorExpressionImage.plan(self,node,args,signatures,scope)
        tokens_after,event_after=self.span_tape.selected_event(node,scope,self.residual_bindings)
        _need(tokens_after==tokens and event_after==event,'actual immutable native descriptor selection changed')
        after,after_chunks=_canonical_tokens(self.native,tokens_after)
        _need(tokens_after==tuple(sw.neutral_ast_tokens(node)),'independent original event-after AST witness differs')
        _need(raw==after and before==after_chunks,'original author expression canonical changed')
        self.native_records.append({'scope':scope,'coordinate':len(self.native_records),'canonical_ast_sha256':_sha(raw),'canonical_ast_bytes':len(raw),'native_serializer_chunks':before})
        self.span_tape.record_event(node,event,raw,after,before,after_chunks)
        return result
