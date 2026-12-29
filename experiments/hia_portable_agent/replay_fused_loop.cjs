"use strict";
// Resource tracking for the reviewed HIA fragments. No machine code is loaded.
const path=require("node:path");
const fs=require("node:fs");
const crypto=require("node:crypto");

function fusedReplay(read,sha){
"use strict";
// Interpreter for the fixed composed pipeline and its three stages. This implements
// the forms those programs use. It is not the HIA type or ownership checker.
function compileLimited(text) {
  const need=(ok,key)=>{if(!ok)throw Error(key)};
  const words=(s)=>s ? s.split(",").map(p=>p.split(":")[0]) : [];
  const readCall=(s)=>{let m=/^([\w.]+)\(([\w,]*)\)$/.exec(s);need(m,s);return [m[1],words(m[2])]};
  const lines=text.trimEnd().split("\n");
  need(lines.shift()==="hia-asm.v2 hepta.hia.program.v9 selfhost_exec","program");
  const functions=new Map(), bits={u8:8,u32:32,u64:64,usize:64};
  let fn,block,entry;
  for(let line of lines){
    line=line.trim();if(!line)continue;
    let m;
    if((m=/^fn (\w+)\(([\w:,]*)\) -> \((u32|u64|usize|bool)\) effects\(([\w,]*)\) entry\((\w+)\)$/.exec(line))){
      need(!fn&&!functions.has(m[1]),line);
      fn={name:m[1],params:words(m[2]),start:m[5],blocks:new Map()};
      functions.set(m[1],fn);entry??=m[1];continue;
    }
    if(line==="end"){need(fn&&block?.term,line);fn=null;block=null;continue}
    if((m=/^block (\w+)\(([\w,:*]*)\)$/.exec(line))){
      need(fn&&!fn.blocks.has(m[1])&&(!block||block.term),line);
      block={params:m[2]==="*"?fn.params:words(m[2]),ops:[],term:null};fn.blocks.set(m[1],block);continue
    }
    need(fn&&block&&!block.term,line);
    if(line.startsWith("branch ")){let [,test,a,b]=line.split(" ");block.term={test,yes:readCall(a),no:readCall(b)};continue}
    if(line.startsWith("jump ")){block.term={yes:readCall(line.slice(5))};continue}
    if((m=/^ret\((\w+)\)$/.exec(line))){block.term={result:m[1]};continue}
    if((m=/^(\w+):buffer,(\w+):bool = buffer\.try_new\((\w+)\)$/.exec(line))){
      block.ops.push({name:m[1],ok:m[2],args:[m[3]],key:"allocate"});continue
    }
    m=/^(\w+)(?::(\w+))? = (.*)$/.exec(line);need(m,line);
    const [,name,type,rhs]=m;
    if(rhs.startsWith("const ")) {
      const literal=rhs.slice(6);
      need(type==="bool" ? /^(true|false)$/.test(literal) : /^[0-9]+$/.test(literal),"literal");
      const constant=type==="bool" ? literal==="true" : BigInt(literal);
      block.ops.push({name,type,key:"const",constant,args:[]});
    }
    else{
      const call=rhs.startsWith("call ");
      const [key,args]=readCall((call?rhs.slice(5):rhs).replace(/ \{"mode":"wrap"\}$/,""));
      block.ops.push({name,type,key,args,call})
    }
  }
  need(!fn&&entry,"entry");
  return function run(input,limit=16384,fail=0){
    let fuel=2000000;
    // Fresh disjoint regions. No endpoint, external call, executable memory
    // or OS-owned device is available to the programs.
    const src=Uint8Array.from(input),out=new Uint8Array(limit),work=new Uint8Array(limit);
    let allocations=0,peak=0,live=0,started=0,ended=0;
    const owners=new Set(),borrowed=new Map(),suspended=new Set(),expired=new Set();
    const section=(buf,off,len,write=false)=>{
      need(!expired.has(buf)&&!suspended.has(buf)&&(!write||!borrowed.has(buf)||borrowed.get(buf).write),
           "active loan and write permission");
      need(buf instanceof Uint8Array&&(!write||buf!==src)&&typeof off==="bigint"&&typeof len==="bigint"&&off>=0n&&len>=0n&&off+len<=BigInt(buf.length),"bounded buffer");
      return Number(off);
    };
    function apply(id,vals,depth){
      need(depth<40&&functions.has(id),"function");
      const f=functions.get(id);let key=f.start;
      for(;;){
        need(--fuel>0,"fuel");
        const b=f.blocks.get(key);
        need(b&&b.params.length===vals.length,"args "+key);
        // Only explicit block arguments survive a control transfer.
        const env=Object.create(null);
        b.params.forEach((p,i)=>env[p]=vals[i]);
        const val=(n)=>{need(env[n]!==undefined,n);return env[n]};
        for(const op of b.ops){
          const p=op.args.map(val),[a,v,c,d,e]=p;
          let value;
          if(op.key==="allocate"){
            need(a<=1024n,"allocation budget");
            const ok=++allocations!==fail;
            const owned=new Uint8Array(ok?Number(a):0);
            owners.add(owned);live+=owned.length;peak=Math.max(live,peak);
            env[op.name]=owned;env[op.ok]=ok;continue
          }
          if(op.call)value=apply(op.key,p,depth+1);
          else switch(op.key){
            case "borrow.read":
            case "borrow.mut":{
              const wr=op.key==="borrow.mut";
              need((a===work||owners.has(a))&&!suspended.has(a)&&!expired.has(a),"borrowable root");
              const view=a.subarray(0);
              borrowed.set(view,{root:a,write:wr});suspended.add(a);started++;
              env[op.name]=view;continue
            }
            case "loan.end":{
              need(borrowed.has(a),"live loan");
              suspended.delete(borrowed.get(a).root);
              borrowed.delete(a);expired.add(a);ended++;break
            }
            case "owner.drop":{
              need(owners.has(a)&&!suspended.has(a),"free owner");
              owners.delete(a);expired.add(a);live-=a.length;break
            }
            case "const":value=op.constant;break;
            case "buffer.len":value=BigInt(a.length);break;
            case "buffer.load":value=BigInt(a[section(a,v,1n)]);break;
            case "buffer.load.u64.le":value=new DataView(a.buffer).getBigUint64(section(a,v,8n),true);break;
            case "buffer.store":a[section(a,v,1n,true)]=Number(c);break;
            case "buffer.store.u64.le":new DataView(a.buffer).setBigUint64(section(a,v,8n,true),c,true);break;
            case "buffer.fill_range":a.fill(Number(d),section(a,v,c,true),Number(v+c));break;
            case "buffer.copy_range":need(a.buffer!==v.buffer,"disjoint copy");a.set(v.slice(section(v,d,e),Number(d+e)),section(a,c,e,true));break;
            case "bit.and":value=a&v;break;
            case "bit.or":value=a|v;break;
            case "bool.and":value=a&&v;break;
            case "bool.or":value=a||v;break;
            case "bool.not":value=!a;break;
            case "compare.lt":value=a<v;break;
            case "compare.gt":value=a>v;break;
            case "compare.le":value=a<=v;break;
            case "compare.ge":value=a>=v;break;
            case "compare.eq":value=a===v;break;
            case "compare.ne":value=a!==v;break;
            case "int.cast":value=BigInt(a);break;
            case "int.add.wrap":value=a+v;break;
            case "int.sub.wrap":value=a-v;break;
            case "int.mul.wrap":value=a*v;break;
            case "int.shr.checked":need(v<BigInt(bits[op.type]),"shift");value=a>>v;break;
            case "int.shl.checked":need(v<BigInt(bits[op.type]),"shift");value=a<<v;break;
            case "select":value=a?v:c;break;
            default:throw Error(op.key)
          }
          if(op.name!=="_"){
            need(op.type==="bool"?typeof value==="boolean":typeof value==="bigint","result type");
            need(env[op.name]===undefined,"definition "+op.name);
            env[op.name]=op.type==="bool"?value:BigInt.asUintN(bits[op.type],value);
          }else need(value===undefined,"ignored output");
        }
        if(b.term.result)return val(b.term.result);
        const [next,args]=(!b.term.test||val(b.term.test))?b.term.yes:b.term.no;
        key=next;vals=args.map(val);
      }
    }
    const count=Number(apply(entry,[src,out,work],0));
    need(!live&&!owners.size&&!borrowed.size&&!suspended.size&&started===ended,"balanced local state");
    const accounting={allocations,peak,started,ended};
    if(count>limit){
      need(count===4294967294||count===4294967295,"result extent");
      return {count,output:null,accounting};
    }
    return {count,accounting,output:out.slice(0,count)};
  }
}

function compose(read){
 let result=read("loop_entry.hia.inc").trimEnd();
 for(const [p,name] of [["sel","recommend_loop.hepta"],["emit","fold_loop.hepta"],["link","../hia_multi_leaf/native/link.hepta"]]){
  let lines=read(name).trimEnd().split("\n");
  if(lines.shift()!=="hia-asm.v2 hepta.hia.program.v9 selfhost_exec")throw Error("header")
  result+="\n"+lines.join("\n").replace(/^fn (\w+)\(/gm,"fn "+p+"_$1(").replace(/ = call (\w+)\(/g," = call "+p+"_$1(");
 }
 return result+"\n";
}

const need=(b,key)=>{if(!b)throw Error(key)};
const checked=(name,id)=>{
  const src=read(name);need(sha(src)===id,"identity: "+name);return src;
};
const ids={
  "loop_entry.hia.inc":"de04f6532e39973959c08d584b753cee8ba4d86d32b866985d49ea7f31de6942",
  "recommend_loop.hepta":"02fbbd88b8f710611ecd74f44503bea81a3201da163ade069a082842a15a57a9",
  "fold_loop.hepta":"9b6e4fc13a4fc04755ceb91a994c3e42bc970611580a7f94ad43e3b2a29738ef",
  "../hia_multi_leaf/native/link.hepta":"5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418"
};
const source=compose(name=>checked(name,ids[name]));
need(source===checked("fused_loop.hepta","8fa88262b37bb2ab9e5fc706a7d438aff65b2e488e66a5059ba477f49399521c"),"pipeline reconstruction");
const v8=JSON.parse(checked("policy-v8.json","654530920395622beac190b432b0869f74ea73a804b941d2ea9eb15558de41c8"));
const frozen=JSON.parse(checked("strategy.json",v8.policy_sha256));
const records=JSON.parse(checked("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d")).records;
const choices=new Map(frozen.selected.map(item=>[item.packet,item]));
const run=compileLimited(source);
const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};
const hex=u=>Array.from(u,b=>b.toString(16).padStart(2,"0")).join("");
const traces=[],frames=[];
let prefilled=0,short=0,long=0,over=0,small=0,maxBytes=0,ownerErrors=0,total=0,peak=0;
function rejected(q,limit=16384){
  const reply=run(q,limit);
  need(reply.count===4294967295&&reply.output===null,"rejected request");
  return reply.accounting;
}
for(let index=0;index<records.length;index++){
  const [plan,width,m,s,obj,lib,code,n]=records[index];
  const answer=packet(plan,width,m,s);
  const expected=choices.get(hex(answer));
  rejected(answer);prefilled++;
  if(!expected)continue;
  const request=answer.slice();request[2]=255;
  const result=run(request);
  const frame=result.output;
  const view=new DataView(frame.buffer,frame.byteOffset,frame.byteLength);
  const ol=Number(view.getBigUint64(8,true)),ll=Number(view.getBigUint64(16,true));
  need(String.fromCharCode(...frame.slice(0,8))==="HIALOOP1"&&
       ol>=656&&ol<=1024&&ll>=4097&&ll<=13536&&frame.length===42+ol+ll,"frame");
  const rel=frame.slice(42,42+ol),dso=frame.slice(42+ol);
  const packetHex=hex(frame.slice(24,42));
  need(packetHex===expected.packet&&sha(rel)===obj&&sha(dso)===lib&&
       sha(rel.slice(64,64+n))===code&&sha(dso.slice(4096,4096+n))===code,"products");
  need(result.accounting.allocations===2&&result.accounting.peak===ol+18&&
       result.accounting.started===6&&result.accounting.ended===6,"successful owners and loans");
  traces.push([hex(request),packetHex,index,obj,lib,code]);
  frames.push([index,frame.length,sha(frame)]);
  total+=frame.length;
  maxBytes=Math.max(maxBytes,frame.length);peak=Math.max(peak,result.accounting.peak);
  for(const at of [1,2]){
    const miss=run(request,16384,at);
    need(miss.count===4294967294&&miss.output===null&&miss.accounting.allocations===at&&
         miss.accounting.peak===18*(at-1),"simulated allocation failure");
    ownerErrors++;
  }
  need(rejected(request,16383).allocations===0,"insufficient capacity");small++;
  need(rejected(request.slice(0,17)).allocations===0,"short");short++;
  need(rejected(Uint8Array.from([...request,0])).allocations===0,"long");long++;
  for(let i=0;i<18;i++){
    const malformed=request.slice();malformed[i]^=128;
    need(rejected(malformed).allocations===1,"invalid packet allocation trace");
    over++;
  }
}
const ordered=sha(JSON.stringify(traces));
need(ordered===v8.ordered_trace_sha256&&traces.length===248&&ownerErrors===496&&prefilled===496&&
     over===4464&&short===248&&long===248&&small===248,"complete matrix");
return {schema:"hepta.hia.fused-loop-v8.v1",source:sha(source),source_bytes:source.length,
  stage_provenance:ids,reference_trace_sha256:ordered,frame_index_sha256:sha(JSON.stringify(frames)),
  frames:frames.length,total_bytes:total,max_frame_bytes:maxBytes,peak_owned_payload_bytes:peak,
  successful_allocations_per_frame:2,successful_borrows_per_frame:6,
  simulated_allocation_failures:ownerErrors,capacity_rejections:small,invalid_field_rejections:over,
  length_rejections:short+long,prefilled_rejections:prefilled,
  all_observed_returns_balanced:true,interpreter_only:true,native_payloads_executed:false};
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
console.log(JSON.stringify(fusedReplay(read,sha)));
