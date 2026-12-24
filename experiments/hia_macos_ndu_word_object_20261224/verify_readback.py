"""Independent exact retained physical Mac original case/output verification."""
import pathlib,struct,hashlib,json,sys

def main():
    r=pathlib.Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
    raw=(r/"summary.json").read_bytes()
    assert sha(raw)=="973793f51484ce81cac1045df532a8cd0de8e226eb7f0cf01fc1940dbd41ad80"
    d=json.loads(raw)
    assert d["status"]=="passed" and d["actual_calls"]==11 and d["native_resource_preflight"]
    for k,v in d["exact_inputs"].items():assert sha((r/k).read_bytes())==v
    out=(r/"execute.stdout").read_bytes();err=(r/"execute.stderr").read_bytes()
    assert sha(out)==d["stdout_sha256"] and sha(err)==d["stderr_sha256"] and not err
    corpus=(r/"cases.bin").read_bytes();actual=(r/"actual.bin").read_bytes()
    assert sha(actual)==d["actual_raw_sha256"]=="ecf5cac29fee0edec3e7fc2e3daccb406d060323709b328a1d5251a66995d055" and len(actual)==66220
    assert corpus[:16]==actual[:16] and actual[:8]==b"HMACUV91"
    count=struct.unpack_from("<Q",actual,8)[0];p=q=16;records=[]
    for i in range(count):
        which,raw_n,out_n,binding_n,decode,budget,wanted,expected_n=struct.unpack_from("<8Q",corpus,p);p+=64
        request=corpus[p:p+raw_n];p+=raw_n;binding=corpus[p:p+binding_n];p+=binding_n
        expected=corpus[p:p+expected_n];p+=expected_n
        t=struct.unpack_from("<4Q",actual,q);q+=32;value=actual[q:q+t[2]];q+=t[2]
        assert t==(i,wanted,expected_n,1) and value==expected and sha(value)==d["rows"][i]["response_sha256"]
        if expected_n:
            j=json.loads(value)
            assert j["identity"]["authority"]=="DENY_ALL" and j["identity"]["provider_binding_digest"]==sha(b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"+binding)
        records.append({"index":i,"input_bytes":raw_n,"request_sha256":sha(request),
                        "status":wanted,"response_bytes":expected_n,"response_sha256":sha(value)})
    assert p==len(corpus) and q==len(actual)
    lines=out.decode().splitlines();assert len(lines)==12
    for i,row in enumerate(records):
        assert lines[i]==f"case {i} status {row['status']} response {row['response_bytes']} abi_canary_loaded_ok"
    assert lines[-1]=="complete 11 actual normal/refusal calls; loaded text before/after; x18,GPR,FP,SP,LR and guards exact"
    summary={"actual_report_sha256":sha(raw),"independent_input_files":3,"actual_raw_sha256":sha(actual),
             "actual_raw_bytes":len(actual),"records":records,"actual_stdout_sha256":sha(out),
             "actual_stderr_sha256":sha(err),"complete":True}
    result=(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode()
    print(json.dumps({"independent_sha256":sha(result),"actual_calls":len(records),
         "actual_raw_sha256":sha(actual),"actual_raw_bytes":len(actual),"input_files":3,
         "stdout_lines":len(lines),"complete":True}))
    return result

if __name__=="__main__":main()
