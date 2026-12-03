"""Actual Lease Value call, close and enter through the fixed native owner."""
from pathlib import Path
import ast,json,re
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_generation_runtime_public_lease_core as prior
from tools import generate_hia_generation_runtime_public_lease_fusion_packer as pack_author
ROOT=Path(__file__).resolve().parents[1]
C={k:int.from_bytes(v,"little")for k,v in {
"V5":b"HIABVQ05","V6":b"HIABVQ06","V10":b"HIABVQ10","V11":b"HIABVQ11",
"VR1":b"HIABVR01","VR2":b"HIABVR02","VD1":b"HIABVD01","HQ1":b"HIAMVHQ1",
"HR1":b"HIAMVHR1","EX3":b"HIAMVEX3","ER1":b"HIAMVER1","TC1":b"HIAMVTC1",
"LA1":b"HIAMVLA1","MR1":b"HIAGLMR1"}.items()}
ADDITION = "\ndef method_begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    put(o,1600,word_load(s,8))\n    put(o,1632,1)\n    put(o,1576,1)\n    put(o,1592,1)\n    put(w,72,get(w,72)+1)\n    put(o,1584,1)\n    return method_retain(s,o,72,0,130)\n\ndef method_retain(s:readbuf,o:mutbuf,at:u64,slot:u64,next:u64) -> u32:\n    zero(o,4096,128)\n    zero(o,8192,128)\n    put(o,4096,V5)\n    put(o,4104,91)\n    copy_source(s,o,at,4120,24)\n    put(o,1560,slot)\n    put(o,256,next)\n    return 15\n\ndef method_take(o:mutbuf,base:u64,slot:u64,deferred:u64) -> bool:\n    if get(o,384)!=0 or get(o,base)!=VR1:\n        put(o,1632,0)\n        return False\n    if get(o,base+24)!=0:\n        within(o,1408+slot*24,base+24,24)\n        put(o,1552,get(o,1552)|(1<<slot))\n    valid=get(o,base+8)==0 and get(o,base+24)!=0\n    if deferred==1:\n        valid=get(o,base+88)==1 and get(o,base+96)==1 and get(o,base+120)==1 and get(o,base+24)!=0\n        if valid:\n            valid=get(o,base+104)==0 and get(o,base+112)<=1\n        if valid:\n            valid=get(o,base+8)==0 or (get(o,base+8)==11 and get(o,base+112)==1)\n    elif deferred==2:\n        if valid:\n            valid=get(o,base+128)==VD1 and get(o,base+136)==1 and get(o,base+144)==0 and get(o,base+152)<=1 and get(o,base+160)==1\n    return valid\n\ndef method_value(o:mutbuf,magic:u64,op:u64,next:u64) -> u32:\n    zero(o,4096,128)\n    zero(o,8192,192)\n    put(o,4096,magic)\n    put(o,4104,op)\n    put(o,256,next)\n    return 15\n\ndef method_main(o:mutbuf,base:u64) -> u32:\n    if get(o,384)==0 and get(o,base)==VR1 and get(o,base+24)!=0:\n        within(o,2048,base,128)\n        put(o,1160,1)\n        put(o,704,4)\n    else:\n        put(o,1144,5)\n    return 0\n\ndef method_import(o:mutbuf,n:u64,next:u64) -> u32:\n    zero(o,32768,128)\n    zero(o,16384,192)\n    put(o,32768,V10)\n    put(o,32776,1)\n    put(o,32864,n)\n    put(o,1112,n)\n    put(o,256,next)\n    return 24\n\ndef method_request(o:mutbuf) -> u32:\n    zero(o,4352,384)\n    zero(o,16384,128)\n    put(o,4352,HQ1)\n    put(o,4360,4)\n    within(o,4376,960,24)\n    put(o,4424,256)\n    op=get(o,1600)\n    if op==11:\n        put(o,4480,TC1)\n        within(o,4520,1432,24)\n        within(o,4544,1456,24)\n    elif op==12:\n        put(o,4480,EX3)\n        put(o,4488,5)\n    else:\n        put(o,4480,LA1)\n    put(o,560,2)\n    put(o,568,384)\n    put(o,256,135)\n    return 12\n\ndef method_cleanup(o:mutbuf) -> u32:\n    mask=get(o,1552)\n    if mask!=0:\n        slot=0\n        while slot<6:\n            if (mask&(1<<slot))!=0:\n                put(o,1560,slot)\n                result=method_value(o,V5,78,150)\n                within(o,4120,1408+slot*24,24)\n                return result\n            slot=slot+1\n    if get(o,1160)!=0:\n        within(o,16384,2048,128)\n    result=method_value(o,V5,56,152)\n    if get(o,1592)==1:\n        put(o,1592,0)\n        put(o,256,151)\n        return 3\n    return result\n\ndef method_finish(o:mutbuf,status:u64,kind:u64) -> u32:\n    count=get(o,1616)\n    put(o,720,choose(count>2,2,count))\n    i=0\n    while i<get(o,720):\n        within(o,736+i*24,6144+i*64,24)\n        i=i+1\n    result=finish(o,status,kind)\n    within(o,192,6144,count*64)\n    put(o,128,MR1)\n    put(o,136,get(o,1632))\n    pending=get(o,728)!=0 or count!=0\n    put(o,144,choose(pending,1,0))\n    put(o,152,get(o,1160))\n    put(o,160,choose(get(o,1160)==0,0,get(o,1576)))\n    put(o,168,0)\n    put(o,176,count)\n    put(o,184,192)\n    return result\n\ndef method_phases(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:\n    if phase==130 or phase==132 or phase==133:\n        slot=get(o,1560)\n        if method_take(o,8192,slot,1)==False:\n            put(o,1144,5)\n            return method_cleanup(o)\n        if phase==130:\n            within(o,2304,8192,128)\n            result=method_value(o,V6,49,131)\n            within(o,4120,1408,24)\n            put(o,4200,2)\n            return result\n        if phase==132:\n            return method_retain(s,o,120,2,133)\n        put(o,1592,0)\n        put(o,256,134)\n        return 3\n    if phase==131:\n        if get(o,384)!=0 or get(o,8192)!=VR1 or get(o,8200)!=0 or get(o,8208)!=2 or get(o,8216)==0:\n            put(o,1144,1)\n            return method_cleanup(o)\n        within(o,960,8216,24)\n        if get(o,1600)==11:\n            return method_retain(s,o,96,1,132)\n        put(o,1592,0)\n        put(o,256,134)\n        return 3\n    if phase==134:\n        return method_request(o)\n    if phase==135:\n        if get(o,384)!=0 or get(o,16384)!=HR1 or get(o,16392)!=0:\n            put(o,1144,5)\n            return method_cleanup(o)\n        at=get(o,16440)\n        if at==0 or at>100663296-1024 or get(o,16448)!=1024:\n            put(o,1144,5)\n            return method_cleanup(o)\n        at=at+16384\n        if get(o,at)!=ER1:\n            put(o,1144,5)\n            return method_cleanup(o)\n        status=get(o,at+8)\n        if status!=0:\n            code=0\n            if status==32 or get(o,at+16)==32:\n                code=1\n            elif status==33 or get(o,at+16)==33:\n                detail=get(o,at+72)\n                if detail>=20 and detail<=22:\n                    code=detail-18\n            if code==0:\n                put(o,1144,5)\n                return method_cleanup(o)\n            return method_error(o,code)\n        op=get(o,1600)\n        if op==13:\n            within(o,2048,2304,128)\n            put(o,1160,1)\n            put(o,704,4)\n            put(o,1552,get(o,1552)&62)\n            return method_cleanup(o)\n        if op==12:\n            put(o,32896,1819047278)\n            return method_import(o,4,144)\n        n=get(o,at+112)\n        where=get(o,at+120)\n        if n==0 or n>64 or where>100663296-16384-at or n>100663296-16384-at-where:\n            put(o,1144,5)\n            return method_cleanup(o)\n        within(o,32896,at+where,n)\n        return method_import(o,n,144)\n    if phase==144:\n        method_main(o,16384)\n        if get(o,384)!=0 or get(o,16384)!=VR1 or get(o,16392)!=0:\n            put(o,1144,5)\n        return method_cleanup(o)\n    if phase==145:\n        if method_take(o,16384,4,0)==False:\n            put(o,1144,5)\n            return method_cleanup(o)\n        result=method_value(o,V11,40,146)\n        within(o,4120,1504,24)\n        return result\n    if phase==146:\n        if method_take(o,8192,5,2)==False:\n            put(o,1144,5)\n            return method_cleanup(o)\n        result=method_value(o,V11,87,147)\n        put(o,4200,41)\n        return result\n    if phase==147:\n        if method_take(o,8192,3,2)==False:\n            put(o,1144,5)\n            return method_cleanup(o)\n        result=method_value(o,V11,75,148)\n        within(o,4120,1480,24)\n        within(o,4144,1528,24)\n        return result\n    if phase==148:\n        method_main(o,8192)\n        valid=get(o,384)==0 and get(o,8192)==VR1 and get(o,8200)==0\n        if valid:\n            valid=get(o,8320)==VD1 and get(o,8328)==1 and get(o,8336)==0 and get(o,8344)<=1 and get(o,8352)==1\n        if valid==False:\n            put(o,1144,5)\n        return method_cleanup(o)\n    if phase==150:\n        slot=get(o,1560)\n        known=get(o,384)==0 and get(o,8192)==VR2 and get(o,8280)==1\n        consumed=known and get(o,8288)==1\n        if consumed==False:\n            count=get(o,1616)\n            at=6144+count*64\n            within(o,at,1408+slot*24,24)\n            put(o,at+24,choose(known,1,0))\n            put(o,at+40,1)\n            put(o,1616,count+1)\n            put(o,1144,5)\n            put(o,728,11)\n            if known==False:\n                put(o,1632,0)\n        else:\n            clean=get(o,8312)==1 and get(o,8296)==0 and get(o,8304)<=1\n            if clean:\n                clean=get(o,8200)==0 or (get(o,8200)==11 and get(o,8304)==1)\n            if clean==False:\n                put(o,1144,5)\n                put(o,728,11)\n        put(o,1552,get(o,1552)&(63-(1<<slot)))\n        return method_cleanup(o)\n    if phase==151:\n        put(o,256,152)\n        return 15\n    if phase==152:\n        if get(o,384)!=0 or get(o,8192)!=VR1 or get(o,8200)!=0:\n            put(o,1144,5)\n            put(o,728,11)\n        put(o,256,153)\n        return 2\n    if phase==153:\n        if get(o,384)!=0:\n            return 2\n        if get(o,1584)!=1 or get(w,72)==0:\n            put(o,1144,5)\n        else:\n            put(w,72,get(w,72)-1)\n            put(o,1584,0)\n        if get(o,1160)!=0:\n            within(o,16384,2048,128)\n        return unlock(o,w,get(o,1144),get(o,704))\n    return 4294967293\n"
def source_program():
 s=prior.source_program()
 s=prior.once(s,'        if op!=9 and op!=10:\n','        if op<9 or op>13:\n')
 s=prior.once(s,'    elif op==10:\n        if size!=0:\n            return 4294967293\n',
 '''    elif op==10:
        if size!=0:
            return 4294967293
    elif op==11:
        if size!=80 or word_load(s,64)!='''+str(int.from_bytes(b'HIAGLCQ1','little'))+''':
            return 4294967293
    elif op==12 or op==13:
        if size!=32 or word_load(s,64)!='''+str(int.from_bytes(b'HIAGLLQ1','little'))+''':
            return 4294967293
''')
 s=prior.function(s,'locked',lambda x:prior.once(x,'    if op==9:\n',
 '''    if op>=11 and op<=13:
        if get(w,72)==18446744073709551615:
            return lease_return(o,w,2,0)
        return method_begin(s,o,w)
    if op==9:
'''))
 s=prior.function(s,'owner',lambda x:prior.once(x,'    if phase>=100 and phase<=123:\n',
 '''    if phase>=130 and phase<=153:
        return method_phases(s,o,w,phase)
    if phase>=100 and phase<=123:
'''))
 s=prior.function(s,'lease_finish',lambda x:prior.once(x,'    result=finish(o,status,kind)\n',
 '''    if get(o,1600)!=0:
        return method_finish(o,status,kind)
    result=finish(o,status,kind)
'''))
 extra=ADDITION+'\ndef method_error(o:mutbuf,code:u64) -> u32:\n    put(o,1576,2)\n'
 messages={1:'generation lease is closed',2:'unknown function in this generation',
 3:'native arguments must be an exact scalar list or tuple',4:'native arguments differ from the exact scalar ABI'}
 for code,message in messages.items():
  raw=json.dumps(['E_HIA_MULTIVERSION: '+message],separators=(',',':')).encode()
  extra+='    if code=='+str(code)+':\n'
  for at in range(0,len(raw),8):
   extra+='        put(o,'+str(32896+at)+','+str(int.from_bytes(raw[at:at+8].ljust(8,b'\0'),'little'))+')\n'
  extra+='        return method_import(o,'+str(len(raw))+',145)\n'
 extra+='    put(o,1144,5)\n    return method_cleanup(o)\n'
 for key,value in sorted(C.items(),key=lambda x:-len(x[0])):
  extra=re.sub(r'\b'+key+r'\b',str(value),extra)
 return s+'\n'+extra
def document(source,module):
    # Bound the exact emitted native program after the existing CFG compactor.
    # Intermediate authoring blocks are not native executable role inputs.
    authoring=pack_author.authoring
    tree=ast.parse(source);nodes={n.name:n for n in tree.body}
    assert len(nodes)==len(tree.body)
    entry=tree.body[0].name;selected={entry};pending=[entry]
    while pending:
        for node in ast.walk(nodes[pending.pop()]):
            if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id in nodes and node.func.id not in selected:
                selected.add(node.func.id);pending.append(node.func.id)
    ordered=[nodes[entry]]+[n for n in tree.body if n.name in selected and n.name!=entry]
    names={n.name:'f'+str(i)for i,n in enumerate(ordered)}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id)for n in ordered}
    total=authoring.total_scalar_functions(ordered);functions=[]
    for n in ordered:
        b=authoring.CaptureBuilder(n,names,sigs,total);b.statements(n.body)
        functions.append(dict(name=names[n.name],params=[b.param(p)for p in b.params],returns=[b.returns],effects=['read','write','trap'],entry='b0',blocks=b.blocks))
    d=authoring.compact_authoring_cfg(dict(schema='hepta.hia.program.v9',module=module,functions=functions))
    assert len(d['functions'])<=128
    assert all(len(f['blocks'])<256 for f in d['functions'])
    assert sum(len(f['blocks'])for f in d['functions'])<=1536
    assert sum(len(b['ops'])for f in d['functions']for b in f['blocks'])<=8192
    return d

def main():
 d=document(source_program(),'generation_runtime_public_methods_core')
 p=ROOT/'examples/hia_bootstrap/generation_runtime_public_methods_core.hepta'
 p.write_text(render_assembly(d))
 print(p.name,p.stat().st_size,len(d['functions']),sum(len(f['blocks'])for f in d['functions']),sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
