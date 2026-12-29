"use strict";
// No native execution. Interpret only the original and merged owner tools.
const fs=require("node:fs");
const path=require("node:path");
const crypto=require("node:crypto");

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
    let fuel=160000000;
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
      need(depth<=127&&functions.has(id),"function");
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
            case "bit.xor":value=a^v;break;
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
    return {count,fuel:160000000-fuel,accounting,output:out.slice(0,count)};
  }
}

function vectors(read,sha,owner,armTools){
 const make=function make(p,w,sha){
 const type="u"+w;
 const params=Array.from({length:(p.length+1)/2},(_,i)=>({name:"field"+i,type}));
 const t=params.map(p=>p.name+":"+type).join(",");
 const lines=["hia-asm.v2 hepta.hia.program.v8 loop_input","exports(combine)",
           "fn combine("+t+") -> ("+type+") effects() entry(start)","block start(*)"];
 let prev="field0",ops=[];
 for(let j=1;j<params.length;j++){
   const op="int."+(p[2*j-1]==="+"?"add":"sub")+".wrap",dest="total"+j;
   lines.push("  "+dest+":"+type+" = "+op+"("+prev+",field"+j+")");
   ops.push({args:[prev,"field"+j],attrs:{},op,out:[{name:dest,type}]});
   prev=dest;
 }
 lines.push("  ret("+prev+")","end","");
 const block={id:"start",ops,params,term:{op:"ret",values:[prev]}};
 const fn={blocks:[block],effects:[],entry:"start",name:"combine",params,returns:[type]};
 const core={exports:["combine"],functions:[fn],module:"loop_input",schema:"hepta.hia.program.v8"};
 return [lines.join("\n"),JSON.stringify(core)]
},edges=function edges(){
 const data=new Uint8Array(1572864),v=new DataView(data.buffer);
 const set=[0n,1n,0x7fffffffn,0x80000000n,0xffffffffn,0x100000000n,
            0x7fffffffffffffffn,0x8000000000000000n,0xffffffffffffffffn];
 for(let row=0;row<32768;row++){
   for(let j=0;j<6;j++)v.setBigUint64(48*row+8*j,set[(row+2*j+Math.floor(row/17))%9],true);
 }
 return data;
},primary=function inputs(){
 const bytes=new Uint8Array(32768*48),view=new DataView(bytes.buffer);
 let state=0xa6c24795a4719d3en;
 for(let i=0;i<bytes.length;i+=8){
   state^=BigInt.asUintN(64,state<<13n);
   state^=state>>7n;
   state^=BigInt.asUintN(64,state<<17n);
   view.setBigUint64(i,state,true);
 }
 return bytes;
},expected=function expected(plan,w,data){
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
};
 const files={"seed-a":owner,"owner_status.hepta":sha(read("owner_status.hepta"))};
 files["owner_status_probe.hepta"]=sha(read("owner_status_probe.hepta"));
 files["owner_status_probe.arm"]="a39bea7c9df1c8d84623c031e7c5530d6ec3f4db0f371bef4e508080d6e1ce9b";
 const check=JSON.parse(read("check-loop.json")).records;
 const sources=check.filter(([p,w,m,s])=>m===0&&s===0).map(([p,w])=>[p,w,...make(p,w).map(sha)]);
 if(sha(JSON.stringify(sources))!=="308cd5c16611ee3a8511cbe6fed7eab012c6e486c88aea81f8d1a209bb900c18")
    throw Error("complete business input inventory");
 const a=JSON.parse(read("standalone-arm-v8.json")).ledger;
 const x=JSON.parse(read("standalone-x86-v8.json")).ledger;
 const ordinary=primary(),edge=edges();
 files["primary.bin"]=sha(ordinary);files["boundary.bin"]=sha(edge);
 for(let [name,id] of Object.entries(armTools)){
   files[name]=sha(read(name));files[name.replace(".hepta",".arm")]=id;
 }
 const profiles=[],packed=v=>Uint8Array.from({length:8},(_,i)=>Number((v>>BigInt(i*8))&255n));
 for(let j=0;j<x.length;j++){
   const [index,xid,ref]=x[j];
   const [plan,width,m,s]=check[index];
   let label;
   if(plan==="a+b"&&width===32&&m===1)label="chain32";
   else if(plan==="a-b+c-d+e-f"&&width===64)label=m?"chain64":"stream64";
   else continue;
   const [src,core]=make(plan,width);
   const query=Uint8Array.from([width,m,255,(plan.length+1)/2,...Array.from({length:5},(_,i)=>plan.charCodeAt(2*i+1)||0),...Array.from("fold_loop",c=>c.charCodeAt(0))]);
   const answer=query.slice();answer[2]=s;
   const [i,aid,out]=a[j],value=expected(plan,width,ordinary)[m];
   if(i!==index||ref!==out||ref!==value.toString())throw Error("test case");
   files[label+".hepta"]=sha(src);
   files[label+".query"]=sha(query);
   files[label+".answer"]=sha(answer);
   files[label+".x86"]=xid;
   files[label+".arm"]=aid;
   files[label+".primary"]=sha(packed(value));
   files[label+".boundary"]=sha(packed(expected(plan,width,edge)[m]));
   const packet=Array.from(answer,n=>n.toString(16).padStart(2,"0")).join("");
   profiles.push({core:sha(core),index,label,mode:m?"chain":"stream",packet,plan,width});
 }
 if(profiles.length!==3)throw Error("profile count");
 files["contexts.json"]=sha(JSON.stringify(profiles)+"\n");
 const sums=Object.keys(files).sort().map(k=>files[k]+"  "+k+"\n").join("");
 return {profiles,files:Object.keys(files).length,inventory_sha256:sha(sums)};
}

function replay(read,sha){
 const need=(x,k)=>{if(!x)throw Error(k)};
 const part=(filename,id)=>{
   const source=read(filename);
   need(sha(source)===id,"input "+filename);
   return source;
 };
 const old=part("../hia_a64_owner/owner.hepta","f95d3d39c37d4943359ebe3884f400e91484fbb8134fe11c2c2f28ddf6b05992");
 const status=part("../hia_a64_status/status.hepta","9643db0fcc43864e05828031958a70c715c9be46dfa344e377b97e17db4344c6");
 const raw=part("owner_status.hepta","bbf0c95704275a61a1f3741c21e1c0a8c210e6c41422fd0e4ca11d6829949ed0");
 const probe=part("owner_status_probe.hepta","b8477d20acae15a3df8fef469d5c4be043a87dfdb25679b457af5978d1491af3");
 const owner=old.split(/\n(?=fn )/),source=status.split(/\n(?=fn )/);
 const relocate=s=>s.replace(/\bf([0-9]+)\(/g,(_,n)=>"f"+(Number(n)+1)+"(");
 need(owner[76]===relocate(source[75]),"same helper");
 owner[77]=relocate(source[76]);
 need(raw===owner.join("\n"),"single startup function");
 const earlier=compileLimited(old),merged=compileLimited(raw);
 function build(run,text){
    const p=run(Uint8Array.from(text,c=>c.charCodeAt(0)),1<<20);
    need(p.output!==null,"compilation");
    return {source:sha(text),identity:sha(p.output),blocks:p.fuel,bytes:p.count,
            header:sha(p.output.slice(240,8192)),body:sha(p.output.slice(8192))};
 }
 const first=build(earlier,raw),self=build(merged,raw);
 need(first.identity==="32597cde2d590126ffae9eb21dd2b2dd513080c306585ef9fd6e04a4e844e1de"&&
      self.identity==="86ebf99e2b0b1254dde3caadb40df14a626b8eed6732253e83776e7e1f8a5337"&&
      first.header!==self.header&&first.body===self.body,"reviewed host images");
 const fixed={
   "inspect_loop_pair.hepta": "cac7d828c4db20b7f89c35149dc37a4954cf82c46cb317399895062b32cc5d35",
   "recommend_loop.hepta": "02fbbd88b8f710611ecd74f44503bea81a3201da163ade069a082842a15a57a9",
   "standalone_x86_loop.hepta": "82c94be4a6b683febb0ff7e08981d9bfce7e71312774953fa5f9deaea7f82a44",
   "standalone_arm_loop.hepta": "5d12fad23132ff2dff4a2236cb6e6af5b81bfdfed821704a821d7c376bfba5c3"
};
 const programs={},identities={};
 for(let [name,hash] of Object.entries(fixed)){
    const image=build(merged,part(name,hash));
    need(image.header===self.header&&image.bytes===65536,"updated header");
    programs[name]=image;identities[name]=image.identity;
 }
 const before=build(earlier,probe),after=build(merged,probe);
 need(before.header===first.header&&after.header===self.header&&before.body===after.body&&
      before.identity==="96ac00cf450b56a531b1d800cc17b575a69241d8f4a8e758574ec8fa249213fd"&&
      after.identity==="a39bea7c9df1c8d84623c031e7c5530d6ec3f4db0f371bef4e508080d6e1ce9b",
      "reviewed probe pair");
 const kit=vectors(read,sha,self.identity,identities);
 need(kit.inventory_sha256==="d3a5bd7db6261329aa2885a4145e17e9d6d7ac981c700b8d914d6b6374a15303","inventory");
 return {schema:"hepta.hia.owner-status-v8.v1",old:first,self,programs,probe:{old:before,new:after},
         kit,machine_code_executed:false,device_execution:false}
}

const read=name=>fs.readFileSync(path.resolve(__dirname,name),"utf8");
const sha=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
console.log(JSON.stringify(replay(read,sha)));
