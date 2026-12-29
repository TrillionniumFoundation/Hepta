"use strict";
// Interpret only the pinned HIA sources and the reviewed A64 forms.
const path=require("node:path");
const fs=require("node:fs");
const crypto=require("node:crypto");

function run(read,sha){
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

function start(){
 const words=[];
 const mov=(r,n,h=0)=>words.push(0xd2800000|(h<<21)|(n<<5)|r);
 const copy=(dst,src)=>words.push(0xaa0003e0|(src<<16)|dst);
 function svc(number){mov(8,number);words.push(0xd4000001)}
 function cond(c,to){words.push(0x54000000|(((to-words.length)&0x7ffff)<<5)|c)}
 function b(to){words.push(0x14000000|((to-words.length)&0x3ffffff))}
 mov(19,80,1);mov(20,24,1);
 mov(0,0);copy(1,19);copy(2,20);svc(63);words.push(0xf100001f);cond(13,32);
 words.push(0x8b000273,0xeb000294);cond(1,2);
 mov(0,0);copy(1,19);mov(2,1);svc(63);
 words.push(0xb5000000|((32-words.length)<<5));
 mov(0,0);mov(1,80,1);mov(2,32768);
 words.push(0x94000000|(64-words.length),0xf9000260);
 mov(0,1);copy(1,19);mov(2,8);svc(64);
 words.push(0xf100201f);cond(1,34);
 mov(0,0);b(35);mov(0,2);b(35);mov(0,3);svc(93);words.push(0xd4200000);
 const code=new Uint8Array(4*words.length),view=new DataView(code.buffer);
 words.forEach((x,i)=>view.setUint32(4*i,x,true));
 return code;
}

function executable(text){
 const bytes=new Uint8Array(65544),v=new DataView(bytes.buffer);
 bytes.set([127,69,76,70,2,1,1]);
 const set=(at,n)=>v.setUint32(at,n,true);
 set(16,(183<<16)|2);set(20,1);set(24,0x400100);
 set(32,64);set(52,64|(56<<16));set(56,3);
 function segment(i,tag,flags,offset,address,file,mem,align){
   const p=64+56*i;
   set(p,tag);set(p+4,flags);set(p+8,offset);set(p+16,address);
   set(p+24,address);set(p+32,file);set(p+40,mem);set(p+48,align);
 }
 segment(0,1,5,0,0x400000,512+text.length,512+text.length,65536);
 segment(1,1,6,65536,0x500000,8,1572872,65536);
 segment(2,0x6474e551,6,0,0,0,0,16);
 bytes.set(start(),256);
 bytes.set(text,512);
 return bytes;
}

function simulate(elf,n,data,length,packetSize,expected,readError=false,shortWrite=false){
  const v=new DataView(elf.buffer,elf.byteOffset,elf.byteLength);
  const regs=Array(32).fill(0);
  let pc=0,cmp=0,read=0,reads=0,wrote=0,stored=null,called=false;
  const need=(b,tag)=>{if(!b)throw Error("Linux fixture "+tag)};
  const start=0x500000,end=start+data.length;
  for(let fuel=0;fuel<20000;fuel++){
    const here=pc++;
    const word=v.getUint32(256+4*here,true);
    if((word>>>23)===(0xd2800000>>>23)){
      regs[word&31]=((word>>>5)&65535)*2**(16*((word>>>21)&3));
    }else if((word>>>21)===(0xaa000000>>>21)){
      need((word&0xffe0)===0x03e0,"MOV");
      regs[word&31]=regs[(word>>>16)&31];
    }else if(word===0xd4000001){
      switch(regs[8]){
        case 63:{
          const ptr=regs[1],requested=regs[2];
          need(regs[0]===0&&ptr===start+read&&requested===(ptr===end?1:end-ptr)&&
               requested>0&&ptr+requested<=end+8,"read range");
          const got=Math.min(length-read,requested,packetSize);
          reads++;
          if(readError&&reads===2){regs[0]=-4;break}
          read+=got;regs[0]=got;break;
        }
        case 64:
          need(regs[0]===1&&regs[1]===end&&regs[2]===8&&stored===expected&&called,"write");
          wrote=shortWrite?7:8;regs[0]=wrote;break;
        case 93:
          need(regs[0]===((length!==data.length||readError)?2:shortWrite?3:0),"exit code");
          need(called===(length===data.length&&!readError),"only valid input invokes payload");
          return {status:regs[0],wrote,reads};
        default:throw Error("unknown system call");
      }
    }else if((word>>>22)===(0xf1000000>>>22)){
      need((word&1023)===31,"CMP X0");cmp=regs[0]-((word>>>10)&4095);
    }else if(word>>>24===0x54){
      const cond=word&15;need(cond===1||cond===13,"conditional branch");
      if(cond===1?cmp!==0:cmp<=0)pc=here+((word<<8)>>13);
    }else if(word===0x8b000273)regs[19]+=regs[0];
    else if(word===0xeb000294){regs[20]-=regs[0];cmp=regs[20]}
    else if(word>>>24===0xb5){
      need((word&31)===0,"CBNZ X0");
      if(regs[0]!==0)pc=here+((word<<8)>>13);
    }else if(word>>>26===37){
      const offset=256+4*(here+((word<<6)>>6));
      need(offset===512&&regs[0]===0&&regs[1]===start&&regs[2]===32768&&read===length&&
           length===data.length&&!called,"BL to verified fold_loop");
      called=true;regs[0]=interpret(elf.slice(offset,offset+n),data,regs[2]);
    }else if(word===0xf9000260){
      need(regs[19]===end&&regs[0]===expected,"result slot");stored=regs[0];
    }else if(word>>>26===5)pc=here+((word<<6)>>6);
    else throw Error("unknown launcher instruction "+word.toString(16));
  }
  throw Error("fixture budget");
}

const need=(b,n)=>{if(!b)throw Error(n)};
const pinned=(name,id)=>{const raw=read(name);need(sha(raw)===id,"identity "+name);return raw};
const src=pinned("standalone_arm_loop.hepta","5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3");
const frozen=pinned("frozen_arm_loop.hepta","8d84794a2523e14e7f6c9d626212d327904a4378394f296b0764b51aa7719034");
need(src.endsWith(frozen.slice(frozen.indexOf("\n")+1)),"exact emitter suffix");
const rows=JSON.parse(pinned("arm-loop-index.json","b999511f218992b93243fc10d84c31de1bce77f3fb5c16224341d5ff90d8301c"));
const strategy=JSON.parse(pinned("strategy.json","7267413610a9b37b1d65fa82c3ab19c431939916057714f35904630e8e6ffbe0"));
const chosen=new Set(strategy.selected.map(e=>e.packet));
const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};
const hex=u=>Array.from(u,b=>b.toString(16).padStart(2,"0")).join("");
const emit=compileLimited(src),generate=compileLimited(frozen);
const data=inputs(),ledger=[],selected=[];
let reference,errors=0,preset=0,capacity=0,allocation=0,short=0,readErrors=0;
for(let k=0;k<rows.length;k++){
  const [plan,w,m,s,obj,text,n]=rows[k];
  if(!m&&!s)reference=expected(plan,w,data);
  const actual=packet(plan,w,m,s);
  need(emit(actual,65544).count===4294967295,"refuse prefilled");preset++;
  if(!chosen.has(hex(actual)))continue;
  const raw=actual.slice();raw[2]=255;
  const source=generate(raw,1024).output,code=source.slice(64,64+n);
  need(sha(source)===obj&&sha(code)===text,"selected ET_REL");
  const reply=emit(raw,65544);
  const elf=reply.output,gold=executable(code);
  need(elf.length===gold.length&&elf.every((x,i)=>x===gold[i]),"independent ELF writer");
  need(reply.accounting.peak===18&&reply.accounting.started===3,"owner and borrow shape");
  const value=reference[m];
  const correct=simulate(elf,n,data,data.length,8191,value);
  need(correct.status===0&&correct.wrote===8&&correct.reads>2,"fragmented input");
  for(const size of [0,1,data.length-8,data.length-1,data.length+1,data.length+48]){
    const result=simulate(elf,n,data,size,131071,value);
    need(result.status===2&&result.wrote===0,"invalid length");errors++;
  }
  need(simulate(elf,n,data,data.length,65536,value,true).status===2,"read failure");readErrors++;
  need(simulate(elf,n,data,data.length,65536,value,false,true).status===3,"short write");short++;
  need(emit(raw,65543).count===4294967295,"output space");capacity++;
  need(emit(raw,65544,1).count===4294967294,"simulated OOM");allocation++;
  ledger.push([k,sha(elf),value.toString()]);selected.push(k);
}
const indices=sha(JSON.stringify(selected));
need(ledger.length===248&&indices==="62015003d954340c6a3eaeea9ddfd114e653ed0da100b90fd94207379dfc6bf5","full selection");
return {schema:"hepta.hia.standalone-a64-reference.v1",source:sha(src),input_table:sha(data),
        caller:sha(start()),indices,images:ledger.length,program_bytes:65544,
        ordered_images_and_answers:sha(JSON.stringify(ledger)),preset_rejections:preset,
        length_rejections:errors,output_capacity_rejections:capacity,simulated_allocation_failures:allocation,
        simulated_read_errors:readErrors,simulated_short_writes:short,fragmented_valid_inputs:ledger.length,
        interpreted_only:true,machine_code_executed:false,ledger}
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=data=>crypto.createHash("sha256").update(data).digest("hex");
console.log(JSON.stringify(run(read,sha)));
