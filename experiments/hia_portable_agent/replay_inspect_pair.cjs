"use strict";
// Note: V8 replay of the bounded forms only. The official verifier checks
// types, effects, ownership, scopes and the complete control-flow graph.
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");

function compileLimited(text) {
  const need=(ok,key)=>{if(!ok)throw Error(key)};

  for(const def of text.split(/^fn /m).slice(1)){
    const names=new Set();
    for(const match of def.matchAll(/\b(\w+):(?:u8|u32|u64|usize|bool|readbuf|mutbuf|buffer)\b/g)){
      need(!names.has(match[1]),"SSA redefinition "+match[1]);
      names.add(match[1]);
    }
  }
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

function build(compile,src,x,a){
 let verify=compile(src),xs=compile(x),as=compile(a);
 function pair(plan,w,m) {
   const n=(plan.length+1)/2;
   const request=Uint8Array.from([w,m,255,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+2*i)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))]);
   const xe=xs(request,65544).output,ae=as(request,65544).output;
   const frame=new Uint8Array(131106);frame.set(request);frame.set(xe,18);frame.set(ae,65562);
   return [request,xe,ae,frame]
 }
 return {verify,pair};
}

function replay(read,sha){
 const need=(b,x)=>{if(!b)throw Error(x)};
 function pinned(name,id) {
   let source=read(name);
   need(sha(source)===id,name);
   return source;
 }
 const gate=pinned("inspect_loop_pair.hepta","cac7d828c4db20b7f89c35149dc37a4954cf82c46cb317399895062b32cc5d35");
 const xsrc=pinned("standalone_x86_loop.hepta","82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44");
 const asrc=pinned("standalone_arm_loop.hepta","5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3");
 const xdoc=JSON.parse(pinned("standalone-x86-v8.json","4451f9ad1b770255541ec77d43caf82cf130fbbefccc8fe50e5688b477b8d1e8"));
 const adoc=JSON.parse(pinned("standalone-arm-v8.json","446cc6002dc8b156fad41c1ad861c9d87a66e3a42f16f136069ee1dce978d3a9"));
 const rows=JSON.parse(pinned("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d")).records;
 const {verify,pair}=build(compileLimited,gate,xsrc,asrc);
 const counters={},seen=new Set(),frames=[],text=b=>Array.from(b,i=>i.toString(16).padStart(2,"0")).join("");
 function refuse(frame,key,cap=18){
    const r=verify(frame,cap);
    need(r.count===4294967295&&r.output===null,"refusal: "+key);
    counters[key]=(counters[key]||0)+1;
 }
 for(let j=0;j<xdoc.ledger.length;j++){
    const [i,xid,result]=xdoc.ledger[j],[other,aid,answer]=adoc.ledger[j];
    const [p,w,m,s]=rows[i];
    const [request,x,a,frame]=pair(p,w,m);
    need(i===other&&result===answer&&sha(x)===xid&&sha(a)===aid,"reviewed inventories");
    const selected=request.slice();selected[2]=s;
    let reply=verify(frame,18);
    need(reply.count===18&&text(reply.output)===text(selected)&&!reply.accounting.allocations,
         "decision on pair "+i);
    frames.push([i,sha(frame),text(selected)]);
    function flip(index,label,bit=1){
       frame[index]^=bit;
       refuse(frame,label);
       frame[index]^=bit;
    }
    refuse(frame,"short_output",17);
    refuse(frame.subarray(1),"short_frame");
    const tooLong=new Uint8Array(131107);
    tooLong.set(frame);refuse(tooLong,"long_frame");
    frame[2]=s;refuse(frame,"prefilled");frame[2]=255;
    flip(4,"different_sign",6); // '+' (43) <-> '-' (45)
    flip(1,"different_mode");
    frame[0]=96-w;refuse(frame,"different_width");frame[0]=w;
    for(let base of [18,65562]){
       for(const [off,key] of [[18,"isa"],[24,"entry"],[96,"file_extent"],[104,"mapping_extent"],
                               [180,"stack"],[256,"startup"],[512,"count_guard"]])flip(base+off,key);
       const n=new DataView(frame.buffer).getUint32(base+96,true);
       flip(base+n-1,"return");
       const x86=base===18;
       // Invert a real arithmetic operation, preserving encoding validity.
       const off=x86?n-(m?(s?12:13):3):n-(m?20:8)+3;
       need(x86?[1,3,41,43].includes(frame[base+off]):[11,75].includes(frame[base+off]&127),
            "final arithmetic opcode "+i);
       flip(base+off,"valid_opcode",x86?40:64);
    }
    const context=[w,m,request[3]].join("/");
    if(!seen.has(context)){
      seen.add(context);
      for(let pos=0;pos<18;pos++)flip(pos,"request_field",128);
      for(let base of [18,65562]){
         const n=new DataView(frame.buffer).getUint32(base+96,true);
         flip(base+n,"first_padding");
         flip(base+65543,"last_byte");
      }
      frame.set(a,18);frame.set(x,65562);refuse(frame,"swapped");
    }
 }
 need(seen.size===20&&frames.length===248,"coverage");
 return {schema:"hepta.hia.dual-inspection-v8.v1",source:sha(gate),contexts:seen.size,accepted:frames.length,
         ordered_frames_sha256:sha(JSON.stringify(frames)),refusals:counters,
         rejected:Object.values(counters).reduce((a,b)=>a+b,0),executed_machine_code:false}
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
console.log(JSON.stringify(replay(read,sha)));
