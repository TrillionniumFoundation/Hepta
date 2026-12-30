// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Optional independent HIA v9 interpreter for the two fixed stream modules and a closed trace.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

function compile(source) {
  const functions = new Map();
  let fn, block;
  const params = s => s ? s.split(",").map(x => Number(/^v(\d+)(?::[a-z0-9]+)?$/.exec(x)[1])) : [];
  const target = s => {
    const m = /^b(\d+)\((.*?)\)$/.exec(s);
    return [Number(m[1]),params(m[2])];
  };
  for (const line of source.split("\n")) {
    let m;
    if (line === "hia-asm.v1 hepta.hia.program.v9 selfhost_exec" || line === "" || line === "end") continue;
    if ((m=/^fn f(\d+)\(.*\) -> \(u(?:32|64)\) effects\(read,write,trap\) entry\(b0\)$/.exec(line))) {
      fn = new Map();
      functions.set(Number(m[1]),fn);
    } else if ((m=/^block b(\d+)\((.*?)\)$/.exec(line))) {
      block = {args:params(m[2]), ops:[]};
      fn.set(Number(m[1]),block);
    } else if ((m=/^  branch v(\d+) (\S+) (\S+)$/.exec(line))) {
      block.done = {test:Number(m[1]), yes:target(m[2]), no:target(m[3])};
    } else if ((m=/^  jump (\S+)$/.exec(line))) {
      block.done = {yes:target(m[1])};
    } else if ((m=/^  ret\(v(\d+)\)$/.exec(line))) {
      block.done = {ret:Number(m[1])};
    } else if ((m=/^  (?:v(\d+):([a-z0-9]+)|_) = ([a-z.0-9]+)\((.*?)\)(?: (.*))?$/.exec(line))) {
      const attr = m[5] || "";
      const val = /^\{"value":(\d+)\}$/.exec(attr);
      const func = /^\{"function":"f(\d+)"\}$/.exec(attr);
      block.ops.push({dest:m[1] === undefined ? -1 : Number(m[1]), type:m[2], op:m[3],
                      args:params(m[4]), n:val ? BigInt(val[1]) : undefined,
                      call:func ? Number(func[1]) : undefined});
    } else throw Error("unsupported line " + line);
  }
  function run(id,args,depth=0) {
    if (depth > 24) throw Error("depth");
    const fn = functions.get(id), reg = [];
    let label = 0;
    for (let step=0; step<5000000; step++) {
      const bb=fn.get(label);
      if (bb.args.length !== args.length) throw Error("arity " + id);
      for (let i=0; i<args.length; i++) reg[bb.args[i]]=args[i];
      for (const instr of bb.ops) {
        const a=reg[instr.args[0]], b=reg[instr.args[1]], c=reg[instr.args[2]];
        let v;
        switch(instr.op) {
          case "buffer.len": v=BigInt(a.byteLength); break;
          case "buffer.load.u64.le": v=a.getBigUint64(Number(b),true); break;
          case "buffer.load": v=BigInt(a.getUint8(Number(b))); break;
          case "buffer.store": a.setUint8(Number(b),Number(c)); break;
          case "buffer.store.u64.le": a.setBigUint64(Number(b),c,true); break;
          case "int.cast": v=BigInt.asUintN(instr.type==="u8"?8:instr.type==="u32"?32:64,a); break;
          case "const": v=instr.n; break;
          case "int.add.wrap": v=BigInt.asUintN(64,a+b); break;
          case "int.sub.wrap": v=BigInt.asUintN(64,a-b); break;
          case "int.mul.wrap": v=BigInt.asUintN(64,a*b); break;
          case "int.shl.checked":
          case "int.shr.checked":
            if (b>=64n) throw Error("count");
            v=instr.op==="int.shl.checked"?BigInt.asUintN(64,a<<b):a>>b; break;
          case "bool.and": v=a && b; break;
          case "bool.or": v=a || b; break;
          case "bit.and": v=a&b; break;
          case "bit.or": v=a|b; break;
          case "compare.lt": v=a<b; break;
          case "compare.le": v=a<=b; break;
          case "compare.ge": v=a>=b; break;
          case "compare.gt": v=a>b; break;
          case "compare.eq": v=a===b; break;
          case "compare.ne": v=a!==b; break;
          case "select": v=a?b:c; break;
          case "call": v=run(instr.call,instr.args.map(j=>reg[j]),depth+1); break;
          default: throw Error(instr.op);
        }
        if (instr.dest !== -1) {
          if (v === undefined) throw Error(instr.op + " has no result");
          reg[instr.dest]=v;
        }
      }
      const term=bb.done;
      if (term.ret!==undefined) return reg[term.ret];
      const next=term.test===undefined || reg[term.test] ? term.yes : term.no;
      label=next[0];
      args=next[1].map(j=>reg[j]);
    }
    throw Error("steps");
  }
  return (s,o,w) => Number(run(0,[s,o,w]));
}

function exercise(scanner,router,trace,utf8,hash,widths) {
  const rows = [
    {jsonrpc:"2.0",id:2,method:"tools/list",params:{}},
    {jsonrpc:"2.0",id:1,method:"initialize",params:{protocolVersion:"2025-03-26"}},
    {jsonrpc:"2.0",id:2,method:"tools/list",params:{}},
    {jsonrpc:"2.0",method:"notifications/initialized"},
    {jsonrpc:"2.0",id:2,method:"tools/list",params:{}},
    {jsonrpc:"2.0",id:"原生😀",method:"ping",params:{}},
    ...trace.map(([name,args],i)=>({jsonrpc:"2.0",id:i+3,method:"tools/call",params:{name,arguments:args}}))
  ];
  const canonical=o=>o && typeof o==="object" ? Object.fromEntries(
    Object.keys(o).sort().map(k=>[k,canonical(o[k])])) : o;
  const strings = rows.map(q=>JSON.stringify(canonical(q))+"\n");
  const requests = utf8(strings.join(""));
  const frame = new DataView(new ArrayBuffer(1<<20));
  const scratch = new DataView(new ArrayBuffer(1<<20));
  const output = new DataView(new ArrayBuffer(1<<20));
  const state = new DataView(new ArrayBuffer(32));
  const counts = [0,0,0,0,0,0];
  const packets = [];
  const reject = [];
  let pieces=0,seen=0,at=0,offset=0;
  for(;;) {
    const len = Math.min(widths[pieces%widths.length],requests.length-at);
    const chunk = new DataView(requests.buffer,at,len);
    at+=len;
    pieces++;
    while (state.getBigUint64(24,true)===0n) {
      const n=scanner(chunk,frame,state);
      if (n===0) break;
      if (n===4294967295 || seen>=rows.length) throw Error("scanner ABI");
      const encoded=utf8(strings[seen]);
      if(n!==encoded.length+1 || frame.getUint8(0)!==Number(state.getBigUint64(16,true))) throw Error("state");
      if (encoded.some((v,i)=>frame.getUint8(i+1)!==v)) throw Error("frame");
      const m=router(new DataView(frame.buffer,0,n),output,scratch);
      if (m<88 || m>262144) throw Error("reply length");
      const field=i=>Number(output.getBigUint64(i*8,true));
      const phase=field(0),kind=field(1);
      if (phase!==(seen===0?0:seen<3?1:2)) throw Error("phase");
      if (kind>5) throw Error("kind");
      state.setBigUint64(16,BigInt(phase),true);
      counts[kind]++;
      if (seen<6) {
        if (seen===3) {if(kind!==1 || m!==88)throw Error("initialized");}
        else {
          const reply=String.fromCharCode(...new Uint8Array(output.buffer,88,m-88));
          if (kind!==0 || field(2)!==m-88 || !reply.endsWith("\n")) throw Error("discovery");
          if ([0,2].includes(seen) && JSON.parse(reply).error.code!==-32601) throw Error("order");
          if (seen===1 && JSON.parse(reply).result.protocolVersion!=="2025-03-26") throw Error("version");
          if (seen===4 && JSON.parse(reply).result.tools.length!==4) throw Error("tools");
        }
      } else {
        const [name,args,failed]=trace[seen-6];
        const msg=rows[seen];
        if (kind===0) {
          const value=JSON.parse(String.fromCharCode(...new Uint8Array(output.buffer,88,m-88)));
          if(!failed || !value.result.isError || value.id!==msg.id) throw Error("rejection "+seen);
          reject.push(seen-6);
        } else {
          if(kind!==["hia_lookup","hia_core","hia_emit","hia_pair"].indexOf(name)+2)
            throw Error("method");
          const fields=[JSON.stringify(msg.id),...["query","source","target","profile","plan"].map(k=>args[k]||"")];
          const command=kind===2 ? args.query : kind===4 ? args.profile+" "+args.target+"\n"+args.source : args.source;
          const body=utf8(fields.join("")+command);
          if(fields.some((v,i)=>field(3+i)!==utf8(v).length) || field(9)!==88+field(2) ||
               field(10)!==utf8(command).length || field(9)+field(10)!==m || m!==88+body.length ||
               body.some((v,i)=>output.getUint8(i+88)!==v))throw Error("fields "+seen);
        }
      }
      let bytes="";
      for (let j=0;j<m;j+=8192) bytes+=String.fromCharCode(...new Uint8Array(output.buffer,j,Math.min(m-j,8192)));
      packets.push(bytes);
      offset+=n-1;seen++;
    }
    if(len===0) break;
  }
  if(offset!==requests.length || seen!==rows.length || state.getBigUint64(24,true)!==1n)
    throw Error("complete");
  return {pieces,seen,counts,reject,bytes:offset,source:hash(strings.join("")),
          descriptor:hash(packets.join(""))};
}

function relay(words,scan,parse,request,readMax,writeMax) {
  // Start at argv validation for the fixed --pipes mode. User code is never an instruction source.
  // Model X28 as the base, preserve AAPCS64 nonvolatile registers, stop at the return epilogue.
  const ram=new ArrayBuffer(30<<20), mem=new DataView(ram), bytes=new Uint8Array(ram);
  const r=new Array(32).fill(0);
  const input=request;
  const sent=[],stage=[];
  const jump=(pc,v,bits)=>pc+(v>=2**(bits-1)?v-2**bits:v);
  const need=(cond,why)=>{if(!cond)throw Error(why);};
  const match=(pc,seq)=>need(seq.every((w,i)=>words[pc+i]===w),"unexpected word "+pc);
  const view=(start,n)=>new DataView(ram,start,n);
  const u64=addr=>Number(mem.getBigUint64(addr,true));
  const set=(addr,v)=>mem.setBigUint64(addr,BigInt(v),true);
  const clobber=value=>{r.fill(NaN,0,18); r[0]=value;};
  match(5,[0xd2800017,0x9000341c,0x7100041f,0x54000760,0x7100081f,0x54001021,0xf9400421]);
  for(let i=0;i<8;i++){
    const pc=12+3*i, byte="--pipes\0".charCodeAt(i);
    match(pc,[0x39400028+(i<<10),0x7100011f+(byte<<10),0x54000001+((139-pc-2)<<5)]);
  }
  let pc=36,left=0,right=0,src=0,reads=0,writes=0,frames=0,appends=0;
  for(let step=0;step<2000000;step++) {
    if(pc===142) {
      need(r[0]===0,"error "+r[0]);
      let consumed=0;
      for(const [parser,native] of stage){
        const size=parser.length+native.length;
        const count=sent.slice(consumed,consumed+8).reduceRight((n,b)=>n*256+b,0);
        need(count===size,"packet length");
        consumed+=8;
        need(parser.every((v,i)=>v===sent[consumed+i]),"parser prefix");
        consumed+=parser.length;
        need(native.every((v,i)=>v===sent[consumed+i]),"reply suffix");
        consumed+=native.length;
      }
      need(consumed===sent.length,"extra data");
      return {readMax,writeMax,reads,writes,frames,appends,input:src,output:consumed};
    }
    const w=words[pc],dest=w&31,rn=(w>>>5)&31,rm=(w>>>16)&31;
    const test=(mask,value)=>((w&mask)>>>0)===value;
    let next=pc+1;
    if(typeof w==="string"){
      const args=r.slice(0,6);
      if(w==="22") {
        need(r[0]===0x1940000&&r[1]<=65536&&r[2]===0&&r[3]===1048576&&r[4]===0x1950000&&r[5]===32,
             "scanner arguments");
        clobber(scan(view(args[0],args[1]),view(args[2],args[3]),view(args[4],args[5])));
      }else if(w==="21") {
        need(r[0]===0&&r[1]>=2&&r[1]<=262146&&r[2]===0x1640000&&r[3]===1048576&&
             r[4]===0x1740000&&r[5]===1048576,"router arguments");
        const n=parse(view(args[0],args[1]),view(args[2],args[3]),view(args[4],args[5]));
        need(n>=88&&n<=262144,"router length");
        stage.push([bytes.slice(args[2],args[2]+n),[]]);
        frames++;
        clobber(n);
      }else if(w==="2"||w==="0") {
        const q=0x1640000,k=u64(q+8),count=u64(q+80);
        need((k===2||k===4)===(w==="0")&&r[0]===q+u64(q+72)&&r[1]===count&&
             r[2]===0x110000&&r[3]===(w==="2"?1:14)*1048576&&r[4]===r[2]+r[3]&&
             r[5]===(w==="2"?1:6)*1048576,"downstream arguments");
        need(!bytes[r[2]]&&!bytes[r[4]]&&!bytes[r[4]+r[5]-1],"scratch reset");
        // Opaque synthetic module, including zero, rejected and maximum valid lengths.
        const n=[41,0,262145,262144,4294967295][appends++%5];
        bytes.fill(0xa5,r[2],r[2]+262144);
        bytes[r[4]]=0x33;
        bytes[r[4]+r[5]-1]=0x99;
        if(n<=262144)stage[frames-1][1]=bytes.slice(r[2],r[2]+n);
        clobber(n);
      }else throw Error("module "+w);
    }else if(pc===42 || pc===128) {
      const read=pc===42;
      need(w>>>26===37 && 16384+4*(pc+(w&0x3ffffff))===0x680000-64+(read?0:12),"stub");
      if(read){
        need(r[0]===0&&r[1]===0x1940000&&r[2]===65536,"read");
        const n=Math.min(input.length-src,readMax,r[2]);
        bytes.set(input.subarray(src,src+n),r[1]);src+=n;reads++;clobber(n);
      }else{
        need(r[0]===1&&r[1]>=262146&&r[2]>0&&r[2]<=524296,"send");
        const n=Math.min(r[2],writeMax);
        for(let i=0;i<n;i++) sent.push(bytes[r[1]+i]);
        writes++;clobber(n);
      }
    }else if(pc===208){
      match(pc,[0xa8817d5f,0xf100416b,0x54ffffc1]);
      need(r[10]===0x110000&&r[11]===20*1048576,"reset region");
      bytes.fill(0,r[10],r[10]+r[11]);
      r[10]+=r[11];r[11]=0;next=211;
    }else if(pc===226){
      match(pc,[0x38686aa9,0x38286a89,0x91000508,0xeb13011f,0x54ffff83]);
      need(r[8]===0&&r[20]===0x110000-r[19]&&r[21]===0x1640000,"copy");
      bytes.copyWithin(r[20],r[21],r[21]+r[19]);r[8]=r[19];next=231;
    }else if(test(0xfc000000,0x14000000)){
      next=jump(pc,w&0x3ffffff,26);
    }else if(test(0xff000010,0x54000000)){
      const b={0:left===right,1:left!==right,2:left>=right,3:left<right,8:left>right,13:left<=right}[w&15];
      need(b!==undefined,"condition");
      if(b)next=jump(pc,(w>>>5)&0x7ffff,19);
    }else if(test(0x7e000000,0x34000000)){
      if((r[dest]!==0)===!!(w&(1<<24)))next=jump(pc,(w>>>5)&0x7ffff,19);
    }else if(w===0xb7f80bc0){
      need(r[0]>=0,"read error");
    }else if(w===0x360000c9){
      if((r[9]&1)===0)next=pc+6;
    }else if(test(0xffc00000,0xf9400000)) {
      r[dest]=u64(r[rn]+((w>>>10)&4095)*8);
    }else if(w===0xf9000ae8) {
      set(r[23]+16,r[8]);
    }else if(w===0xa94486a8) {
      r[8]=u64(r[21]+72);r[1]=u64(r[21]+80);
    }else if(w===0xf81f8e93) {
      r[20]-=8;set(r[20],r[19]);
    }else if(w===0x1a9f900b){
      r[11]=left<=right?r[0]:0;
    }else if(test(0x7f800000,0x52800000)){
      r[dest]=((w>>>5)&65535)*2**(((w>>>21)&3)*16);
    }else if(test(0x7fe0ffe0,0x2a0003e0)){
      r[dest]=r[rm];
    }else if(test(0x7f800000,0x71000000)||test(0x7f800000,0x11000000)){
      const n=((w>>>10)&4095)*((w&0x400000)?4096:1);
      if(w&0x20000000){left=r[rn];right=n;}
      else r[dest]=r[rn]+n;
    }else if(test(0x7fe0fc00,0x6b000000)||test(0x7fe0fc00,0x4b000000)||test(0x7fe0fc00,0x0b000000)){
      const a=r[rn], b=r[rm];
      if(w&0x20000000){left=a;right=b;}
      if(dest!==31)r[dest]=(w&0x40000000)?a-b:a+b;
    }else throw Error("opcode "+pc+" "+w.toString(16));
    pc=next;
  }
  throw Error("step budget");
}

function checkBridge(words,scan,parse,utf8) {
  const rpc=(method,id,params={})=>JSON.stringify({jsonrpc:"2.0",method,id,params})+"\n";
  const invoke=(name,id,args)=>rpc("tools/call",id,{name,arguments:args});
  const init=rpc("initialize",1,{protocolVersion:"2025-03-26"})+rpc("notifications/initialized",undefined);
  const q=invoke("hia_lookup",2,{query:"help"});
  const target="arm64-apple-macos13";
  const whole=init+q+invoke("hia_core",3,{source:"x"})+
              invoke("hia_emit",4,{source:"x",target,profile:"flow"})+
              invoke("hia_pair",5,{source:"x",target,plan:"x"})+
              q+rpc("tools/list",6)+rpc("ping","👋")+q;
  const extra=rpc("ping",7);
  return [[whole,65536,65536],[whole,43,127],[whole,1,512],[whole.slice(0,-1),1024,1024],
          [init+" ".repeat(262144)+extra+extra,65536,12],["",512,8]].map(
    ([stream,r,w])=>relay(words,scan,parse,utf8(stream),r,w));
}

function scannerVectors(source,hash,scan,bytes){
  const updates=new Map(),transcript=[]
  let matrix={tested:0,no_frame:0,emitted:0,refused:0,borrow_limits:3}
  const pack=a=>{let v=new DataView(new ArrayBuffer(a.length*8));a.forEach((n,i)=>v.setBigUint64(i*8,BigInt(n),true));return v}
  const hex=s=>s.match(/../g).map(s=>parseInt(s,16))
  const b=new Uint8Array(262160),m=new Uint8Array(262160)
  for(const text of ["","a","\n","ab\n","a\nb\n","wxyz","*".repeat(65532)+"\nZ10","!".repeat(65537)]){
  const raw=bytes(text),len=raw.length
  for(const pos of [...new Set([0,len,len+1,Math.max(0,len-1),Math.max(0,len-3)])].sort((a,b)=>a-b)){
  if(len===65536&&pos===0)continue
  for(const carry of [0,1,2,65536,262142,262143,262144,262145,262146]){
  for(const [phase,stop] of [[0,0],[1,0],[2,0],[3,0],[2,1]]){
  const state=[pos,carry,phase,stop]
  const w=pack(state);b.fill(33);m.fill(33)
  const result=scan(new DataView(raw.buffer),new DataView(b.buffer),w)
  let n=carry||1, after=state, value=4294967295
  if(len<=65536&&pos<=len&&carry<=262145&&phase<=2&&!stop){
  if(!carry)m[0]=phase
  let a=raw.slice(pos,pos+262146-n)
  let lf=a.indexOf(10)+1
  if (lf)a=a.slice(0,lf)
  m.set(a,n)
  n+=a.length
  if(lf||n===262146){value=n;after=[pos+a.length,0,phase,+(n===262146)]}
  else if(len===0){value=n>1?n:0;after=[pos,carry,phase,1]}
  else{value=0;after=[0,n,phase,0]}
  }
  if(result!==value || after.some((v,i)=>Number(w.getBigUint64(i*8,true))!==v))throw Error("cursor")
  let sig=''
  for(let i=0;i<m.length;i++){if(b[i]!==m[i])throw Error("write");if(m[i]!==33)sig+=i+'='+m[i]+','}
  if(!updates.has(sig))updates.set(sig,hash(b))
  transcript.push(...new Uint8Array(pack([len,...state,result]).buffer),...new Uint8Array(w.buffer),...hex(updates.get(sig)))
  matrix.tested++
  matrix[result===0?"no_frame":result===4294967295?"refused":"emitted"]++
  }
  }
  }
  }
  for(const [olen,wlen] of [[262145,32],[262146,31],[262146,32]]){
  const got=scan(new DataView(bytes("\n").buffer),new DataView(new ArrayBuffer(olen)),new DataView(new ArrayBuffer(wlen)))
  if(got!==((olen===262146&&wlen===32)?2:4294967295))throw Error("limit")
  }
  return {...matrix,source:hash(source),transcript:hash(Uint8Array.from(transcript))};
}

const hash = data => createHash("sha256").update(data).digest("hex");
function file(path,expected) {
  const bytes = readFileSync(path);
  if(hash(bytes)!==expected)throw Error("identity");
  return bytes.toString("utf8");
}
const scan = file(fileURLToPath(new URL("./scanner.hepta.inc",import.meta.url)),
                  "397a936aed5e62b4f53081ead377be62179a05d0d16c27ab292cdbd906e45b0b");
const parse = file(fileURLToPath(new URL("../hia_darwin_mcp_router/router.hepta.inc",import.meta.url)),
                   "b2e568450e690eab6149e2788287c2a445402a67988dd1a2656d0cfe912a5e43");
const trace = JSON.parse(file(process.argv[2],
                         "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8"));
const args = trace.trace.map(([m,p,expected])=>[m,p,expected===null]);
const schedules=[[65536],[17,1,5,83,8,2,1,256],[1,30,65532,25,65531,1,1,419],[4096],[8192,8193,8191]];
const proof=[];
for (const widths of schedules) {
  // The descriptor digest hashes the UTF-8 encoding of a byte-to-code-point projection.
  const observation=exercise(compile(scan),compile(parse),args,s=>new Uint8Array(Buffer.from(s)),hash,widths);
  if (observation.descriptor!=="bc15f8714a6a274c66f681f510df7c6f00f069936fc94e04b81727ba5f487cc3" ||
      observation.source!=="93a95502610ac13446f0492da0af47b276ff031a2c5c294cb8556ba3089f5cd1")throw Error("fixture");
  proof.push({widths,...observation});
}
const entries=JSON.parse(file(fileURLToPath(new URL("./entry.json",import.meta.url)),
                              "bbb6e5b3e7117b514277878841998d322122aa955e567b4d976e60585e8a5e17"));
const bridge=checkBridge(entries,compile(scan),compile(parse),s=>new Uint8Array(Buffer.from(s)));
const vectors=scannerVectors(scan,hash,compile(scan),s=>new Uint8Array(Buffer.from(s)));
console.log(JSON.stringify({protocol:proof,bridge,vectors},null,2));
