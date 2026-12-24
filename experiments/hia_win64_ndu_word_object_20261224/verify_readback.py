"""Independent actual retained Linux Microsoft ABI diagnostic readback, no execution."""
from pathlib import Path
import argparse,hashlib,json,struct
from audit_object import parse,need,IMPORTS
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("object","cases","expected","bridge","actual"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();raw=a.object.read_bytes();corpus=a.cases.read_bytes();expected=json.loads(a.expected.read_bytes())
    bridge=a.bridge.read_bytes();report=(a.actual/"report.json").read_bytes();r=json.loads(report)
    actual=(a.actual/"actual.bin").read_bytes();linked=(a.actual/"diagnostic-resolved-text.bin").read_bytes()
    need((sha(raw),sha(corpus),sha(bridge),sha(actual),sha(linked))==
         (r["actual_coff_sha256"],r["actual_corpus_sha256"],r["actual_linux_observer_sha256"],r["actual_raw_sha256"],r["diagnostic_resolved_text_sha256"]),
         "exact retained object/corpus/bridge/mapped raw bytes")
    text,rows,calls=parse(raw);funcs={n:b for n,b,*_ in rows};stub_off=(len(text)+15)&-16
    stubs={k:stub_off+16*i for i,k in enumerate(sorted(IMPORTS))};restored=bytearray(linked)
    for at,(name,kind) in calls.items():
        need(kind==4 and at+4+struct.unpack_from("<i",linked,at)[0]==(funcs[name] if name in funcs else stubs[name]),"actual diagnostic REL32 target")
        restored[at:at+4]=bytes(4)
    need(restored==text and len(text)==len(linked),"actual exact body bytes excluding relocations")
    need(actual[:16]==corpus[:16] and actual[:8]==b"HWINUV91","original case output header")
    p=q=16;records=[]
    for i in range(11):
        which,n,out,bn,decode,budget,wanted,expected_n=struct.unpack_from("<8Q",corpus,p);p+=64
        request=corpus[p:p+n];p+=n;binding=corpus[p:p+bn];p+=bn;want=corpus[p:p+expected_n];p+=expected_n
        row=struct.unpack_from("<4Q",actual,q);q+=32;got=actual[q:q+row[2]];q+=row[2]
        e=expected["rows"][i];d=r["actual_rows"][i]
        need(row==(i,wanted,expected_n,1) and got==want and sha(got)==e["expected_response_sha256"]==d["response_sha256"],"whole original case/result")
        need(sha(request)==e["wire_sha256"] and d["live_count"]==d["live_bytes"]==0 and d["allocations"]==d["frees"],"raw request and actual heap owner")
        if expected_n:
            j=json.loads(got)
            need(j["identity"]["authority"]=="DENY_ALL" and j["identity"]["provider_binding_digest"]==expected["original_binding_digest"] and
                 sha(got)==e["published_original_response_sha256"],"actual exact original previous-binding published response")
        records.append({"index":i,"id":e["id"],"status":wanted,"bytes":expected_n,"sha256":sha(got),"actual_live":0})
    need(p==len(corpus) and q==len(actual) and len(r["actual_additional_numeric_abi_refusals"])==4 and all(
        x["actual_runtime_calls"]==0 and x["all_buffers_unchanged"] for x in r["actual_additional_numeric_abi_refusals"]),"whole raw results and numeric refusal rows")
    need(r["actual_microsoft_nonvolatile_gpr_xmm_stack_home_df_fp_checks"]==15 and r["actual_own_mapping_cleanup"]
         and not r["windows_execution"] and not r["windows_provider_identity"],"explicit diagnostic scope")
    summary={"actual_report_sha256":sha(report),"actual_raw_sha256":sha(actual),"actual_raw_bytes":len(actual),
             "exact_original_cases":records,"additional_numeric_refusals":4,"actual_relocation_count":len(calls),
             "original_binding_only":True,"windows_execution":False}
    print(json.dumps(summary,sort_keys=True))
if __name__=="__main__":main()
