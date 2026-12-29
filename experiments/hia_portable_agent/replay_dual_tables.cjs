"use strict";
// Independent expected stdout for the two fixed input tables. No target execution.
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");
function replay(read,sha) {
 const need=(b,x)=>{if(!b)throw Error(x)};
 function document(name,hash){
   const source=read(name);
   need(sha(source)===hash,"unexpected "+name);
   return JSON.parse(source);
 }
 const rows=document("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d").records;
 const x=document("standalone-x86-v8.json","4451f9ad1b770255541ec77d43caf82cf130fbbefccc8fe50e5688b477b8d1e8");
 const a=document("standalone-arm-v8.json","446cc6002dc8b156fad41c1ad861c9d87a66e3a42f16f136069ee1dce978d3a9");
 const digest=values=>sha(JSON.stringify(values));
 const le=n=>Array.from({length:8},(_,i)=>Number((n>>BigInt(i*8))&255n).toString(16).padStart(2,"0")).join("");

 // Reconstruct both tables as unsigned 64-bit little-endian words.
 const primary=new Uint8Array(32768*48),edge=new Uint8Array(primary.length);
 const t=new DataView(primary.buffer),u=new DataView(edge.buffer);
 const mask=(1n<<64n)-1n;
 const limits=[0n,1n,(1n<<31n)-1n,1n<<31n,(1n<<32n)-1n,1n<<32n,
               (1n<<63n)-1n,1n<<63n,mask];
 let r=0xa6c24795a4719d3en;
 for(let i=0;i<32768;i++){
   for(let j=0;j<6;j++){
     r^=(r<<13n)&mask;
     r^=r>>7n;
     r^=(r<<17n)&mask;
     t.setBigUint64(i*48+j*8,r,true);
     u.setBigUint64(i*48+j*8,limits[(i+Math.floor(i/17)+2*j)%limits.length],true);
   }
 }
 const tables=[sha(primary),sha(edge)];
 need(tables[0]===x.input_table&&tables[0]===a.input_table&&
      tables[1]==="072f6aa4b084a3a87281724e5808f08a895c91be9d36cde824a22d4635ae8363","fixed tables");

 // Fold each operand separately. Narrow at each operation, including
 // unsigned subtraction. Consume only bytes used by the declared width.
 function reference(table,p,w,chain){
   const mod=(1n<<BigInt(w))-1n;
   const load=w===32?pos=>BigInt(table.getUint32(pos,true)):pos=>table.getBigUint64(pos,true);
   let state=chain?0x12345678n:0n;
   for(let at=0;at<table.byteLength;at+=48){
     let value=load(at);
     if(chain)value^=state;
     for(let k=1;k<p.length;k+=2){
       const rhs=load(at+4*(k+1));
       value=(p[k]==="+"?value+rhs:value-rhs)&mod;
     }
     state=chain?value:(state+value)&mod;
   }
   return state;
 }
 const paired=[],outputs=[],edgeDecimal=[],contexts=new Set();
 need(x.ledger.length===248&&a.ledger.length===248&&rows.length===496,"plan inventory");
 for(let j=0;j<248;j++){
   const [i,hash,answer]=x.ledger[j],[k,other,want]=a.ledger[j];
   const [p,w,m,s]=rows[i];
   need(i===k&&i>>1===j&&i%2===s&&answer===want,"paired indices");
   const ordinary=reference(t,p,w,m),boundary=reference(u,p,w,m);
   need(ordinary.toString()===answer,"ordinary result");
   paired.push([i,hash,other,answer]);
   edgeDecimal.push([i,boundary.toString()]);
   outputs.push([i,le(ordinary),le(boundary)]);
   contexts.add([w,m,p.length].join(":"));
 }
 need(contexts.size===20&&digest(paired)===x.paired_images_and_answers&&
      digest(edgeDecimal)==="1f84f9f8db66499a569ab4378ade0ca6bf4fe17252a322bf417e4adc44bb7f9d",
      "paired artifact or boundary mismatch");
 return {schema:"hepta.hia.linux-loop-pair-answers.v1",input_tables:tables,
         ordered_pair_sha256:digest(paired),edge_results_sha256:digest(edgeDecimal),
         ordered_output_pairs_sha256:digest(outputs),pairs:outputs.length,contexts:contexts.size,
         evaluations:2*outputs.length,rows_per_evaluation:32768,executed_target_files:false};
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
const report=replay(read,sha);
if(process.argv.length>3)throw Error("usage: node replay_dual_tables.cjs [dual-native.json]");
if(process.argv.length===3){
 const result=JSON.parse(fs.readFileSync(process.argv[2],"utf8"));
 const exec=result.execution;
 if(result.schema!=="hepta.hia.linux-loop-pair-trial.v1"||
    result.pairs!==report.pairs||result.programs!==2*report.pairs||
    result.ordered_pair_sha256!==report.ordered_pair_sha256||
    result.edge_results_sha256!==report.edge_results_sha256||
    JSON.stringify(result.input_tables)!==JSON.stringify(report.input_tables)||
    !exec||exec.full_io!==true||exec.matching_valid_table_pairs!==report.evaluations||
    exec.matching_invalid_length_pairs!==6*report.pairs||exec.total_runs!==16*report.pairs||
    exec.per_target_rows!==report.evaluations*report.rows_per_evaluation||
    exec.ordered_output_pairs_sha256!==report.ordered_output_pairs_sha256)
   throw Error("full paired execution report disagrees with reference");
}
console.log(JSON.stringify(report));
