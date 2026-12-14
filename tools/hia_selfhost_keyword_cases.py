"""Independent keyword-table and scanner-preservation qualification fixtures."""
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
    ROOT,LIMIT,HEADER_BYTES,BUCKET_BYTES,
    keyword_source,initialization_guard,lower,table_bytes)
from tools.qualify_hia_selfhost import compile_stage,invalid_sources
from tools.hia_selfhost_cases import call_graph_invalid_sources,recursion_refusals
from tools.hia_selfhost_keyword_profiles import V1,select
from tools.hia_selfhost_keyword_author import source_text
CHILD=ROOT/"tools/hia_selfhost_keyword_child.py"

def digest(raw):
    return sha256(raw).hexdigest()

def lookup_source(offset,*,profile=V1):
    select(profile)
    if offset not in (0,3):
        raise ValueError("fixture offset outside test inventory")
    entry=f'''def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < {LIMIT}:
        return 4294967294
    if length(s) < {offset}:
        return 4294967295
'''
    entry+=textwrap.indent(initialization_guard(profile),"    ")
    entry+=f"    return keyword(s, w, {offset}, length(s) - {offset})\n"
    get=next(n for n in ast.parse(source_text(profile)).body if n.name=="get")
    nodes=ast.parse(entry).body+[ast.parse(keyword_source(profile)).body[0],get]
    return render_assembly(lower(nodes,"keyword_table_probe",profile=profile)).encode()

def ordinary_lookup_source(offset,*,profile=V1):
    """Compile the packed-word lookup from this profile's complete author."""
    select(profile)
    if offset not in (0,3):
        raise ValueError("fixture offset outside test inventory")
    from hepta.hia_agent_assembly import assemble_program
    from tools.hia_selfhost_bulk import Body
    from tools.hia_selfhost_cases import HEADER
    node=next(n for n in ast.parse(source_text(profile)).body if n.name=="keyword")
    builder=legacy.Builder(node,{"keyword":"f1"},{})
    builder.statements(node.body)
    function={"name":"f1","params":[builder.param(p) for p in builder.params],
              "returns":["u64"],"effects":["read","write","trap"],
              "entry":"b0","blocks":builder.blocks}
    document={"schema":"hepta.hia.program.v8","module":"keyword_fixture","functions":[function]}
    keyword=legacy.compact_authoring_cfg(document)["functions"][0]
    body=Body()
    begin=body.const("u64",offset)
    size=body.value("usize","buffer.len",["v0"])
    wide=body.value("u64","int.cast",[size],{"mode":"wrap"})
    remaining=body.value("u64","int.sub.wrap",[wide,begin])
    token=body.value("u64","call",["v0",begin,remaining],{"function":"f1"})
    result=body.value("u32","int.cast",[token],{"mode":"wrap"})
    helper=render_assembly({"schema":"hepta.hia.program.v8","module":"selfhost",
                            "functions":[keyword]}).split("\n",1)[1]
    raw=(HEADER+body.text()+"  ret("+result+")\nend\n"+helper).encode()
    assemble_program(raw)
    return raw

def values(*,profile=V1):
    selected=select(profile)
    dictionary={word.encode("ascii"):token for word,token in selected.word_tokens.items()}
    subjects=set(dictionary)
    for raw in dictionary:
        subjects.add(raw+b"x"); subjects.add(raw[:-1]+b"!")
        for i in range(len(raw)):
            subjects.add(raw[:i]+bytes([raw[i]^0x80])+raw[i+1:])
    subjects.update((b"",b"\0",b"fn\0",b"\xff",b"x"*32,b"x"*33,b"x"*256))
    return [(raw,dictionary.get(raw,0)) for raw in sorted(subjects)]

def observe(directory,images,cases,*,profile=V1):
    selected=select(profile)
    child_hash=digest(CHILD.read_bytes())
    request={"schema":"hepta.hia.keyword-module-observer-request.v1","profile":profile,
             "profile_identity":selected.observer_identity,
             "images":{k:{"path":str(p.resolve()),"sha256":digest(p.read_bytes()),"keyword_profile":profile} for k,p in images.items()},
             "cases":cases,"output":str((directory/"observations.json").resolve())}
    path=directory/"observer-request.json"
    path.write_text(json.dumps(request,sort_keys=True,indent=2)+"\n")
    p=subprocess.run([sys.executable,"-I","-S","-B",str(CHILD),str(path)],
                     cwd=directory,capture_output=True,timeout=20)
    (directory/"observer.stdout").write_bytes(p.stdout)
    (directory/"observer.stderr").write_bytes(p.stderr)
    if p.returncode or digest(CHILD.read_bytes())!=child_hash:
        raise AssertionError({"observer_returncode":p.returncode,"stderr":p.stderr.decode(errors="replace")})
    result=json.loads(Path(request["output"]).read_text())
    if (result.get("profile")!=profile or result.get("profile_identity")!=selected.observer_identity
            or result.get("table_start")!=selected.table_start
            or result.get("table_end")!=selected.table_end):
        raise ValueError("observer keyword profile or complete table range differs")
    if result["image_sha256"]!={k:v["sha256"] for k,v in request["images"].items()}:
        raise ValueError("observer image pin inventory differs")
    result["observer_source_sha256"]=child_hash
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

def qualify_initialization(directory,bundle,images,baseline,checks,*,profile=V1):
    selected=select(profile)
    directory.mkdir(mode=0o700)
    loaded={**images,"bundle":bundle,"baseline":baseline}
    for offset in (0,3):
        for kind,raw in (("table",lookup_source(offset,profile=profile)),("old",ordinary_lookup_source(offset,profile=profile))):
            image,_=compile_stage(directory,f"probe-{kind}-{offset}",bundle,raw)
            loaded[f"{kind}-{offset}"]=image
    sample=(ROOT/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    cases=[{"id":"initializer-only","image":"initializer","source_hex":b"fixture".hex(),
            "capacity":17,"workspace_fill":165,"include_table_hex":True},
           {"id":"missing-initializer","image":"semantic","source_hex":sample.hex()},
           {"id":"valid-initializer","image":"semantic","initializer":"initializer","source_hex":sample.hex()}]
    expected={"initializer-only":selected.table_bytes,"missing-initializer":0xffffffff}
    table=table_bytes(profile)
    edits=[(f"header-{i}",selected.table_start+i*8,table[i*8]^1) for i in range(8)]
    edits += [("bucket-count",selected.table_start+HEADER_BYTES+8,selected.record_count+1),
              ("bucket-offset",selected.table_start+HEADER_BYTES,0),
              ("record-length",selected.record_start,255),("record-token",selected.record_start+8,0)]
    for label,at,value in edits:
        caseid="refuse-"+label
        cases.append({"id":caseid,"image":"semantic","initializer":"initializer",
                      "source_hex":sample.hex(),"table_edits":[[at,value]]})
        expected[caseid]=0xffffffff
    pairs=[]
    for offset in (0,3):
        for index,(data,token) in enumerate(values(profile=profile)):
            ids=[]
            for kind in ("table","old"):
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
    observed=observe(directory,loaded,cases,profile=profile)
    rows={row["id"]:row for row in observed["cases"]}
    init=rows["initializer-only"]
    checks[f"initializer_exact_{selected.table_bytes}_bytes"]=init["table_hex"]==table.hex()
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
    result={"schema":"hepta.hia.keyword-initialization-qualification.v1","profile":profile,
            "status":"PASS" if all(checks.values()) else "FAIL","checks":dict(checks),
            "keyword_subject_count":len(values(profile=profile)),"native_keyword_calls":len(pairs)*2,
            "scanner_program_pairs":len(source_pairs),"ABI_invalid_length_pairs":len(abi_pairs),"observer_cases":len(rows),
            "observer_source_sha256":observed["observer_source_sha256"],
            "observations_sha256":digest((directory/"observations.json").read_bytes())}
    (directory/"qualification.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    return result
