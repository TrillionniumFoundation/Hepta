"use strict";
// No machine code loading. Only fixed source and observation files.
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

function interpret(text,data,count){
 const need=(b,why)=>{if(!b)throw Error(why)};
 const bytes=new DataView(text.buffer,text.byteOffset,text.length);
 const table=new DataView(data.buffer,data.byteOffset,data.length);
 let pc=0;
 const take=()=>bytes.getUint8(pc++);
 const next=()=>bytes.getUint8(pc);
 const exact=a=>a.forEach(x=>need(take()===x,"x86 structure"));
 exact([72,129,250,0,128,0,0,116,3,49,192,195]);
 if(count!==32768)return 0n;
 const regs=Array(16).fill(null),body=[],tail=[];
 if(next()===184){take();regs[0]=BigInt(bytes.getUint32(pc,true));pc+=4}
 else{
   exact([49,192]);regs[0]=0n;
   if(next()===49){
     exact([49,201]);regs[1]=0n;
     for(let i=0;i<4;i++){exact([69,49,192+9*i]);regs[i+8]=0n}
   }
 }
 const start=pc;
 function operation(){
   const rex=next()>=64&&next()<80?take():0;
   need([0,68,72,76].includes(rex),"x86 prefix");
   const op=take(),m=take(),reg=((m>>3)&7)+(rex&4?8:0);
   const mask=rex&8?0xffffffffffffffffn:0xffffffffn;
   if((m&199)===192){
     need(op===1||op===41,"x86 reduction");
     return [op,0,reg,mask];
   }
   need(((m&199)===6||(m&199)===70)&&[3,43,51,139].includes(op),"x86 row access");
   const off=(m&64)?take():0;
   need(off%8===0&&off<=40,"x86 displacement");
   return [op,reg,off,mask];
 }
 while(!(next()===72&&text[pc+1]===131))body.push(operation());
 exact([72,131,198,48,72,255,202,117]);
 const back=take();
 need(pc+back-256===start,"x86 loop");
 while(next()!==195)tail.push(operation());
 take();need(pc===text.length,"x86 RET");
 function apply(instruction,base){
   const [op,r,src,mask]=instruction;
   const x=op===1||op===41?regs[src]:table.getBigUint64(base+src,true);
   regs[r]=(op===139?x:op===51?regs[r]^x:op===43||op===41?regs[r]-x:regs[r]+x)&mask;
 }
 for(let at=0;at<data.length;at+=48)for(let j=0;j<body.length;j++)apply(body[j],at);
 for(const instruction of tail)apply(instruction,0);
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
 const out=[],label={},patch=[];
 function here(k){label[k]=out.length}
 function bytes(text){out.push(...text.match(/../g).map(h=>parseInt(h,16)))}
 function jump(op,k){out.push(op,0);patch.push([out.length-1,k])}
 bytes("41bc0000500041bd00001800");
 here("read");
 bytes("31c031ff4c89e64c89ea0f054885c0");
 jump(0x7e,"invalid");
 bytes("4901c44929c5");
 jump(0x75,"read");
 bytes("31c031ff4c89e6ba010000000f054885c0");
 jump(0x75,"invalid");
 bytes("31ffbe00005000ba00800000e8");
 const rel=512-(256+out.length+4);
 out.push(rel&255,(rel>>8)&255,0,0);
 bytes("49890424bf01000000be00006800ba08000000b8010000000f054883f808");
 jump(0x75,"short");
 bytes("31ff");jump(0xeb,"exit");
 here("invalid");bytes("bf02000000");jump(0xeb,"exit");
 here("short");bytes("bf03000000");
 here("exit");bytes("b83c0000000f050f0b");
 for(const [p,k] of patch){
   const d=label[k]-p-1;
   if(!(d>=-128&&d<=127))throw Error("offset");
   out[p]=d&255;
 }
 return Uint8Array.from(out)
}

function simulate(elf,n,data,length,packetSize,expected,readError=false,shortWrite=false){
 const need=(b,x)=>{if(!b)throw Error(x)};
 const view=new DataView(elf.buffer,elf.byteOffset,elf.length);
 let pc=256,ax=0,di=0,si=0,dx=0,r12=0,r13=0,flag=0,read=0,reads=0,stored=null,written=0,calls=0;
 const byte=()=>view.getUint8(pc++);
 function imm(){const x=view.getUint32(pc,true);pc+=4;return x}
 const start=0x500000,end=start+data.length;
 for(let budget=0;budget<20000;budget++){
   const op=byte();
   switch(op){
     case 65:{
       const sub=byte();need(sub===188||sub===189,"fixed MOV");
       if(sub===188)r12=imm();else r13=imm();
       break;
     }
     case 49:{
       const sub=byte();need(sub===192||sub===255,"fixed XOR");
       if(sub===192)ax=0;else di=0;
       break;
     }
     case 76:{
       need(byte()===137,"move read arguments");
       const sub=byte();need(sub===230||sub===234,"read register");
       if(sub===230)si=r12;else dx=r13;
       break;
     }
     case 15:{
       need(byte()===5,"SYSCALL");
       if(ax===0){
         need(di===0&&si===start+read&&dx===(si===end?1:end-si)&&dx>0,"input window");
         reads++;
         if(readError&&reads===2){ax=-4;break}
         ax=Math.min(length-read,dx,packetSize);read+=ax;
       }else if(ax===1){
         need(di===1&&si===end&&dx===8&&stored===expected,"write window");
         ax=written=shortWrite?7:8;
       }else{
         need(ax===60&&di===((length!==data.length||readError)?2:shortWrite?3:0),"exit code");
         need(calls===Number(length===data.length&&!readError),"call count");
         return {status:di,reads,written};
       }
       break;
     }
     case 72:{
       const sub=byte();need(sub===133||sub===131,"flag operation");
       if(sub===133){need(byte()===192,"TEST RAX");flag=ax}
       else {need(byte()===248,"CMP RAX");flag=ax-byte()}
       break;
     }
     case 73:{
       const sub=byte(),m=byte();
       if(sub===1&&m===196)r12+=ax;
       else if(sub===41&&m===197){r13-=ax;flag=r13}
       else {need(sub===137&&m===4&&byte()===36&&r12===end&&ax===expected,"store");stored=ax}
       break;
     }
     case 126:case 117:case 235:{
       const rel=view.getInt8(pc++);
       if(op===235||(op===126?flag<=0:flag!==0))pc+=rel;
       break;
     }
     case 184:ax=imm();break;
     case 186:dx=imm();break;
     case 190:si=imm();break;
     case 191:di=imm();break;
     case 232:{
       const rel=imm(),target=pc+rel;
       need(target===512&&di===0&&si===start&&dx===32768&&read===length&&length===data.length,"CALL");
       calls++;ax=interpret(elf.slice(target,target+n),data,dx);break;
     }
     default:throw Error("unmodeled x86 launcher opcode "+op);
   }
 }
 throw Error("fixture budget");
}

function form(read){
 let start=read("loop_entry.hia.inc").split("\nfn object_stage(")[0].replace("min_cap:usize = const 16384","min_cap:usize = const 1024").replace("call object_stage(","call emit_emit(");
 for(const [prefix,name] of [["sel","recommend_loop.hepta"],["emit","fold_loop.hepta"]]){
  const lines=read(name).trimEnd().split("\n");
  if(lines.shift()!=="hia-asm.v2 hepta.hia.program.v9 selfhost_exec")throw Error("profile")
  start+="\n"+lines.join("\n").replace(/^fn (\w+)\(/gm,"fn "+prefix+"_$1(").replace(/ = call (\w+)\(/g," = call "+prefix+"_$1(")
 }
 return start+"\n"
}
function executable(text){
 const bytes=new Uint8Array(65544),v=new DataView(bytes.buffer);
 bytes.set([127,69,76,70,2,1,1]);
 const set=(at,n)=>v.setUint32(at,n,true);
 set(16,(62<<16)|2);set(20,1);set(24,0x400100);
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

const need=(b,x)=>{if(!b)throw Error(x)};
const pinned=(n,id)=>{const raw=read(n);need(sha(raw)===id,n);return raw};
const source=pinned("standalone_x86_loop.hepta","82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44");
const stage=pinned("fold_loop.hepta","9b6e4fc13a4fc04755ceb91a994c3e42bc970611580a7f94ad43e3b2a29738ef");
const object=compileLimited(stage);
const composed=form(read);
need(source.endsWith(composed.slice(composed.indexOf("\n")+1)),"original HIA fragments");
const emit=compileLimited(source);
const policy=JSON.parse(pinned("strategy.json","7267413610a9b37b1d65fa82c3ab19c431939916057714f35904630e8e6ffbe0"));
const selected=new Set(policy.selected.map(e=>e.packet));
const rows=JSON.parse(pinned("check-loop.json","5cd0a2a9dec02fac02acc79048838c6e411f91d6ff76494b70e06e035093d57d")).records;
const arm=JSON.parse(pinned("standalone-arm-v8.json","446cc6002dc8b156fad41c1ad861c9d87a66e3a42f16f136069ee1dce978d3a9"));
const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};
const hex=u=>Array.from(u,b=>b.toString(16).padStart(2,"0")).join("");
const data=inputs(),ledger=[],both=[];
let expect,sizes=0,capacity=0,oom=0,preset=0,readFault=0,shortWrite=0;
for(let i=0;i<rows.length;i++){
  const [p,w,m,s,obj,lib,text,n]=rows[i];
  if(!m&&!s)expect=expected(p,w,data);
  const choice=packet(p,w,m,s);
  need(emit(choice,65544).count===4294967295,"preset");preset++;
  if(!selected.has(hex(choice)))continue;
  const request=choice.slice();request[2]=255;
  const exact=object(choice,1024).output;
  const code=exact.slice(64,64+n);
  need(sha(exact)===obj&&sha(code)===text,"original x86 object");
  const generated=emit(request,65544),image=generated.output;
  need(generated.accounting.peak===18&&generated.accounting.started===3,"borrow trace");
  const gold=executable(code);
  need(image.length===gold.length&&image.every((b,i)=>b===gold[i]),"x86 complete image");
  const wanted=expect[m],side=arm.ledger[ledger.length];
  need(side[0]===i&&side[2]===wanted.toString(),"same A64 plan and reference result");
  const ok=simulate(image,n,data,data.length,8191,wanted);
  need(ok.status===0&&ok.written===8&&ok.reads>2,"fragmented table");
  for(const size of [0,1,data.length-8,data.length-1,data.length+1,data.length+48]){
    const bad=simulate(image,n,data,size,131071,wanted);
    need(bad.status===2&&!bad.written,"length");sizes++;
  }
  need(simulate(image,n,data,data.length,65536,wanted,true).status===2,"read error");readFault++;
  need(simulate(image,n,data,data.length,65536,wanted,false,true).status===3,"short write");shortWrite++;
  need(emit(request,65543).count===4294967295,"short output");capacity++;
  need(emit(request,65544,1).count===4294967294,"allocator failure");oom++;
  const hash=sha(image);
  ledger.push([i,hash,wanted.toString()]);
  both.push([i,hash,side[1],wanted.toString()]);
}
need(ledger.length===248&&arm.images===248&&sha(data)===arm.input_table,"pair coverage");
return {schema:"hepta.hia.standalone-x86-reference.v1",source:sha(source),input_table:sha(data),
        caller:sha(start()),indices:arm.indices,images:ledger.length,program_bytes:65544,
        ordered_images_and_answers:sha(JSON.stringify(ledger)),paired_images_and_answers:sha(JSON.stringify(both)),
        arm_reference:arm.ordered_images_and_answers,preset_rejections:preset,
        length_rejections:sizes,output_capacity_rejections:capacity,simulated_allocation_failures:oom,
        simulated_read_errors:readFault,simulated_short_writes:shortWrite,fragmented_valid_inputs:ledger.length,
        interpreted_only:true,machine_code_executed:false,ledger};
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
console.log(JSON.stringify(replay(read,sha)));
