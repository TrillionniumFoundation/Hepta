"use strict";
// Offline reference. The caller bytes are constructed but never loaded here.
const path=require("node:path");
const fs=require("node:fs");
const crypto=require("node:crypto");

function replay(read,sha){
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

function form(read){
 let start=read("loop_entry.hia.inc").split("\nfn object_stage(")[0].replace("min_cap:usize = const 16384","min_cap:usize = const 1024").replace("call object_stage(","call arm_a64_emit(");
 for(const [prefix,name] of [["sel","recommend_loop.hepta"],["arm","arm_loop.hepta"]]){
  const lines=read(name).trimEnd().split("\n");
  if(lines.shift()!=="hia-asm.v2 hepta.hia.program.v9 selfhost_exec")throw Error("profile")
  start+="\n"+lines.join("\n").replace(/^fn (\w+)\(/gm,"fn "+prefix+"_$1(").replace(/ = call (\w+)\(/g," = call "+prefix+"_$1(")
 }
 return start+"\n"
}

function reference(plan,width,mode,strategy){
 const words=[0xf140205f,0x54000060,0x52800000,0xd65f03c0];
 const n=(plan.length+1)/2,columns=strategy&&!mode,delta=strategy&&mode;
 const sf=width===64?0x80000000:0;
 if(mode)words.push(0x528acf00,0x72a24680);
 else {
   words.push(0x52800000);
   if(columns)for(let x=3;x<=7;x++)words.push(0x52800000|x);
 }
 const top=words.length;
 function add(register,minus=false,source=9){
   words.push(sf|0x0b000000|(minus?0x40000000:0)|source<<16|register<<5|register);
 }
 for(let i=0;i<n;i++){
   words.push(0xb9400000|(width===64?0x40000000:0)|(i*(64/width))<<10|1<<5|9);
   if(!i){
     if(mode)words.push(sf|0x4a000000|9<<16);
     else add(0);
   }else if(columns)add(i+2);
   else if(delta){
     if(i===1)words.push(sf|0x2a000000|9<<16|31<<5|3);
     else add(3,plan[i*2-1]!==plan[1]);
   }
   else add(0,plan[i*2-1]==="-");
 }
 if(delta)add(0,plan[1]==="-",3);
 words.push(0x9100c021,0xf1000442);
 words.push(0x54000001|((top-words.length)&0x7ffff)<<5);
 if(columns)for(let i=1;i<n;i++)add(0,plan[2*i-1]==="-",2+i);
 words.push(0xd65f03c0);
 const bytes=new Uint8Array(4*words.length),v=new DataView(bytes.buffer);
 words.forEach((word,j)=>v.setUint32(4*j,word,true));
 return bytes;
}

function object(text){
 const ascii=s=>Uint8Array.from(s,c=>c.charCodeAt(0));
 const str=ascii("\0$x\0fold_loop\0");
 const sections=[".text",".rela.text",".symtab",".strtab",".shstrtab",".note.GNU-stack"];
 const sh=ascii("\0"+sections.join("\0")+"\0");
 const sym=(64+text.length+7)&~7;
 const off=sym+96;
 const names=off+str.length;
 const end=names+sh.length;
 const table=(end+7)&~7;
 const out=new Uint8Array(table+448),v=new DataView(out.buffer);
 const w=(i,b)=>v.setUint32(i,b,true);
 out.set([127,69,76,70,2,1,1]);
 w(16,183<<16|1);w(20,1);w(40,table);w(52,64);w(56,64<<16);w(60,5<<16|7);
 out.set(text,64);
 w(sym+28,1<<16|3);
 w(sym+48,1);w(sym+52,1<<16);
 w(sym+72,4);w(sym+76,1<<16|18);w(sym+88,text.length);
 out.set(str,off);out.set(sh,names);
 let p=table+64,label=1;
 function row(typ,flags,at,n,link,info,align,step){
   w(p,label);w(p+4,typ);w(p+8,flags);w(p+24,at);w(p+32,n);w(p+40,link);w(p+44,info);w(p+48,align);w(p+56,step);
   label+=sections[(p-table)/64-1].length+1;p+=64;
 }
 row(1,6,64,text.length,0,0,16,0);
 row(4,0,sym,0,3,1,8,24);
 row(2,0,sym,96,4,3,8,24);
 row(3,0,off,str.length,0,0,1,0);
 row(3,0,names,sh.length,0,0,1,0);
 row(1,0,end,0,0,0,1,0);
 return out;
}

function interpret(code,data,count){
 const need=(x,k)=>{if(!x)throw Error("arm evaluator "+k)};
 const view=new DataView(code.buffer,code.byteOffset,code.length);
 const row=new DataView(data.buffer,data.byteOffset,data.length);
 let pc=0;
 function word(){const w=view.getUint32(pc,true);pc+=4;return w;}
 need(word()===0xf140205f&&word()===0x54000060&&word()===0x52800000&&word()===0xd65f03c0,"guard");
 if(count!==32768)return 0n;
 const regs=Array(32).fill(null);regs[31]=0n;
 while(pc<code.length){
   const w=word(),key=w>>>23;
   if(key!==(0x52800000>>>23)&&key!==(0x72800000>>>23)){pc-=4;break;}
   const d=w&31,shift=(w>>>21)&3,imm=BigInt((w>>>5)&65535);
   if(key===(0x52800000>>>23)){need(!shift,"MOVZ");regs[d]=imm}
   else {need(shift===1&&regs[d]!==null,"MOVK");regs[d]=(regs[d]&65535n)|(imm<<16n)}
 }
 const loop=pc,ops=[],tail=[];
 let width=0;
 function arithmetic(w){
   const kind=(w>>>21)&1023;
   need((w>>>31?64:32)===width&&[0x0b000000,0x4b000000,0x4a000000,0x2a000000]
        .some(c=>kind===(c>>>21))&&!(w&0xfc00),"arithmetic form");
   return [w&0x7f000000,(w>>>5)&31,(w>>>16)&31,w&31];
 }
 while(pc<code.length){
   const w=word();
   if(w===0x9100c021)break;
   if(w>>>22===(0xf9400000>>>22)||w>>>22===(0xb9400000>>>22)){
     const bits=(w>>>30===3)?64:32;
     width=width||bits;
     const offset=((w>>>10)&4095)*(bits/8);
     need(width===bits&&offset<=40&&offset%8===0&&((w>>>5)&31)===1,"load");
     ops.push([offset,w&31,...arithmetic(word())]);
   }else ops.push([-1,-1,...arithmetic(w)]);
 }
 need(word()===0xf1000442,"decrement");
 const branchAt=pc,b=word();
 need((b&0xff00001f)===0x54000001&&branchAt+((b<<8)>>13)*4===loop,"branch");
 while(pc<code.length-4)tail.push(arithmetic(word()));
 need(word()===0xd65f03c0&&pc===code.length,"RET");
 const mask=(1n<<BigInt(width))-1n;
 function execute(kind,l,r,d){
   const a=regs[l],x=regs[r];
   const v=kind===0x0b000000?a+x:kind===0x4b000000?a-x:kind===0x4a000000?a^x:a|x;
   regs[d]=v&mask;
 }
 for(let offset=0;offset<count*48;offset+=48){
   for(let j=0;j<ops.length;j++){
     const entry=ops[j];
     if(entry[0]>=0)regs[entry[1]]=row.getBigUint64(offset+entry[0],true)&mask;
     execute(entry[2],entry[3],entry[4],entry[5]);
   }
 }
 for(const entry of tail)execute(...entry);
 return regs[0];
}

function expected(plan,w,data){
 let stream=0n,chain=0x12345678n;
 const table=new DataView(data.buffer,data.byteOffset,data.length);
 for(let pos=0;pos<data.length;pos+=48){
   let diff=0n;
   for(let i=1;i<plan.length;i+=2){
     let term=table.getBigUint64(pos+4*(i+1),true);
     diff+=plan[i]==="+"?term:-term;
   }
   const first=table.getBigUint64(pos,true);
   stream=BigInt.asUintN(w,stream+first+diff);
   chain=BigInt.asUintN(w,(chain^first)+diff);
 }
 return [stream,chain]
}

function inputs(){
 const bytes=new Uint8Array(32768*48),view=new DataView(bytes.buffer);
 let state=0xa6c24795a4719d3en;
 for(let i=0;i<bytes.length;i+=8){
   state^=BigInt.asUintN(64,state<<13n);
   state^=state>>7n;
   state^=BigInt.asUintN(64,state<<17n);
   view.setBigUint64(i,state,true);
 }
 return bytes;
}

function launcher(){
 const words=[],errors=[];
 function mov(rd,value,high=0){words.push(0xd2800000|(high<<21)|(value<<5)|rd)}
 function check(r){words.push(0xeb00001f|(r<<5)|(23<<16));errors.push(words.length);words.push(0)}
 mov(19,64,1);words.push(0x91000000|(1024<<10)|(19<<5)|19);
 mov(20,80,1);mov(21,112,1);mov(22,496);
 words.push(0x910003f7);
 const top=words.length;
 for(const [i,count] of [0,32767,32769,-1,32768].entries()){
   words.push(0x92800000,0xaa1403e1);
   if(count<0)words.push(0x92800002);
   else mov(2,count);
   words.push(0xd63f0260,0x910003e9);
   check(9);
   words.push(0xf90002a0|(i<<10));
 }
 words.push(0x91000000|(128<<10)|(19<<5)|19,0x91000000|(40<<10)|(21<<5)|21,0xf10006d6);
 words.push(0x54000001|((top-words.length)&0x7ffff)<<5);
 mov(0,1);mov(1,112,1);mov(2,496*40);mov(8,64);
 words.push(0xd4000001);
 mov(24,496*40);
 words.push(0xeb18001f);
 errors.push(words.length);words.push(0);
 mov(0,0);words.push(0x14000002);
 const fail=words.length;
 mov(0,9);mov(8,93);
 words.push(0xd4000001,0xd4200000);
 for(const at of errors)words[at]=0x54000001|((fail-at)<<5);
 const raw=new Uint8Array(words.length*4),view=new DataView(raw.buffer);
 words.forEach((x,i)=>view.setUint32(4*i,x,true));
 return raw;
}

function image(texts,table){
 const out=new Uint8Array(0x190000+496*40),v=new DataView(out.buffer);
 out.set([127,69,76,70,2,1,1]);
 function set(i,n){v.setUint32(i,n,true)}
 set(16,183<<16|2);set(20,1);set(24,0x400140);set(32,64);set(52,56<<16|64);set(56,4);
 function segment(j,type,flags,off,addr,sz,align){
   const pos=64+j*56;
   for(const [i,value] of [[0,type],[4,flags],[8,off],[16,addr],[24,addr],[32,sz],[40,sz],[48,align]])set(pos+i,value);
 }
 segment(0,1,5,0,0x400000,1024+128*496,65536);
 segment(1,1,4,65536,0x500000,table.length,65536);
 segment(2,1,6,0x190000,0x700000,496*40,65536);
 segment(3,0x6474e551,6,0,0,0,16);
 out.set(launcher(),320);
 texts.forEach((t,i)=>out.set(t,1024+128*i));
 out.set(table,65536);
 return out;
}

 const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};
 const need=(c,k)=>{if(!c)throw Error(k)};
 const hex=u=>Array.from(u,b=>b.toString(16).padStart(2,"0")).join("");
 const pinned=(n,s)=>{let t=read(n);need(sha(t)===s,n);return t};
 const direct=pinned("arm_loop.hepta","fa451f06a7533894f115f10cbb53749868dc812c8c9b92035468ea9a882cd3ee");
 const frozen=pinned("frozen_arm_loop.hepta","8d84794a2523e14e7f6c9d626212d327904a4378394f296b0764b51aa7719034");
 need(form(read)===frozen,"recomposed selector");
 const original=pinned("../hia_a64_leaf/object.hepta","12cde5a86145fad09e78baedde1005fdfb1dfb925641095c5e77e274c508832f");
 need(direct.endsWith(original.slice(original.indexOf("\nfn f3("))),"existing HIA ELF writer");
 const emitter=compileLimited(direct),auto=compileLimited(frozen);
 const policy=JSON.parse(pinned("strategy.json","7267413610a9b37b1d65fa82c3ab19c431939916057714f35904630e8e6ffbe0"));
 const admitted=new Set(policy.selected.map(e=>e.packet));
 const source=JSON.parse(pinned("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d"));
 const ledger=[],selected=[],texts=[];
 const data=inputs(),answers=new Uint8Array(496*40),test=new DataView(answers.buffer);
 let expect,bad=0,memory=0,changed=0,entries=0;
 for(let i=0;i<source.records.length;i++){
   let [p,width,mode,strategy]=source.records[i];
   if(!mode&&!strategy)expect=expected(p,width,data);
   const req=packet(p,width,mode,strategy);
   const obj=emitter(req,1024).output,raw=reference(p,width,mode,strategy),gold=object(raw);
   need(raw.length<=128&&gold.length===obj.length&&obj.every((b,i)=>b===gold[i]),"ELF identity");
   const text=obj.slice(64,64+raw.length);
   ledger.push([p,width,mode,strategy,sha(obj),sha(text),text.length]);texts.push(text);
   const decision=auto(req,1024);
   need(decision.output===null&&decision.count===4294967295,"preset decision");bad++;
   const query=req.slice();query[2]=255;
   need(emitter(query,1024).count===4294967295,"direct marker");bad++;
   if(admitted.has(hex(req))){
     const out=auto(query,1024);
     need(out.output.length===obj.length&&out.output.every((v,i)=>v===obj[i])&&
          out.accounting.peak===18&&out.accounting.started===2,"policy exactly selected");
     selected.push(i);
     const failure=auto(query,1024,1);
     need(failure.count===4294967294&&failure.output===null,"allocator failure");memory++;
     for(let j=0;j<18;j++){
       const flip=query.slice();flip[j]^=128;
       need(auto(flip,1024).count===4294967295,"invalid query");bad++;
     }
   }
   for(const [j,n] of [0,32767,32769,-1,32768].entries()){
     const observed=interpret(text,data,n);
     need(observed===(n===32768?expect[mode]:0n),"concrete A64 result");
     test.setBigUint64(i*40+j*8,observed,true);entries++;
   }
   const mutant=text.slice();
   mutant[mutant.length-(!mode&&strategy?8:20)+3]^=64;
   if(interpret(mutant,data,32768)!==expect[mode])changed++;
 }
 const indices=sha(JSON.stringify(selected));
 need(ledger.length===496&&selected.length===248&&changed===496&&bad===5456&&memory===248&&
      indices==="62015003d954340c6a3eaeea9ddfd114e653ed0da100b90fd94207379dfc6bf5","coverage");
 const probe=image(texts,data);
 return {schema:"hepta.hia.a64-loop-reference.v1",direct_source:sha(direct),frozen_source:sha(frozen),
         objects:ledger.length,object_index_sha256:sha(JSON.stringify(ledger)),selected_objects:selected.length,
         policy_indices_sha256:indices,refusals:bad,simulated_allocation_failures:memory,
         evaluated_calls:entries,rows_per_valid_call:32768,changed_results:changed,
         table_sha256:sha(data),caller_sha256:sha(launcher()),probe_sha256:sha(probe),probe_bytes:probe.length,
         result_bytes:answers.length,result_sha256:sha(answers),machine_code_execution:false}
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
console.log(JSON.stringify(replay(read,sha)));
