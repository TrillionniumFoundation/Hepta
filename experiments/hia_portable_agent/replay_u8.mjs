// Run from the Hepta tree root. Only the pinned snapshots are input.
// HIA instructions are interpreted. No produced machine code is executed.
const sources=[
  [
    "experiments/hia_multi_leaf/native/object.hepta",
    "e660b129e6ae9b558d43a14c460d33cef6b194867c8a3b731b2b3015d370c1ea"
  ],
  [
    "experiments/hia_multi_leaf/native/link.hepta",
    "5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418"
  ],
  [
    "experiments/hia_a64_leaf/object.hepta",
    "12cde5a86145fad09e78baedde1005fdfb1dfb925641095c5e77e274c508832f"
  ],
  [
    "experiments/hia_a64_leaf/link.hepta",
    "0d21b1b419bac49d630656c76fbdcd119924b1aae029fcf39ad9ac5ecb023cc4"
  ],
  [
    "experiments/hia_a64_jni/shared.hepta",
    "7774c89bc678399e220d19be8f80d9e8216c176c196b63a12b37fc0cbf6024b0"
  ],
  [
    "experiments/hia_a64_apple_kit/apple.hepta",
    "ba07c2ef9a152a6e07218a2ae1defaa04558b78aa00ed3697ced37d56e988432"
  ],
  [
    "experiments/hia_windows_kit/windows.hepta",
    "e52b2798f84d40e2cf87ce923a773b1ff4f6e4b82c527974c1dc6270c88327df"
  ]
];
const reports=[
  [
    "experiments/hia_multi_leaf/native/links.json",
    "2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5"
  ],
  [
    "experiments/hia_a64_leaf/observation.json",
    "c0c66b35ecdf50a5cfa994f6ce89223bcad8124154b47072c78eb2ba9eb2a0fe"
  ],
  [
    "experiments/hia_a64_apple_kit/observation.json",
    "e2aa65dc792a883b5f3641a2bb3446e2300b0a3b3f47260b3177c9d9e30627ab"
  ],
  [
    "experiments/hia_a64_jni/observation.json",
    "19376720487863c34a0f3855994a6d9e91deab9bce51b426fc83ef88b347651f"
  ],
  [
    "experiments/hia_windows_kit/observation.json",
    "910db7871346cc7e84d420a333ce53f4dae2ccee0380b1cefd7766d1bba7df86"
  ]
];

// Interpreter for the exact seven source snapshots below. This implements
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

function trial(compiler,tools,reports,sha,lim=1){
 const [xobj,xlink,obj,link,jni,apple,win]=tools.map(compiler);
 const tables=reports.map(r=>Object.fromEntries(r.rows.filter(x=>!x.mode||x.mode==="fold").map(row=>[row.plan,row])));
 const records=[],byProduct={},byNegative={};
 let checks=0,negatives=0,row;
 const check=(fn,input,key,want)=>{
   const {count,output}=fn(input);
   if(!output||sha(output)!==want)throw Error(key+" mismatch in "+row.plan);
   row.outputs[key]=[count,want];
   byProduct[key]=(byProduct[key]??0)+1;
   checks++;
   return output;
 };
 const reject=(fn,input,key)=>{
   const {count,output}=fn(input);
   if(output||count!==4294967295)throw Error(key+" did not return INVALID");
   byNegative[key]=(byNegative[key]??0)+1;
   negatives++;
 };
 const prefix=(a,b,data)=>{
   const result=new Uint8Array(data.length+16),v=new DataView(result.buffer);
   v.setBigUint64(0,BigInt(a),true);
   v.setBigUint64(8,BigInt(b),true);
   result.set(data,16);
   return result;
 };
 for(const plan of Object.keys(tables[0]).sort().slice(0,lim)){
   const [x,a,m,j,w]=tables.map(t=>t[plan]);
   if(new Set([x,a,m,j,w].map(r=>r.core)).size!==1)throw Error("mismatched Core");
   row={plan,core:x.core,outputs:{}};
   const wire=Uint8Array.from(plan+":combine",c=>c.charCodeAt(0));
   const x86=check(xobj,wire,"x86",x.fold.object);
   check(xlink,x86,"xlink",x.fold.image);
   const arm=check(obj,wire,"arm",a.fold.object_sha256);
   check(link,arm,"arm_link",a.fold.image_sha256);
   check(jni,arm,"jni",j.library.sha256);
   for(const [tag,name] of [[1,"macos"],[2,"ios"],[7,"ios-simulator"]]){
     const row=m.fold.targets[name];
     for(const i of [0,1])check(apple,prefix(tag,i,arm),name+(i?".a":".o"),i?row.archive:row.object);
   }
   for(const [tag,name] of [[0x8664,"x64"],[0xaa64,"arm64"]]){
     const row=w[name];
     for(const i of [0,1])check(win,prefix(tag,i,wire),"win-"+name+(i?".lib":".obj"),i?row.library:row.object);
   }
   const bad=wire.slice();bad[1]=42;
   reject(xobj,bad,"operator-x64");reject(obj,bad,"operator-arm");
   reject(win,prefix(0x8664,1,bad),"operator-win");
   const badO=arm.slice();badO[64]^=1;
   reject(link,badO,"operand-arm");reject(jni,badO,"operand-jni");reject(apple,prefix(7,1,badO),"operand-apple");
   records.push(row);
 }
 if(lim===62&&(records.length!==62||checks!==930||negatives!==372))
   throw Error("coverage");
 return {plans:records.length,checks,negatives,byProduct,byNegative,
         ordered_records_sha256:sha(JSON.stringify(records))};
}

function replay(read,sha){
  const pin=([name,want])=>{
    const file=read(name);
    if(sha(file)!==want)throw Error("snapshot mismatch "+name);
    return file;
  };
  const code=sources.map(pin);
  const data=reports.map(pin).map(blob=>JSON.parse(blob));
  return {schema:"hepta.hia.portable-u8.interpreted-replay.v1",
          revision:"c4d4b946680cc6fee497da9b033a3dab127ada8b",
          source_count:code.length,report_count:data.length,
          machine_code_executed:false,core_reverified:false,
          ...trial(compileLimited,code,data,sha,62)};
}

import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {pathToFileURL} from "node:url";
const read=name=>readFileSync(name,"utf8");
const sha=data=>createHash("sha256").update(data).digest("hex");
export {compileLimited,sources,reports,read,sha};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
  console.log(JSON.stringify(replay(read,sha),null,2));
}
