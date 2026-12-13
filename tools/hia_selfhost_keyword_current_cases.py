"""Current 106-token/v9 table observations; the prior observer remains unchanged.

Each bounded batch runs under the existing 20-second work and 3-second cleanup
owner. The fixed v2 child reads exactly the current table region. These component
observations do not qualify a native cold build or whole-product delivery.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import textwrap
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as legacy
from tools.generate_hia_selfhost_keyword_modules import (
    ROOT,LIMIT,TABLE_START,TABLE_END,HEADER_BYTES,BUCKET_BYTES,RECORD_START,
    keyword_source,initialization_guard,lower,table_bytes)
from tools.qualify_hia_selfhost import compile_stage,invalid_sources
from tools.hia_native_prepare_process import capture
from tools.hia_selfhost_keywords import lookup_program as original_lookup
from tools.hia_selfhost_cases import call_graph_invalid_sources,recursion_refusals
CHILD=ROOT/"tools/hia_selfhost_keyword_child_v2.py"

def digest(raw):
    return sha256(raw).hexdigest()

def lookup_source(offset):
    if offset not in (0,3):
        raise ValueError("fixture offset outside test inventory")
    entry=f'''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < {LIMIT}:
        return 4294967294
    if length(s) < {offset}:
        return 4294967295
'''
    entry+=textwrap.indent(initialization_guard(),"    ")
    entry+=f"    return keyword(s, w, {offset}, length(s) - {offset})\n"
    get=next(n for n in ast.parse(legacy.source_program()).body if n.name=="get")
    nodes=ast.parse(entry).body+[ast.parse(keyword_source()).body[0],get]
    return render_assembly(lower(nodes,"keyword_table_probe")).encode()

def values():
    dictionary={word.encode("ascii"):token for word,token in legacy.W.items()}
    subjects=set(dictionary)
    for raw in dictionary:
        subjects.add(raw+b"x"); subjects.add(raw[:-1]+b"!")
        for i in range(len(raw)):
            subjects.add(raw[:i]+bytes([raw[i]^0x80])+raw[i+1:])
    subjects.update((b"",b"\0",b"fn\0",b"\xff",b"x"*32,b"x"*33,b"x"*256))
    return [(raw,dictionary.get(raw,0)) for raw in sorted(subjects)]

def observe(directory,images,cases):
    directory=Path(directory)
    directory.mkdir(mode=0o700,exist_ok=True)
    child_raw=CHILD.read_bytes()
    pinned={key:path.read_bytes() for key,path in images.items()}
    identities={key:{"path":str(path.resolve()),"sha256":digest(pinned[key])}
                for key,path in images.items()}
    rows,batches,owners=[],[],[]
    for number,start in enumerate(range(0,len(cases),512)):
        batch=cases[start:start+512]
        label=f"observer-{number:03d}"
        output=directory/(label+".json")
        request={"schema":"hepta.hia.keyword-module-observer-request.v2",
                 "images":identities,"cases":batch,"output":str(output.resolve())}
        request_path=directory/(label+".request.json")
        raw=(json.dumps(request,sort_keys=True,separators=(",",":"))+"\n").encode()
        request_path.write_bytes(raw)
        process,owner=capture([sys.executable,"-I","-S","-B",str(CHILD),str(request_path.resolve())],
            cwd=directory,env={"PATH":"","LANG":"C","LC_ALL":"C"},output=directory,
            label=label,timeout=20)
        owners.append(owner)
        if not (owner["preparation_completed"] and process.returncode==0 and not process.stderr):
            raise ValueError("current keyword observation did not complete inside the original owned bound")
        if request_path.read_bytes()!=raw or CHILD.read_bytes()!=child_raw:
            raise ValueError("current keyword observation input or child changed")
        result_raw=output.read_bytes()
        result=json.loads(result_raw)
        if (result.get("schema")!="hepta.hia.keyword-module-observer.v2"
                or result.get("status")!="OBSERVED" or result.get("table_layout_version")!=2
                or result.get("keyword_count")!=106
                or (result.get("table_start"),result.get("table_end"))!=(TABLE_START,TABLE_END)
                or result.get("image_sha256")!={key:value["sha256"] for key,value in identities.items()}
                or result.get("forbidden_language_modules_loaded")!=[]
                or result.get("all_three_buffer_allocations_disjoint") is not True
                or [row["id"] for row in result["cases"]]!=[case["id"] for case in batch]):
            raise ValueError("current keyword observation profile or complete input custody differs")
        for case,row in zip(batch,result["cases"]):
            if row["image"]!=case["image"] or row["input_sha256"]!=digest(bytes.fromhex(case["source_hex"])):
                raise ValueError("current keyword observation image or source binding differs")
        rows.extend(result["cases"])
        batches.append({"path":str(output),"bytes":len(result_raw),"sha256":digest(result_raw)})
    if any(path.read_bytes()!=pinned[key] for key,path in images.items()):
        raise ValueError("current keyword image changed during observation")
    result={"schema":"hepta.hia.keyword-module-observer.v2","status":"OBSERVED",
            "cases":rows,"batches":batches,"process_owners":owners,
            "observer_source_sha256":digest(child_raw),
            "forbidden_language_modules_loaded":[],"all_three_buffer_allocations_disjoint":True,
            "native_keyword_profile_qualified":False,"whole_cold_qualified":False,
            "whole_native_delivery_qualified":False,"historical_qualification_transferred":False}
    (directory/"observations.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    return result

def abi_length_cases(sample):
    """Real allocated, bounded boundary fixtures; inspect refusals only."""
    cases=[]; pairs=[]
    for flags in range(1,8):
        short_workspace=bool(flags&1)
        long_source=bool(flags&2)
        long_output=bool(flags&4)
        data=b" "*(LIMIT+1) if long_source else sample
        capacity=LIMIT+1 if long_output else LIMIT
        workspace_size=LIMIT-1 if short_workspace else LIMIT
        expected=0xfffffffe if short_workspace else (0xffffffff if long_source else 0xfffffffe)
        ids=[]
        for image in ("baseline","bundle"):
            cid=f"abi-lengths-{flags}-{image}"; ids.append(cid)
            cases.append({"id":cid,"image":image,"source_hex":data.hex(),
                          "capacity":capacity,"workspace_size":workspace_size,"workspace_fill":165})
        pairs.append((ids[0],ids[1],expected))
    return cases,pairs

def case_plan(sample):
    if (TABLE_START,TABLE_END,len(table_bytes()))!=(1035032,1040712,5680):
        raise ValueError("current table observer requires exact 106-token/v2 layout")
    cases=[{"id":"initializer-only","image":"initializer","source_hex":b"fixture".hex(),
            "capacity":17,"workspace_fill":165,"include_table_hex":True},
           {"id":"missing-initializer","image":"semantic","source_hex":sample.hex()},
           {"id":"valid-initializer","image":"semantic","initializer":"initializer","source_hex":sample.hex()}]
    expected={"initializer-only":TABLE_END-TABLE_START,"missing-initializer":0xffffffff}
    table=table_bytes()
    edits=[(f"header-{i}",TABLE_START+i*8,table[i*8]^1) for i in range(8)]
    edits += [("bucket-count",TABLE_START+HEADER_BYTES+8,99),
              ("bucket-offset",TABLE_START+HEADER_BYTES,0),
              ("record-length",RECORD_START,255),("record-token",RECORD_START+8,0)]
    for label,at,value in edits:
        caseid="refuse-"+label
        cases.append({"id":caseid,"image":"semantic","initializer":"initializer",
                      "source_hex":sample.hex(),"table_edits":[[at,value]]})
        expected[caseid]=0xffffffff
    pairs=[]
    for offset in (0,3):
        for index,(data,token) in enumerate(values()):
            ids=[]
            for kind in ("table","packed"):
                cid=f"keyword-{offset}-{index}-{kind}"; ids.append(cid)
                cases.append({"id":cid,"image":f"{kind}-{offset}",
                              "initializer":"initializer" if kind=="table" else None,
                              "source_hex":(b"?"*offset+data).hex(),"capacity":1})
                expected[cid]=token
            pairs.append(tuple(ids))
    programs={"sample":sample}
    programs.update({"invalid-"+k:v for k,v in invalid_sources(sample).items()})
    programs.update({"calls-"+k:v for k,v in call_graph_invalid_sources(sample).items()})
    programs.update({"recursion-"+k:v for k,v in recursion_refusals().items()})
    source_pairs=[]
    for key,source in programs.items():
        if isinstance(source,str):
            source=source.encode()
        ids=[]
        for compiler in ("baseline","bundle"):
            cid=f"compiler-{key}-{compiler}"; ids.append(cid)
            cases.append({"id":cid,"image":compiler,"source_hex":source.hex()})
        source_pairs.append(tuple(ids))
    for compiler in ("baseline","bundle"):
        cases.append({"id":"larger-workspace-"+compiler,"image":compiler,
                      "source_hex":sample.hex(),"workspace_size":LIMIT+64,"workspace_fill":165})
    abi_cases,abi_pairs=abi_length_cases(sample)
    cases.extend(abi_cases)
    if len({case["id"] for case in cases})!=len(cases):
        raise ValueError("current observation IDs repeat")
    return cases,expected,pairs,source_pairs,abi_pairs


def check_observations(directory,observed,plan,checks):
    cases,expected,pairs,source_pairs,abi_pairs=plan
    table=table_bytes()
    rows={row["id"]:row for row in observed["cases"]}
    if list(rows)!=[case["id"] for case in cases]:
        raise ValueError("complete current observation plan differs")
    init=rows["initializer-only"]
    checks["initializer_exact_5680_bytes"]=init["table_hex"]==table.hex()
    checks["initializer_preserves_other_workspace_regions"]=init["workspace_outside_table_unchanged"]
    checks["initializer_preserves_source_and_output"]=init["source_unchanged"] and init["output_unchanged"]
    checks["all_initialization_and_keyword_results"]=all(rows[k]["core_u32"]==v for k,v in expected.items())
    checks["all_source_buffers_preserved"]=all(row["source_unchanged"] for row in rows.values())
    checks["all_three_buffer_allocations_disjoint"]=observed["all_three_buffer_allocations_disjoint"]
    checks["all_keyword_results_match_original_native_lookup"]=all(rows[a]["result_u64"]==rows[b]["result_u64"] for a,b in pairs)
    checks["keyword_table_preserved_after_lookup"]=all(
        rows[a]["table_preserved_by_entry"] and rows[a]["table_after_sha256"]==digest(table) for a,_ in pairs)
    checks["initialization_refusals_publish_no_output"]=all(
        rows[k]["output_unchanged"] for k in expected if k.startswith("refuse-") or k=="missing-initializer")
    checks["semantic_compilation_preserves_table"]=rows["valid-initializer"]["table_preserved_by_entry"]
    checks["scanner_first_error_and_machine_output_match_baseline"]=all(
        all(rows[a][field]==rows[b][field] for field in
            ("result_u64","produced_sha256","output_unchanged","workspace_header")) for a,b in source_pairs)
    a,b=rows["larger-workspace-baseline"],rows["larger-workspace-bundle"]
    checks["larger_live_workspace_preserves_original_ABI"]=all(
        a[field]==b[field] for field in ("result_u64","produced_sha256","output_unchanged","workspace_header"))
    checks["larger_live_workspace_keeps_tail_sentinel"]=(
        a["workspace_after_required_span_unchanged"] and b["workspace_after_required_span_unchanged"]
        and a["workspace_bytes"]==LIMIT+64 and b["workspace_bytes"]==LIMIT+64
        and 0<a["core_u32"]<LIMIT and 0<b["core_u32"]<LIMIT)
    checks["ABI_multiple_length_first_refusal_preserved"]=all(
        rows[a]["core_u32"]==expected and rows[b]["core_u32"]==expected
        for a,b,expected in abi_pairs)
    checks["ABI_invalid_lengths_do_not_write"]=all(
        rows[cid]["source_unchanged"] and rows[cid]["output_unchanged"]
        and rows[cid]["table_preserved_by_entry"] and rows[cid]["workspace_outside_table_unchanged"]
        for a,b,_ in abi_pairs for cid in (a,b))
    checks["observer_has_no_language_or_compiler_modules"]=observed["forbidden_language_modules_loaded"]==[]
    result={"schema":"hepta.hia.keyword-initialization-qualification.v2",
            "status":"PASS" if all(checks.values()) else "FAIL","checks":dict(checks),
            "keyword_subject_count":len(values()),"native_keyword_calls":len(pairs)*2,
            "scanner_program_pairs":len(source_pairs),"ABI_invalid_length_pairs":len(abi_pairs),"observer_cases":len(rows),
            "observer_source_sha256":observed["observer_source_sha256"],
            "observations_sha256":digest((directory/"observations.json").read_bytes())}
    (directory/"qualification.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    return result


def qualify_initialization(directory,bundle,images,baseline,checks):
    directory=Path(directory)
    directory.mkdir(mode=0o700)
    loaded={**images,"bundle":bundle,"baseline":baseline}
    for offset in (0,3):
        for kind,raw in (("table",lookup_source(offset)),("packed",original_lookup(offset).encode())):
            image,_=compile_stage(directory,f"probe-{kind}-{offset}",bundle,raw)
            loaded[f"{kind}-{offset}"]=image
    plan=case_plan((ROOT/"examples/hia_bootstrap/bytesum.hepta").read_bytes())
    observed=observe(directory,loaded,plan[0])
    return check_observations(directory,observed,plan,checks)
