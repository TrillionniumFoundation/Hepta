"use strict";
// Offline reference only. No code loading or host subprocess.
const path=require("node:path");
const fs=require("node:fs");
const crypto=require("node:crypto");

function replay(read,sha,packed){
  "use strict";
  const insist=(b,k)=>{if(!b)throw Error(k)};
  const fromHex=s=>Uint8Array.from(s.match(/../g),pair=>parseInt(pair,16));
  const packet=(plan,w,m,k)=>{let n=(plan.length+1)/2;let b=[w,m,k,n,...Array.from({length:5},(_,i)=>plan.charCodeAt(1+i*2)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))];return Uint8Array.from(b)};

// Interpreter for the pinned v2 emitter and linker sources. This implements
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
function loopRef(plan,w,m,k){
 let q=Array.from(fromHex("4881fa00800000740331c0c3"));
 let regs=[0,1,8,9,10,11],n=(plan.length+1)/2;
 function prefix(reg){let b=64+(reg>=8?4:0)+(w===64?8:0);if(b!==64)q.push(b)}
 function final(i){let r=regs[i];prefix(r);q.push(plan[2*i-1]=="+"?1:41,192+8*(r&7))}
 if(m)q.push(184,120,86,52,18);
 else {
  q.push(49,192);
  if(k)q.push(49,201,69,49,192,69,49,201,69,49,210,69,49,219)
 }
 let loop=q.length;
 for(let i=0;i<n;i++){
   let reg=(!k||!i)?0:m?1:regs[i];
   let op=3;
   if(i===0)op=m?51:3;
   else if(!k)op=plan[i*2-1]=="+"?3:43;
   else if(m)op=i===1?139:plan[1]===plan[i*2-1]?3:43;
   prefix(reg);
   q.push(op,6+(i?64:0)+8*(reg&7));
   if(i)q.push(i*8)
 }
 if(m&&k)final(1)
 q.push(72,131,198,48,72,255,202,117)
 q.push((loop-q.length-1)&255)
 if(!m&&k)for(let i=1;i<n;i++)final(i)
 q.push(195)
 return Uint8Array.from(q)
}

function packedRef(plan,w){
 let q=Array.from(fromHex("4881fa00800000740331c0c3"));
 let n=(plan.length+1)/2;
 for(let k=0;k<3;k++)q.push(102,15,239,192+9*k);
 let start=q.length;
 for(let row=0;row<2;row++)for(let col=0;col<n;col+=2){
    q.push(243,15,111,94,48*row+8*col);
    q.push(102,15,212,195+4*col)
 }
 q.push(72,131,198,96,72,131,234,2,117,(start-q.length-10)&255);
 for(let j=0;j<n;j++){
  let xmm=j>>1;
  if(j&1)q.push(102,15,115,216+xmm,8);
  q.push(102,72,15,126,192+8*xmm+(j?1:0));
  if(j){if(w===64)q.push(72);q.push(plan[2*j-1]=='+'?1:41,200)}
 }
 q.push(195);
 return Uint8Array.from(q)
}

function emu(text,data,n){
 const need=(b)=>{if(!b)throw Error("packed decode")};
 let pc=0,step=()=>text[pc++],match=a=>a.forEach(v=>need(v===step()))
 match([0x48,0x81,0xfa,0x00,0x80,0x00,0x00,0x74,0x03,0x31,0xc0,0xc3])
 if(n!==32768)return 0n;
 let X=Array(8).fill(0n);
 for(let i=0;i<3;i++){match([102,15,239]);let mod=step();need(mod===192+9*i)}
 let start=pc, seq=[];
 while(text[pc]===0xf3){
   match([243,15,111,94]);let off=step();need(off%8===0&&off<=80);match([102,15,212]);
   let mod=step(),reg=(mod>>3)&7;need(mod===195+8*reg&&reg<3)
   seq.push([2*reg,off/8])
 }
 match([72,131,198,96,72,131,234,2,117]);let disp=step();need(pc+disp-256===start)
 let mask=(1n<<64n)-1n;
 for(let row=0;row<n;row+=2){
    for(let j=0;j<seq.length;j++){
      let [dst,src]=seq[j];src+=row*6;
      X[dst]=(X[dst]+data[src])&mask;
      X[dst+1]=(X[dst+1]+data[src+1])&mask;
    }
 }
 match([102,72,15,126,192]);let acc=X[0]
 while(text[pc]!==195){
   if(text[pc+1]===15){
     match([102,15,115]);let r=step()-216;need(r>=0&&r<3&&step()===8);X[2*r]=X[2*r+1];X[2*r+1]=0n
   }
   match([102,72,15,126]);let r=(step()-193)/8;need(r>=0&&r<3&&Number.isInteger(r))
   let bits=32;if(text[pc]===72){bits=64;step()}
   let op=step();need((op===1||op===41)&&step()===200);
   acc=BigInt.asUintN(bits, op===1?acc+X[2*r]:acc-X[2*r]);
 }
 need(pc+1===text.length);
 return acc;
}

  function source(name,digest){
    const src=read(name);
    insist(sha(src)===digest,"unexpected bytes in "+name);
    return compileLimited(src)
  }
  const emit=source("fold_loop.hepta","9b6e4fc13a4fc04755ceb91a994c3e42bc970611580a7f94ad43e3b2a29738ef");
  const link=source("../hia_multi_leaf/native/link.hepta","5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418");
  const vector=packed?source("packed_loop.hepta","73d49f43302f0af03f78647bb075480eb46fd752b883ac6d0e2427551531a53c"):null;
  const plans=[];
  function profile(p,n){
    if(n>1)plans.push(p);
    if(n<6)for(const op of ["+","-"])profile(p+op+"abcdef"[n],n+1);
  }
  profile("a",1);plans.sort();
  const rows=[],vectors=[],answers=[];
  let negative=0,vectorNegative=0,changed=0;
  const n=32768,table=new BigUint64Array(n*6),sums=Array(6).fill(0n);
  let state=0xa6c24795a4719d3en;
  for(let i=0;i<table.length;i++){
    state^=BigInt.asUintN(64,state<<13n);
    state^=state>>7n;
    state^=BigInt.asUintN(64,state<<17n);
    table[i]=state;
    sums[i%6]+=state;
  }

  function check(plan,w,m,k,model){
    const tool=k===2?vector:emit;
    const req=packet(plan,w,m,k);
    const obj=tool(req).output,lib=link(obj).output;
    const view=new DataView(obj.buffer,obj.byteOffset,obj.length);
    const sh=Number(view.getBigUint64(40,true));
    const size=Number(view.getBigUint64(sh+96,true));
    const text=obj.slice(64,64+size);
    insist(model.length===size&&model.every((u,i)=>u===text[i]&&u===lib[4096+i]),"code identity");
    const cells=[sha(obj),sha(lib),sha(text),size];
    const flips=k===2?Array.from(req.keys()):[0,1,2,3,4,8,9,17];
    for(const j of flips){
      const invalid=req.slice();invalid[j]^=128;
      const r=tool(invalid);
      insist(r.count===4294967295&&r.output===null,"malformed request");
    }
    if(k<2){
      rows.push([plan,w,m,k,...cells]);negative+=flips.length;
    }else{
      vectors.push([plan,w,...cells]);vectorNegative+=flips.length;
      let answer=sums[0];
      for(let i=1;i<(plan.length+1)/2;i++)answer+=plan[2*i-1]==="+"?sums[i]:-sums[i];
      answer=BigInt.asUintN(w,answer);
      insist(emu(text,table,n)===answer&&emu(text,table,n-1)===0n&&emu(text,table,n+1)===0n,"lane behavior");
      answers.push([plan,w,answer.toString()]);
      text[text.length-3]^=40;
      if(emu(text,table,n)!==answer)changed++;
    }
  }

  for(const p of plans)for(const w of [32,64]){
    for(const m of [0,1])for(const k of [0,1])check(p,w,m,k,loopRef(p,w,m,k));
    if(packed)check(p,w,0,2,packedRef(p,w));
  }
  const lock=list=>sha(JSON.stringify(list));
  insist(rows.length===496&&negative===3968&&lock(rows)==="f9fcf18ab731c3734a8ea6e95998bdeda166c251d823106d509500013d33118e","scalar corpus");
  if(packed)insist(vectors.length===124&&vectorNegative===2232&&changed===124&&
     lock(vectors)==="5877552c7371d72e95c5da76cb3982bafc901461c55ff0c176a2b8d0eba329eb"&&
     lock(answers)==="6f0b248c22c2a17705022d7ded0cffa3d4d37e62e8136e3be443ba39509ae9e9","packed corpus");
  return {schema:"hepta.hia.loop-reference.v1",native_execution:false,scalar:{outputs:rows.length,
    refused:negative,records:lock(rows)},packed:packed?{outputs:vectors.length,refused:vectorNegative,
    records:lock(vectors),mutations_observed:changed,checksums:lock(answers)}:null}
}

const argv=process.argv.slice(2);
if(argv.length>1||(argv.length&&argv[0]!=="--packed"))throw Error("node loop_replay.cjs [--packed]");
const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=raw=>crypto.createHash("sha256").update(raw).digest("hex");
console.log(JSON.stringify(replay(read,sha,argv.length===1)));
