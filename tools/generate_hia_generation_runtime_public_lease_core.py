"""Public Runtime.lease producer using the sole native Value and carrier.

The new outer request profile adds only acquisition and explicit retained
cleanup retry. Existing Q1 operations, strict Info and BG identity checks are
unchanged. Native ownership is captured before any finalizer can run.
"""
from pathlib import Path
import re
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_multiversion_future import document
from tools import generate_hia_generation_runtime_info_background_core as prior
from tools import generate_hia_generation_lease_owner as base
ROOT=Path(__file__).resolve().parents[1]
C=dict(base.C)
C.update(NEW=int.from_bytes(b'HIAGLOQ2','little'),LEASE_REQUEST=int.from_bytes(b'HIAGLAQ1','little'),
 LEASE_REPLY=int.from_bytes(b'HIAGLMR1','little'),VALUE6=int.from_bytes(b'HIABVQ06','little'),
 VALUE8=int.from_bytes(b'HIABVQ08','little'),LEASE_INNER=int.from_bytes(b'HIAMVEX3','little'))
ADDITION='\ndef lease_begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    put(w,1024,5)\n    put(w,1032,2)\n    zero(w,1040,48)\n    put(o,704,4)\n    zero(o,4096,128)\n    zero(o,8192,128)\n    put(o,4096,VALUE5)\n    put(o,4104,91)\n    copy_source(s,o,72,4120,24)\n    put(o,256,100)\n    return 15\n\ndef lease_copy_pin(o:mutbuf,w:mutbuf) -> u32:\n    put(o,640,get(w,1064))\n    put(o,648,get(w,1072))\n    put(o,656,get(w,1080))\n    put(o,688,choose(get(w,1064)==0,0,1))\n    return 0\n\ndef lease_guard(o:mutbuf,w:mutbuf) -> u32:\n    if get(o,1264)==0:\n        put(w,72,get(w,72)+1)\n        put(o,1264,1)\n    return 0\n\ndef lease_return(o:mutbuf,w:mutbuf,status:u64,kind:u64) -> u32:\n    mode=get(w,1024)\n    put(o,1304,choose(mode==4,0,1))\n    pending=mode!=0 or get(o,728)!=0\n    put(o,1312,choose(pending,1,0))\n    put(o,1320,mode)\n    return unlock(o,w,status,kind)\n\ndef lease_quarantine(o:mutbuf,w:mutbuf,kind:u64) -> u32:\n    put(w,1024,4)\n    lease_guard(o,w)\n    put(o,1264,0)\n    return lease_return(o,w,5,kind)\n\ndef lease_local_drop(o:mutbuf,w:mutbuf) -> u32:\n    if get(o,1160)!=0:\n        within(o,16384,2048,128)\n        put(o,704,4)\n    zero(o,4096,128)\n    zero(o,8192,128)\n    if get(o,688)!=0:\n        put(o,4096,VALUE5)\n        put(o,4104,78)\n        within(o,4120,640,24)\n        put(o,256,120)\n        return 15\n    put(o,4096,VALUE5)\n    put(o,4104,56)\n    lease_guard(o,w)\n    put(o,256,121)\n    return 3\n\ndef lease_pending_start(o:mutbuf,w:mutbuf,mode:u64) -> u32:\n    put(o,1272,mode)\n    put(w,1024,5)\n    lease_guard(o,w)\n    put(o,256,110)\n    return 3\n\ndef lease_retry(o:mutbuf,w:mutbuf) -> u32:\n    mode=get(w,1024)\n    if mode==0:\n        return lease_return(o,w,0,0)\n    if mode==4:\n        return lease_return(o,w,5,0)\n    if mode!=2 and mode!=3:\n        return lease_return(o,w,2,0)\n    if get(w,1032)!=2 or get(w,1040)==0 or get(w,1064)==0 or get(w,72)==0:\n        return lease_return(o,w,5,0)\n    put(o,1264,1)\n    put(o,1144,0)\n    return lease_pending_start(o,w,mode)\n\ndef lease_finish(o:mutbuf,status:u64,kind:u64) -> u32:\n    result=finish(o,status,kind)\n    put(o,128,LEASE_REPLY)\n    put(o,136,get(o,1304))\n    put(o,144,get(o,1312))\n    put(o,152,get(o,1160))\n    put(o,160,choose(get(o,1160)==0,0,1))\n    put(o,168,get(o,1320))\n    return result\n\ndef lease_phases(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:\n    if phase==100:\n        if get(o,384)!=0 or get(o,8192)!=VREPLY1:\n            return lease_quarantine(o,w,4)\n        if get(o,8216)!=0:\n            put(w,1064,get(o,8216))\n            put(w,1072,get(o,8224))\n            put(w,1080,get(o,8232))\n        valid=get(o,8280)==1 and get(o,8288)==1 and get(o,8312)==1\n        if valid:\n            valid=get(o,8216)!=0 and get(o,8224)!=0 and get(o,8232)!=0 and get(o,8296)==0\n        if valid:\n            valid=get(o,8200)==0 or (get(o,8200)==11 and get(o,8304)==1)\n        if valid==False:\n            within(o,16384,8192,128)\n            if get(w,1064)!=0:\n                return lease_quarantine(o,w,4)\n            zero(w,1024,64)\n            put(o,1144,5)\n            return lease_local_drop(o,w)\n        zero(o,4096,128)\n        zero(o,8192,128)\n        put(o,4096,VALUE6)\n        put(o,4104,49)\n        put(o,4120,get(w,1064))\n        put(o,4128,get(w,1072))\n        put(o,4136,get(w,1080))\n        put(o,4200,1)\n        put(o,256,101)\n        return 15\n    if phase==101:\n        if get(o,384)!=0 or get(o,8192)!=VREPLY1 or get(o,8200)!=0 or get(o,8208)!=1 or get(o,8216)==0:\n            within(o,16384,8192,128)\n            put(o,1144,1)\n            lease_copy_pin(o,w)\n            zero(w,1024,64)\n            return lease_local_drop(o,w)\n        within(o,960,8216,24)\n        zero(o,4352,384)\n        zero(o,16384,128)\n        put(o,4352,HANDLES)\n        put(o,4360,4)\n        within(o,4376,960,24)\n        put(o,4424,256)\n        put(o,4480,LEASE_INNER)\n        put(o,4488,3)\n        put(o,4552,18446744073709551615)\n        put(o,560,2)\n        put(o,568,384)\n        put(o,256,102)\n        return 12\n    if phase==102:\n        put(o,608,get(o,384))\n        if get(o,608)!=0 or get(o,16384)!=HREPLY:\n            return lease_quarantine(o,w,1)\n        if get(o,16392)!=0:\n            if get(o,16408)!=0:\n                return lease_quarantine(o,w,1)\n            put(o,1144,1)\n            put(o,704,1)\n            lease_copy_pin(o,w)\n            zero(w,1024,64)\n            return lease_local_drop(o,w)\n        if get(o,16400)!=2 or get(o,16408)==0 or get(o,16416)==0 or get(o,16424)==0:\n            return lease_quarantine(o,w,1)\n        put(w,1040,get(o,16408))\n        put(w,1048,get(o,16416))\n        put(w,1056,get(o,16424))\n        zero(o,4096,152)\n        zero(o,16384,128)\n        put(o,4096,VALUE8)\n        put(o,4104,48)\n        put(o,4120,get(w,1064))\n        put(o,4128,get(w,1072))\n        put(o,4136,get(w,1080))\n        put(o,4192,24)\n        put(o,4200,2)\n        put(o,4224,get(w,1040))\n        put(o,4232,get(w,1048))\n        put(o,4240,get(w,1056))\n        put(o,256,103)\n        return 21\n    if phase==103:\n        put(o,608,get(o,384))\n        if get(o,608)!=0 or get(o,16384)!=VREPLY1:\n            return lease_quarantine(o,w,4)\n        if get(o,16408)!=0:\n            within(o,2048,16384,128)\n        known=get(o,16472)\n        consumed=get(o,16480)\n        if known!=1 or consumed>1:\n            return lease_quarantine(o,w,4)\n        if consumed==1:\n            if get(o,16400)!=8 or get(o,16408)==0 or get(o,16416)==0 or get(o,16424)==0:\n                return lease_quarantine(o,w,4)\n            put(o,1160,1)\n            valid=get(o,16504)==1 and get(o,16488)==0 and get(o,16496)<=1\n            if valid:\n                valid=get(o,16392)==0 or (get(o,16392)==11 and get(o,16496)==1)\n            if valid==False:\n                put(o,1144,5)\n                put(o,728,choose(get(o,16392)==0,11,get(o,16392)))\n            lease_copy_pin(o,w)\n            zero(w,1024,64)\n            return lease_local_drop(o,w)\n        if get(o,16408)!=0:\n            return lease_quarantine(o,w,4)\n        put(o,1144,5)\n        return lease_pending_start(o,w,2)\n    if phase==110:\n        zero(o,4096,128)\n        zero(o,8192,128)\n        put(o,4096,FREQUEST)\n        put(o,4104,choose(get(o,1272)==3,1,0))\n        put(o,4112,get(w,832))\n        put(o,4120,2)\n        put(o,4128,get(w,1040))\n        put(o,4136,get(w,1048))\n        put(o,4144,get(w,1056))\n        put(o,256,111)\n        return 22\n    if phase==111:\n        put(o,1280,get(o,384))\n        put(o,256,112)\n        return 2\n    if phase==112:\n        if get(o,384)!=0:\n            return 2\n        if get(o,1280)!=0 or get(o,8192)!=FREPLY:\n            return lease_quarantine(o,w,get(o,704))\n        if get(o,8208)!=1 or get(o,8216)>1 or get(o,8224)>1:\n            return lease_quarantine(o,w,get(o,704))\n        if get(o,8216)==1 and get(o,8224)==0 and get(o,8200)==0:\n            lease_copy_pin(o,w)\n            zero(w,1024,64)\n            return lease_local_drop(o,w)\n        mode=2\n        if get(o,8216)==1 or get(o,1272)==3:\n            mode=3\n        put(w,1024,mode)\n        put(o,1264,0)\n        put(o,728,choose(get(o,8200)==0,11,get(o,8200)))\n        return lease_return(o,w,5,get(o,704))\n    if phase==120:\n        consumed=get(o,384)==0 and get(o,8192)==VREPLY2\n        if consumed:\n            consumed=get(o,8280)==1 and get(o,8288)==1\n        if consumed==False:\n            within(o,736,640,24)\n            put(o,720,1)\n            put(o,1144,5)\n            put(o,728,11)\n        else:\n            clean=get(o,8312)==1 and get(o,8296)==0 and get(o,8304)<=1\n            if clean:\n                clean=get(o,8200)==0 or (get(o,8200)==11 and get(o,8304)==1)\n            if clean==False:\n                put(o,728,choose(get(o,8200)==0,11,get(o,8200)))\n                put(o,1144,5)\n        put(o,688,0)\n        return lease_local_drop(o,w)\n    if phase==121:\n        put(o,256,122)\n        return 15\n    if phase==122:\n        if get(o,384)!=0 or get(o,8192)!=VREPLY1:\n            put(o,1144,5)\n            put(o,728,11)\n        elif get(o,8200)!=0:\n            put(o,1144,5)\n            put(o,728,get(o,8200))\n        put(o,256,123)\n        return 2\n    if phase==123:\n        if get(o,384)!=0:\n            return 2\n        if get(o,1264)!=1 or get(w,72)==0:\n            return lease_return(o,w,5,0)\n        put(w,72,get(w,72)-1)\n        put(o,1264,0)\n        return lease_return(o,w,get(o,1144),get(o,704))\n    return BAD\n'

def once(source,old,new):
 assert source.count(old)==1,(old,source.count(old))
 return source.replace(old,new,1)

def function(source,name,edit):
 m=re.search(r'^def '+name+r'\(.*?(?=^def |\Z)',source,re.S|re.M);assert m,name
 return source[:m.start()]+edit(m.group())+source[m.end():]

def source_program():
 source=prior.source_program()
 def begin(s):
  old=f'    if word_load(s,0)!={C["MAGIC"]} or (word_load(s,8)>8 or word_load(s,8)==5) or word_load(s,16)!=length(s)-64:\n        return {C["BAD"]}\n'
  new=f'''    magic=word_load(s,0)
    op=word_load(s,8)
    if magic=={C["MAGIC"]}:
        if op>8 or op==5:
            return {C["BAD"]}
    elif magic=={C["NEW"]}:
        if op!=9 and op!=10:
            return {C["BAD"]}
    else:
        return {C["BAD"]}
    if word_load(s,16)!=length(s)-64:
        return {C["BAD"]}
'''
  s=once(s,old,new)
  return once(s,'    zero(o,128,8192-128)\n',f'''    elif op==9:
        if size!=32 or word_load(s,64)!={C["LEASE_REQUEST"]}:
            return {C["BAD"]}
    elif op==10:
        if size!=0:
            return {C["BAD"]}
    zero(o,128,8192-128)
''')
 source=function(source,'begin',begin)
 def locked(s):
  return once(s,'    if op==8:\n',f'''    if op==9:
        if get(w,1024)!=0:
            return lease_return(o,w,5,0)
        if get(w,72)==18446744073709551615:
            return lease_return(o,w,2,0)
        return lease_begin(s,o,w)
    if op==10:
        return lease_retry(o,w)
    if op==8:
''')
 source=function(source,'locked',locked)
 def owner(s):
  s=once(s,'    if phase>=40 and phase<=57:\n','    if phase>=100 and phase<=123:\n        return lease_phases(s,o,w,phase)\n    if phase>=40 and phase<=57:\n')
  return once(s,'    if phase==20:\n        return finish(o,get(o,600),get(o,616))\n',f'''    if phase==20:
        if word_load(s,0)=={C["NEW"]}:
            return lease_finish(o,get(o,600),get(o,616))
        return finish(o,get(o,600),get(o,616))
''')
 source=function(source,'owner',owner)
 extra=ADDITION
 for key,value in sorted(C.items(),key=lambda row:-len(row[0])):
  extra=re.sub(r'\b'+key+r'\b',str(value),extra)
 return source+'\n'+extra

def main():
 doc=document(source_program(),'generation_runtime_public_lease_core')
 target=ROOT/'examples/hia_bootstrap/generation_runtime_public_lease_core.hepta'
 target.write_text(render_assembly(doc))
 print(target.name,target.stat().st_size,len(doc['functions']),sum(len(f['blocks'])for f in doc['functions']),sum(len(b['ops'])for f in doc['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()
