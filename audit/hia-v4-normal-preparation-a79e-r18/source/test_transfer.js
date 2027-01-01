const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const { transferStep } = require("./TRANSFER.js");
const sha = b => crypto.createHash("sha256").update(b).digest("hex");
const results = [];
function fixture(bytes) {
  let saved = null, output = null;
  const retained = [], writes = [], chunks = new Map();
  const plan = { schema:"hepta.audit.v4-create-only-file-transfer.v1", ready:true,
    source:{host:"ai395",path:"/fixture/export/objects.pack"},
    destination:{host:"pocket4",root:"/fixture/incoming",path:"/fixture/incoming/objects.pack"},
    bytes:bytes.length,sha256:sha(bytes),upload_id:"inert-fixture-upload-only" };
  const api = {
    sha256:sha,decode:s=>Buffer.from(s,"base64"),value:x=>x.structuredContent,
    checkpoint:async s=>{saved=structuredClone(s);},
    retain:async r=>{const b=Buffer.from(JSON.stringify(r));retained.push(b);return {path:"inert/"+retained.length,bytes:b.length,sha256:sha(b)};},
    file_info:async r=>({structuredContent:{size:(r.host==="ai395"?bytes:output).length,sha256:sha(r.host==="ai395"?bytes:output),version:"inert-v1"}}),
    binary_read:async r=>{const b=bytes.subarray(r.offset,Math.min(bytes.length,r.offset+r.limit));return {structuredContent:{size:bytes.length,version:"inert-v1",data_base64:b.toString("base64"),chunk_sha256:sha(b),next_offset:r.offset+b.length,eof:r.offset+b.length===bytes.length}};},
    binary_upload:async r=>{writes.push(structuredClone(r));assert.equal(r.expected_version,"absent");assert.equal(r.upload_id,plan.upload_id);
      if(r.action==="chunk"){const b=Buffer.from(r.data_base64,"base64");if(chunks.has(r.offset))assert.deepEqual(chunks.get(r.offset),b);chunks.set(r.offset,b);}
      else{output=Buffer.concat([...chunks].sort((a,b)=>a[0]-b[0]).map(x=>x[1]));assert.equal(output.length,plan.bytes);assert.equal(sha(output),plan.sha256);}
      return {structuredContent:{accepted:true}};}
  };
  return {plan,api,writes,retained,get state(){return saved;},get output(){return output;}};
}
async function test(name,fn){try{await fn();results.push({name,status:"PASS"});}catch(e){results.push({name,status:"FAIL",error:String(e)});throw e;}}
(async()=>{
  await test("three_chunks_commit_full_pin",async()=>{const f=fixture(Buffer.alloc(140001,17));let s=null;for(let i=0;i<4;i++)s=await transferStep(f.plan,s,f.api);assert.equal(s.complete,true);assert.equal(f.output.length,140001);assert.ok(JSON.stringify(s).length<10000);});
  await test("zero_bytes_stages_then_commits",async()=>{const f=fixture(Buffer.alloc(0));let s=await transferStep(f.plan,null,f.api);assert.equal(s.staged,true);s=await transferStep(f.plan,s,f.api);assert.equal(s.complete,true);});
  await test("unbound_does_not_write",async()=>{const f=fixture(Buffer.from("a"));f.plan.ready=false;await assert.rejects(()=>transferStep(f.plan,null,f.api),/unbound/);assert.equal(f.writes.length,0);});
  await test("destination_escape_does_not_write",async()=>{const f=fixture(Buffer.from("a"));f.plan.destination.path="/fixture/incoming/../other";await assert.rejects(()=>transferStep(f.plan,null,f.api),/closed/);assert.equal(f.writes.length,0);});
  await test("bad_chunk_digest_does_not_write",async()=>{const f=fixture(Buffer.from("a"));const old=f.api.binary_read;f.api.binary_read=async r=>{const x=await old(r);x.structuredContent.chunk_sha256="0".repeat(64);return x;};await assert.rejects(()=>transferStep(f.plan,null,f.api),/chunk differs/);assert.equal(f.writes.length,0);});
  await test("source_version_change_does_not_write",async()=>{const f=fixture(Buffer.from("a"));const old=f.api.binary_read;f.api.binary_read=async r=>{const x=await old(r);x.structuredContent.version="other";return x;};await assert.rejects(()=>transferStep(f.plan,null,f.api),/chunk differs/);assert.equal(f.writes.length,0);});
  await test("unknown_upload_requires_exact_reconciliation",async()=>{const f=fixture(Buffer.from("a"));const old=f.api.binary_upload;f.api.binary_upload=async r=>{await old(r);throw Error("unknown synthetic response");};await assert.rejects(()=>transferStep(f.plan,null,f.api),/unknown synthetic/);const pending=structuredClone(f.state.pending);f.api.binary_upload=old;await assert.rejects(()=>transferStep(f.plan,f.state,f.api),/unknown/);const s=await transferStep(f.plan,f.state,f.api,true);assert.equal(s.offset,1);assert.deepEqual(f.writes[0],pending);assert.deepEqual(f.writes[1],pending);});
  await test("changed_upload_identity_refuses",async()=>{const f=fixture(Buffer.from("a"));const s=await transferStep(f.plan,null,f.api);f.plan.upload_id="other-inert-upload";await assert.rejects(()=>transferStep(f.plan,s,f.api),/same upload/);});
  await test("complete_commit_recheck_is_read_only",async()=>{const f=fixture(Buffer.from("a"));let s=await transferStep(f.plan,null,f.api);s=await transferStep(f.plan,s,f.api);const n=f.writes.length;s=await transferStep(f.plan,s,f.api);assert.equal(f.writes.length,n);assert.equal(s.complete,true);});
  await test("actual_destination_whole_hash_required",async()=>{const f=fixture(Buffer.from("a"));let s=await transferStep(f.plan,null,f.api);const old=f.api.file_info;f.api.file_info=async r=>{const x=await old(r);if(r.host==="pocket4")x.structuredContent.sha256="0".repeat(64);return x;};await assert.rejects(()=>transferStep(f.plan,s,f.api),/complete transfer/);assert.equal(f.state.complete,false);assert.equal(f.state.pending.action,"commit");});
  fs.writeFileSync(__dirname+"/TRANSFER_TEST_REPORT.json",JSON.stringify({schema:"hepta.audit.v4.transfer-parser-controls.v1",actual_node:process.version,scope:"synthetic transport API fixtures; zero H calls",product_executions:0,results},null,2)+"\n",{flag:"wx"});
  console.log(JSON.stringify({status:"PASS_SYNTHETIC_TRANSFER_CONTROLS_ONLY",tests:results.length,h_calls:0}));
})().catch(e=>{console.error(e);process.exitCode=1;});
