"""Application ABI fixtures for the 58 remaining original HIA sources."""
from hashlib import sha256
import json
from struct import pack
from role_reference import Sample,unit,word,need,M
from service_cases import ref,ROLES,wire

SERVICE = "mcp_service_"
BRIDGE = "mcp_job_bridge_"
AUDIT = "mcp_request_audit_"
PACKERS = {BRIDGE:(18,3544421152384436552),AUDIT:(21,3832657021933537608),SERVICE:(24,3688536413525068104)}
SESSION = 27263040
ARTIFACT = dict(id="a-"+"1"*32,sha256=sha256(b"ok").hexdigest(),uri="hia://artifacts/"+"2"*32)
ARGS = dict(catalog_sha256=ref.CATALOG,artifact=ARTIFACT)
PAGE = dict(artifact=ARTIFACT,content="ok",encoding="utf8",next_cursor=None)
VALID = wire(dict(contract_version="hepta.hia.agent-native.v1",request_id="r-"+"3"*64,
                  result=PAGE,status="completed"))
SAMPLE = wire(dict(rows=[24,42,None],actor="role-test",enabled=True))
BOOT = {SERVICE:384*M,BRIDGE:256*M,AUDIT:80*M}
# This document is input for a pure configuration parser. No host is contacted.
PROFILE = dict(host="fixture",python_executable="/fixture/bin/compiler",working_directory="/fixture/project",
               state_root="/fixture/state",worker_sha256="1"*64,backend_sha256="2"*64,catalog_sha256=ref.CATALOG)
HOST = dict(ssh_target="fixture",allow_execute=True,allow_write=True,remote_state_dir="/fixture/worker",
            allowed_read_path_prefixes=["/fixture"],allowed_write_path_prefixes=["/fixture/state"])
CONFIG = dict(hosts=dict(fixture=HOST),hia_worker=PROFILE)
STEPS = {
    SERVICE+"stream":[0,0],
    SERVICE+"state":[5],
    SERVICE+"bootstrap":[1001],
    BRIDGE+"bootstrap":[17],
    BRIDGE+"audit":[8],
    AUDIT+"session":[1001,17,1001],
    AUDIT+"metadata":[-2],
}


def slots(values):
    return [(1,k,word(v%(1<<64))) for k,v in values.items()]


def packet(group):
    count,magic = PACKERS[group]
    # Packer fixtures are inert labelled segments. None of their
    # x86 results are selected as executables on the phone.
    parts = [f"segment:{i}".encode()+bytes([i])*(i+1) for i in range(count)]
    body = b"".join(parts)
    keys = b"".join(sha256(part).digest() for part in parts[-2:]) if group==SERVICE else b""
    return word(magic)+b"".join(word(len(part)) for part in parts)+keys+body,body


def setup(name,corpus):
    if name=="agent_response_schema":
        return VALID,M,32*M,[(1,0,word(3)+ref.CATALOG.encode())]
    if name=="job_terminal_receipt":
        return wire(dict(exit_code=0,timed_out=False,cancelled=False)),8192,16*M,[]
    if name=="mcp_input_diagnostic":
        return wire(ARGS),8389120,32*M,[(1,0,word(3)+ref.CATALOG.encode())]
    if name=="sha256_stream":
        return b"\0",32,1184,[]
    if name=="worker_config_json":
        return SAMPLE,4096,4096,slots({0:7})
    group = next(g for g in BOOT if name.startswith(g))
    role = name[len(group):]
    if role=="packer":
        return packet(group)[0],16384,65536,[]
    if role=="json":
        return SAMPLE,65536,65536,[(1,48,pack("<QQ",128,64))]
    if name==AUDIT+"index_tree":
        return bytes(64),4160,65536,[]
    if name==SERVICE+"session":
        query = ref.requests().splitlines()[2]
        sdk = ref.unit(corpus["mcp_sdk_request"])["fn0"]
        reply = bytearray(160)
        need(sdk(query,reply,bytearray(32768))==len(reply),"typed SDK ping")
        return query,16*M+512,SESSION+256,[(1,SESSION+8,word(160)+reply)]
    if name==SERVICE+"config":
        return wire(dict(configuration=CONFIG,default_state_dir="/private-test",catalog_sha256=ref.CATALOG)),4*M,27*M+64,[]
    if name==SERVICE+"admission":
        return wire(dict(context=dict(profile=PROFILE,host=HOST),arguments=dict(catalog_sha256=ref.CATALOG,limit=7),tool=4)),M//2,26*M+64,[]
    patches = {
        BRIDGE+"bootstrap":{0:1,8:1001},
        BRIDGE+"compat":{832:1},
        BRIDGE+"transactions":{264:1},
        BRIDGE+"transport":{528:1,560:1000000},
        SERVICE+"bootstrap":{112:4,120:128,128:128},
        SERVICE+"dispatch":{0:32,2016:1},
        SERVICE+"transport":{528:20},
    }
    if name==SERVICE+"setup":
        values = slots({320:len(wire(CONFIG))})+[(1,268435456,wire(CONFIG))]
    elif role=="files":
        values = slots({1016:1,1024:7,1032:12288})+[(1,12288,b"demo.bin\x00")]
    else:
        values = slots(patches.get(name,{}))
    return SAMPLE,128,BOOT[group],values


def series(name,corpus):
    src,cap,room,patches = setup(name,corpus)
    owner = unit(corpus[name])
    one = Sample(owner,src,cap,room,patches)
    one.label = "start-"+name
    result = [one]

    def resume(payload,changes=()):
        item = Sample(owner,payload,cap,room,changes,result[-1])
        item.label = "resume-"+name+"-"+str(len(result))
        result.append(item)

    if name=="sha256_stream":
        resume(b"\x01"+SAMPLE)
        resume(b"\x01"+corpus["mcp_request_audit_leases"][:513])
        resume(b"\x02")
        expected = sha256(SAMPLE+corpus["mcp_request_audit_leases"][:513]).digest()
        need(result[-1].rc==32 and result[-1].read(0,0,32)==expected,"incremental SHA result")
    elif name.endswith("_packer"):
        group = name[:-6]
        body = packet(group)[1]
        need(one.read(0,0,4)==b"\x7fELF" and one.u64(0,96)==one.u64(0,104)==one.rc and
             one.read(0,one.rc-len(body),len(body))==body,"complete packer segments")
    elif name in STEPS:
        for value in STEPS[name]:
            resume(src,slots({8:value}))

    def independent(tag,payload,expected):
        item = Sample(owner,payload,cap,room,patches)
        item.label = tag+"-"+name
        need(item.rc==expected,"independent response "+item.label)
        result.append(item)
        return item

    if name=="agent_response_schema":
        need(one.rc==0,"valid read response")
        independent("invalid",b"{}",1)
    elif name=="mcp_input_diagnostic":
        need(one.rc==0,"valid read arguments")
        bad = independent("invalid",wire(dict(limit=42)),128)
        detail = json.loads(bad.read(0,0,bad.rc))
        need(detail["code"]==-32602 and "catalog_sha256" in detail["message"],"correct diagnostic")
    elif name=="job_terminal_receipt":
        need(one.rc==16 and one.u64(0,8)==5,"normal completion")
        for state,doc in enumerate((dict(effect_outcome="unknown"),dict(timed_out=True),
                                    dict(cancelled=True),dict(exit_code=4)),1):
            alt = independent("state"+str(state),wire(doc),16)
            need(alt.u64(0)==one.u64(0) and alt.u64(0,8)==state,"classified terminal report")
    elif name==SERVICE+"config":
        doc = json.loads(one.read(0,0,one.rc))
        need(doc["profile"]["host"]=="fixture" and doc["profile"]["worker_sha256"]==PROFILE["worker_sha256"]
             and doc["state_dir"]=="/private-test","configuration projection")
        independent("invalid",b"{}",4294967280)
    elif name==SERVICE+"admission":
        need(json.loads(one.read(0,0,one.rc))==json.loads(src)["arguments"],"unchanged admitted arguments")
        invalid = json.loads(src)
        invalid["arguments"]["catalog_sha256"] = "f"*64
        independent("invalid",wire(invalid),4294967265)
    elif name==SERVICE+"session":
        need(json.loads(one.read(0,0,one.rc))==dict(jsonrpc="2.0",id="alive",result={}),"typed ping")
    elif name.endswith("_json") and name!="worker_config_json":
        need(one.rc==593 and one.u64(0,8)==7 and one.u64(0,64)==6,"JSON root and seven nodes")
    return result
