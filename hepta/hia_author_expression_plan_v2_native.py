"""Explicit closed-original typed expression owner v2; no ordinary default."""
from pathlib import Path
import json,struct
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import NativeHiaJsonImage,_unique_manifest_pairs
from .hia_author_cache_native import _invoke
from .hia_author_expression_plan_frame import TYPES,TYPE_NAMES
from .hia_author_statement_action_frame import receipt as decode_action
from .hia_original_author_source_native import _Expression,sha,require
SOURCE=Path(__file__).with_name('hia_author_expression_plan_return_v2.hepta')
SCHEMA='hepta.hia.author-expression-plan-native.v2'
SOURCE_SHA256='c3c390c350e484b2322cdd6f78ccce2d3db5665d1b8a23d6d91b95bb215fca84'
CORE_SHA256='1d1d67c845de23019827c81cbfb129611e2761ac2ce31a0358e8d891d923b818'
IMAGE_SHA256='12c8bbdfaf985f004cb9df977fb2f4327be309a4396e2b34b58bd88a7887c636'
COMPILER_SHA256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
HISTORICAL_COLD_SHA256='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
IMAGE_NAME='native-author-expression-plan-return-v2.image.bin'
MAGIC=int.from_bytes(b'HIARET02','little');INVALID=0xfffffffd
def _admit(manifest,manifest_sha256):
    require(type(manifest_sha256) is str and len(manifest_sha256)==64 and all(c in '0123456789abcdef' for c in manifest_sha256),'exact expression v2 manifest SHA256 required')
    p=Path(manifest);raw=regular_bytes(p,4096);require(sha(raw)==manifest_sha256,'expression v2 manifest SHA256 differs')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique_manifest_pairs)
    expected={'schema':SCHEMA,'source_sha256':SOURCE_SHA256,'core_sha256':CORE_SHA256,'image_path':IMAGE_NAME,'image_sha256':IMAGE_SHA256,'compiler_sha256':COMPILER_SHA256,'historical_cold_sha256':HISTORICAL_COLD_SHA256,'matching_current_cold':False}
    require(type(value) is dict and value==expected and value['matching_current_cold'] is False,'exact expression v2 qualification tuple differs')
    require(sha(regular_bytes(SOURCE,1<<20))==SOURCE_SHA256,'expression v2 source differs')
    image=regular_bytes(p.parent/IMAGE_NAME,1<<20);require(sha(image)==IMAGE_SHA256,'expression v2 image differs')
    return raw,image
def numeric(name,prefix,bound):
    require(type(name) is str and name.startswith(prefix) and name[1:] and name[1:].isascii() and name[1:].isdigit(),'original numeric SSA/function/block spelling')
    v=int(name[1:]);require(name==prefix+str(v) and 0<=v<bound,'original numeric identifier bound')
    return v+1
class OriginalExpressionV2(_Expression):
    """One existing expression owner instance; inherited plan/canonical path."""
    def __init__(self,native,**kw):
        super().__init__(native,**kw);self.return_records=[]
    def __enter__(self):
        require(not self._used,'expression v2 owner already used')
        self._raw,self._image=_admit(self.manifest,self.manifest_sha256)
        self._owner=NativeHiaJsonImage(self._image,IMAGE_SHA256);self._used=True
        try:
            self._owner._bind_manifest_source(SOURCE_SHA256);self._owner.admitted_manifest_sha256=sha(self._raw)
        except BaseException:
            self._owner._mapping.close();self._owner=None;raise
        return self
    def __exit__(self,kind,error,traceback):
        if self._owner is not None:self._owner._mapping.close();self._owner=None
        if kind is None:
            require(_admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'expression v2 admission changed');self._completed=True
    def adapt_return(self,builder,statement,plan,value,role,action_owner,condition=None):
        """Fresh action bytes, actual typed expression slot; no hosted identity choice."""
        require(self._owner is not None and type(role) is int and role in (1,2,3),'explicit active expression v2 return adaptation scope required')
        f,i=action_owner.binding.stmt_refs[id(statement)];require(f==builder.node.name,'selected return adaptation function binding differs')
        record=action_owner.records[-1];raw=bytes.fromhex(record['actual_output_hex'])
        require(record['mode']==1 and (record['function'],record['statement'])==(f,i) and record['action']==plan['action'] and sha(raw)==record['actual_output_sha256'] and decode_action(raw)==plan,'selected fresh action receipt binding differs')
        if role==1:
            require(plan['action']=='RETURN' and condition is None,'direct native return site binding')
            arm=i;site='RETURN'
        else:
            require(plan['action']=='IF_RETURN_SELECT' and type(condition) is tuple and len(condition)==2 and condition[1]=='bool','eager native return site binding')
            arm=plan['arm' if role==2 else 'other'];site='IF_RETURN_SELECT.then' if role==2 else 'IF_RETURN_SELECT.else'
        require(action_owner.binding.stmt_refs[id(action_owner.binding.stmt(f,arm))]==(f,arm),'actual adapted arm binding differs')
        require(type(value) is tuple and len(value)==2 and value[1] in TYPES and builder.returns in TYPES,'actual typed return operand')
        core_name=builder.names[f];fi=numeric(core_name,'f',126);block=builder.block;bid=block['id'];bi=numeric(bid,'b',256)
        slot=numeric(value[0],'v',2048);t=TYPES[value[1]];dest=TYPES[builder.returns]
        packet=struct.pack('<12Q',MAGIC,2,fi,bi,i,arm,role,slot,t,dest,0,0)+raw
        require(len(packet)==224,'expression v2 return packet geometry')
        before=len(block['ops']);serial=builder.serial
        status,out,w=_invoke(self._owner,self._image,packet,129,16)
        if status==INVALID:
            require(out==b'\xa5'*129 and w==b'\x6b'*16,'nontransactional expression v2 return refusal')
            raise ValueError('native return adaptation refused')
        require(status==112 and out[112:]==b'\xa5'*17 and w==b'\x6b'*16,'native return adaptation extent/tail/workspace differs')
        result_raw=out[:112];m,v,choice,of,ob,oi,oa,orr,os,ot,od,op,mode,z=struct.unpack('<14Q',result_raw)
        require((m,v,of,ob,oi,oa,orr,os,ot,od,z)==(MAGIC,2,fi,bi,i,arm,role,slot,t,dest,0),'native return adaptation typed receipt binding differs')
        if choice==1:
            require((op,mode)==(0,0),'native identity relay receipt geometry')
            result=value
        elif choice==2:
            require((op,mode)==(26,1),'native wrap cast request receipt geometry')
            result=builder.op('int.cast',[value],TYPE_NAMES[od-1],mode='wrap')
        else:raise ValueError('unknown native return adaptation decision')
        # Check relay type/extent after native decision, never choose or
        # substitute based on a hosted comparison of input/target types.
        require(type(result) is tuple and len(result)==2 and result[1]==builder.returns and builder.block is block and block['id']==bid and len(block['ops'])-before in (0,1),'native return relay output type/extent differs')
        delta=json.loads(json.dumps(block['ops'][before:],separators=(',',':'),ensure_ascii=True))
        if choice==1:
            require(result is value and not delta and builder.serial==serial,'native identity relay changed builder state')
            category='identity'
        else:category='emitted-cast' if delta else 'reused-cast-result'
        self.return_records.append({'function':f,'core_function':core_name,'statement':i,'adapted_return_statement':arm,'action':plan['action'],'site':site,'role':role,'action_packet_sha256':record['packet_sha256'],'action_output_sha256':record['actual_output_sha256'],'block':bid,'pre_slot_type':list(value),'target_type':builder.returns,'post_slot_type':list(result),'condition_slot_type':None if condition is None else list(condition),'before_op_count':before,'after_op_count':len(block['ops']),'serial_before':serial,'serial_after':builder.serial,'actual_operation_delta':delta,'category':category,'original_returned_same_object':result is value,'native_choice':choice,'native_opcode':op,'native_mode':mode,'actual_packet_hex':packet.hex(),'actual_packet_sha256':sha(packet),'actual_receipt_hex':result_raw.hex(),'actual_receipt_sha256':sha(result_raw),'actual_native_workspace_sha256':sha(w),'actual_native_status':status})
        return result
    def receipt(self):
        require(self._completed and self._owner is None,'expression v2 receipt requires completed owner')
        return {'schema':'hepta.hia.author-expression-plan.v2','status':'SCOPED_NATIVE_AUTHOR_EXPRESSION_PLAN_RETURN_V2','manifest_sha256':sha(self._raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'actual_events':len(self._events),'actual_function_scopes':len(set(e['scope'] for e in self._events)),'events':self._events,'native_entry_observed':True,'hosted_opcode_cast_fallback':False,'matching_current_cold':False,'default_changed':False,'runtime_effect_execution':False}
    def return_receipt(self):
        require(self._completed and self._owner is None,'return adaptation v2 receipt requires completed expression owner')
        return {'schema':'hepta.hia.author-expression-plan.return-adaptation.v2','manifest_sha256':sha(self._raw),'source_sha256':SOURCE_SHA256,'image_sha256':IMAGE_SHA256,'core_sha256':CORE_SHA256,'actual_rows':len(self.return_records),'actual_identity_relays':sum(r['native_choice']==1 for r in self.return_records),'actual_wrap_cast_requests':sum(r['native_choice']==2 for r in self.return_records),'records':self.return_records,'same_existing_expression_owner':True,'new_owner_count':0,'native_entry_observed':True,'hosted_return_cast_choice':False,'existing_self_op_memo_materialization':True,'matching_current_cold':False,'default_changed':False,'runtime_effect_execution':False}
