function createFailedOriginalCaseReader(H, codec, strictUtf8, losslessJson) {
  "use strict";
  const CONTROLLER={
  "repository": "TrillionniumFoundation/Hepta",
  "commit": "fa5a2a672ad0bd199362d7374e02b0f48e9b5a9e",
  "tree": "7e1d2be27242bb3a9e1ee6a6d33959fc45fba138",
  "parent": "7974d68b031475285fd615c43073d1a16795dd50",
  "branch": "audit/typed-native-original-failures-a6095",
  "workflow_path": ".github/workflows/hia-original-evidence-a6095.yml",
  "reader_step": "Recover only fixed original failure records",
  "upload_step": "Retain originals and read-only transport provenance",
  "method_path": "audit-controller/read_original_ci_artifact.py",
  "method": {
    "bytes": 37323,
    "sha256": "1ae3e783959e2fe93b18b2fc2474c1b71bd5788d981387954276b3a31ab26960",
    "git_blob": "693308a1aad62ff751de50f5556b75ab46644c14"
  },
  "workflow": {
    "bytes": 4811,
    "sha256": "b0ff89f6474dc098ed5fef441ece26910a847283d345a782acda09e57057fcd2",
    "git_blob": "4743f71dda2997ce3d1f1656dd01a5d977ef4c6c"
  }
};
  const POLICIES={
  "typed-native6": {
    "input_path": "audit-controller/original-readback-input.json",
    "job_name": "read_native6",
    "input_identity": {
      "bytes": 7786,
      "sha256": "3a6275d0ed0e0aab71caa0d22782f63547fa0af7c8ef79df96ae9c8f41064733",
      "git_blob": "e53b80edf8546d2b5da14f4a72163569d52ffaf2"
    },
    "config": {
      "schema": "hepta.audit.failed-qualification-original-readback-input.v1",
      "binding_finalized": true,
      "repository": "TrillionniumFoundation/Hepta",
      "run_attempt": 1,
      "published_source_commit": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
      "source_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
      "expected_run_conclusion": "failure",
      "expected_job_conclusion": "failure",
      "method_sha256": "1ae3e783959e2fe93b18b2fc2474c1b71bd5788d981387954276b3a31ab26960",
      "case": "typed-native6",
      "run_id": 49056849391,
      "job_id": 150898896108,
      "run_head_sha": "7974d68b031475285fd615c43073d1a16795dd50",
      "run_head_tree": "5ee0dbf6995e1a41a433b085cc7e1d892d8d783d",
      "actual_checkout_commit": null,
      "actual_checkout_basis": "Original preparation/source/owner receipts unread; no observed source checkout asserted.",
      "artifact_id": 16657636733,
      "artifact_name": "hia-typed-owned-49056849391-1",
      "zip_bytes": 74361203,
      "zip_sha256": "52d0faf754eab31403bcd8fa040e8cc1f715c1d6c62f627de77ec0da91deeaff",
      "artifact_upload_step": "Retain complete original reports, full nested bytes and native subjects",
      "required_steps": [
        {
          "name": "Run original Source32 under 120 seconds plus 3 cleanup",
          "conclusion": "success"
        },
        {
          "name": "Run one fresh same-source official cold under 180 seconds plus 3 cleanup",
          "conclusion": "success"
        },
        {
          "name": "Run original Native6 under 150 command and 180 whole seconds plus 3 cleanup",
          "conclusion": "failure"
        },
        {
          "name": "Preserve original lifecycle results and bounded raw streams",
          "conclusion": "failure"
        },
        {
          "name": "Retain complete original reports, full nested bytes and native subjects",
          "conclusion": "success"
        }
      ],
      "members": [
        {
          "member": "evidence/phase-native6/failure.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-native6/result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-native6/dispatch.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-native6/transport-capture.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-native6/entry.stdout",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-native6/entry.stderr",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "methods/native6-binding-v1.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/binding-original.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/qualification-summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/owned-result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/process-owner.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/process-owner.json.request.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/launcher-summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/workload.stdout",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/workload.stderr",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/native-test-result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/selected-native-test-ids.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/native-command.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/native-controls.stdout",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/native-controls.stderr",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/native6-attempt01/fixture-retained/selection.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/prepared-source.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/preparation/summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-source32/result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/source32-attempt01/qualification-summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/source32-attempt01/owned-result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/source32-attempt01/launcher-summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/phase-cold/result.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/cold-attempt01/summary.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "qualifications/cold-attempt01/command.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "evidence/collection/inline-originals.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        }
      ],
      "diagnostic_candidates": [
        "evidence/phase-native6/failure.json",
        "evidence/phase-native6/transport-capture.json",
        "qualifications/native6-attempt01/qualification-summary.json",
        "qualifications/native6-attempt01/native-test-result.json",
        "qualifications/native6-attempt01/native-controls.stderr"
      ]
    }
  },
  "keyword-matrix": {
    "input_path": "audit-controller/keyword-original-readback-input.json",
    "job_name": "read_keyword",
    "input_identity": {
      "bytes": 3471,
      "sha256": "325d421615ad7ec1594fdbeb9820b2d31fff7f7f8030ea861eab9b8eda0b732a",
      "git_blob": "2e487eec6cff7a634cc6dadcc70e0bc6c2404ccd"
    },
    "config": {
      "schema": "hepta.audit.failed-qualification-original-readback-input.v1",
      "binding_finalized": true,
      "repository": "TrillionniumFoundation/Hepta",
      "run_attempt": 1,
      "published_source_commit": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
      "source_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
      "expected_run_conclusion": "failure",
      "expected_job_conclusion": "failure",
      "method_sha256": "1ae3e783959e2fe93b18b2fc2474c1b71bd5788d981387954276b3a31ab26960",
      "case": "keyword-matrix",
      "run_id": 49055460721,
      "job_id": 150894309120,
      "run_head_sha": "9e6ffecbb022d18ebbacf97edbe96ec2878fb9f1",
      "run_head_tree": "aecd65cf36d4d9ad3096b9f843591550da30e7f4",
      "actual_checkout_commit": "15a4d0048a9f1cc47d56c05ad971ad89a2afad25",
      "actual_checkout_basis": "Original full log1adcc6c22d46183a8e12cf10a98e40c0135d90fa and Git GET in8360c336e0edd691ab9b06f9ddd3348b7ee984cc.",
      "artifact_id": 16657482490,
      "artifact_name": "hia-keyword-module-evidence",
      "zip_bytes": 66480815,
      "zip_sha256": "70c28d05856d82a232a878d278278618445645f8b9c4893adb6176202206f919",
      "artifact_upload_step": "Preserve keyword-module candidate evidence",
      "required_steps": [
        {
          "name": "Separate keyword-module native delivery controls",
          "conclusion": "success"
        },
        {
          "name": "Separate keyword-module generations and unchanged native matrix",
          "conclusion": "failure"
        },
        {
          "name": "Preserve keyword-module candidate evidence",
          "conclusion": "success"
        }
      ],
      "members": [
        {
          "member": "hia-keyword-bundle.json",
          "mode": "raw",
          "required": true,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/process-owner.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/process-owner.json.request.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/process-owner.json.stdout.log",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/process-owner.json.stderr.log",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/request.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/stdout.log",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/stderr.log",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/phase-index.json",
          "mode": "raw",
          "required": false,
          "max_bytes": 131072,
          "expected_sha256": null
        },
        {
          "member": "hia-keyword-bundle.evidence/qualification.json",
          "mode": "hash_only",
          "required": false,
          "max_bytes": 67108864,
          "expected_sha256": null
        }
      ],
      "diagnostic_candidates": [
        "hia-keyword-bundle.json",
        "hia-keyword-bundle.evidence/process-owner.json"
      ]
    }
  }
};
  const MAX_LOG=3*1024*1024, MAX_RAW=512*1024, MAX_STDOUT=1800*1024;
  function need(ok,s){if(!ok)throw Error("Failed original framing: "+s);}
  function integer(x,min,max){return Number.isSafeInteger(x)&&x>=min&&x<=max;}
  function digest(x,n){return typeof x==="string"&&new RegExp("^[0-9a-f]{"+n+"}$").test(x);}
  function stable(x){if(Array.isArray(x))return "["+x.map(stable).join(",")+"]";if(x&&typeof x==="object")return "{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+stable(x[k])).join(",")+"}";return JSON.stringify(x);}
  function rawId(bytes){
    const prefix=H.utf8("blob "+bytes.length+"\0"),all=new Uint8Array(prefix.length+bytes.length);
    all.set(prefix);all.set(bytes,prefix.length);
    return {bytes:bytes.length,sha256:H.byteSHA256(bytes),git_blob:H.byteSHA1(all)};
  }
  const crcTable=new Uint32Array(256);
  for(let i=0;i<256;i++){let c=i;for(let j=0;j<8;j++)c=c&1?0xedb88320^(c>>>1):c>>>1;crcTable[i]=c>>>0;}
  function crc32(bytes){let c=0xffffffff;for(const b of bytes)c=crcTable[(c^b)&255]^(c>>>8);return (c^0xffffffff)>>>0;}
  function fileIdentity(row){return {bytes:row.bytes,sha256:row.sha256,git_blob:row.git_blob};}
  function keys(row,expected,label){
    need(row&&typeof row==="object"&&!Array.isArray(row),"object "+label);
    need(stable(Object.keys(row).sort())===stable(expected.slice().sort()),"exact keys "+label);
  }
  // Keep the reviewed lossless number conversion unchanged. This extra pass
  // rejects duplicate object keys before a derived API/protocol view is used.
  // Original selected member bytes are never automatically parsed or rewritten.
  function json(raw,label){
    need(typeof raw==="string","JSON text "+label);
    const value=losslessJson(raw);let p=0,nodes=0;
    function ws(){while(p<raw.length&&/[\x20\t\r\n]/.test(raw[p]))p++;}
    function string(){
      need(raw[p]==='"',"JSON string "+label);const start=p++;
      while(p<raw.length){const c=raw[p++];if(c==="\\"){p++;continue;}if(c==='"')return JSON.parse(raw.slice(start,p));}
      throw Error("Failed original framing: unterminated JSON string");
    }
    function item(depth){
      need(depth<=128&&++nodes<=200000,"JSON structure bound "+label);ws();
      const c=raw[p];
      if(c==="{"){
        p++;ws();const seen=new Set();if(raw[p]==="}"){p++;return;}
        for(;;){ws();const key=string();need(!seen.has(key),"duplicate JSON key "+label);seen.add(key);
          ws();need(raw[p++]===":","JSON colon");item(depth+1);ws();
          if(raw[p]==="}"){p++;return;}need(raw[p++]===",","JSON object separator");
        }
      }
      if(c==="["){
        p++;ws();if(raw[p]==="]"){p++;return;}
        for(;;){item(depth+1);ws();if(raw[p]==="]"){p++;return;}need(raw[p++]===",","JSON array separator");}
      }
      if(c==='"'){string();return;}
      const token=/^(?:null|true|false|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)/.exec(raw.slice(p));
      need(token,"JSON value "+label);p+=token[0].length;
    }
    item(0);ws();need(p===raw.length,"JSON trailing bytes "+label);return value;
  }
  function rawRecord(record,label,limit,expected){
    need(record&&record.isError!==true&&record.complete===true&&typeof record.raw==="string","complete raw record "+label);
    const bytes=H.utf8(record.raw);need(bytes.length<=limit,"raw record limit "+label);
    const id=rawId(bytes);
    need(stable(fileIdentity(record))===stable(id),"raw identity "+label);
    if(expected)need(stable(id)===stable(expected),"fixed raw identity "+label);
    return {bytes,id,raw:record.raw};
  }
  function api(record,label,urls){
    need(record&&urls.includes(record.url),"exact API URL "+label);
    return json(rawRecord(record,label,1024*1024).raw,label);
  }
  function unique(rows,predicate,label){
    need(Array.isArray(rows),"array "+label);const matches=rows.filter(predicate);
    need(matches.length===1,"unique "+label);return matches[0];
  }
  function successfulStep(job,name){
    const step=unique(job.steps,s=>s.name===name,"carrier step "+name);
    need(step.status==="completed"&&step.conclusion==="success","successful final carrier step "+name);
    return step;
  }
  function sourceCommit(commit,sha,tree,label){
    need(commit&&commit.sha===sha&&commit.tree&&commit.tree.sha===tree,"source commit/tree "+label);
  }
  function originalApiNames(config){
    const names=["original-run-attempt","original-job","original-artifact","original-run-head-commit"];
    for(const sha of new Set([config.published_source_commit,config.actual_checkout_commit].filter(Boolean)))
      if(sha!==config.run_head_sha)names.push("source-commit-"+sha);
    return names.sort();
  }
  function verifyCarrier(args,policy){
    const b=args.binding;
    need(b&&b.finalized===true,"actual carrier binding disabled or missing");
    need(b.carrier_commit===CONTROLLER.commit&&b.carrier_tree===CONTROLLER.tree,"fixed carrier source");
    need(integer(b.carrier_run_id,1,Number.MAX_SAFE_INTEGER)&&integer(b.carrier_job_id,1,Number.MAX_SAFE_INTEGER)&&b.carrier_run_attempt===1,"actual carrier run/job/attempt");
    need(b.input_sha256===policy.input_identity.sha256&&b.method_sha256===CONTROLLER.method.sha256,"fixed input/method binding");
    const input=rawRecord(args.input,"fixed input",1024*1024,policy.input_identity);
    need(stable(json(input.raw,"fixed input"))===stable(policy.config),"exact reviewed input body");
    rawRecord(args.method,"fixed method",1024*1024,CONTROLLER.method);
    rawRecord(args.workflow,"fixed workflow",1024*1024,CONTROLLER.workflow);
    const prefix="https://api.github.com/repos/"+CONTROLLER.repository;
    const run=api(args.carrier_run_api,"carrier run",[
      prefix+"/actions/runs/"+b.carrier_run_id,
      prefix+"/actions/runs/"+b.carrier_run_id+"/attempts/1"]);
    const collection=api(args.carrier_jobs_api,"carrier jobs",[
      prefix+"/actions/runs/"+b.carrier_run_id+"/jobs",
      prefix+"/actions/runs/"+b.carrier_run_id+"/jobs?per_page=100"]);
    const commit=api(args.carrier_commit_api,"carrier commit",[prefix+"/git/commits/"+CONTROLLER.commit]);
    sourceCommit(commit,CONTROLLER.commit,CONTROLLER.tree,"carrier");
    need(Array.isArray(commit.parents)&&commit.parents.length===1&&commit.parents[0].sha===CONTROLLER.parent,"sole controller parent");
    need(run.id===b.carrier_run_id&&run.run_attempt===1&&run.head_sha===CONTROLLER.commit&&run.event==="push"&&run.head_branch===CONTROLLER.branch,"actual carrier run binding");
    need(run.repository&&run.repository.full_name===CONTROLLER.repository&&run.path===CONTROLLER.workflow_path,"carrier repository/workflow");
    // Acceptance is per successful case. Another job's failure must not turn
    // these preserved bytes into failure, or turn the original qualification green.
    need((run.status==="completed"&&["success","failure"].includes(run.conclusion))
      ||(run.status==="in_progress"&&run.conclusion===null),"actual carrier run state");
    need(collection&&Array.isArray(collection.jobs)&&collection.total_count===collection.jobs.length
      &&integer(collection.total_count,1,2),"complete observed case-job API collection");
    need(new Set(collection.jobs.map(j=>j.id)).size===collection.jobs.length
      &&new Set(collection.jobs.map(j=>j.name)).size===collection.jobs.length,"unique job collection");
    need(collection.jobs.every(j=>["read_native6","read_keyword"].includes(j.name)&&j.run_id===b.carrier_run_id&&j.run_attempt===1&&j.head_sha===CONTROLLER.commit),"carrier jobs source/attempt");
    const job=unique(collection.jobs,j=>j.id===b.carrier_job_id&&j.name===policy.job_name,"selected case job");
    need(job.status==="completed"&&job.conclusion==="success","selected case job succeeded");
    successfulStep(job,CONTROLLER.reader_step);successfulStep(job,CONTROLLER.upload_step);
    const log=rawRecord(args.log,"original carrier job log",MAX_LOG);
    need(args.log.isError===false&&args.log.job_id===b.carrier_job_id&&args.log.repository===CONTROLLER.repository&&args.log.operation==="fetch_workflow_job_logs","original log provenance");
    return {binding:b,run,job,collection,commit,log};
  }
  function read(args){
    need(args&&Object.hasOwn(POLICIES,args.case_id),"one fixed original case");
    const policy=POLICIES[args.case_id],config=policy.config,carrier=verifyCarrier(args,policy),b=carrier.binding;
    const apiNames=originalApiNames(config),rawSelections=config.members.map((row,index)=>({row,index}))
      .filter(x=>x.row.mode==="raw");
    const possiblePaths=[...rawSelections.map(x=>"originals/"+String(x.index).padStart(4,"0")+".bin"),
      ...apiNames.map(n=>"api/"+n+".json")];
    const rank=new Map(possiblePaths.map((p,i)=>[p,i])),byPath=new Map(rawSelections.map(x=>[
      "originals/"+String(x.index).padStart(4,"0")+".bin",x.row]));
    const files=new Map();
    let active=null,lastRank=-1,declared=0,actual=0,chunks=0,protocolBytes=0,result=null,terminal=null;
    for(const original of carrier.log.raw.split("\n")){
      const line=original.endsWith("\r")?original.slice(0,-1):original;
      const match=/^(?:\uFEFF)?(?:[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z )?(HIA_[A-Z_]+) (.*)$/.exec(line);
      if(!match){
        need(!/HIA_ORIGINAL_BYTES_|HIA_FAILED_ORIGINAL_READBACK_/.test(line),"malformed reserved marker line");
        continue;
      }
      const label=match[1];
      if(!label.startsWith("HIA_ORIGINAL_BYTES_")&&!label.startsWith("HIA_FAILED_ORIGINAL_READBACK_"))continue;
      protocolBytes+=H.utf8(label+" "+match[2]+"\n").length;
      need(protocolBytes<=MAX_STDOUT,"original protocol stdout limit");
      if(label.startsWith("HIA_ORIGINAL_BYTES_"))need(protocolBytes<=MAX_STDOUT-65536,"reserved final publication stdout");
      const row=json(match[2],"protocol row");
      need(row&&typeof row==="object"&&!Array.isArray(row),"protocol object");
      if(label==="HIA_FAILED_ORIGINAL_READBACK_RESULT"){
        need(!active&&!result&&!terminal,"unique result after complete frames");result=row;continue;
      }
      if(label==="HIA_FAILED_ORIGINAL_READBACK_TERMINAL"){
        need(result&&!active&&!terminal,"unique terminal after result");terminal=row;continue;
      }
      need(!result&&!terminal,"no original bytes after result/terminal");
      if(label==="HIA_ORIGINAL_BYTES_BEGIN"){
        const path=row.reader_path;
        need(!active&&rank.has(path)&&!files.has(path)&&rank.get(path)>lastRank,"unique ordered fixed frame path");
        need(integer(row.bytes,0,MAX_RAW)&&digest(row.sha256,64)&&digest(row.git_blob,40),"original frame identity");
        declared+=row.bytes;need(declared<=MAX_RAW,"declared raw aggregate");lastRank=rank.get(path);
        if(path.startsWith("api/")){
          keys(row,["kind","reader_path","bytes","sha256","git_blob"],"API header");
          need(row.kind==="original-read-only-api-response","API header kind");
        }else{
          const wanted=byPath.get(path);
          keys(row,["kind","reader_path","member","mode","required","present","bytes","sha256","git_blob",
            "zip_crc32","compressed_bytes","crc_checked_for_this_member","expected_sha256_was_previously_bound",
            "bytes_returned","reader_copy"],"selected original header");
          need(wanted&&row.kind==="selected-original-member"&&row.member===wanted.member&&row.mode==="raw"
            &&row.required===wanted.required&&row.present===true&&row.bytes_returned===true
            &&row.reader_copy===path&&row.bytes<=wanted.max_bytes,"exact raw member header");
          need(row.crc_checked_for_this_member===true&&integer(row.zip_crc32,0,4294967295)
            &&integer(row.compressed_bytes,0,config.zip_bytes),"selected original CRC/size");
          need(row.expected_sha256_was_previously_bound===(wanted.expected_sha256!==null),"expected SHA boundary");
          if(wanted.expected_sha256!==null)need(row.sha256===wanted.expected_sha256,"previous original SHA");
        }
        active={header:row,bytes:new Uint8Array(row.bytes),offset:0};continue;
      }
      if(label==="HIA_ORIGINAL_BYTES_CHUNK"){
        keys(row,["reader_path","offset","bytes","base64"],"chunk");
        need(active&&row.reader_path===active.header.reader_path&&row.offset===active.offset,"exact next offset");
        const n=Math.min(3072,active.header.bytes-active.offset);
        need(n>0&&row.bytes===n&&typeof row.base64==="string","exact chunk size");
        const data=codec.from64(row.base64,n);need(codec.to64(data)===row.base64,"canonical base64");
        active.bytes.set(data,active.offset);active.offset+=n;actual+=n;chunks++;
        need(actual<=MAX_RAW,"actual raw aggregate");continue;
      }
      if(label==="HIA_ORIGINAL_BYTES_END"){
        need(active&&row.complete===true&&active.offset===active.header.bytes,"complete current original");
        const end={...row};delete end.complete;
        need(stable(end)===stable(active.header),"unchanged END header");
        need(stable(rawId(active.bytes))===stable(fileIdentity(active.header)),"full original bytes/SHA/Git blob");
        files.set(active.header.reader_path,active);active=null;continue;
      }
      throw Error("Failed original framing: unexpected reserved marker "+label);
    }
    need(!active&&result&&terminal,"complete original frames and both final records");
    need(actual===declared,"all declared original bytes returned");
    keys(result,["schema","status","scope","qualification_status_recomputed","new_tests","new_native","new_cold","new_solver","qualification_pass","original_failure_reclassified","original_log_full_read","original_required_steps","original_artifact_upload_step","original_case","original_run_head_sha","original_run_head_tree","expected_published_source","observed_actual_checkout_from_prior_log","source_qualification_not_accepted_from_API_or_transport","original_run_id","original_run_attempt","original_job_id","original_job_status","original_job_conclusion","original_run_status","original_run_conclusion","source_commits","source_tree","original_artifact_id","original_artifact_name","original_artifact_digest_available","expected_original_zip_bytes","expected_original_zip_sha256","reader_run_id","reader_run_attempt","reader_commit","authorization_scope","central_directory_observation","selected_directory_entries","observed_archive_roots","members","diagnostic_original_present","root_cause_not_inferred","full_Source32_or_cold_or_Native6_acceptance","missing_required","archive_member_count","selected_raw_bytes","complete_original_zip_identity_verified","whole_archive_CRC_claimed","bytes_of_hash_only_members_returned","original_qualification_outcomes_are_not_reclassified","cooperative_transport_seconds","http","original_qualification_status_recomputed","source_or_CI_mutations","original_ZIP_retained_only_at_its_authoritative_artifact_id","maximum_framed_raw_bytes","maximum_method_stdout_bytes","seconds","elapsed_includes_all_original_byte_framing","transport_deadline_met"],"complete result");
    keys(terminal,["schema","status","seconds","cooperative_transport_seconds","result_sha256","result_bytes",
      "original_qualification_status_recomputed"],"terminal");
    need(result.schema==="hepta.audit.failed-qualification-original-readback.v1"
      &&terminal.schema==="hepta.audit.failed-original-transport-terminal.v1","exact carrier schemas");
    need(result.status==="COMPLETE"&&terminal.status==="COMPLETE","both final samples complete");
    need(result.scope==="READ_ONLY_FAILURE_ORIGINALS_NO_QUALIFICATION"&&result.original_case===config.case,"fixed readback scope");
    need(result.reader_commit===CONTROLLER.commit&&result.reader_run_id===String(b.carrier_run_id)
      &&result.reader_run_attempt==="1","actual carrier fields");
    need(result.cooperative_transport_seconds===180&&terminal.cooperative_transport_seconds===180
      &&Number.isFinite(result.seconds)&&result.seconds>=0&&result.seconds<180
      &&Number.isFinite(terminal.seconds)&&terminal.seconds>=result.seconds&&terminal.seconds<180
      &&result.transport_deadline_met===true&&result.elapsed_includes_all_original_byte_framing===true,
      "final timing includes original frames and remains within180 seconds");
    need(integer(terminal.result_bytes,1,MAX_LOG)&&digest(terminal.result_sha256,64),"unframed result-file identity syntax");
    need(result.maximum_framed_raw_bytes===MAX_RAW&&result.maximum_method_stdout_bytes===MAX_STDOUT,"unchanged transport limits");
    for(const name of ["qualification_status_recomputed","qualification_pass","original_failure_reclassified",
      "original_log_full_read","original_qualification_status_recomputed","full_Source32_or_cold_or_Native6_acceptance",
      "whole_archive_CRC_claimed","bytes_of_hash_only_members_returned"])
      need(result[name]===false,"false scope field "+name);
    need(terminal.original_qualification_status_recomputed===false,"terminal has no qualification promotion");
    for(const name of ["new_tests","new_native","new_cold","new_solver","source_or_CI_mutations"])
      need(result[name]===0,"zero execution/mutation "+name);
    for(const name of ["source_qualification_not_accepted_from_API_or_transport","root_cause_not_inferred",
      "complete_original_zip_identity_verified","original_qualification_outcomes_are_not_reclassified",
      "original_ZIP_retained_only_at_its_authoritative_artifact_id"])
      need(result[name]===true,"required carrier boundary "+name);
    for(const name of ["error_type","error","framing_error_type","framing_error","deadline_exhausted"])
      need(!Object.hasOwn(result,name),"failed original transport field "+name);
    need(result.authorization_scope==="contents:read and actions:read; no repository/source/CI mutation","read-only authorization scope");
    verifyOriginalApi(files,result,config,apiNames);
    const expectedFiles=verifyMembers(files,result,config,apiNames);
    need(files.size===expectedFiles.length&&expectedFiles.every(p=>files.has(p)),"all and only present raw originals plus complete APIs");
    const apiRaw=apiNames.reduce((n,k)=>n+files.get("api/"+k+".json").bytes.length,0);
    need(result.selected_raw_bytes+apiRaw===actual&&actual<=MAX_RAW,"selected raw plus APIs exact512KiB tally");
    verifyHttp(files,result,config,apiNames);
    return {files,result,terminal,frame_chunks:chunks,framed_raw_bytes:actual,protocol_stdout_bytes:protocolBytes,
      case_id:config.case,readback_accepted:true,carrier_case_job_verified:true,
      carrier_overall_status:carrier.run.status,carrier_overall_conclusion:carrier.run.conclusion,
      carrier_overall_success_required:false,carrier_overall_terminal_required:false,
      carrier_binding:{commit:CONTROLLER.commit,tree:CONTROLLER.tree,run_id:b.carrier_run_id,
        job_id:b.carrier_job_id,run_attempt:1,input_sha256:policy.input_identity.sha256,
        method_sha256:CONTROLLER.method.sha256},
      original_run_conclusion:"failure",original_job_conclusion:"failure",
      original_failure_reclassified:false,qualification_pass:false,root_cause_inferred:false,
      original_API_raw_identity_verified:true,original_log_full_read:false,
      central_directory_full_bytes_received:false,whole_original_ZIP_independently_rehashed:false,
      hash_only_member_bytes_received:false,terminal_result_file_digest_independently_checked:false,
      unsafe_original_JSON_numbers:"Original raw Uint8Array is authoritative; optional derived views preserve unsafe integer tokens as decimal strings."};
  }
  function framedJSON(files,name){
    const file=files.get("api/"+name+".json");
    need(file,"required framed original API "+name);
    return json(strictUtf8(file.bytes),"original API "+name);
  }
  function verifyOriginalApi(files,result,config,apiNames){
    const run=framedJSON(files,"original-run-attempt");
    const job=framedJSON(files,"original-job");
    const artifact=framedJSON(files,"original-artifact");
    const head=framedJSON(files,"original-run-head-commit");
    need(run.id===config.run_id&&run.run_attempt===1&&run.head_sha===config.run_head_sha
      &&run.repository&&run.repository.full_name===CONTROLLER.repository,"original run identity");
    need(job.id===config.job_id&&job.run_id===config.run_id&&job.run_attempt===1
      &&job.head_sha===config.run_head_sha,"original job identity");
    need(run.status==="completed"&&job.status==="completed"
      &&run.conclusion==="failure"&&job.conclusion==="failure","original failures remain failures");
    const steps=config.required_steps.map(expected=>{
      const found=unique(job.steps,s=>s.name===expected.name,"original step "+expected.name);
      need(found.status==="completed"&&found.conclusion===expected.conclusion,"original step outcome "+expected.name);
      return found;
    });
    const upload=unique(job.steps,s=>s.name===config.artifact_upload_step,"original artifact upload");
    need(upload.status==="completed"&&upload.conclusion==="success","original artifact successfully retained");
    need(stable(result.original_required_steps)===stable(steps)
      &&stable(result.original_artifact_upload_step)===stable(upload),"original raw API step/result join");
    need(artifact.id===config.artifact_id&&artifact.name===config.artifact_name
      &&artifact.size_in_bytes===config.zip_bytes&&artifact.expired===false
      &&artifact.workflow_run&&artifact.workflow_run.id===config.run_id
      &&artifact.workflow_run.head_sha===config.run_head_sha
      &&artifact.digest==="sha256:"+config.zip_sha256,"fixed original artifact API");
    sourceCommit(head,config.run_head_sha,config.run_head_tree,"original workflow");
    const commits={};
    for(const sha of new Set([config.published_source_commit,config.actual_checkout_commit].filter(Boolean))){
      const record=sha===config.run_head_sha?head:framedJSON(files,"source-commit-"+sha);
      sourceCommit(record,sha,config.source_tree,"original product or known checkout");
      commits[sha]={commit:sha,tree:config.source_tree};
    }
    need(stable(result.source_commits)===stable(commits),"exact source commit records");
    const pinned={
      original_run_head_sha:config.run_head_sha,original_run_head_tree:config.run_head_tree,
      expected_published_source:config.published_source_commit,
      observed_actual_checkout_from_prior_log:config.actual_checkout_commit,
      original_run_id:config.run_id,original_run_attempt:1,original_job_id:config.job_id,
      original_job_status:"completed",original_job_conclusion:"failure",
      original_run_status:"completed",original_run_conclusion:"failure",source_tree:config.source_tree,
      original_artifact_id:config.artifact_id,original_artifact_name:config.artifact_name,
      original_artifact_digest_available:true,
      expected_original_zip_bytes:config.zip_bytes,expected_original_zip_sha256:config.zip_sha256};
    for(const [key,value] of Object.entries(pinned))
      need(stable(result[key])===stable(value),"fixed result/API field "+key);
    need(apiNames.length===5,"fixed five original raw API objects");
  }
  function verifyMembers(files,result,config,apiNames){
    const central=result.central_directory_observation;
    keys(central,["reader_copy","bytes","sha256","git_blob","member_count",
      "framed_inline","retained_artifact_only","whole_archive_CRC_verified"],"central observation descriptor");
    need(central.reader_copy==="central-directory-observation.json"
      &&integer(central.bytes,1,8*1024*1024)&&digest(central.sha256,64)&&digest(central.git_blob,40)
      &&integer(central.member_count,1,100000)&&central.member_count===result.archive_member_count
      &&central.framed_inline===false&&central.retained_artifact_only===true
      &&central.whole_archive_CRC_verified===false,"unframed central observation boundary");
    const roots=result.observed_archive_roots;
    need(Array.isArray(roots)&&roots.length<=128&&roots.every(s=>typeof s==="string"&&H.utf8(s).length<=2048)
      &&new Set(roots).size===roots.length&&stable(roots)===stable(roots.slice().sort()),"bounded reported archive roots");
    need(Array.isArray(result.members)&&result.members.length===config.members.length
      &&Array.isArray(result.selected_directory_entries)
      &&result.selected_directory_entries.length===config.members.length,"exact member inventory denominator");
    const expected=apiNames.map(n=>"api/"+n+".json");
    let total=0,present=0,diagnostic=false;
    for(let i=0;i<config.members.length;i++){
      const wanted=config.members[i],row=result.members[i],directory=result.selected_directory_entries[i];
      need(row&&row.member===wanted.member&&row.mode===wanted.mode&&row.required===wanted.required
        &&typeof row.present==="boolean","exact selected member/order");
      need(directory&&directory.member===wanted.member&&directory.present===row.present,"selected directory presence");
      if(!row.present){
        keys(row,["member","mode","required","present","bytes_returned"],"absent original member");
        keys(directory,["member","present"],"absent selected directory");
        need(!wanted.required&&row.bytes_returned===false,"only optional original may be absent");
        continue;
      }
      present++;
      const common=["member","mode","required","present","bytes","sha256","git_blob","zip_crc32",
        "compressed_bytes","crc_checked_for_this_member","expected_sha256_was_previously_bound","bytes_returned"];
      keys(row,wanted.mode==="raw"?common.concat("reader_copy"):common,"present original member");
      keys(directory,["member","present","declared_bytes","compressed_bytes","crc32","directory"],"present selected directory");
      need(integer(row.bytes,0,wanted.max_bytes)&&digest(row.sha256,64)&&digest(row.git_blob,40)
        &&integer(row.zip_crc32,0,4294967295)&&integer(row.compressed_bytes,0,config.zip_bytes)
        &&row.crc_checked_for_this_member===true,"bounded original member identity");
      need(directory.directory===false&&directory.declared_bytes===row.bytes
        &&directory.compressed_bytes===row.compressed_bytes&&directory.crc32===row.zip_crc32,"selected directory/member binding");
      need(roots.includes(wanted.member.split("/",1)[0]),"selected member root observed");
      need(row.expected_sha256_was_previously_bound===(wanted.expected_sha256!==null),"original expected SHA declaration");
      if(wanted.expected_sha256!==null)need(row.sha256===wanted.expected_sha256,"original prebound member SHA");
      if(wanted.mode==="raw"){
        const path="originals/"+String(i).padStart(4,"0")+".bin",file=files.get(path);
        need(row.bytes_returned===true&&row.reader_copy===path&&file,"raw original actually framed");
        need(stable(file.header)===stable({kind:"selected-original-member",reader_path:path,...row}),
          "exact original result/frame join");
        need(crc32(file.bytes)===row.zip_crc32,"independent returned member CRC");
        total+=row.bytes;expected.push(path);
      }else{
        need(wanted.mode==="hash_only"&&row.bytes_returned===false&&!Object.hasOwn(row,"reader_copy"),
          "hash-only original has no framed byte claim");
      }
      if(config.diagnostic_candidates.includes(wanted.member)&&row.bytes>0)diagnostic=true;
    }
    need(present<=central.member_count,"present subset fits reported central denominator");
    need(integer(result.selected_raw_bytes,0,MAX_RAW)&&result.selected_raw_bytes===total,"selected raw original count");
    need(diagnostic&&result.diagnostic_original_present===true
      &&Array.isArray(result.missing_required)&&result.missing_required.length===0,"required diagnostic original preserved");
    return expected;
  }
  function verifyHttp(files,result,config,apiNames){
    const prefix="/repos/"+CONTROLLER.repository;
    const requests=[
      ["original-run-attempt",prefix+"/actions/runs/"+config.run_id+"/attempts/1"],
      ["original-job",prefix+"/actions/jobs/"+config.job_id],
      ["original-artifact",prefix+"/actions/artifacts/"+config.artifact_id],
      ["original-run-head-commit",prefix+"/git/commits/"+config.run_head_sha]];
    for(const sha of new Set([config.published_source_commit,config.actual_checkout_commit].filter(Boolean)))
      if(sha!==config.run_head_sha)requests.push(["source-commit-"+sha,prefix+"/git/commits/"+sha]);
    need(Array.isArray(result.http)&&result.http.length===requests.length+1,"exact bounded original HTTP observation");
    for(let i=0;i<requests.length;i++){
      const [name,path]=requests[i],row=result.http[i],file=files.get("api/"+name+".json");
      keys(row,["operation","api_path","retry_count","http_status","bytes","sha256","complete"],"original API HTTP record");
      need(row.operation==="GET"&&row.api_path===path&&row.retry_count===0&&row.http_status===200
        &&row.complete===true&&row.bytes===file.bytes.length&&row.sha256===file.header.sha256,
        "exact original API HTTP/raw-body binding");
    }
    const download=result.http[result.http.length-1];
    keys(download,["operation","api_path","retry_count","http_status","storage_host","signed_location_retained",
      "authorization_forwarded","downloaded_bytes","downloaded_sha256","complete"],"original ZIP HTTP observation");
    const host=download.storage_host;
    need(download.operation==="GET"&&download.api_path===prefix+"/actions/artifacts/"+config.artifact_id+"/zip"
      &&download.retry_count===0&&download.http_status===302&&download.complete===true
      &&typeof host==="string"&&/^[a-z0-9.-]+$/.test(host)
      &&[".blob.core.windows.net",".amazonaws.com"].some(s=>host.endsWith(s)&&host!==s.slice(1))
      &&download.signed_location_retained===false&&download.authorization_forwarded===false
      &&download.downloaded_bytes===config.zip_bytes&&download.downloaded_sha256===config.zip_sha256,
      "fixed original ZIP reported download; no signed URL or authorization forwarded");
  }
  return Object.freeze({
    read,rawId,crc32,parseLosslessOriginalJSON:raw=>json(raw,"caller-requested original JSON view"),
    policy:caseId=>{need(Object.hasOwn(POLICIES,caseId),"fixed policy query");return JSON.parse(JSON.stringify(POLICIES[caseId]));},
    controller:()=>JSON.parse(JSON.stringify(CONTROLLER))
  });
}
