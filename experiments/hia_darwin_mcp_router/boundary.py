# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read packets from actual verified Darwin tools. No execution of generated application code."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
import json
import lzma
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from adapter import checked, HOST

OLD = "bb25bfad99dd247f23facd2c52184c781122b5f3bb71e23ce2d87485ad8e5da7"
TRACE = "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8"
HEAD = b"@rpc-v1\n"
LINE = 262144


def need(ok,why):
    if not ok:
        raise ValueError(why)


def invoke(path,raw,status=0):
    p = subprocess.run([path],input=raw,capture_output=True,timeout=20)
    need(p.returncode == status and not p.stderr and bool(p.stdout) == (status == 0),
         (path.name,len(raw),p.returncode))
    return p.stdout


def line(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()+b"\n"


def rpc(method,params,tag):
    return line(dict(jsonrpc="2.0",id=tag,method=method,params=params))


def call(name,args,tag):
    return rpc("tools/call",dict(name=name,arguments=args),tag)


def examine(exe,previous,syntax,trace):
    checked(exe,HOST)
    checked(previous,OLD)
    for path in (exe,previous):
        subprocess.run(["/usr/bin/codesign","--verify","--strict",path],timeout=30,check=True)
    raw = lzma.decompress(trace.read_bytes())
    need(sha256(raw).hexdigest() == TRACE,"trace")
    checked(syntax/"agent.py","6cfeba222227ac8995c2b102efc025d71a18c0fecb83180f6f2de61762393c70")
    sys.path.insert(0,str(syntax))
    import agent
    json_rows = json.loads(raw)["trace"]
    counts = Counter()
    payloads = sha256()
    controls = sha256()
    tested = 0

    def request(state,data):
        wire = HEAD+bytes([state])+data
        got = invoke(exe,wire)
        meta = unpack_from("<11Q",got)
        need(meta[0] <= 2 and meta[1] <= 5,meta)
        if meta[1] <= 1:
            need(len(got) == 88+meta[2] and not any(meta[3:]),"control length")
        else:
            need(meta[2] == sum(meta[3:9]) and meta[9] == 88+meta[2]
                 and 0 < meta[10] <= 65536+64 and meta[9]+meta[10] <= len(got),"packet length")
        return got,meta

    def control(state,data,after,code=0,result=None,tag=None,kind=0):
        nonlocal tested
        tested += 1
        got,m = request(state,data)
        need((m[0],m[1]) == (after,kind),("control",tested,m))
        if kind == 0:
            expected = dict(id=tag,jsonrpc="2.0")
            if code:
                expected["error"] = dict(code=code,message="Request rejected")
            else:
                expected["result"] = result
            need(json.loads(got[88:]) == expected,("response",tested,got[88:200]))
        elif kind == 1:
            need(got[88:] == b"","notification")
        controls.update(line([state,sha256(data).hexdigest(),sha256(got).hexdigest()]))

    error = dict(isError=True,content=[dict(type="text",text=
        "Request rejected. Check the ABI, source, target, lengths and native tools.")])
    control(0,rpc("tools/list",{},5),0,-32601,tag=5)
    control(0,rpc("initialize",{},6),0,-32602,tag=6)
    for v in ("2024-11-05","2025-03-26",agent.VERSION,"2025-11-25","unknown"):
        init = rpc("initialize",dict(protocolVersion=v,capabilities={},clientInfo={"name":"fixture"}),-18)
        answer = dict(protocolVersion=agent.VERSION if v == "unknown" else v,
                      serverInfo=dict(name="hia-darwin-syntax",version="1"),capabilities={"tools":{}})
        control(0,init,1,result=answer,tag=-18)
    note = line(dict(jsonrpc="2.0",method="notifications/initialized"))
    for state in range(3):
        control(state,note,0 if state == 0 else 2,kind=1)
        control(state,rpc("ping",{},"创作\n☃❤😀"),state,result={},tag="创作\n☃❤😀")
    control(1,rpc("tools/list",{},1),1,-32601,tag=1)
    control(2,rpc("initialize",{},1),2,-32601,tag=1)
    control(2,rpc("tools/list",{},"list"),2,result=dict(tools=json.loads(line(agent.TOOLS))),tag="list")
    control(2,rpc("tools/call",{"name":"a"},2),2,-32602,tag=2)
    control(2,rpc("tools/call",{"name":"a","arguments":{},"other":0},2),2,-32602,tag=2)
    control(2,rpc("tools/call",{"name":"a","arguments":{},"_meta":{"x":[True,None,1.5]}},2),2,
            result=error,tag=2)
    control(2,rpc("ping",[],3),2,-32602,tag=3)
    control(2,rpc("ping",{},True),2,-32600)
    control(2,rpc("ping",{},1.5),2,-32600)
    control(2,rpc("ping",{},None),2,-32600)
    control(2,rpc("ping",{},"a"*510),2,result={},tag="a"*510)
    control(2,rpc("ping",{},"a"*511),2,-32600)
    control(2,b' {"m\\u0065thod" : "ping","id" : "-1","jsonrpc":"2.0"}\r\n',2,result={},tag="-1")
    control(2,'{"method":"ping","id":"\u00ff多😀","jsonrpc":"2.0"}\n'.encode(),2,result={},tag="ÿ多😀")
    for bad in (b'',b' ',b'[] extra',b'{',b'{"x":1,}',b'{"abc":12,"\\u0061bc":13}',
                b'["a",]',b'01',b'1.',b'1e+',b'nul',b'"\\v"',b'"\\u000"',b'"\\ud800"',b'"\\udcff"',
                b'"\xc0\x80"',b'"\xed\xa0\x80"',b'"\xf4\x90\x80\x80"',b'{}\n{}'):
        control(2,bad+b"\n",2,-32700)
    control(2,b'{}',2,-32700)
    valid = rpc("ping",{},88)
    control(2,b" "*(LINE-len(valid))+valid,2,result={},tag=88)
    control(2,b" "*(LINE+1-len(valid))+valid,2,-32700)
    for count in (15,16):
        control(2,b"["*count+b"0"+b"]"*count+b"\n",2,-32600)
    control(2,b"["*17+b"0"+b"]"*17+b"\n",2,-32700)
    for count,code in ((255,-32600),(256,-32700)):
        control(2,line([1]*count),2,code)
    for key in ("execute","file","command","path","env"):
        control(2,call("hia_lookup",{"query":"help",key:True},1),2,result=error,tag=1)
    for q in ("","help\n","near ","spec ABC","find "+"a"*33,"demo\0"):
        control(2,call("hia_lookup",dict(query=q),1),2,result=error,tag=1)
    for bad in ({"source":"x","target":agent.MAC,"profile":"reg"},
                {"source":"x","target":"unknown","profile":"flow"}):
        control(2,call("hia_emit",bad,1),2,result=error,tag=1)
    for k,name,args,kind in (("source","hia_core",dict(source="é"*32768),3),
                            ("plan","hia_pair",dict(source="x",plan="x"*4096,target=agent.MAC),5),
                            ("query","hia_lookup",dict(query="find "+"a"*32),2)):
        control(2,call(name,args,1),2,kind=kind)
        args[k] += "x"
        control(2,call(name,args,1),2,result=error,tag=1)
    for data in (b"",b"\3"+valid,b"\2"+b" "*(LINE+2)):
        invoke(exe,HEAD+data,75)
    invoke(exe,HEAD+b" "*(1048576+1),74)
    for index,(name,args,expected) in enumerate(json_rows):
        tag = "id:"+str(index) if index%2 else index
        msg = call(name,args,tag)
        got,m = request(2,msg)
        payloads.update(line([index,sha256(msg).hexdigest(),sha256(got).hexdigest()]))
        need(m[0] == 2,"phase")
        if m[1] == 0:
            need(expected is None and json.loads(got[88:]) == {"id":tag,"jsonrpc":"2.0","result":error},
                 ("admission",index))
            counts["rejected_at_router"] += 1
            continue
        kind = ("hia_lookup","hia_core","hia_emit","hia_pair").index(name)+2
        fields = [line(tag)[:-1]]+[args.get(k,"").encode() for k in ("query","source","target","profile","plan")]
        need(m[1] == kind and list(m[3:9]) == list(map(len,fields)) and
             got[88:m[9]] == b"".join(fields),("field",index))
        cmd = fields[1] if kind == 2 else fields[2]
        if kind == 4:
            cmd = fields[4]+b" "+fields[3]+b"\n"+fields[2]
        cut = m[9]+m[10]
        need(cmd == got[m[9]:cut],("command",index))
        actual = got[cut:]
        prior = cmd if kind in (2,4) else b"@front1\n"+cmd
        old = subprocess.run([previous],input=prior,timeout=20,capture_output=True)
        need(not old.stderr and old.returncode in (0,75) and old.stdout == actual
             and (old.returncode == 0) == bool(actual),("response",index,old.returncode))
        if expected is not None:
            need(actual,("missing",index))
            counts[name] += 1
        else:
            counts["rejected_after_first_stage" if actual else "rejected_in_first_stage"] += 1
    return dict(host=HOST,previous=OLD,controls=tested,control_hash=controls.hexdigest(),
                abi_refusals=4,requests=len(json_rows),packets=payloads.hexdigest(),
                counts=counts,application_executions=0)


if __name__ == "__main__":
    print(json.dumps(examine(*(Path(x).resolve(strict=True) for x in sys.argv[1:])),sort_keys=True,indent=2))
