"use strict";
// Restricted straight-line f107 with explicit contracts for the lower emission helpers.
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");

function emit107(source){
 const need=(ok,msg)=>{if(!ok)throw Error(msg)};
 const output=[],env=new Map([['v0','out'],['v1','work']]),work=new Map();
 const write=(at,v,n)=>{need(Number.isInteger(at)&&at>=0&&at<=output.length,"position");v=BigInt(v);for(let i=0;i<n;++i){output[at+i]=Number(v&255n);v>>=8n}};
 const emit=(v,n)=>write(output.length,v,n);
 const branch=(condition)=>{
   if(condition===0n)emit(233,1);else {emit(15,1);emit(condition,1);}
   const i=output.length;emit(0,4);return BigInt(i);
 };
 const target=(at,dest)=>write(Number(at),BigInt(dest)-at-4n,4);
 let ops=0;
 for(const line of source.split("\n").slice(2,-2)){
  const record=/^  (v\d+):u64 = (const|call)\(([^)]*)\) \{"(value|function)":("f\d+"|\d+)\}$/.exec(line);
  need(record,"syntax "+line); const [,id,kind,inputs,key,term]=record;
  need(!env.has(id),"duplicate "+id);
  const values=inputs?inputs.split(",").map(x=>{need(env.has(x),"unbound "+x);return env.get(x)}):[];
  const [a,b,c,d]=values;
  let value=0n;
  if(kind==="const"){need(key==="value"&&!values.length,"literal");value=BigInt(term)}
  else{
    need(key==="function","call");
    if(term==='"f36"'){need(a==="work"&&values.length===3,"put");work.set(Number(b),c)}
    else if(term==='"f39"'||term==='"f37"'){
      need(a==="work"&&values.length===2,"get");value=b===56n?BigInt(output.length):work.get(Number(b));
      need(typeof value==="bigint","initialized"); 
    }else{
      need(a==="out"&&b==="work","buffers");
      switch(term){
       case '"f45"':need(values.length===4&&d>=1n&&d<=8n,"emit literal");emit(c,Number(d));break;
       case '"f24"':need(values.length===3,"emit4");emit(c,4);break;
       case '"f70"':need(values.length===3,"branch");value=branch(c);break;
       case '"f71"':need(values.length===3,"patch");target(c,output.length);break;
       case '"f108"':need(values.length===4,"backedge");target(branch(c),d);break;
       default:throw Error(term);
      }
    }
  }
  env.set(id,value);ops++;
 }
 need(work.get(448)===BigInt(output.length),"end");target(work.get(440),work.get(448));
 return {ops,body:output.length,after:Number(work.get(440))+4,bytes:Uint8Array.from(output)};
}

function replay(read,sha){
 const need=(ok,msg)=>{if(!ok)throw Error(msg)};
 const bootstrap=read("../../examples/hia_bootstrap/selfhost.hepta");
 const selected=bootstrap.split(/\n(?=fn )/).filter(f=>f.startsWith("fn f107("));
 need(selected.length===1,"one f107");
 const before=selected[0];
 need(sha(before)==="1f4668a2fa43e8d3decd1f2b221a6bba868f27eea310c73b5d1b87b371ebbfc1","old identity");
 const edits=read("retry.inc");
 need(sha(edits)==="8ee1fa3cdeaef1865d881e597a42ce9076a3edc6aeabcdc1472ee9ef53bc0115","edits");
 let rest=edits,after="",at=0,count=0;
 while(rest.length){
   const m=/^(\d+) (\d+) (\d+)\n/.exec(rest);
   need(m&&count<4,"fixed operation");
   const start=Number(m[1])-394906,end=Number(m[2])-394906,n=Number(m[3]);
   rest=rest.slice(m[0].length);
   need(at<=start&&start<=end&&end<=before.length&&n<=rest.length,"write bounds");
   after+=before.slice(at,start)+rest.slice(0,n);
   rest=rest.slice(n);at=end;count++;
 }
 after+=before.slice(at);
 need(count===4&&sha(after)==="cc01b0eb5830ae9ba9433f0176ae8788fa441a3a04d982e082a8dab24011ef37","new identity");
 const a=emit107(before),b=emit107(after);
 need(a.body===542&&b.body===560&&a.after===394&&b.after===403,"layout");
 const describe=(f,r)=>({source:sha(f),bytes:f.length,ops:r.ops,body:r.body,after:r.after,template:sha(r.bytes)});
 const view=new DataView(b.bytes.buffer);
 const step=(p,remaining,result)=>{
   const [init,cmp,target]=p;
   need(view.getUint8(init)===189&&view.getUint32(init+1,true)===8&&init+5===target,"MOV EBP,8");
   need(view.getUint32(cmp,true)===0xfcf88348,"CMP RAX,-4");
   need(view.getUint16(cmp+4,true)===0x0875&&view.getUint16(cmp+6,true)===0xcdff,"JNE and DEC");
   need(view.getUint16(cmp+8,true)===0x890f&&cmp+14+view.getInt32(cmp+10,true)===target,"JNS rel32");
   if(result!==view.getInt8(cmp+3))return [false,remaining];
   const next=(remaining-1)|0;
   return [next>=0,next];
 };
 const expected=(n,r)=>r===-4?(n===0?"error":"retry"):r<0?"error":"progress";
 const runs=[];
 for(const [mode,p] of [["read",[292,315,297]],["write",[443,475,448]]]){
    let steps=0,shortRuns=0,checks=0;
    for(let n=0;n<=8;n++)for(let r=-4095;r<=1048577;r++){
       const [retry,next]=step(p,n,r);
       const outcome=retry?"retry":r<0?"error":"progress";
       need(outcome===expected(n,r),"retry decision");
       need(retry?next===n-1:(r===-4||next===n),"progress preserves allowance");
       steps++;
    }
    // Positive transfers between interruptions never replenish the allowance.
    for(let mask=0;mask<256;mask++){
       let n=8;
       for(let j=0;j<9;j++){
         if(mask>>j&1){
           const [retry,next]=step(p,n,1);
           need(!retry&&next===n,"short transfer");
           shortRuns++;
         }
         const [retry,next]=step(p,n,-4);
         need(retry===(j<8),"phase limit");
         n=next;checks++;
       }
    }
    runs.push({mode,steps,shortRuns,interruptions:checks});
 }
 return {schema:"hepta.hia.retry-v8.v1",old:describe(before,a),current:describe(after,b),
         edits:sha(edits),runs,scope:"two retry gates, other syscall outcomes pass through",machine_code_executed:false}
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
console.log(JSON.stringify(replay(read,sha)));
