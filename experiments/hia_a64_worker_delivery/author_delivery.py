"""Two-tool HIA dispatch, claim validation and delivery of independently pinned ARM64 images."""
import sys
from pathlib import Path
from types import FunctionType

HERE=Path(__file__).resolve().parent
CONTROL=HERE.parent/"hia_a64_worker_control"
JOB=HERE.parent/"hia_a64_worker_job"
sys.path[:0]=[str(HERE),str(CONTROL),str(JOB)]
import author_control as old
import job_plan as job
from job_plan import pin,need,canonical,cold

PART_IMAGE="b634f4455c4d6f8a66c80fbce8c304859eeceaa4e81abcb3745dd834006afd0f"
SUM_IMAGE="92884cc6d08948ff5443b04ac7b48198d50d5f72c88a9bb58939c2ccc9e392ad"
SUM_SOURCE="74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae"
COMPILE="fixture_compile"
PARTITION=job.TOOL
CATALOG=canonical(dict(schema="hepta.hia.private-test-catalog.v2",tools=[
    dict(name=COMPILE,program_sha256=cold.IMAGE,target="arm64-v8a",deliverable=[PART_IMAGE,SUM_IMAGE]),
    dict(name=PARTITION,program_sha256=job.PART,parts=4,executable_sha256=PART_IMAGE)]))

# Preserve the original worker request admission functions. Only the authorized
# catalog identity consumed by the added entry changes.
def gate(root):
    owner=job.gate
    return FunctionType(owner.__code__,dict(owner.__globals__,CATALOG=CATALOG))(root)


# All job names are shared by the two routes. Matching the admitted request
# chooses the tool. Neither the operation name nor the path chooses a program.
ROUTING="""
def permit(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if unsigned(s,3,3) != 0:
        return deny(o,45)
    op = byte(s,1)
    key = byte(s,2)
    if op != 114 and op != 115 and op != 105:
        return deny(o,46)
    if key != 97 and key != 98 and key != 103 and key != 100 and key != 115 and key != 105 and key != 114:
        return deny(o,46)
    sep = 6
    while sep < length(s):
        if byte(s,sep) == 0:
            return route(s,o,w,op,key,sep)
        sep = sep+1
    return deny(o,46)

def key_text(o:mutbuf, at:u64, key:u64) -> u64:
    if key == 97:
        return key_a(o,at)
    if key == 98:
        return key_b(o,at)
    if key == 103:
        return key_g(o,at)
    if key == 100:
        return key_d(o,at)
    if key == 115:
        return key_s(o,at)
    if key == 105:
        return key_i(o,at)
    return key_r(o,at)

def route(s:readbuf, o:mutbuf, w:mutbuf, op:u64, key:u64, sep:u64) -> u64:
    n = length(s)-sep-1
    if n < 1 or n > 250000:
        return deny(o,46)
    copy(s,sep+1,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return deny(o,46)
    hexdigest(o,1024,w)
    at = number(o,prefix(o,0),n)
    base = hexdigest(o,input_hash(o,at),w)
    tool = 66
    at = compile_suffix(o,key_text(o,compile_key(o,base),key))
    if at != sep-6:
        tool = 68
    elif equal(s,6,o,0,at) == False:
        tool = 68
    if tool == 68:
        if n < 2 or byte(s,sep+1) != 4:
            return deny(o,46)
        at = suffix(o,key_text(o,key_prefix(o,base),key))
        if at != sep-6:
            return deny(o,46)
        if equal(s,6,o,0,at) == False:
            return deny(o,46)
    if widen(hash_sha256(o,w,at)) != 32:
        return deny(o,46)
    store(o,0,choose(op == 114,82,67))
    store(o,1,tool)
    hexdigest(o,2,w)
    i = 0
    while i < 64:
        store(o,66+i,byte(o,1024+i))
        i = i+1
    return 130

def claim(s:readbuf, o:mutbuf) -> u64:
    if length(s) != 262:
        return deny(o,50)
    if same(s,4,133,129) == False:
        return deny(o,50)
    if unsigned(s,1,3) != 0:
        return deny(o,47)
    tool = byte(s,4)
    if tool != 66 and tool != 68:
        return deny(o,46)
    store(o,0,tool)
    return 1

def complete(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < 134:
        return deny(o,48)
    if byte(s,2) != 66 and byte(s,2) != 68:
        return deny(o,48)
    rc = unsigned(s,131,3)
    if rc != 0 and rc != 75 and rc != 2:
        return deny(o,48)
    if byte(s,1) == 105:
        return deny(o,49)
    if byte(s,1) != 115:
        return deny(o,48)
    return publish(s,o,w,80,3,134,rc)
"""

RECOVERY="""
def reopen(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < 268:
        return deny(o,50)
    if same(s,1,130,129) == False:
        return deny(o,50)
    tool = byte(s,1)
    if tool != 66 and tool != 68:
        return deny(o,50)
    n = unsigned(s,259,6)
    if n > 512 or n+268 > length(s):
        return deny(o,50)
    if n == 0 and length(s) == 268:
        if byte(s,265) != 45 or byte(s,266) != 45 or byte(s,267) != 45:
            return deny(o,52)
        store(o,0,85)
        at = copy(s,2,o,unknown(o,1),64)
        return ending(o,at)
    rc = unsigned(s,265,3)
    if rc != 0 and rc != 75 and rc != 2:
        return deny(o,51)
    at = publish(s,o,w,84,2,n+268,rc)
    if at != n+1 or at < 128:
        return deny(o,52)
    if equal(s,268,o,1,n) == False:
        return deny(o,52)
    if tool == 66 and rc == 0:
        hexdigest(o,1024,w)
        pinned(o,1088)
        matched = True
        other = True
        i = 0
        while i < 64:
            matched = matched and byte(o,1024+i) == byte(o,1088+i) and byte(s,66+i) == byte(o,1216+i)
            other = other and byte(o,1024+i) == byte(o,1152+i) and byte(s,66+i) == byte(o,1280+i)
            i = i+1
        if matched == False and other == False:
            return deny(o,57)
        store(o,0,76)
    return at
"""


def program(metadata,profile):
    from tools.generate_hia_artifact_publication import document
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_worker_request import hash_program
    for name,expected in old.AUTHORS.items():
        need(pin(Path(sys.modules["tools.generate_hia_"+name].__file__).read_bytes())==expected,"owner "+name)
    need(pin(Path(old.__file__).read_bytes())=="8659bfa5b5ace22d5d8cf166c38ab6405847938d1d7c05fa12459bfadb3b855d",
         "prior HIA policy")
    policy=old.POLICY
    code=policy[:policy.index("def permit(")]+ROUTING
    code+=policy[policy.index("def publish("):policy.index("def reopen(")]+RECOVERY
    rest='},"catalog_sha256":"'+pin(CATALOG)+'","profile_sha256":"'+profile+'","schema":"hia-agent-worker-request-v1","tool":"'
    words=dict(load_profile=metadata+profile+pin(CATALOG),pinned=PART_IMAGE+SUM_IMAGE+job.PART+SUM_SOURCE,
               prefix='{"arguments":{"input_bytes":',input_hash=',"input_sha256":"',
               compile_key='","request_key":"',compile_suffix='","target":"arm64-v8a"'+rest+COMPILE+'"}',
               key_prefix='","parts":4,"request_key":"',suffix='"'+rest+PARTITION+'"}',
               exit_head='{"cancelled":false,"exit_code":',bytes_head=',"output_bytes":',
               output_hash=',"output_complete":true,"output_sha256":"',request_hash='","request_sha256":"',
               unknown='{"cancelled":false,"effect_outcome":"unknown","exit_code":null,"output_complete":false,'
                       '"output_durable":false,"request_sha256":"',
               ending='","timed_out":false}')
    for name in ("alpha","beta","gamma","delta","stopped","invalid","refused"):
        words["key_"+name[0]]=name
    for name,literal in words.items():
        code+=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
        for i in range(0,len(literal),8):
            chunk=literal[i:i+8].encode("ascii")
            code+=f"    word(o,at+{i},{int.from_bytes(chunk,'little')})\n"
        code+=f"    return at+{len(literal)}\n"
    return render_assembly(document(code+"\n"+hash_program(),"selfhost_exec")).encode()
