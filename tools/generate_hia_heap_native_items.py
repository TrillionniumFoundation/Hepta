"""Owned native container item continuations for the heap mechanical owner.

The original issued graph is materialized by the shared native decoder. This
role only applies its exact native key and value to the retained container;
it does not inspect a heap policy or manufacture a source object. Unknown
Value receipts remain outstanding and cannot complete the outer permission.
"""
import ast

C = dict(
    HJ_PHASE=13120, HJ_SEQUENCE=13128, HJ_OPERATION=13136,
    HJ_TARGET=13144, HJ_QUERY=13152, HJ_KIND=13160,
    HJ_RESULT=13168, HJ_WIRE=13176, HJ_WIRE_N=13184,
    HJ_OUTCOME=13192, HJ_DROP=13200, HJ_AFTER=13208,
    HJ_BUFFER=13216, HJ_ERROR_CLASS=13224, HJ_TEXT=13232,
    HJ_TEXT_N=13240, HJ_ERROR_STATUS=13248, HJ_MUTATED=13256,
    HJ_SOURCE_COPY=13312, HJ_QUERY_COPY=13344,
    HJ_OUTER_COPY=13376, HJ_RESULT_COPY=13504,
)

SOURCE = r'''
def hj_materialize(o:mutbuf) -> u32:
    phase=hget(o,HG_PHASE)
    if phase!=33900 and phase!=33910:
        return hg_materialize(o)
    if phase==33900:
        identifier=hp_adopt(o,HMC_TEMP)
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HG_RESULT,identifier)
        hput(o,HG_PHASE,33910)
    if hg_inputs_unchanged(o)==False or hget(o,HG_READY)!=hget(o,HMC_SEQUENCE):
        return hfail(o,41000)
    return 0

def hj_again(o:mutbuf,phase:u64) -> u32:
    hput(o,HJ_PHASE,phase)
    return HMC_CONTINUE

def hj_shadow(o:mutbuf) -> u64:
    at=hget(o,HJ_BUFFER)
    if at<HMC_DATA or hspan(o,at,1024)==False:
        return 0
    return at

def hj_temp_saved(o:mutbuf,slot:u64) -> u64:
    return hj_shadow(o)+slot-HMC_TEMP

def hj_source(o:mutbuf) -> bool:
    if hv_outer(o)==False or hg_inputs_unchanged(o)==False:
        return False
    if hget(o,HJ_SEQUENCE)!=hget(o,HMC_SEQUENCE) or hget(o,HG_READY)!=hget(o,HMC_SEQUENCE):
        return False
    if hget(o,HJ_OPERATION)!=hget(o,HMC_PRIMITIVE) or hget(o,HJ_TARGET)!=hget(o,HMC_ISSUED+8) or hget(o,HJ_QUERY)!=hget(o,HG_RESULT):
        return False
    left=hp_slot(o,hget(o,HJ_TARGET))
    right=hp_slot(o,hget(o,HJ_QUERY))
    at=hj_shadow(o)
    if left==0 or right==0 or at==0:
        return False
    i=0
    while i<32:
        if byte(o,left+i)!=byte(o,HJ_SOURCE_COPY+i) or byte(o,right+i)!=byte(o,HJ_QUERY_COPY+i):
            return False
        i=i+1
    i=0
    while i<128:
        if byte(o,HMC_ISSUED+i)!=byte(o,HJ_OUTER_COPY+i):
            return False
        i=i+1
    i=0
    while i<HMC_TEMP_END-HMC_TEMP:
        if byte(o,HMC_TEMP+i)!=byte(o,at+i):
            return False
        i=i+1
    if hget(o,HJ_RESULT_COPY)!=0:
        slot=hp_slot(o,hget(o,HJ_RESULT))
        if slot==0:
            return False
        i=0
        while i<32:
            if byte(o,slot+i)!=byte(o,HJ_RESULT_COPY+i):
                return False
            i=i+1
    return True

def hj_issue(o:mutbuf,phase:u64,magic:u64,op:u64,a:u64,b:u64,c:u64,arg0:u64,arg1:u64,tail:u64,n:u64) -> u32:
    if hj_source(o)==False:
        return hfail(o,41001)
    result=hv_issue(o,magic,op,a,b,c,arg0,arg1,tail,n,phase)
    if hget(o,HV_PENDING)==1:
        hput(o,HJ_PHASE,phase)
        hwithin(o,hj_shadow(o)+512,HJ_PHASE,144)
    return result

def hj_enter(o:mutbuf) -> bool:
    if hj_source(o)==False:
        return False
    i=0
    while i<144:
        if byte(o,HJ_PHASE+i)!=byte(o,hj_shadow(o)+512+i):
            return False
        i=i+1
    return hv_enter(o)

def hj_complete(o:mutbuf,phase:u64) -> bool:
    if hj_source(o)==False:
        return False
    i=0
    while i<144:
        if byte(o,HJ_PHASE+i)!=byte(o,hj_shadow(o)+512+i):
            return False
        i=i+1
    return hv_complete(o,phase)

def hj_owned(o:mutbuf,phase:u64,slot:u64) -> bool:
    if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hv_take_owned(o,slot)==False:
        return False
    hwithin(o,hj_temp_saved(o,slot),slot,32)
    return True

def hj_row(o:mutbuf,phase:u64,slot:u64) -> bool:
    if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HV_ROW_COUNT)!=1 or hget(o,HMC_VALUE_REPLY+16)!=5:
        return False
    if hv_take_row_owned(o,0,1,slot)==False:
        return False
    hwithin(o,hj_temp_saved(o,slot),slot,32)
    return True

def hj_start(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HJ_SEQUENCE)==hget(o,HMC_SEQUENCE) or hget(o,HG_READY)!=hget(o,HMC_SEQUENCE):
        return hfail(o,41002)
    op=hget(o,HMC_PRIMITIVE)
    if op!=HP_GET_ITEM and op!=HP_SET_ITEM:
        return hfail(o,41003)
    if hget(o,HMC_PROFILE)!=HMC_HEAP and hget(o,HMC_PROFILE)!=HMC_STATIC:
        return hfail(o,41004)
    if hget(o,HMC_ISSUED+16)!=0 or hget(o,HMC_ISSUED+24)!=0 or hget(o,HMC_ISSUED+32)!=0:
        return hfail(o,41005)
    if hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hg_inputs_unchanged(o)==False:
        return hfail(o,41006)
    target=hp_slot(o,hget(o,HMC_ISSUED+8))
    query=hp_slot(o,hget(o,HG_RESULT))
    if target==0 or query==0:
        return hfail(o,41007)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,41008)
        i=i+32
    at=halloc(o,1024)
    if at==0:
        return HMC_RESIZE
    hzero(o,at,1024)
    hzero(o,HJ_PHASE,HJ_RESULT_COPY+32-HJ_PHASE)
    hput(o,HJ_BUFFER,at)
    hput(o,HJ_SEQUENCE,hget(o,HMC_SEQUENCE))
    hput(o,HJ_OPERATION,op)
    hput(o,HJ_TARGET,hget(o,HMC_ISSUED+8))
    hput(o,HJ_QUERY,hget(o,HG_RESULT))
    hwithin(o,HJ_SOURCE_COPY,target,32)
    hwithin(o,HJ_QUERY_COPY,query,32)
    hwithin(o,HJ_OUTER_COPY,HMC_ISSUED,128)
    return hj_again(o,41010)

def hj_drop(o:mutbuf) -> u32:
    if hget(o,HJ_PHASE)==41901:
        if hj_complete(o,41901)==False or hget(o,HV_KNOWN)!=1 or hget(o,HV_CONSUMED)!=1:
            return hfail(o,41901)
        at=hget(o,HJ_DROP)
        hzero(o,at,32)
        hzero(o,hj_temp_saved(o,at),32)
        hput(o,HJ_DROP,at+32)
        hput(o,HJ_PHASE,41900)
    at=hget(o,HJ_DROP)
    while at<HMC_TEMP_END:
        state=hget(o,at+24)
        if state==1:
            hput(o,HJ_DROP,at)
            return hj_issue(o,41901,HV_Q5,78,at,0,0,0,0,0,0)
        if state!=0 or hget(o,at)!=0 or hget(o,at+8)!=0 or hget(o,at+16)!=0:
            return hfail(o,41902)
        at=at+32
    return hj_again(o,hget(o,HJ_AFTER))

def hj_publish(o:mutbuf) -> u32:
    identifier=hp_adopt(o,HMC_TEMP+64)
    if identifier==HMC_MAX:
        return HMC_RESIZE
    hzero(o,hj_temp_saved(o,HMC_TEMP+64),32)
    hput(o,HJ_RESULT,identifier)
    hwithin(o,HJ_RESULT_COPY,hp_slot(o,identifier),32)
    return hj_again(o,41801)

def hj_finish(o:mutbuf) -> u32:
    if hj_source(o)==False or hget(o,HV_PENDING)!=0 or hget(o,HV_OWNED_REMAINING)!=0 or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,41990)
    i=HMC_TEMP
    while i<HMC_TEMP_END:
        if hget(o,i)!=0 or hget(o,i+8)!=0 or hget(o,i+16)!=0 or hget(o,i+24)!=0:
            return hfail(o,41991)
        i=i+32
    at=hget(o,HJ_WIRE)
    n=hget(o,HJ_WIRE_N)
    if hget(o,HJ_OUTCOME)>1:
        return hfail(o,41992)
    if hget(o,HJ_OUTCOME)==1:
        if at!=0 or n!=0 or hp_slot(o,hget(o,HJ_RESULT))==0:
            return hfail(o,41993)
    elif at<HMC_DATA or n<16 or hspan(o,at,n)==False or hget(o,at+8)!=n-16:
        return hfail(o,41994)
    if n>36:
        return hfail(o,41995)
    i=0
    while i<n:
        if byte(o,at+i)!=byte(o,hj_shadow(o)+768+i):
            return hfail(o,41996)
        i=i+1
    hput(o,HMC_RESULT,at)
    hput(o,HMC_RESULT_N,n)
    hput(o,HMC_VALUE,hget(o,HJ_RESULT))
    hput(o,HMC_OBJECT_OUTCOME,hget(o,HJ_OUTCOME))
    hput(o,HMC_OBJECT_CLASSIFICATION,0)
    hput(o,HMC_OBJECT_FINISHED,hget(o,HMC_SEQUENCE))
    hput(o,HJ_PHASE,0)
    return 0

def hj_index_overflow(o:mutbuf) -> bool:
    at=HMC_VALUE_REPLY+8192
    n=hget(o,HJ_TEXT_N)
    negative=byte(o,at)==45
    index=0
    if negative:
        index=1
    value=0
    while index<n:
        digit=byte(o,at+index)-48
        last=7
        if negative:
            last=8
        if value>922337203685477580 or (value==922337203685477580 and digit>last):
            return True
        value=value*10+digit
        index=index+1
    return False

def hj_step(o:mutbuf) -> u32:
    if hv_outer(o)==False or hget(o,HMC_OBJECT_FINISHED)!=0:
        return hfail(o,41020)
    phase=hget(o,HJ_PHASE)
    if phase==0:
        return hj_start(o)
    if hj_source(o)==False:
        return hfail(o,41021)
    target=hp_slot(o,hget(o,HJ_TARGET))
    query=hp_slot(o,hget(o,HJ_QUERY))
    if phase==41010:
        return hj_issue(o,41011,HV_Q6,7,target,0,0,0,0,0,0)
    if phase==41011:
        if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,41011)
        kind=hget(o,HMC_VALUE_REPLY+16)
        if kind!=5 and kind!=6 and kind!=11:
            return hfail(o,41012)
        hput(o,HJ_KIND,kind)
        if hget(o,HJ_OPERATION)==HP_GET_ITEM:
            return hj_again(o,41200)
        if kind==11:
            return hfail(o,41013)
        return hj_again(o,41100)
    if phase==41100:
        return hj_issue(o,41101,HV_Q6,7,query,0,0,0,0,0,0)
    if phase==41101:
        if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=5 or hget(o,HMC_VALUE_REPLY+48)!=2:
            return hfail(o,41101)
        return hj_again(o,41102)
    if phase==41102:
        return hj_issue(o,41103,HV_Q1,23,query,0,0,0,1,0,0)
    if phase==41103:
        if hj_row(o,phase,HMC_TEMP)==False:
            return hfail(o,41103)
        return hj_again(o,41104)
    if phase==41104:
        return hj_issue(o,41105,HV_Q1,23,query,0,0,1,1,0,0)
    if phase==41105:
        if hj_row(o,phase,HMC_TEMP+32)==False:
            return hfail(o,41105)
        return hj_again(o,41210)
    if phase==41200:
        if hget(o,HJ_KIND)==6:
            return hj_issue(o,41201,HV_Q6,9,target,query,0,0,0,0,0)
        return hj_issue(o,41201,HV_Q7,12,target,query,0,0,0,0,0)
    if phase==41201:
        if hj_complete(o,phase)==False:
            return hfail(o,41201)
        if hget(o,HV_STATUS)!=0:
            hput(o,HJ_ERROR_STATUS,hget(o,HV_STATUS))
            return hj_again(o,41600)
        if hv_take_owned(o,HMC_TEMP+64)==False:
            return hfail(o,41202)
        hwithin(o,hj_temp_saved(o,HMC_TEMP+64),HMC_TEMP+64,32)
        return hj_again(o,41800)
    if phase==41210:
        if hget(o,HJ_KIND)==6:
            return hj_issue(o,41211,HV_Q6,10,target,HMC_TEMP,HMC_TEMP+32,0,0,0,0)
        return hj_issue(o,41211,HV_Q1,13,target,HMC_TEMP,HMC_TEMP+32,0,0,0,0)
    if phase==41211:
        if hj_complete(o,phase)==False:
            return hfail(o,41211)
        if hget(o,HV_STATUS)!=0:
            hput(o,HJ_ERROR_STATUS,hget(o,HV_STATUS))
            return hj_again(o,41600)
        hput(o,HJ_MUTATED,1)
        return hj_again(o,41801)
    if phase==41600:
        status=hget(o,HJ_ERROR_STATUS)
        if status==3 and hget(o,HJ_KIND)==6 and hget(o,HJ_OPERATION)==HP_GET_ITEM:
            hput(o,HJ_ERROR_CLASS,82)
            return hj_again(o,41610)
        if status==4 and hget(o,HJ_KIND)!=6:
            hput(o,HJ_ERROR_CLASS,88)
            return hj_again(o,41602)
        if status==5:
            hput(o,HJ_ERROR_CLASS,27)
            return hj_again(o,41610)
        return hfail(o,41600)
    if phase==41602:
        index=query
        if hget(o,HJ_OPERATION)==HP_SET_ITEM:
            index=HMC_TEMP
        return hj_issue(o,41603,HV_Q6,7,index,0,0,0,0,0,0)
    if phase==41603:
        if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,41603)
        kind=hget(o,HMC_VALUE_REPLY+16)
        if kind==1:
            return hj_again(o,41620)
        if kind!=2 or hget(o,HMC_VALUE_REPLY+72)==0:
            return hfail(o,41604)
        n=hget(o,HMC_VALUE_REPLY+72)
        hput(o,HJ_TEXT_N,n)
        if n>20:
            return hj_again(o,41624)
        return hj_again(o,41604)
    if phase==41604:
        index=query
        if hget(o,HJ_OPERATION)==HP_SET_ITEM:
            index=HMC_TEMP
        return hj_issue(o,41605,HV_Q6,19,index,0,0,0,hget(o,HJ_TEXT_N),0,0)
    if phase==41605:
        if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0 or hget(o,HMC_VALUE_REPLY+16)!=2 or hget(o,HMC_VALUE_REPLY+56)!=0 or hget(o,HMC_VALUE_REPLY+64)!=hget(o,HJ_TEXT_N):
            return hfail(o,41605)
        if hj_index_overflow(o):
            return hj_again(o,41624)
        return hj_again(o,41620)
    if phase==41624:
        at=halloc(o,48)
        if at==0:
            return HMC_RESIZE
        hzero(o,at,48)
        hput(o,at,7359009813066309987)
        hput(o,at+8,2843018662684685417)
        hput(o,at+16,7953674079979858208)
        hput(o,at+24,8299422065185679648)
        hput(o,at+32,8389758743682054761)
        hput(o,at+40,1919248229)
        hput(o,HJ_TEXT,at)
        hput(o,HJ_TEXT_N,44)
        return hj_again(o,41610)
    if phase==41620:
        at=halloc(o,48)
        if at==0:
            return HMC_RESIZE
        hzero(o,at,48)
        if hget(o,HJ_OPERATION)==HP_SET_ITEM:
            hput(o,at,8319099728704006508)
            hput(o,at+8,2338615488418834281)
            hput(o,at+16,8462017926321696361)
            hput(o,at+24,7953763900396085364)
            hput(o,at+32,25959)
            hput(o,HJ_TEXT_N,34)
        elif hget(o,HJ_KIND)==11:
            hput(o,at,7955925836709786996)
            hput(o,at+8,2338623226658710884)
            hput(o,at+16,7306930285237528175)
            hput(o,HJ_TEXT_N,24)
        else:
            hput(o,at,7236837239344556396)
            hput(o,at+8,8007528185189136485)
            hput(o,at+16,28542696426709094)
            hput(o,HJ_TEXT_N,23)
        hput(o,HJ_TEXT,at)
        return hj_again(o,41610)
    if phase==41610:
        if hget(o,HJ_ERROR_CLASS)>30:
            return hj_issue(o,41611,HV_Q21,131,0,0,0,hget(o,HJ_ERROR_CLASS),0,0,0)
        return hj_issue(o,41611,HV_Q6,32,0,0,0,hget(o,HJ_ERROR_CLASS),0,0,0)
    if phase==41611:
        if hj_owned(o,phase,HMC_TEMP+160)==False:
            return hfail(o,41611)
        return hj_again(o,41612)
    if phase==41612:
        return hj_issue(o,41613,HV_Q7,3,0,0,0,0,0,0,0)
    if phase==41613:
        if hj_owned(o,phase,HMC_TEMP+96)==False:
            return hfail(o,41613)
        if hget(o,HJ_ERROR_CLASS)==82:
            return hj_again(o,41616)
        if hget(o,HJ_TEXT_N)!=0:
            return hj_again(o,41614)
        return hj_again(o,41618)
    if phase==41614:
        return hj_issue(o,41615,HV_Q6,2,0,0,0,4,0,hget(o,HJ_TEXT),hget(o,HJ_TEXT_N))
    if phase==41615:
        if hj_owned(o,phase,HMC_TEMP+192)==False:
            return hfail(o,41615)
        return hj_again(o,41616)
    if phase==41616:
        value=HMC_TEMP+192
        if hget(o,HJ_ERROR_CLASS)==82:
            value=query
        return hj_issue(o,41617,HV_Q7,16,HMC_TEMP+96,value,0,0,0,0,0)
    if phase==41617:
        if hj_complete(o,phase)==False or hget(o,HV_STATUS)!=0:
            return hfail(o,41617)
        return hj_again(o,41618)
    if phase==41618:
        return hj_issue(o,41619,HV_Q11,40,HMC_TEMP+96,0,0,0,0,0,0)
    if phase==41619:
        if hj_owned(o,phase,HMC_TEMP+128)==False:
            return hfail(o,41619)
        return hj_again(o,41630)
    if phase==41630:
        return hj_issue(o,41631,HV_Q11,75,HMC_TEMP+160,HMC_TEMP+128,0,0,0,0,0)
    if phase==41631:
        if hj_owned(o,phase,HMC_TEMP+64)==False:
            return hfail(o,41631)
        hput(o,HJ_OUTCOME,1)
        return hj_again(o,41800)
    if phase==41800:
        return hj_publish(o)
    if phase==41801:
        if hget(o,HJ_OUTCOME)==0:
            at=halloc(o,36)
            if at==0:
                return HMC_RESIZE
            end=at+16
            if hget(o,HJ_OPERATION)==HP_SET_ITEM:
                if hget(o,HJ_MUTATED)!=1:
                    return hfail(o,41801)
                hput(o,at,0)
                hput(o,at+8,0)
            else:
                end=hw_u64(o,at,hget(o,HJ_RESULT),hget(o,HMC_PROFILE))
                if end==0:
                    return hfail(o,41802)
            hput(o,HJ_WIRE,at)
            hput(o,HJ_WIRE_N,end-at)
            hwithin(o,hj_shadow(o)+768,at,end-at)
        hput(o,HJ_DROP,HMC_TEMP)
        hput(o,HJ_AFTER,41999)
        return hj_again(o,41900)
    if phase==41900 or phase==41901:
        return hj_drop(o)
    if phase==41999:
        return hj_finish(o)
    return hfail(o,41998)
'''


def bind(source, common, protocol, pool, wire, graph):
    tree = ast.parse(source+'\n'+SOURCE)
    class Constants(ast.NodeTransformer):
        def visit_Name(self,node):
            if isinstance(node.ctx,ast.Load) and node.id in C:
                return ast.copy_location(ast.Constant(C[node.id]),node)
            return node
    bound=ast.parse(graph.bind(ast.unparse(ast.fix_missing_locations(Constants().visit(tree))),common,protocol,pool,wire))
    functions={node.name:node for node in bound.body}
    assert len(functions)==len(bound.body)and all(isinstance(node,ast.FunctionDef)for node in bound.body)
    roots={node.name for node in ast.parse(source).body}
    selected=set(roots);pending=list(roots)
    while pending:
        name=pending.pop()
        for call in ast.walk(functions[name]):
            if isinstance(call,ast.Call):
                assert isinstance(call.func,ast.Name)
                target=call.func.id
                if target in functions and target not in selected:
                    selected.add(target);pending.append(target)
    # Each fixed role retains its entire reachable body. The item role does
    # not carry the decoder executor, and the decoder role does not carry
    # uncalled item continuations; neither role changes compiler limits.
    bound.body=[node for node in bound.body if node.name in selected]
    return ast.unparse(ast.fix_missing_locations(bound))+'\n'
