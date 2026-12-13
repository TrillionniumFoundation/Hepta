function runFailedOriginalReaderControls(createReader, deps, fixed) {
  "use strict";
  const H=Function("return ("+deps.hash_factory.content+")")()();
  const codec=Function(deps.base64_factory.content)();
  const utf8=Function("return ("+deps.strict_utf8.content+")")();
  const lossless=Function("return ("+deps.lossless_json.content+")")();
  const R=createReader(H,codec,utf8,lossless),C=R.controller(),results=[];
  const clone=x=>JSON.parse(JSON.stringify(x)),wire=x=>JSON.stringify(x,null,2)+"\n";
  function assert(ok,why){if(!ok)throw Error("Synthetic control construction/assertion: "+why);}
  function raw(raw,extra={}){return {raw,...R.rawId(H.utf8(raw)),complete:true,isError:false,...extra};}
  function frame(bytes,header){
    const rows=[["HIA_ORIGINAL_BYTES_BEGIN",header]];
    for(let offset=0;offset<bytes.length;offset+=3072){
      const data=bytes.slice(offset,offset+3072);
      rows.push(["HIA_ORIGINAL_BYTES_CHUNK",{reader_path:header.reader_path,offset,bytes:data.length,base64:codec.to64(data)}]);
    }
    rows.push(["HIA_ORIGINAL_BYTES_END",{...header,complete:true}]);return rows;
  }
  function fixture(caseId,options={}){
    const p=R.policy(caseId),config=p.config,prefix="/repos/"+C.repository;
    const carrierRun=900000000001,carrierJob=caseId==="typed-native6"?900000000011:900000000012;
    const sources=[...new Set([config.published_source_commit,config.actual_checkout_commit].filter(Boolean))];
    const originals={
      "original-run-attempt":{id:config.run_id,run_attempt:1,head_sha:config.run_head_sha,
        repository:{full_name:C.repository},status:"completed",conclusion:"failure"},
      "original-job":{id:config.job_id,run_id:config.run_id,run_attempt:1,head_sha:config.run_head_sha,
        status:"completed",conclusion:"failure",steps:config.required_steps.map((s,i)=>({
          name:s.name,number:i+1,status:"completed",conclusion:s.conclusion,
          started_at:"2026-12-13T01:00:00Z",completed_at:"2026-12-13T01:00:01Z"}))},
      "original-artifact":{id:config.artifact_id,name:config.artifact_name,size_in_bytes:config.zip_bytes,
        expired:false,digest:"sha256:"+config.zip_sha256,
        workflow_run:{id:config.run_id,head_sha:config.run_head_sha}},
      "original-run-head-commit":{sha:config.run_head_sha,tree:{sha:config.run_head_tree}}
    };
    for(const sha of sources)if(sha!==config.run_head_sha)
      originals["source-commit-"+sha]={sha,tree:{sha:config.source_tree}};
    if(options.originalApi)options.originalApi(originals);
    const originalRaw={};
    for(const name of Object.keys(originals))originalRaw[name]=wire(originals[name]);
    if(options.originalRaw)options.originalRaw(originalRaw);
    const bodyByIndex=new Map();
    const unsafe='{"status":"FAIL","start_ns":18446744073709551615,"negative_ns":-18446744073709551615}\n';
    bodyByIndex.set(0,H.utf8(unsafe));
    if(caseId==="typed-native6"){
      bodyByIndex.set(5,H.utf8('{"partial":'));
      bodyByIndex.set(14,H.utf8("original diagnostic stderr\n".repeat(350)));
      bodyByIndex.set(18,new Uint8Array());
    }else{
      bodyByIndex.set(1,H.utf8('{"owned_before_deadline":false,"historical_result":"FAIL"}\n'));
      bodyByIndex.set(3,new Uint8Array());
      bodyByIndex.set(9,H.utf8('{"hash_only_nested_original":"synthetic; not framed"}\n'));
    }
    if(options.bodies)options.bodies(bodyByIndex,config);
    const rows=[],directory=[];
    let total=0;
    for(let i=0;i<config.members.length;i++){
      const wanted=config.members[i],bytes=bodyByIndex.get(i);
      if(bytes===undefined){
        rows.push({member:wanted.member,mode:wanted.mode,required:wanted.required,present:false,bytes_returned:false});
        directory.push({member:wanted.member,present:false});continue;
      }
      const id=R.rawId(bytes),crc=R.crc32(bytes),compressed=Math.min(bytes.length,1234);
      const row={member:wanted.member,mode:wanted.mode,required:wanted.required,present:true,...id,
        zip_crc32:crc,compressed_bytes:compressed,crc_checked_for_this_member:true,
        expected_sha256_was_previously_bound:wanted.expected_sha256!==null,bytes_returned:wanted.mode==="raw"};
      if(wanted.mode==="raw"){row.reader_copy="originals/"+String(i).padStart(4,"0")+".bin";total+=bytes.length;}
      rows.push(row);directory.push({member:wanted.member,present:true,declared_bytes:bytes.length,
        compressed_bytes:compressed,crc32:crc,directory:false});
    }
    const rawApiOrder=["original-run-attempt","original-job","original-artifact","original-run-head-commit",
      ...sources.filter(s=>s!==config.run_head_sha).map(s=>"source-commit-"+s)];
    const paths={
      "original-run-attempt":prefix+"/actions/runs/"+config.run_id+"/attempts/1",
      "original-job":prefix+"/actions/jobs/"+config.job_id,
      "original-artifact":prefix+"/actions/artifacts/"+config.artifact_id,
      "original-run-head-commit":prefix+"/git/commits/"+config.run_head_sha};
    for(const sha of sources)if(sha!==config.run_head_sha)paths["source-commit-"+sha]=prefix+"/git/commits/"+sha;
    const http=rawApiOrder.map(name=>({operation:"GET",api_path:paths[name],retry_count:0,http_status:200,
      bytes:H.utf8(originalRaw[name]).length,sha256:R.rawId(H.utf8(originalRaw[name])).sha256,complete:true}));
    http.push({operation:"GET",api_path:prefix+"/actions/artifacts/"+config.artifact_id+"/zip",
      retry_count:0,http_status:302,storage_host:"synthetic.blob.core.windows.net",
      signed_location_retained:false,authorization_forwarded:false,
      downloaded_bytes:config.zip_bytes,downloaded_sha256:config.zip_sha256,complete:true});
    const sourceCommits={};for(const sha of sources)sourceCommits[sha]={commit:sha,tree:config.source_tree};
    const count=rows.filter(r=>r.present).length+7;
    const centralRaw=wire({schema:"synthetic-unframed-central-not-accepted-as-original",member_count:count});
    const result={
      schema:"hepta.audit.failed-qualification-original-readback.v1",status:"COMPLETE",
      scope:"READ_ONLY_FAILURE_ORIGINALS_NO_QUALIFICATION",
      qualification_status_recomputed:false,new_tests:0,new_native:0,new_cold:0,new_solver:0,
      qualification_pass:false,original_failure_reclassified:false,original_log_full_read:false,
      original_required_steps:config.required_steps.map(expected=>originals["original-job"].steps.find(s=>s.name===expected.name)),
      original_artifact_upload_step:originals["original-job"].steps.find(s=>s.name===config.artifact_upload_step),
      original_case:config.case,original_run_head_sha:config.run_head_sha,original_run_head_tree:config.run_head_tree,
      expected_published_source:config.published_source_commit,observed_actual_checkout_from_prior_log:config.actual_checkout_commit,
      source_qualification_not_accepted_from_API_or_transport:true,
      original_run_id:config.run_id,original_run_attempt:1,original_job_id:config.job_id,
      original_job_status:"completed",original_job_conclusion:"failure",
      original_run_status:"completed",original_run_conclusion:"failure",source_commits:sourceCommits,
      source_tree:config.source_tree,original_artifact_id:config.artifact_id,original_artifact_name:config.artifact_name,
      original_artifact_digest_available:true,expected_original_zip_bytes:config.zip_bytes,
      expected_original_zip_sha256:config.zip_sha256,reader_run_id:String(carrierRun),reader_run_attempt:"1",
      reader_commit:C.commit,authorization_scope:"contents:read and actions:read; no repository/source/CI mutation",
      central_directory_observation:{reader_copy:"central-directory-observation.json",...R.rawId(H.utf8(centralRaw)),
        member_count:count,framed_inline:false,retained_artifact_only:true,whole_archive_CRC_verified:false},
      selected_directory_entries:directory,
      observed_archive_roots:[...new Set(["unselected",...rows.filter(r=>r.present).map(r=>r.member.split("/")[0])])].sort(),
      diagnostic_original_present:true,root_cause_not_inferred:true,
      full_Source32_or_cold_or_Native6_acceptance:false,members:rows,missing_required:[],
      archive_member_count:count,selected_raw_bytes:total,complete_original_zip_identity_verified:true,
      whole_archive_CRC_claimed:false,bytes_of_hash_only_members_returned:false,
      original_qualification_outcomes_are_not_reclassified:true,
      cooperative_transport_seconds:180,http,original_qualification_status_recomputed:false,source_or_CI_mutations:0,
      original_ZIP_retained_only_at_its_authoritative_artifact_id:true,
      maximum_framed_raw_bytes:512*1024,maximum_method_stdout_bytes:1800*1024,
      seconds:1.25,elapsed_includes_all_original_byte_framing:true,transport_deadline_met:true
    };
    const terminal={schema:"hepta.audit.failed-original-transport-terminal.v1",status:"COMPLETE",
      seconds:1.5,cooperative_transport_seconds:180,...Object.fromEntries(Object.entries(R.rawId(H.utf8(wire(result))))
        .filter(([k])=>k!=="git_blob").map(([k,v])=>["result_"+k,v])),
      original_qualification_status_recomputed:false};
    const sourceApi={sha:C.commit,tree:{sha:C.tree},parents:[{sha:C.parent}]};
    const runApi={id:carrierRun,run_attempt:1,head_sha:C.commit,event:"push",head_branch:C.branch,
      repository:{full_name:C.repository},path:C.workflow_path,status:"completed",conclusion:options.overallFailure?"failure":"success"};
    const jobsApi={total_count:2,jobs:["read_native6","read_keyword"].map((name,i)=>({
      id:900000000011+i,run_id:carrierRun,run_attempt:1,head_sha:C.commit,name,
      status:"completed",conclusion:options.overallFailure&&name!==p.job_name?"failure":"success",
      steps:[{name:C.reader_step,status:"completed",conclusion:"success"},
        {name:C.upload_step,status:"completed",conclusion:"success"}]}))};
    const args={case_id:caseId,binding:{finalized:true,carrier_commit:C.commit,carrier_tree:C.tree,
      carrier_run_id:carrierRun,carrier_job_id:carrierJob,carrier_run_attempt:1,
      input_sha256:p.input_identity.sha256,method_sha256:C.method.sha256},
      input:raw(fixed.inputs[caseId]),method:raw(fixed.method),workflow:raw(fixed.workflow),
      carrier_run_api:raw(wire(runApi),{url:"https://api.github.com"+prefix+"/actions/runs/"+carrierRun}),
      carrier_jobs_api:raw(wire(jobsApi),{url:"https://api.github.com"+prefix+"/actions/runs/"+carrierRun+"/jobs"}),
      carrier_commit_api:raw(wire(sourceApi),{url:"https://api.github.com"+prefix+"/git/commits/"+C.commit})};
    const state={args,result,terminal,bodyByIndex,rows,originalRaw,config,unsafe};
    state.render=function(){
      const protocol=[];
      for(let i=0;i<rows.length;i++){
        const row=rows[i];if(row.present&&row.mode==="raw")
          protocol.push(...frame(bodyByIndex.get(i),{kind:"selected-original-member",reader_path:row.reader_copy,...row}));
      }
      for(const name of Object.keys(originalRaw).sort()){
        const bytes=H.utf8(originalRaw[name]);
        protocol.push(...frame(bytes,{kind:"original-read-only-api-response",reader_path:"api/"+name+".json",...R.rawId(bytes)}));
      }
      protocol.push(["HIA_FAILED_ORIGINAL_READBACK_RESULT",result],["HIA_FAILED_ORIGINAL_READBACK_TERMINAL",terminal]);
      let lines=protocol.map(([label,row],i)=>(options.bom&&i%3===0?"\uFEFF":"")+
        (options.timestamp?"2026-12-13T01:02:03.1234567Z ":"")+label+" "+JSON.stringify(row));
      if(options.lines)lines=options.lines(lines,state);
      args.log=raw("Synthetic GitHub log fixture; no original execution.\n"+lines.join(options.crlf?"\r\n":"\n")+"\n",
        {operation:"fetch_workflow_job_logs",repository:C.repository,job_id:carrierJob});
      return args;
    };
    state.render();return state;
  }
  function rebuildRaw(record,text){return raw(text,Object.fromEntries(Object.entries(record).filter(([k])=>
    !["raw","bytes","sha256","git_blob","complete","isError"].includes(k))));}
  function changeLog(f,fn){f.args.log=rebuildRaw(f.args.log,fn(f.args.log.raw));return f.args;}
  function changeAPI(f,key,fn){
    const value=JSON.parse(f.args[key].raw);fn(value);f.args[key]=rebuildRaw(f.args[key],wire(value));return f.args;
  }
  function changeLine(f,label,fn,n=0){
    let hit=0;return changeLog(f,log=>log.split("\n").map(line=>{
      if(!line.startsWith(label+" "))return line;
      if(hit++!==n)return line;
      const value=JSON.parse(line.slice(label.length+1));fn(value);
      return label+" "+JSON.stringify(value);
    }).join("\n"));
  }
  function accept(name,f,check){
    const got=R.read(f.args);assert(got.readback_accepted===true&&got.qualification_pass===false
      &&got.original_run_conclusion==="failure"&&got.original_job_conclusion==="failure",name+" scope");
    if(check)check(got,f);results.push({name,expected:"accept-scoped-readback-only",observed:"accepted",pass:true});
  }
  function reject(name,maker,fragment){
    const args=maker();let error=null;
    try{R.read(args);}catch(e){error=String(e&&e.message||e);}
    assert(error&&error.includes(fragment),name+" expected "+fragment+", got "+error);
    results.push({name,expected:"reject",observed:error,pass:true});
  }
  const N=()=>fixture("typed-native6"),K=()=>fixture("keyword-matrix");
  accept("native bounded originals and exact APIs",N(),(got,f)=>{
    const bytes=got.files.get("originals/0000.bin").bytes;
    assert(utf8(bytes)===f.unsafe,"raw unsafe ns preserved");
    const view=R.parseLosslessOriginalJSON(utf8(bytes));
    assert(view.start_ns==="18446744073709551615"&&view.negative_ns==="-18446744073709551615","exact unsafe decimal views");
    assert(utf8(got.files.get("originals/0005.bin").bytes)==='{"partial":',"partial failure JSON retained without interpretation");
    assert(got.files.get("originals/0018.bin").bytes.length===0,"zero-byte original preserved");
    assert(got.frame_chunks>8&&got.central_directory_full_bytes_received===false
      &&got.whole_original_ZIP_independently_rehashed===false,"framing and ZIP boundary");
  });
  accept("keyword raw owner with nested hash-only",K(),got=>{
    assert(!got.files.has("originals/0009.bin")&&got.result.members[9].bytes_returned===false
      &&got.hash_only_member_bytes_received===false,"hash-only remains unreceived");
  });
  accept("native own success while other case and total run fail",fixture("typed-native6",{overallFailure:true}),
    got=>assert(got.carrier_overall_conclusion==="failure"&&got.carrier_case_job_verified,"per-case acceptance native"));
  accept("keyword own success while other case and total run fail",fixture("keyword-matrix",{overallFailure:true}),
    got=>assert(got.carrier_overall_conclusion==="failure"&&got.carrier_case_job_verified,"per-case acceptance keyword"));
  {
    const f=N();changeAPI(f,"carrier_run_api",v=>{v.status="in_progress";v.conclusion=null;});
    changeAPI(f,"carrier_jobs_api",v=>{v.jobs[1].status="in_progress";v.jobs[1].conclusion=null;v.jobs[1].steps=[];});
    accept("native completed while other case and overall run remain in progress",f,got=>{
      assert(got.carrier_overall_status==="in_progress"&&got.carrier_overall_conclusion===null
        &&got.carrier_overall_terminal_required===false,"own successful terminal sufficient");
    });
  }
  {
    const f=N();changeAPI(f,"carrier_run_api",v=>{v.status="in_progress";v.conclusion=null;});
    changeAPI(f,"carrier_jobs_api",v=>{v.jobs.pop();v.total_count=1;});
    accept("native completed before second case appears in complete current API collection",f);
  }
  accept("one line-leading BOM plus timestamps and CRLF",fixture("typed-native6",{bom:true,timestamp:true,crlf:true}));
  accept("optional nested original absent",fixture("keyword-matrix",{bodies:b=>b.delete(9)}));
  accept("only one nonempty native diagnostic required",fixture("typed-native6",{bodies:b=>{
    for(const key of [...b.keys()])if(key!==0)b.delete(key);
  }}));
  reject("disabled actual binding",()=>{const f=N();f.args.binding.finalized=false;return f.args;},"actual carrier binding disabled");
  reject("unknown actual job not prefilled",()=>{const f=N();f.args.binding.carrier_job_id=null;return f.args;},"actual carrier run/job/attempt");
  reject("wrong selected case",()=>{const f=N();f.args.case_id="other";return f.args;},"one fixed original case");
  reject("wrong controller commit",()=>{const f=N();f.args.binding.carrier_commit="0".repeat(40);return f.args;},"fixed carrier source");
  reject("wrong controller tree",()=>{const f=N();f.args.binding.carrier_tree="0".repeat(40);return f.args;},"fixed carrier source");
  reject("rerun attempt rejected",()=>{const f=N();f.args.binding.carrier_run_attempt=2;return f.args;},"actual carrier run/job/attempt");
  reject("wrong input SHA binding",()=>{const f=N();f.args.binding.input_sha256="0".repeat(64);return f.args;},"fixed input/method binding");
  reject("wrong method SHA binding",()=>{const f=N();f.args.binding.method_sha256="0".repeat(64);return f.args;},"fixed input/method binding");
  reject("changed input raw with honest new hash",()=>{const f=N();f.args.input=raw(f.args.input.raw+" ");return f.args;},"fixed raw identity fixed input");
  reject("changed method raw with honest new hash",()=>{const f=N();f.args.method=raw(f.args.method.raw+" ");return f.args;},"fixed raw identity fixed method");
  reject("changed workflow raw with honest new hash",()=>{const f=N();f.args.workflow=raw(f.args.workflow.raw+" ");return f.args;},"fixed raw identity fixed workflow");
  reject("mismatched raw checksum",()=>{const f=N();f.args.log.sha256="0".repeat(64);return f.args;},"raw identity original carrier job log");
  reject("transport error is not original log",()=>{const f=N();f.args.log=raw("Transport closed",{...f.args.log,raw:"Transport closed",isError:true});return f.args;},"complete raw record");
  reject("omitted isError provenance",()=>{const f=N();delete f.args.log.isError;return f.args;},"original log provenance");
  reject("wrong log job provenance",()=>{const f=N();f.args.log.job_id++;return f.args;},"original log provenance");
  reject("wrong API endpoint",()=>{const f=N();f.args.carrier_jobs_api.url+="&page=2";return f.args;},"exact API URL carrier jobs");
  reject("carrier source commit parent changed",()=>changeAPI(N(),"carrier_commit_api",v=>v.parents.push({sha:"0".repeat(40)})),"sole controller parent");
  reject("carrier source tree changed",()=>changeAPI(N(),"carrier_commit_api",v=>v.tree.sha="0".repeat(40)),"source commit/tree carrier");
  reject("carrier run identity mismatches binding",()=>changeAPI(N(),"carrier_run_api",v=>v.id++),"actual carrier run binding");
  reject("carrier repository mismatch",()=>changeAPI(N(),"carrier_run_api",v=>v.repository.full_name="other/repository"),"carrier repository/workflow");
  reject("carrier workflow path mismatch",()=>changeAPI(N(),"carrier_run_api",v=>v.path="other.yml"),"carrier repository/workflow");
  reject("queued carrier inconsistent with own completed job",()=>changeAPI(N(),"carrier_run_api",v=>{v.status="queued";v.conclusion=null;}),"actual carrier run state");
  reject("incomplete jobs collection",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs.pop()),"complete observed case-job API collection");
  reject("duplicate jobs rejected",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs[1]=v.jobs[0]),"unique job collection");
  reject("selected successful marker cannot override failed job",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs[0].conclusion="failure"),"selected case job succeeded");
  reject("case cannot borrow other successful job ID",()=>{const f=N();f.args.binding.carrier_job_id=900000000012;return f.args;},"unique selected case job");
  reject("failed reader step rejected",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs[0].steps[0].conclusion="failure"),"successful final carrier step");
  reject("failed upload step rejected",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs[0].steps[1].conclusion="failure"),"successful final carrier step");
  reject("duplicate reader step rejected",()=>changeAPI(N(),"carrier_jobs_api",v=>v.jobs[0].steps.push(v.jobs[0].steps[0])),"unique carrier step");
  reject("original run FAIL cannot be replaced by success",()=>fixture("typed-native6",{originalApi:a=>a["original-run-attempt"].conclusion="success"}).args,"original failures remain failures");
  reject("original job FAIL cannot be replaced by success",()=>fixture("keyword-matrix",{originalApi:a=>a["original-job"].conclusion="success"}).args,"original failures remain failures");
  reject("original API run mismatch",()=>fixture("typed-native6",{originalApi:a=>a["original-run-attempt"].id++}).args,"original run identity");
  reject("original API job mismatch",()=>fixture("typed-native6",{originalApi:a=>a["original-job"].id++}).args,"original job identity");
  reject("wrong original artifact identity",()=>fixture("typed-native6",{originalApi:a=>a["original-artifact"].id++}).args,"fixed original artifact API");
  reject("wrong original artifact digest",()=>fixture("keyword-matrix",{originalApi:a=>a["original-artifact"].digest="sha256:"+"0".repeat(64)}).args,"fixed original artifact API");
  reject("wrong original artifact size",()=>fixture("keyword-matrix",{originalApi:a=>a["original-artifact"].size_in_bytes++}).args,"fixed original artifact API");
  reject("expired original artifact",()=>fixture("keyword-matrix",{originalApi:a=>a["original-artifact"].expired=true}).args,"fixed original artifact API");
  reject("wrong original workflow tree",()=>fixture("typed-native6",{originalApi:a=>a["original-run-head-commit"].tree.sha="0".repeat(40)}).args,"source commit/tree original workflow");
  reject("wrong published source tree",()=>fixture("typed-native6",{originalApi:a=>a["source-commit-"+R.policy("typed-native6").config.published_source_commit].tree.sha="0".repeat(40)}).args,"source commit/tree original product");
  reject("wrong prior-log checkout tree",()=>fixture("keyword-matrix",{originalApi:a=>a["source-commit-"+R.policy("keyword-matrix").config.actual_checkout_commit].tree.sha="0".repeat(40)}).args,"source commit/tree original product");
  reject("original required failed step cannot be made green",()=>fixture("typed-native6",{originalApi:a=>a["original-job"].steps[2].conclusion="success"}).args,"original step outcome");
  reject("original upload must actually succeed",()=>fixture("keyword-matrix",{originalApi:a=>a["original-job"].steps[2].conclusion="failure"}).args,"original step outcome");
  reject("duplicate original required step",()=>fixture("keyword-matrix",{originalApi:a=>a["original-job"].steps.push(a["original-job"].steps[0])}).args,"unique original step");
  reject("duplicate JSON key in original API",()=>fixture("typed-native6",{originalRaw:a=>a["original-run-attempt"]=a["original-run-attempt"].replace('"conclusion": "failure"','"conclusion": "success", "conclusion": "failure"')}).args,"duplicate JSON key");
  reject("result cannot infer unobserved native checkout",()=>{const f=N();f.result.observed_actual_checkout_from_prior_log=f.config.published_source_commit;return f.render();},"fixed result/API field observed_actual_checkout");
  reject("result raw step copied incorrectly",()=>{const f=N();f.result.original_required_steps[0]={...f.result.original_required_steps[0],number:999};return f.render();},"original raw API step/result join");
  reject("result source identities incomplete",()=>{const f=N();f.result.source_commits={};return f.render();},"exact source commit records");
  reject("missing final terminal",()=>changeLog(N(),s=>s.split("\n").filter(l=>!l.startsWith("HIA_FAILED_ORIGINAL_READBACK_TERMINAL ")).join("\n")),"complete original frames and both final records");
  reject("missing result",()=>changeLog(N(),s=>s.split("\n").filter(l=>!l.startsWith("HIA_FAILED_ORIGINAL_READBACK_RESULT ")).join("\n")),"unique terminal after result");
  reject("missing original END",()=>changeLog(N(),s=>s.replace(/^HIA_ORIGINAL_BYTES_END .*\n/m,"")),"unique ordered fixed frame path");
  reject("duplicate original BEGIN",()=>changeLog(N(),s=>s.replace(/^(HIA_ORIGINAL_BYTES_BEGIN .*)$/m,"$1\n$1")),"unique ordered fixed frame path");
  reject("overlap next offset",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_CHUNK",v=>v.offset=1),"exact next offset");
  reject("short nonfinal chunk",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_CHUNK",v=>v.bytes--),"exact chunk size");
  reject("noncanonical base64 alphabet",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_CHUNK",v=>v.base64="!"+v.base64.slice(1)),"BASE64_ALPHABET_OR_PADDING");
  reject("full raw bytes differ from BEGIN hash",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_CHUNK",v=>{
    const bytes=codec.from64(v.base64,v.bytes);bytes[0]^=1;v.base64=codec.to64(bytes);
  }),"full original bytes/SHA/Git blob");
  reject("END identity differs",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_END",v=>v.sha256="0".repeat(64)),"unchanged END header");
  reject("unknown original frame path",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_BEGIN",v=>v.reader_path="unapproved.bin"),"unique ordered fixed frame path");
  reject("extra selected header field",()=>changeLine(N(),"HIA_ORIGINAL_BYTES_BEGIN",v=>v.extra=true),"exact keys selected original header");
  reject("two line-leading BOMs rejected",()=>changeLog(N(),s=>s.replace("HIA_ORIGINAL_BYTES_BEGIN ","\uFEFF\uFEFFHIA_ORIGINAL_BYTES_BEGIN ")),"malformed reserved marker");
  reject("reserved marker with malformed timestamp rejected",()=>changeLog(N(),s=>s.replace("HIA_ORIGINAL_BYTES_BEGIN ","not-a-timestamp HIA_ORIGINAL_BYTES_BEGIN ")),"malformed reserved marker");
  reject("unknown reserved frame marker",()=>changeLog(N(),s=>s.replace("HIA_ORIGINAL_BYTES_BEGIN ","HIA_ORIGINAL_BYTES_UNKNOWN ")),"unexpected reserved marker");
  reject("mixed reserved result schema",()=>{const f=N();f.result.schema="hepta.audit.helper-readback.v1";return f.render();},"exact carrier schemas");
  reject("duplicate result",()=>changeLog(N(),s=>s.replace(/^(HIA_FAILED_ORIGINAL_READBACK_RESULT .*)$/m,"$1\n$1")),"unique result");
  reject("bytes after terminal",()=>changeLog(N(),s=>s+s.match(/^HIA_ORIGINAL_BYTES_BEGIN .*$/m)[0]+"\n"),"no original bytes after");
  reject("duplicate protocol key",()=>changeLog(N(),s=>s.replace('"offset":0','"offset":1,"offset":0')),"duplicate JSON key");
  reject("extra result field rejected",()=>{const f=N();f.result.unrecognized_qualification=true;return f.render();},"exact keys complete result");
  reject("stale transport error cannot coexist with COMPLETE",()=>{const f=N();f.result.error_type="TimeoutError";return f.render();},"exact keys complete result");
  reject("raw selection aggregate exceeds fixed512KiB",()=>fixture("typed-native6",{bodies:b=>{
    b.clear();for(const i of [0,1,2,3,4])b.set(i,new Uint8Array(131072));
  }}).args,"declared raw aggregate");
  reject("single raw selection exceeds its128KiB",()=>fixture("typed-native6",{bodies:b=>b.set(0,new Uint8Array(131073))}).args,"exact raw member header");
  reject("required keyword original missing",()=>fixture("keyword-matrix",{bodies:b=>b.delete(0)}).args,"only optional original may be absent");
  reject("all diagnostics empty rejects recovery acceptance",()=>fixture("typed-native6",{bodies:b=>{
    b.clear();b.set(0,new Uint8Array());
  }}).args,"required diagnostic original preserved");
  reject("result row presence differs from frame",()=>{const f=N();f.result.members[0]={member:f.config.members[0].member,mode:"raw",required:false,present:false,bytes_returned:false};return f.render();},"selected directory presence");
  reject("selected directory size mismatch",()=>{const f=N();f.result.selected_directory_entries[0].declared_bytes++;return f.render();},"selected directory/member binding");
  reject("CRC must match raw despite mutually consistent reported CRCs",()=>{const f=N();f.rows[0].zip_crc32=(f.rows[0].zip_crc32+1)>>>0;f.result.selected_directory_entries[0].crc32=f.rows[0].zip_crc32;return f.render();},"independent returned member CRC");
  reject("hash-only member may not claim raw bytes",()=>{const f=K();f.rows[9].bytes_returned=true;return f.render();},"hash-only original has no framed byte claim");
  reject("hash-only member has no reader path",()=>{const f=K();f.rows[9].reader_copy="originals/0009.bin";return f.render();},"exact keys present original member");
  reject("invented hash-only frame rejected",()=>changeLog(K(),s=>s.replace("HIA_ORIGINAL_BYTES_BEGIN ","HIA_ORIGINAL_BYTES_BEGIN ").replace('"reader_path":"originals/0000.bin"','"reader_path":"originals/0009.bin"')),"unique ordered fixed frame path");
  reject("central descriptor is not inline bytes",()=>{const f=N();f.result.central_directory_observation.framed_inline=true;return f.render();},"unframed central observation boundary");
  reject("central denominator not inferred",()=>{const f=N();f.result.archive_member_count++;return f.render();},"unframed central observation boundary");
  reject("central complete CRC claim forbidden",()=>{const f=N();f.result.central_directory_observation.whole_archive_CRC_verified=true;return f.render();},"unframed central observation boundary");
  reject("root list duplicate rejected",()=>{const f=N();f.result.observed_archive_roots.push(f.result.observed_archive_roots[0]);return f.render();},"bounded reported archive roots");
  reject("raw plus APIs tally mismatch",()=>{const f=N();f.result.selected_raw_bytes++;return f.render();},"selected raw original count");
  reject("HTTP raw body digest mismatch",()=>{const f=N();f.result.http[0].sha256="0".repeat(64);return f.render();},"exact original API HTTP/raw-body binding");
  reject("HTTP original endpoint mismatch",()=>{const f=N();f.result.http[0].api_path="/repos/other/project/actions/runs/1";return f.render();},"exact original API HTTP/raw-body binding");
  reject("HTTP retry claim rejected",()=>{const f=N();f.result.http[0].retry_count=1;return f.render();},"exact original API HTTP/raw-body binding");
  reject("HTTP request order fixed",()=>{const f=N();[f.result.http[0],f.result.http[1]]=[f.result.http[1],f.result.http[0]];return f.render();},"exact original API HTTP/raw-body binding");
  reject("different storage host rejected",()=>{const f=N();f.result.http.at(-1).storage_host="example.org";return f.render();},"fixed original ZIP reported download");
  reject("bearer token cannot be forwarded",()=>{const f=N();f.result.http.at(-1).authorization_forwarded=true;return f.render();},"fixed original ZIP reported download");
  reject("download digest fixed",()=>{const f=N();f.result.http.at(-1).downloaded_sha256="0".repeat(64);return f.render();},"fixed original ZIP reported download");
  reject("signed URL extra field rejected",()=>{const f=N();f.result.http.at(-1).signed_url="https://example.org";return f.render();},"exact keys original ZIP HTTP");
  reject("late result sample",()=>{const f=N();f.result.seconds=180;return f.render();},"final timing");
  reject("late terminal sample",()=>{const f=N();f.terminal.seconds=180;return f.render();},"final timing");
  reject("terminal cannot predate result",()=>{const f=N();f.terminal.seconds=1;return f.render();},"final timing");
  reject("COMPLETE result with incomplete terminal",()=>{const f=N();f.terminal.status="INCOMPLETE";return f.render();},"both final samples complete");
  reject("transport deadline false",()=>{const f=N();f.result.transport_deadline_met=false;return f.render();},"final timing");
  reject("framing elapsed not included",()=>{const f=N();f.result.elapsed_includes_all_original_byte_framing=false;return f.render();},"final timing");
  reject("original qualification PASS promotion forbidden",()=>{const f=N();f.result.qualification_pass=true;return f.render();},"false scope field qualification_pass");
  reject("original API success does not authorize new native",()=>{const f=N();f.result.new_native=1;return f.render();},"zero execution/mutation new_native");
  reject("whole ZIP CRC promotion forbidden",()=>{const f=N();f.result.whole_archive_CRC_claimed=true;return f.render();},"false scope field whole_archive_CRC_claimed");
  reject("original log falsely full-read forbidden",()=>{const f=N();f.result.original_log_full_read=true;return f.render();},"false scope field original_log_full_read");
  reject("full lifecycle acceptance forbidden",()=>{const f=N();f.result.full_Source32_or_cold_or_Native6_acceptance=true;return f.render();},"false scope field full_Source32");
  reject("raw hash-only promotion forbidden",()=>{const f=K();f.result.bytes_of_hash_only_members_returned=true;return f.render();},"false scope field bytes_of_hash_only");
  reject("wrong fixed limits cannot enlarge output",()=>{const f=N();f.result.maximum_framed_raw_bytes++;return f.render();},"unchanged transport limits");
  reject("reader commit field mismatch",()=>{const f=N();f.result.reader_commit="0".repeat(40);return f.render();},"actual carrier fields");
  reject("reader run field mismatch",()=>{const f=N();f.result.reader_run_id="900000000002";return f.render();},"actual carrier fields");
  reject("reader attempt field mismatch",()=>{const f=N();f.result.reader_run_attempt="2";return f.render();},"actual carrier fields");
  return {schema:"hepta.audit.failed-original-reader-synthetic-controls.v1",
    synthetic_only:true,original_log_reads:0,original_artifact_reads:0,qualification_runs:0,
    carrier_source_unchanged:true,controls:results.length,passed:results.filter(r=>r.pass).length,
    accepted_fixtures:results.filter(r=>r.expected==="accept-scoped-readback-only").length,
    rejected_fixtures:results.filter(r=>r.expected==="reject").length,results};
}
