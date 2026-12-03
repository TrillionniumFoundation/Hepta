"""Author an explicit collection finalizer while preserving the legacy owner.

The direct-HIA legacy state machine stays byte-identical except the named
collection protocol sites below. Receipt parsing, all-volume consistency and
JSON output are authored in HIA, with the original descriptor/atomic protocol.
"""
from __future__ import annotations
import argparse
import ast
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_release_install as base
from tools import generate_hia_release_collection as collection

ROOT=Path(__file__).resolve().parents[1]
LEGACY=base.ROOT
POLICY=r'''
def parse_receipt(w:mutbuf,size:u64,kind:u64) -> u64:
    if size > length(w)-32768:
        return 0
    end = 32768+size
    at = skip(w,32768,end)
    if at >= end or byte(w,at) != 123:
        return 0
    at = skip(w,at+1,end)
    seen = 0
    done = 0
    volumes = 0
    while done == 0:
        if at >= end or byte(w,at) != 34:
            return 0
        at = at+1
        begin = at
        while at < end and byte(w,at) != 34:
            if byte(w,at) < 32 or byte(w,at) == 92:
                return 0
            at = at+1
        if at >= end:
            return 0
        count = at-begin
        bit = 0
        if count == 6 and same(w,begin,20240,6) != 0:
            bit = 1
        elif count == 5 and same(w,begin,20256,5) != 0:
            bit = 2
        elif count == 5 and same(w,begin,20272,5) != 0:
            bit = 4
        elif count == 6 and same(w,begin,20328,6) != 0:
            bit = 8
        elif count == 9 and same(w,begin,20288,9) != 0:
            bit = 16
        elif count == 15 and same(w,begin,20304,15) != 0:
            bit = 32
        elif count == 7 and same(w,begin,21136,7) != 0:
            bit = 64
        if bit == 0 or seen & bit != 0 or (kind >= 5 and bit > 2) or (kind == 3 and bit == 32):
            return 0
        seen = seen | bit
        at = skip(w,at+1,end)
        if at >= end or byte(w,at) != 58:
            return 0
        at = skip(w,at+1,end)
        if at >= end:
            return 0
        if bit == 1 or bit == 8:
            count = 32
            expected = 20200
            if bit == 1:
                count = 64
                expected = 2448
            if count+2 > end-at or byte(w,at) != 34 or byte(w,at+count+1) != 34:
                return 0
            if same(w,at+1,expected,count) == 0:
                return 0
            at = at+count+2
        elif bit == 2 or bit == 4 or bit == 64:
            begin = at
            value = 0
            while at < end and byte(w,at) >= 48 and byte(w,at) <= 57:
                if value > 1000000000000000000:
                    return 0
                value = value*10+byte(w,at)-48
                at = at+1
            if at == begin or (at > begin+1 and byte(w,begin) == 48):
                return 0
            if bit == 2 and value != word_load(w,48):
                return 0
            if bit == 4 and value != word_load(w,56):
                return 0
            if bit == 64:
                if value == 0 or value > 4:
                    return 0
                if kind != 3 and value != word_load(w,21120):
                    return 0
                volumes = value
        else:
            count = 5
            expected = 20480
            if bit == 32 or kind == 3:
                count = 4
                expected = 20472
            if count > end-at or same(w,at,expected,count) == 0:
                return 0
            at = at+count
        at = skip(w,at,end)
        if at >= end:
            return 0
        ch = byte(w,at)
        if ch == 125:
            at = skip(w,at+1,end)
            done = 1
        elif ch == 44:
            at = skip(w,at+1,end)
        else:
            return 0
    expected_bits = 127
    if kind >= 5:
        expected_bits = 3
    elif kind == 3:
        expected_bits = 95
    if at != end or seen != expected_bits:
        return 0
    if kind == 3:
        word_store(w,21120,volumes)
    return 1

def receipt(w:mutbuf) -> u64:
    at = 5632
    copy(w,at,20800,56)
    at = at+56
    copy(w,at,2448,64)
    at = at+64
    copy(w,at,20920,10)
    at = decimal(w,at+10,word_load(w,48))
    copy(w,at,20960,9)
    at = decimal(w,at+9,word_load(w,56))
    copy(w,at,21152,11)
    at = decimal(w,at+11,word_load(w,21120))
    copy(w,at,21000,42)
    at = at+42
    word_store(w,456,at-5632)
    return 0

def name_length(index:u64) -> u64:
    if index == 0:
        return DIRECTORY_NAME_LENGTH
    if index == 1:
        return 16
    if index == 2:
        return INSTALLER_NAME_LENGTH
    return 12

def initialize(w:mutbuf) -> u64:
    old_init(w)
    word_store(w,21120,0)
    NEW_TEXT
    return 0

def skip(w:mutbuf,at:u64,end:u64) -> u64:
    return 0

def same(w:mutbuf,a:u64,b:u64,n:u64) -> u64:
    return 0

def decimal(w:mutbuf,at:u64,value:u64) -> u64:
    return 0

def copy(w:mutbuf,target:u64,source:u64,n:u64) -> u64:
    return 0

def old_init(w:mutbuf) -> u64:
    return 0
'''
TEXT={20200:b"hepta.hia.release-set-install.v1\0",
      20500:b"hia-directory-release-set\0",
      20628:b"hia-release-set\0",
      20800:b'{"schema":"hepta.hia.release-set-finalize.v1","sha256":"\0',
      21136:b"volumes\0",21152:b',"volumes":\0'}
FUNCTIONS={"parse_receipt":"f17","receipt":"f18","name_length":"f24","initialize":"f37",
           "skip":"f25","same":"f27","decimal":"f20","copy":"f30","old_init":"f38"}

def replacements():
    lines=[]
    for base_at,raw in TEXT.items():
        for index,ch in enumerate(raw):
            lines.append(f"store(w,{base_at+index},{ch})")
    source=POLICY.replace("NEW_TEXT","\n    ".join(lines))
    source=source.replace("DIRECTORY_NAME_LENGTH",str(len(TEXT[20500])-1))
    source=source.replace("INSTALLER_NAME_LENGTH",str(len(TEXT[20628])-1))
    authored=document(source,"release_collection_finalize_extensions")
    source_names=[node.name for node in ast.parse(source).body]
    names={f"f{index}":FUNCTIONS[name] for index,name in enumerate(source_names)}
    result=[]
    for function,name in zip(authored["functions"],source_names,strict=True):
        if name not in ("parse_receipt","receipt","name_length","initialize"):
            continue
        function=deepcopy(function);function["name"]=FUNCTIONS[name]
        for block in function["blocks"]:
            for operation in block["ops"]:
                if operation["op"]=="call":
                    operation["attrs"]["function"]=names[operation["attrs"]["function"]]
        result.append(function)
    return {function["name"]:function for function in result}

def patch_constant(function,block_id,variable,old,new):
    block=next(block for block in function["blocks"] if block["id"]==block_id)
    operation=next(operation for operation in block["ops"]
                   if operation["op"]=="const" and operation["out"][0]["name"]==variable)
    if operation["attrs"]!={"value":old}:
        raise ValueError("legacy finalizer patch site changed: "+function["name"]+"/"+block_id+"/"+variable)
    operation["attrs"]["value"]=new

def program():
    original=(LEGACY/"examples/hia_bootstrap/release_finalize.hepta").read_bytes()
    source=assemble_program(original.decode()).as_dict()
    original_functions={function["name"]:deepcopy(function) for function in source["functions"]}
    if set(original_functions)!={f"f{i}" for i in range(38)}:
        raise ValueError("legacy finalizer function domain changed")
    if any(operation.get("attrs",{}).get("value")==21120
           for function in source["functions"] for block in function["blocks"] for operation in block["ops"]):
        raise ValueError("collection state slot is no longer reserved")
    replacement=replacements()
    # HIAINV02 is the explicit collection-size inventory profile.  Keep
    # the legacy direct-HIA program and all original record bytes intact.
    inventory_site = (
        'block b33(v263:readbuf,v264:mutbuf,v265:mutbuf)\n'
        '  v269:u64 = const() {"value":196624}\n'
        '  v270:u64 = const() {"value":48}\n'
        '  v271:u64 = call(v265,v270) {"function":"f33"}\n'
        '  v272:u64 = call(v265,v269,v271) {"function":"f35"}\n'
        '  v273:u64 = const() {"value":2}\n'
        '  v274:u64 = call(v265,v273) {"function":"f22"}\n'
        '  v275:u64 = const() {"value":196608}\n'
    )
    legacy_f8_text = original.decode().split("fn f8(", 1)[1].split("\nend\n", 1)[0]
    variables = {int(name[1:]) for name in re.findall(r"\bv[0-9]+\b", legacy_f8_text)}
    first_variable = max(variables) + 1
    second_variable = first_variable + 1
    if first_variable in variables or second_variable in variables:
        raise ValueError("collection inventory variable collision")
    inventory_magic = int.from_bytes(b"HIAINV02", "little")
    inventory_patch = inventory_site + (
        f'  v{first_variable}:u64 = const() {{"value":{inventory_magic}}}\n'
        f'  v{second_variable}:u64 = call(v265,v275,v{first_variable}) {{"function":"f35"}}\n'
    )
    if original.decode().count(inventory_site) != 1:
        raise ValueError("legacy finalizer collection inventory patch site changed")
    inventory_source = assemble_program(
        original.decode().replace(inventory_site, inventory_patch, 1)
    ).as_dict()
    replacement["f8"] = next(function for function in inventory_source["functions"]
                             if function["name"] == "f8")
    source["functions"]=[replacement.get(function["name"],function) for function in source["functions"]]
    initializer=deepcopy(original_functions["f37"]);initializer["name"]="f38"
    source["functions"].append(initializer)
    functions={function["name"]:function for function in source["functions"]}
    # Distinct HIASUB02 profile, preserving the old runner/owner byte domains.
    patch_constant(functions["f6"],"b58","v497",536870912,collection.CONSTANTS["SET_LIMIT"])
    patch_constant(functions["f9"],"b0","v75",536870912,collection.CONSTANTS["SET_LIMIT"])
    request_old=int.from_bytes(b"HIASUB01","little")
    reply_old=int.from_bytes(b"HIASBR01","little")
    changes=[]
    for function in source["functions"]:
        for block in function["blocks"]:
            for operation in block["ops"]:
                if operation["op"]=="const" and operation["attrs"].get("value") in (request_old,reply_old):
                    old=operation["attrs"]["value"]
                    operation["attrs"]["value"]=int.from_bytes(b"HIASUB02" if old==request_old else b"HIASBR02","little")
                    changes.append((function["name"],block["id"],old))
    if len(changes)!=2:
        raise ValueError("legacy finalizer subprocess request/receipt sites changed")
    changed={name for name in original_functions if functions[name]!=original_functions[name]}
    if changed!={"f6","f8","f9","f17","f18","f24","f37"}:
        raise ValueError("unexpected collection finalizer changed functions: "+repr(changed))
    source["module"]="release_collection_finalize"
    source["schema"]="hepta.hia.program.v9"
    verify_program(source)
    if (LEGACY/"examples/hia_bootstrap/release_finalize.hepta").read_bytes()!=original:
        raise ValueError("legacy finalizer changed during capture")
    return source,{"legacy_sha256":sha256(original).hexdigest(),"changed_functions":sorted(changed),
                   "appended_functions":["f38"],"subprocess_sites":changes,
                   "work_bytes":262144,"address_space_limit_bytes":2147483648,
                   "stdout_limit_bytes":collection.CONSTANTS["SET_LIMIT"],
                   "legacy_reader_changed":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    source,contract=program();raw=render_assembly(source)
    path=ROOT/"examples/hia_bootstrap/release_collection_finalize.hepta"
    if args.check:
        if path.read_text()!=raw:raise SystemExit("collection finalizer HIA source differs")
    else:path.write_text(raw)
    print(path.name,len(raw.encode()),sha256(raw.encode()).hexdigest(),contract,flush=True)

if __name__=="__main__":main()
