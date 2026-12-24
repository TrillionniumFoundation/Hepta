"""Independent retained device artifact and original corpus verification.

Run only on the operator's own retained work directory. This never contacts
or executes the device, does not re-run a previous target job, and reports
only exact matching hashes/semantic response/refusal rows.
"""
import pathlib,struct,hashlib,json,sys

def main():
    r=pathlib.Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
    report=(r/"summary.json").read_bytes()
    assert sha(report)=="f600e06e119a1e60d4beeca5adf114bd82ca29827e889d4482dbfd20935e18d9"
    d=json.loads(report)
    assert d["status"]=="passed" and d["own_directory_removed"] and d["actual_calls"]==11 and d["same_prior_device_identity_digest_count"]==3
    for k,want in d["exact_inputs"].items():assert sha((r/k).read_bytes())==want
    for row in d["commands"]:
        assert row["exit"]==0
        for field in ("stdout","stderr"):
            b=(r/(row["id"]+"."+field)).read_bytes()
            assert sha(b)==row[field+"_sha256"] and len(b)==row[field+"_bytes"]
    actual=(r/"actual.bin").read_bytes()
    assert sha(actual)==d["actual_raw_sha256"]=="5721a6eb900a440f14cab769a237abbc3b1b48ea9cfd42a1f4d5b387ef3db565"
    corpus=(r/"cases.bin").read_bytes()
    assert actual[:16]==corpus[:16] and actual[:8]==b"HANDUV91"
    count=struct.unpack_from("<Q",actual,8)[0];p=q=16;records=[]
    for i in range(count):
        h=struct.unpack_from("<8Q",corpus,p);which,raw_n,out_n,binding_n,decode,budget,wanted,expected_n=h
        p+=64;raw=corpus[p:p+raw_n];p+=raw_n;binding=corpus[p:p+binding_n];p+=binding_n
        expected=corpus[p:p+expected_n];p+=expected_n
        a=struct.unpack_from("<4Q",actual,q);q+=32;result=actual[q:q+a[2]];q+=a[2]
        assert a==(i,wanted,expected_n,1) and result==expected
        if expected_n:
            j=json.loads(result)
            assert j["identity"]["authority"]=="DENY_ALL" and j["identity"]["provider_binding_digest"]==sha(b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"+binding)
        assert d["rows"][i]["response_sha256"]==sha(result)
        records.append({"index":i,"wire_bytes":raw_n,"status":wanted,"response_bytes":expected_n,
                        "raw_sha256":sha(raw),"response_sha256":sha(result)})
    assert p==len(corpus) and q==len(actual)
    stdout=(r/"execute.stdout").read_text().splitlines()
    assert len(stdout)==12 and all(x.startswith("case "+str(i)+" status "+str(records[i]["status"])+" response "+str(records[i]["response_bytes"])+" abi_canary_loaded_ok") for i,x in enumerate(stdout[:11]))
    assert stdout[-1]=="complete 11 actual normal/refusal calls; loaded text before/after; x18,GPR,FP,SP,LR and guards exact" and not (r/"execute.stderr").read_bytes()
    for k in ("devices","boot","build"):
        assert (r/(k+"-before.stdout" if k=="devices" else "before-"+k+".stdout")).read_bytes()==(r/(k+"-after.stdout" if k=="devices" else "after-"+k+".stdout")).read_bytes()
    for key in ("owned-files-remove","owned-directory-remove","own-directory-absent"):
        assert any(c["id"]==key and c["exit"]==0 for c in d["commands"])
    summary={"actual_summary_sha256":sha(report),"all_command_log_pairs":len(d["commands"]),
             "raw_input_bytes":len(corpus),"raw_output_bytes":len(actual),"raw_output_sha256":sha(actual),
             "records":records,"same_identity_before_after":True,"owned_removed":True,"actual_execution_durable":True}
    raw=(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode()
    print(json.dumps({"independent_sha256":sha(raw),"calls":len(records),"commands":len(d["commands"]),
                      "actual_bytes":len(actual),"actual_sha256":sha(actual),"owned_removed":True}))
    return raw

if __name__=="__main__":main()
