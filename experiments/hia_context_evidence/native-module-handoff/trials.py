"""Static trial inputs and expected results. No candidate code is ever entered."""
from struct import pack
import json


def cases(args,info):
    _,_,_,p,_,_,links,prior=info
    raw=p[4].samples(p[3])
    original={r["name"]:r for r in json.loads((args.admit_dir/"vm.json").read_bytes())["records"]}
    rows=[]
    for case in raw:
        name=case["name"]
        a,b,x,y=case["args"]
        status=original[name]["gate"]["status"] if name in original else case["status"]
        if status:
            outputs=[x,y]
        else:
            old=links[case["base"]]
            packet=bytes.fromhex(old["packet_hex"])
            image=bytes.fromhex(old["image_hex"])
            result=pack("<QQ",len(packet),len(image))+packet+image
            frames=bytes.fromhex(prior[name]["frames_hex"])
            outputs=[result+x[len(result):],frames+y[len(frames):]]
        rows.append((name,case["args"],status,outputs))
    a,b,x,y=rows[0][1]
    for name,u,v,status in [
            ("unknown_symbol",a.replace(b"lib.plus(",b"lib.lost("),b,33),
            ("bad_provider_syntax",a,b.replace(b"ret(r)",b"not_an_instruction"),31),
            ("wrong_export",a.replace(b"exports(entry)",b"exports(other)"),b,30),
            ("alias_unbound",a.replace(b"use=",b"reader_2="),b,33),
            ("declared_two_actual_one",a.replace(b"(u64)->u64",b"(u64,u64)->u64"),b,3)]:
        rows.append((name,[u,v,x,y],status,[x,y]))
    rows.append(("body_31",[a.replace(b"const 30",b"const 31"),b,x,y],0,None))
    return rows


def changed_reference(h,info,rows):
    # VM-only independent oracle. The native request never receives the
    # reference result, an intermediate Core, a selector or a source hash.
    _,_,driver,p,*_=info
    from hepta.hia_agent_buffers import reference_observation
    checked=driver.assemble(h,p)
    observations=[]
    for name,inputs,status,_ in rows[-2:]:
        inv=dict(function="source_pair",arguments=[dict(bytes_hex=x.hex()) for x in inputs])
        result=reference_observation(checked,inv,(("source_pair",16384),),steps=5_000_000,heap=32<<20)
        if result["status"]!="returned" or result["values"]!=[status]:
            raise ValueError((name,result.get("values")))
        observations.append(dict(name=name,core=checked.sha256,status=status,steps=result["ledger"]["steps"],
                                 output_sha256=[b["sha256"] for b in result["buffers"][2:]]))
    return observations
