import base64,gzip,hashlib,io,json,sys,time,urllib.request,zipfile
def inspect(spec):
    started=time.monotonic()
    data=io.BytesIO(); digest=hashlib.sha256()
    with urllib.request.urlopen(spec["download_url"], timeout=20) as response:
        assert response.status==200
        while True:
            if time.monotonic()-started>120:raise TimeoutError("original 120 second artifact download budget")
            block=response.read(min(1048576,spec["bytes"]+1-data.tell()))
            if not block:break
            data.write(block);digest.update(block)
            if data.tell()>spec["bytes"]:raise ValueError("oversize original artifact")
    observed_bytes=data.tell()
    assert observed_bytes==spec["bytes"] and digest.hexdigest()==spec["sha256"]
    members=[];originals=[];summaries=[];seen=set();expanded=0
    with zipfile.ZipFile(data) as z:
        for info in z.infolist():
            assert info.filename not in seen and not info.filename.startswith("/") and ".." not in info.filename.split("/")
            seen.add(info.filename);expanded+=info.file_size
            assert expanded<=1073741824
            h=hashlib.sha256();size=0;keep=info.filename.rsplit("/",1)[-1]=="report.json" and info.file_size<=8388608
            retained=io.BytesIO() if keep else None
            with z.open(info) as stream:
                while True:
                    block=stream.read(1048576)
                    if not block:break
                    size+=len(block);h.update(block)
                    if keep:retained.write(block)
            assert size==info.file_size
            row={"path":info.filename,"bytes":size,"sha256":h.hexdigest(),"crc32":format(info.CRC,"08x")}
            members.append(row)
            if keep:
                raw=retained.getvalue();p=json.loads(raw);originals.append({"member":row,"text":raw.decode("utf-8")})
                summary={key:p.get(key) for key in ("schema","status","ok","expected_head","whole_gate_seconds","per_complete_case_seconds","kernel_timeout_seconds","output_limit_bytes","limits","elapsed_seconds","claims") if key in p}
                summary["path"]=info.filename
                if "expected_head" in p:assert p["expected_head"]==spec["head"]
                src=p.get("source_identity")
                summary["source_identity_type"]=type(src).__name__
                summary["source_identity_keys"]=list(src)[:5] if isinstance(src,dict) else None
                summary["source_identity"]=src
                summary["source_identity_sample"]=list(src.items())[:1] if isinstance(src,dict) else src[:1] if isinstance(src,list) else None
                cases=p.get("cases")
                summary["case_count"]=len(cases) if isinstance(cases,(list,dict)) else None
                summary["first_case_keys"]=list(cases[0]) if isinstance(cases,list) and cases else list(cases)[:3] if isinstance(cases,dict) else None
                summaries.append(summary)
    record={key:value for key,value in spec.items() if key!="download_url"}
    record.update(schema="hepta.root.github-original-artifact-complete-read.v1",status="success",product_execution=False,observed_bytes=observed_bytes,observed_sha256=digest.hexdigest(),all_member_crc_and_sha256_checked=True,members=members,member_count=len(members),expanded_bytes=expanded,selected_originals=originals,elapsed_s=time.monotonic()-started)
    raw=(json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode();gz=gzip.compress(raw,mtime=0)
    return {"id":spec["id"],"status":"success","observed_bytes":observed_bytes,"observed_sha256":digest.hexdigest(),"member_count":len(members),"expanded_bytes":expanded,"elapsed_s":record["elapsed_s"],"record_bytes":len(raw),"record_sha256":hashlib.sha256(raw).hexdigest(),"gzip_bytes":len(gz),"gzip_sha256":hashlib.sha256(gz).hexdigest(),"gzip_base64":base64.b64encode(gz).decode(),"summaries":summaries}
