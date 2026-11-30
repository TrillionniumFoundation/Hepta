"""Retain a real native exception from a completed canonical-freeze refusal.

This fixed leaf consumes only the earlier native freezer's complete captured
reply and message. It creates the actual exception through the existing Value
arena, retains that capability in the sole pool, and finishes only after every
temporary is released. Unknown calls keep their outstanding custody facts.
"""
import ast

C=dict(HRE_VALUE_COPY=4296,HRE_IDENTIFIER=4328)

SOURCE=r'''
def hre_envelope(o:mutbuf,at:u64,n:u64) -> bool:
    if n<=34 or n>896 or hspan(o,at,n)==False:
        return False
    if hget(o,at)!=7449362198107595387 or hget(o,at+4)!=2466321564860248947:
        return False
    last=at+n-22
    if hget(o,last)!=2478510836879076386 or hget(o,last+8)!=5000532069614756410 or hget(o,last+14)!=9016895226936182117:
        return False
    i=at+12
    while i<last:
        value=byte(o,i)
        if value<32 or value>126 or value==34 or value==92:
            return False
        i=i+1
    return True

def hre_source(o:mutbuf,w:mutbuf) -> bool:
    if hr_source(o,w)==False or hr_context_unchanged(o,w)==False:
        return False
    if hget(o,HR_PHASE)!=38200 and hget(o,HR_PHASE)!=38201:
        return False
    if hget(o,HR_FREEZE_ACTIVE)!=0 or hget(o,HR_PAYLOAD)!=0 or hget(o,HR_PENDING)!=0 or hget(o,HI_PENDING)!=0:
        return False
    context=hget(o,HR_CONTEXT)
    if hget(o,context+96)!=0 or hget(o,context+104)!=0 or hget(o,context+112)!=0:
        return False
    at=hget(o,HR_OUTPUT)+17044594
    if hget(o,at)!=HR_REPLY_MAGIC or hget(o,at+8)!=1 or hget(o,at+48)==0:
        return False
    if hre_envelope(o,at+128,hget(o,at+48))==False:
        return False
    if hget(o,HR_PHASE)==38200:
        return True
    if hget(o,HO_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HO_ERROR_CLASS)!=24 or hget(o,HO_ERROR_MESSAGE)!=at+140 or hget(o,HO_ERROR_MESSAGE_N)!=hget(o,at+48)-34:
        return False
    identifier=hget(o,HRE_IDENTIFIER)
    if identifier!=HMC_MAX:
        value=hp_slot(o,identifier)
        if value==0 or hget(o,HO_RESULT_ID)!=identifier or hget(o,HO_OUTCOME)!=1:
            return False
        i=0
        while i<32:
            if byte(o,value+i)!=byte(o,HRE_VALUE_COPY+i):
                return False
            i=i+1
    return True

def hre_start(o:mutbuf,w:mutbuf) -> u32:
    if hre_source(o,w)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0:
        return hfail(o,38210)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,38211)
        i=i+32
    hzero(o,HO_PHASE,HI_PENDING-HO_PHASE)
    at=hget(o,HR_OUTPUT)+17044594
    hput(o,HO_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HO_ERROR_CLASS,24)
    hput(o,HO_ERROR_MESSAGE,at+140)
    hput(o,HO_ERROR_MESSAGE_N,hget(o,at+48)-34)
    hput(o,HRE_IDENTIFIER,HMC_MAX)
    hput(o,HR_PHASE,38201)
    return ho_again(o,32900)

def hre_enter(o:mutbuf,w:mutbuf) -> bool:
    return hre_source(o,w) and hv_enter(o)

def hre_step(o:mutbuf,w:mutbuf) -> u32:
    if hget(o,HMC_OBJECT_FINISHED)!=0 or hre_source(o,w)==False:
        return hfail(o,38212)
    if hget(o,HR_PHASE)==38200:
        return hre_start(o,w)
    phase=hget(o,HO_PHASE)
    if phase>=32900 and phase<32999:
        result=ho_exception(o)
        if hget(o,HO_PHASE)==32800 and hget(o,HO_OUTCOME)==1:
            identifier=hget(o,HO_RESULT_ID)
            value=hp_slot(o,identifier)
            if value==0 or hget(o,HRE_IDENTIFIER)!=HMC_MAX:
                return hfail(o,38213)
            hput(o,HRE_IDENTIFIER,identifier)
            hwithin(o,HRE_VALUE_COPY,value,32)
        return result
    if phase==32800 or phase==32801:
        return ho_drop_temporaries(o)
    if phase==32999:
        if hget(o,HRE_IDENTIFIER)==HMC_MAX or hget(o,HO_WIRE)!=0 or hget(o,HO_WIRE_N)!=0:
            return hfail(o,38214)
        return ho_finished(o)
    return hfail(o,38299)
'''


def bind(source,common,protocol,pool,wire,graph,hashing,objects):
    chosen=[]
    groups=((hashing.SOURCE,{'hr_front','hr_source','hr_error_unchanged','hr_layout','hr_bytes_unchanged','hr_context_unchanged','hr_payload_read_unchanged'}),
            (graph.SOURCE,{'hg_group','hg_inputs_unchanged'}),
            (objects.SOURCE,{'ho_again','ho_issue','ho_owned','ho_finished','ho_exception','ho_drop_temporaries'}))
    for raw,names in groups:
        nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)and n.name in names]
        assert {n.name for n in nodes}==names
        chosen.extend(nodes)
    tree=ast.parse(source+'\n'+SOURCE+'\n'+pool.SOURCE+'\n'+wire.SOURCE)
    tree.body+=chosen
    constants={**graph.C,**hashing.C,**objects.C,**C}
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load)and node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]),node)
            return node
    return protocol.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common)
