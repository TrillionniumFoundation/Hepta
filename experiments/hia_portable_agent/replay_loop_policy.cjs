"use strict";
// No host subprocess or machine code execution. Reads fixed local evidence only.
const path=require("node:path");
const fs=require("node:fs");
const crypto=require("node:crypto");

function policyReplay(read,sha){
 "use strict";
// Interpreter for the three pinned HIA sources below. This implements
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
  return function run(input,limit=131072){
    let fuel=2000000;
    // Fresh disjoint regions. No endpoint, external call, executable memory
    // or OS-owned device is available to the programs.
    const src=Uint8Array.from(input),out=new Uint8Array(limit),work=new Uint8Array(limit);
    const section=(buf,off,len,write=false)=>{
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
          if(op.call)value=apply(op.key,p,depth+1);
          else switch(op.key){
            case "const":value=op.constant;break;
            case "buffer.len":value=BigInt(a.length);break;
            case "buffer.load":value=BigInt(a[section(a,v,1n)]);break;
            case "buffer.load.u64.le":value=new DataView(a.buffer).getBigUint64(section(a,v,8n),true);break;
            case "buffer.store":a[section(a,v,1n,true)]=Number(c);break;
            case "buffer.store.u64.le":new DataView(a.buffer).setBigUint64(section(a,v,8n,true),c,true);break;
            case "buffer.fill_range":a.fill(Number(d),section(a,v,c,true),Number(v+c));break;
            case "buffer.copy_range":a.set(v.slice(section(v,d,e),Number(d+e)),section(a,c,e,true));break;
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
    if(count>limit){
      need(count===4294967294||count===4294967295,"result extent");
      return {count,output:null};
    }
    return {count,output:out.slice(0,count)};
  }
}
 const need=(x,n)=>{if(!x)throw Error(n)};
 const hex=u=>Array.from(u,b=>b.toString(16).padStart(2,"0")).join("");
 const pinned=(name,digest)=>{
    const data=read(name);
    need(sha(data)===digest,"identity: "+name);
    return data;
 };
 const source="02fbbd88b8f710611ecd74f44503bea81a3201da163ade069a082842a15a57a9";
 const frozen="7267413610a9b37b1d65fa82c3ab19c431939916057714f35904630e8e6ffbe0";
 const policy=JSON.parse(pinned("strategy.json",frozen));
 const checks=JSON.parse(pinned("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d"));
 const score=JSON.parse(pinned("score.json","02f56885fa28e89c16d624e792d4cb1c4d998fa4579539ccd5d57c85d9a92a7e"));
 const binding=JSON.parse(pinned("binding.json","11935b93906f2ef888cb04cec5c51343756fcf0e4a432abc94780afaeaea8982"));
 const advise=compileLimited(pinned("recommend_loop.hepta",source));
 const emit=compileLimited(pinned("fold_loop.hepta","9b6e4fc13a4fc04755ceb91a994c3e42bc970611580a7f94ad43e3b2a29738ef"));
 const link=compileLimited(pinned("../hia_multi_leaf/native/link.hepta","5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418"));
 need(score.frozen===frozen&&binding.policy_sha256===frozen&&score.training===policy.training_run,
      "training/frozen binding");
 need(policy.corpus===checks.corpus_order&&sha(JSON.stringify(checks.records))===policy.corpus,
      "complete product corpus");
 const masks={},contexts=new Map(),chosen=new Map();
 for(const mode of ["stream","chain"])for(const width of [32,64]){
   let bits=0;
   for(let n=2;n<=6;n++){
     const cell=policy.policy[mode+"_u"+width+"_n"+n];
     const split=cell.split_over_serial.median<0.98;
     need(cell.strategy===(split?"split":"serial")&&
          cell.split_over_serial.profiles===(1<<(n-1)),"threshold and count");
     if(split)bits|=1<<(n-2);
   }
   masks[mode+width]=bits;
 }
 for(const entry of policy.selected){
   need(!chosen.has(entry.packet),"duplicate policy result");
   chosen.set(entry.packet,entry);
 }
 const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};
 const accepted=new Map(),selected=[],traces=[];
 let refusedPrefilled=0,refusedLength=0,refusedCapacity=0;
 for(let i=0;i<checks.records.length;i++){
   const [plan,width,m,s,obj,lib,text,size]=checks.records[i];
   const answer=packet(plan,width,m,s);
   const decision=chosen.get(hex(answer));
   const preset=advise(answer,18);
   need(preset.count===4294967295&&preset.output===null,"prefilled strategy");
   refusedPrefilled++;
   if(!decision)continue;
   const mode=["stream","chain"][m],name=["serial","split"][s];
   const n=(plan.length+1)/2;
   const key=mode+"_u"+width+"_n"+n;
   need(decision.mode===mode&&decision.width===width&&decision.plan===plan&&
        decision.strategy===name&&policy.policy[key].strategy===name&&
        obj===decision.object_sha256&&lib===decision.image_sha256&&
        text===decision.text_sha256&&size===decision.text_bytes,"closed candidate");
   const query=answer.slice();
   query[2]=255;
   if(!contexts.has(key))contexts.set(key,query);
   const result=advise(query,18);
   need(result.count===18&&hex(result.output)===decision.packet,"strategy answer");
   need(!accepted.has(hex(query)),"single answer per request");
   accepted.set(hex(query),decision.packet);
   selected.push(i);
   traces.push([hex(query),decision.packet,i,obj,lib,text]);
   for(let k=0;k<18;k++){
     const short=advise(query.slice(0,k),18);
     need(short.count===4294967295&&short.output===null,"short query");
     refusedLength++;
     const bounded=advise(query,k);
     need(bounded.count===4294967295&&bounded.output===null,"short destination");
     refusedCapacity++;
   }
   const longer=advise(Uint8Array.from([...query,0]),18);
   need(longer.count===4294967295&&longer.output===null,"long query");
   refusedLength++;
   // Keep the interpreter's output as the actual next HIA program's input.
   const image=emit(result.output).output;
   const dso=link(image).output;
   need(sha(image)===obj&&sha(dso)===lib&&sha(image.slice(64,64+size))===text&&
        sha(dso.slice(4096,4096+size))===text,"native-format artifact bytes");
 }
 need(selected.length===248&&chosen.size===248&&accepted.size===248&&contexts.size===20&&
      checks.records.length===496&&sha(JSON.stringify(selected))===binding.policy_indices_sha256,
      "complete selected matrix");
 const bit=[0,0],octet=[0,0];
 function perturb(q,pos,value,counts){
   const prev=q[pos];q[pos]=value;
   const expected=accepted.get(hex(q));
   const got=advise(q,18);
   q[pos]=prev;
   if(expected){
     need(got.count===18&&hex(got.output)===expected,"neighboring valid context");counts[0]++;
   }else{
     need(got.count===4294967295&&got.output===null,"invalid context");counts[1]++;
   }
 }
 for(const key of accepted.keys()){
   const q=Uint8Array.from(key.match(/../g),pair=>parseInt(pair,16));
   for(let j=0;j<18;j++)for(let b=0;b<8;b++)perturb(q,j,q[j]^(1<<b),bit);
 }
 for(const q of contexts.values())for(let j=0;j<18;j++){
   for(let b=0;b<256;b++)if(b!==q[j])perturb(q,j,b,octet);
 }
 need(bit[0]===248&&bit[1]===35464&&octet[0]===100&&octet[1]===91700,
      "one-bit and one-octet experiments");
 return {
   schema:"hepta.hia.frozen-loop-v8.v1",source,policy_sha256:frozen,masks,
   training_sha256:policy.training_run,records_sha256:policy.corpus,
   strategy_counts:score.selected_profiles,contexts:contexts.size,
   selected_packets:accepted.size,object_and_image_pairs:traces.length,
   ordered_trace_sha256:sha(JSON.stringify(traces)),indices_sha256:sha(JSON.stringify(selected)),
   prefilled_rejected:refusedPrefilled,length_rejected:refusedLength,
   insufficient_output_rejected:refusedCapacity,
   bit_changes:{valid:bit[0],rejected:bit[1]},octet_changes_per_context:{valid:octet[0],rejected:octet[1]},
   interpreter_only:true,native_payloads_executed:false
 };
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
console.log(JSON.stringify(policyReplay(read,sha)));
