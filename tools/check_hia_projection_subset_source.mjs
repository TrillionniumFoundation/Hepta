// Bounded source spelling and local SSA/call/edge audit, not the original Core verifier.
// Grammar is the explicit no-export/no-return-loans subset actually emitted here,
// read from Hepta f182aaaa.../hepta/hia_agent_assembly.py. No HIA instruction is executed.
(function auditHiaSource(source){
"use strict";
const NAME="[A-Za-z_][A-Za-z_0-9]{0,127}",OP="[A-Za-z_][A-Za-z_0-9.]{0,127}";
function need(x,s){if(!x)throw Error(s);}
need(typeof source==="string"&&source.length<=1048576,"bounded ASCII source");
need(!/[^\x09\x0a\x0d\x20-\x7e]/.test(source),"source audit uses explicit ASCII subset");
const lines=source.split("\n");need(lines.length<=16384,"line limit");
const R={
 header:new RegExp("^hia-asm\\.v1\\s+(\\S+)\\s+("+NAME+")$"),
 fn:new RegExp("^fn\\s+("+NAME+")\\(([^()]*)\\)\\s*->\\s*\\(([^()]*)\\)\\s+effects\\(([^()]*)\\)\\s+entry\\(("+NAME+")\\)$"),
 block:new RegExp("^block\\s+("+NAME+")\\(([^()]*)\\)$"),
 ins:new RegExp("^([^=]+)\\s*=\\s*("+OP+")\\(([^()]*)\\)(?:\\s+(.*))?$"),
 ret:/^ret\(([^()]*)\)$/,
 jump:new RegExp("^jump\\s+("+NAME+")\\(([^()]*)\\)$"),
 branch:new RegExp("^branch\\s+("+NAME+")\\s+("+NAME+")\\(([^()]*)\\)\\s+("+NAME+")\\(([^()]*)\\)$")
};
const nameRe=new RegExp("^"+NAME+"$"),paramRe=new RegExp("^("+NAME+")\\s*:\\s*("+NAME+")$");
function list(s){if(!s.trim())return[];const a=s.split(",").map(x=>x.trim());need(a.length<=256&&a.every(x=>x.length),"bounded explicit comma list");return a;}
function names(s){const a=list(s);need(a.every(x=>nameRe.test(x)),"ASCII names");return a;}
function params(s){return list(s).map(x=>{const m=x.match(paramRe);need(m,"explicit typed parameter");return{name:m[1],type:m[2]};});}
function attrs(s,op){
 if(s===undefined)return{};
 if(op==="const"){const m=s.match(/^\{\s*"value"\s*:\s*(-?[0-9]+|true|false)\s*\}$/);need(m,"exact literal const attribute subset");return{value_token:m[1]};}
 const x=JSON.parse(s);need(x&&typeof x==="object"&&!Array.isArray(x),"attribute object");
 need(op==="call"&&Object.keys(x).join(",")==="function"&&typeof x.function==="string"&&nameRe.test(x.function),"explicit call attribute subset");return x;
}
const doc={schema:null,module:null,functions:[]};let fn=null,block=null,ops=0,blocks=0;
for(let li=0;li<lines.length;li++){
 let line=lines[li];need(line.length<=16384,"line length");need(!line.replace(/\r$/,"").includes("\r"),"CRLF only");line=line.replace(/\r$/,"").trim();if(!line)continue;
 if(doc.schema===null){const m=line.match(R.header);need(m&&m[1]==="hepta.hia.program.v11","explicit v11 header");doc.schema=m[1];doc.module=m[2];continue;}
 if(fn===null){const m=line.match(R.fn);need(m,"function header line "+(li+1));fn={name:m[1],params:params(m[2]),returns:names(m[3]),effects:names(m[4]),entry:m[5],blocks:[]};doc.functions.push(fn);block=null;continue;}
 if(line==="end"){need(block&&block.term,"end after terminator");fn=null;block=null;continue;}
 let m=line.match(R.block);
 if(m){need(!block||block.term,"previous block terminator");block={id:m[1],params:params(m[2]),ops:[],term:null};fn.blocks.push(block);blocks++;continue;}
 need(block&&!block.term,"instruction/terminator in current block line "+(li+1));
 if((m=line.match(R.ret)))block.term={op:"ret",values:names(m[1])};
 else if((m=line.match(R.jump)))block.term={op:"jump",target:m[1],args:names(m[2])};
 else if((m=line.match(R.branch)))block.term={op:"branch",cond:m[1],then:{target:m[2],args:names(m[3])},else:{target:m[4],args:names(m[5])}};
 else if((m=line.match(R.ins))){block.ops.push({op:m[2],args:names(m[3]),out:m[1].trim()==="_"?[]:params(m[1]),attrs:attrs(m[4],m[2])});ops++;}
 else throw Error("unsupported explicit source line "+(li+1));
}
need(doc.schema&&fn===null,"complete source document");
need(doc.functions.length<=128&&blocks<=1536&&ops<=8192,"unchanged stricter author capacity envelope");
const fns=new Map();for(const f of doc.functions){need(!fns.has(f.name),"unique function");fns.set(f.name,f);}
need(doc.functions[0].name==="f0","one original borrowed entry first");
const ints=new Set(["u8","u16","u32","u64","i8","i16","i32","i64","usize"]);
const scalars=new Set([...ints,"bool"]);const resources=new Set(["readbuf","mutbuf"]);
const allTypes=new Set([...scalars,...resources,"f64"]);
let callCount=0,maxSsa=0,maxArgs=0,borrowScopes=0;
const rows=[];
for(const f of doc.functions){
 need(f.params.every(p=>allTypes.has(p.type))&&f.returns.every(t=>allTypes.has(t)),"closed type inventory");
 need(f.returns.length<=3,"original selfhost private return tuple limit3");
 need(f.effects.every(x=>["read","write","trap","alloc"].includes(x))&&new Set(f.effects).size===f.effects.length,"effects inventory");
 const bs=new Map();for(const b of f.blocks){need(!bs.has(b.id),"unique block");bs.set(b.id,b);}
 const entry=bs.get(f.entry);need(entry&&JSON.stringify(entry.params)===JSON.stringify(f.params),"explicit entry params");
 const ssa=new Set(),required=new Set();
 for(const b of f.blocks){
  const env=new Map(),loans=new Map();
  need(b.params.length<=16,"original edge argument limit");maxArgs=Math.max(maxArgs,b.params.length);
  for(const p of b.params){need(!ssa.has(p.name)&&allTypes.has(p.type),"unique typed SSA");ssa.add(p.name);env.set(p.name,p.type);}
  const type=n=>{need(env.has(n),"out-of-block/undefined SSA "+f.name+"/"+b.id+"/"+n);return env.get(n);};
  function sig(op,actual,out,wanted,result,effects=[]){need(JSON.stringify(actual)===JSON.stringify(wanted)&&JSON.stringify(out)===JSON.stringify(result),"opcode signature "+op);for(const e of effects)required.add(e);}
  for(const ins of b.ops){
   const a=ins.args.map(type),o=ins.out.map(x=>x.type);const op=ins.op;
   need(a.length<=16&&o.length<=3,"original selfhost instruction argument/result limits");
   for(const name of ins.args)need(!loans.has(name),"parent view suspended while child read loan is live");
   if(op==="const"){
    need(a.length===0&&o.length===1&&scalars.has(o[0])&&Object.keys(ins.attrs).join(",")==="value_token","scalar const");
    const t=ins.attrs.value_token;
    if(o[0]==="bool")need(t==="true"||t==="false","boolean literal");else{
     need(/^-?[0-9]+$/.test(t),"integer literal");
     const n=BigInt(t),signed=o[0][0]==="i",width=o[0]==="usize"?64:Number(o[0].slice(1));
     const lo=signed?-(1n<<BigInt(width-1)):0n,hi=signed?(1n<<BigInt(width-1))-1n:(1n<<BigInt(width))-1n;
     need(n>=lo&&n<=hi,"in-range exact integer literal");
    }
   }else if(op==="call"){
    const c=fns.get(ins.attrs.function);need(c,"existing explicit callee");
    sig(op,a,o,c.params.map(x=>x.type),c.returns,c.effects);callCount++;
   }else{
    need(Object.keys(ins.attrs).length===0,"no extra opcode attributes");
    if(op==="f64.from_bits.checked")sig(op,a,o,["u64"],["f64"],["trap"]);
    else if(op==="f64.to_bits")sig(op,a,o,["f64"],["u64"]);
    else if(["f64.add.rne.checked","f64.mul.rne.checked","f64.div.rne.checked"].includes(op))sig(op,a,o,["f64","f64"],["f64"],["trap"]);
    else if(/^int\.(add|sub|mul)\.checked$/.test(op)){need(a.length===2&&ints.has(a[0])&&a[0]===a[1]&&o.length===1&&o[0]===a[0],"integer same-type operation");required.add("trap");}
    else if(/^compare\.(eq|ne|lt|le|gt|ge)$/.test(op)){need(a.length===2&&scalars.has(a[0])&&a[0]===a[1]&&o.join(",")==="bool","original scalar-only comparison");}
    else if(op==="bool.and")sig(op,a,o,["bool","bool"],["bool"]);
    else if(op==="bool.not")sig(op,a,o,["bool"],["bool"]);
    else if(op==="bit.and"||op==="bit.xor")sig(op,a,o,["u64","u64"],["u64"]);
    else if(op==="select"){need(a.length===3&&a[0]==="bool"&&scalars.has(a[1])&&a[1]===a[2]&&o.length===1&&o[0]===a[1],"scalar-only select");}
    else if(op==="buffer.len"){need(a.length===1&&resources.has(a[0])&&o.join(",")==="usize","buffer length");}
    else if(op==="buffer.load.u64.le"){need(a.length===2&&resources.has(a[0])&&a[1]==="usize"&&o.join(",")==="u64","word load");required.add("read");required.add("trap");}
    else if(op==="buffer.store.u64.le")sig(op,a,o,["mutbuf","usize","u64"],[],["write","trap"]);
    else if(op==="buffer.fill")sig(op,a,o,["mutbuf","u8"],[],["write"]);
    else if(op==="buffer.fill_range")sig(op,a,o,["mutbuf","usize","usize","u8"],[],["write","trap"]);
    else if(op==="buffer.copy")sig(op,a,o,["mutbuf","readbuf","usize"],[],["read","write","trap"]);
    else if(op==="buffer.copy_range")sig(op,a,o,["mutbuf","readbuf","usize","usize","usize"],[],["read","write","trap"]);
    else if(op==="borrow.read"){sig(op,a,o,["mutbuf"],["readbuf"]);loans.set(ins.args[0],ins.out[0].name);borrowScopes++;}
    else if(op==="loan.end"){sig(op,a,o,["readbuf"],[]);const parent=[...loans.entries()].find(x=>x[1]===ins.args[0]);need(parent,"local loan end");loans.delete(parent[0]);}
    else throw Error("unimplemented source audit opcode "+op);
   }
   for(const out of ins.out){need(!ssa.has(out.name)&&allTypes.has(out.type),"unique output SSA "+out.name);ssa.add(out.name);env.set(out.name,out.type);}
  }
  need(loans.size===0,"local read loan closes in same block in this source");
  const t=b.term;need(t,"explicit terminator");
  function edge(e){const target=bs.get(e.target);need(target,"target block");need(JSON.stringify(e.args.map(type))===JSON.stringify(target.params.map(x=>x.type)),"edge arity/types");const rs=e.args.filter(n=>resources.has(type(n)));need(new Set(rs).size===rs.length,"no duplicated edge view");}
  if(t.op==="ret")need(JSON.stringify(t.values.map(type))===JSON.stringify(f.returns),"return types");
  else if(t.op==="jump")edge(t);
  else{need(type(t.cond)==="bool","branch predicate");edge(t.then);edge(t.else);}
 }
 for(const e of required)need(f.effects.includes(e),"declared effect closure "+f.name+"/"+e);
 need(f.blocks.length<=256&&ssa.size<=2048,"original per-function capacity");
 maxSsa=Math.max(maxSsa,ssa.size);
 rows.push({name:f.name,blocks:f.blocks.length,ops:f.blocks.reduce((n,b)=>n+b.ops.length,0),ssa:ssa.size,effects:f.effects,required_effects:[...required].sort()});
}
return{schema:"hepta.hcsn.projection.syntax-local-graph.v1",status:"SOURCE_SPELLING_AND_LOCAL_GRAPH_MATCH",module:doc.module,functions:doc.functions.length,blocks,operations:ops,max_function_ssa:maxSsa,max_block_args:maxArgs,call_sites:callCount,closed_local_read_loans:borrowScopes,rows,original_assembler_run:false,original_Core_verifier_run:false,VM_or_native_or_model_run:false,unsupported_authority_inference:false};
})
