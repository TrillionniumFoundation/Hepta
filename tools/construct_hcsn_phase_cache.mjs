// Source-text construction only; no HIA, phase values, State or native execution.
(function constructHcsnNativePhase(originalLawStepSource,originalExpm1Source,U){
"use strict";
function requirePin(text,bytes,sha,name){
 if(typeof text!=="string"||!U)throw Error(name+": complete source and integrity helper required");
 const raw=U.bytes(text);
 if(raw.length!==bytes||U.sha256(raw)!==sha)throw Error(name+": exact source pin");
}
requirePin(originalLawStepSource,32966,"fbb4b1b5dd50af107fee783090be09e6c415086203ae64978aed3b3211f690ca","original State kernel");
requirePin(originalExpm1Source,5971,"21dda80454d5d5f2b8eed41361e2b10d0374fddf1f6b3cc5f0ed7cf987a16dda","original expm1[-2,0]");
const functions=[],numericConstants={};
const ALL="18446744073709551615",SIGN="9223372036854775808",ABS="9223372036854775807";
const word=x=>{const v=new DataView(new ArrayBuffer(8));v.setFloat64(0,x,true);return v.getBigUint64(0,true).toString();};
const magic=s=>{if(s.length!==8)throw Error("eight-byte magic");let w=0n;for(let i=0;i<8;i++)w|=BigInt(s.charCodeAt(i))<<BigInt(8*i);return w.toString();};
class F{
 constructor(name,returns,effects){this.name=name;this.returns=returns;this.effects=effects;this.blocks=[];this.serial=0;this.entryParams=null;functions.push(this);}
 block(id,types){const ps=types.map(type=>({name:"v"+this.serial++,type}));this.current={id,params:ps,ops:[],term:null};this.blocks.push(this.current);if(this.entryParams===null)this.entryParams=ps;return ps.map(p=>p.name);}
 emit(op,args,type=null,attrs={}){const types=type===null?[]:Array.isArray(type)?type:[type];const out=types.map(type=>({name:"v"+this.serial++,type}));this.current.ops.push({op,args,out,attrs});return Array.isArray(type)?out.map(x=>x.name):out.length?out[0].name:null;}
 c(type,value){return this.emit("const",[],type,{value});}
 fc(x){const w=word(x);numericConstants[w]=Object.is(x,-0)?"-0":String(x);return this.emit("f64.from_bits.checked",[this.c("u64",w)],"f64");}
 call(name,args,returns=null){return this.emit("call",args,returns,{function:name});}
 add(a,b){return this.emit("f64.add.rne.checked",[a,b],"f64");}
 mul(a,b){return this.emit("f64.mul.rne.checked",[a,b],"f64");}
 div(a,b){return this.emit("f64.div.rne.checked",[a,b],"f64");}
 neg(a){return this.emit("f64.from_bits.checked",[this.emit("bit.xor",[this.emit("f64.to_bits",[a],"u64"),this.c("u64",SIGN)],"u64")],"f64");}
 sub(a,b){return this.add(a,this.neg(b));}
 abs(a){return this.emit("f64.from_bits.checked",[this.emit("bit.and",[this.emit("f64.to_bits",[a],"u64"),this.c("u64",ABS)],"u64")],"f64");}
 le(a,b){return this.call("f_le",[a,b],"bool");}
 lt(a,b){return this.emit("bool.not",[this.le(b,a)],"bool");}
 and(a,b){return this.emit("bool.and",[a,b],"bool");}
 eq(a,b){return this.emit("compare.eq",[a,b],"bool");}
 ilt(a,b){return this.emit("compare.lt",[a,b],"bool");}
 iadd(a,b,type="usize"){return this.emit("int.add.checked",[a,b],type);}
 isub(a,b){return this.emit("int.sub.checked",[a,b],"usize");}
 imul(a,b){return this.emit("int.mul.checked",[a,b],"usize");}
 off(base,index){return this.iadd(typeof base==="number"?this.c("usize",base):base,this.imul(index,this.c("usize",8)));}
 idx(base,c,width,j=null){let x=this.iadd(this.c("usize",base),this.imul(c,this.c("usize",width)));return j===null?x:this.iadd(x,j);}
 load(b,o){return this.emit("f64.from_bits.checked",[this.emit("buffer.load.u64.le",[b,o],"u64")],"f64");}
 at(b,base,index){return this.load(b,this.off(base,index));}
 store(b,o,x){this.emit("buffer.store.u64.le",[b,o,this.emit("f64.to_bits",[x],"u64")]);}
 put(b,base,index,x){this.store(b,this.off(base,index),x);}
 choose(c,y,n){return this.emit("f64.from_bits.checked",[this.emit("select",[c,this.emit("f64.to_bits",[y],"u64"),this.emit("f64.to_bits",[n],"u64")],"u64")],"f64");}
 unit(x){return this.and(this.le(this.fc(0),x),this.le(x,this.fc(1)));}
 jump(target,args=[]){this.current.term={op:"jump",target,args};}
 branch(cond,target,args,other,otherArgs=[]){this.current.term={op:"branch",cond,then:{target,args},else:{target:other,args:otherArgs}};}
 ret(...values){this.current.term={op:"ret",values};}
 code(code){this.ret(this.c("u32",code));}
 finite(b,base,count){this.call("f_finite",[b,this.c("usize",base),this.c("usize",count)]);}
 publish(out,work,n){const ro=this.emit("borrow.read",[work],"readbuf");this.emit("buffer.copy",[out,ro,this.c("usize",n)]);this.emit("loan.end",[ro]);this.code(0);}
 clear(b){this.emit("buffer.fill",[b,this.c("u8",0)]);}
 rangeCopy(dst,src,doff,soff,n){this.emit("buffer.copy_range",[dst,src,this.c("usize",doff),this.c("usize",soff),this.c("usize",n)]);}
}

// The original fixed radicand is exactly 5/16. Subtract/add order is literal.
{
 const f=new F("f_kappa",["f64"],["trap"]);
 f.block("b0",[]);
 const mu=f.fc(-0.5),sigma=f.fc(0.25),rate=f.fc(0.5);
 const radicand=f.add(f.mul(mu,mu),f.mul(f.mul(f.mul(f.fc(2),rate),sigma),sigma));
 const root=f.emit("f64.sqrt.rne.checked",[radicand],"f64");
 f.ret(f.div(f.add(root,mu),f.mul(sigma,sigma)));
}
// Cache fields are emitted once: k,scale,call40,psi40,waiting8,delta,missing.
// exp(a)=RN64(1+expm1_profile(a)) is used only at a in [-2,0].
{
 const f=new F("f_phase_cache",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const k=f.call("f_kappa",[],"f64"),factor=f.div(f.fc(1),f.mul(f.fc(0.5),k));
 const kL=f.mul(k,f.fc(2));
 const emL=f.call("f_expm1",[f.mul(f.neg(k),f.fc(2))],"f64");
 const scale=f.mul(factor,f.add(kL,emL));
 f.branch(f.lt(f.fc(0),scale),"b_start",[out,w,k,factor,scale],"b_bad",[]);
 let kk,fac,sc,j,jhalf;
 [out,w,kk,fac,sc]=f.block("b_start",["mutbuf","mutbuf","f64","f64","f64"]);
 f.store(w,f.c("usize",0),kk);f.store(w,f.c("usize",8),sc);
 f.jump("b_samples",[out,w,kk,fac,sc,f.c("usize",0),f.fc(0.5)]);
 [out,w,kk,fac,sc,j,jhalf]=f.block("b_samples",["mutbuf","mutbuf","f64","f64","f64","usize","f64"]);
 f.branch(f.ilt(j,f.c("usize",40)),"b_sample",[out,w,kk,fac,sc,j,jhalf],"b_wait_start",[out,w]);
 [out,w,kk,fac,sc,j,jhalf]=f.block("b_sample",["mutbuf","mutbuf","f64","f64","f64","usize","f64"]);
 const y=f.mul(jhalf,f.fc(0.05)),ky=f.mul(kk,y),arg=f.mul(f.neg(kk),y);
 const em=f.call("f_expm1",[arg],"f64"),exp=f.add(f.fc(1),em);
 f.put(w,16,j,f.div(f.mul(fac,f.add(ky,em)),sc));
 f.put(w,336,j,f.mul(exp,f.sub(f.fc(2),exp)));
 f.jump("b_samples",[out,w,kk,fac,sc,f.iadd(j,f.c("usize",1)),f.add(jhalf,f.fc(1))]);
 [out,w]=f.block("b_wait_start",["mutbuf","mutbuf"]);
 f.jump("b_wait",[out,w,f.c("usize",0),f.fc(0.5)]);
 [out,w,j,jhalf]=f.block("b_wait",["mutbuf","mutbuf","usize","f64"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_wait_word",[out,w,j,jhalf],"b_discount",[out,w]);
 [out,w,j,jhalf]=f.block("b_wait_word",["mutbuf","mutbuf","usize","f64"]);
 const waitArg=f.mul(f.mul(f.fc(-0.5),jhalf),f.fc(0.0125));
 const waitEm=f.call("f_expm1",[waitArg],"f64");
 f.put(w,656,j,f.add(f.fc(1),waitEm));
 f.jump("b_wait",[out,w,f.iadd(j,f.c("usize",1)),f.add(jhalf,f.fc(1))]);
 [out,w]=f.block("b_discount",["mutbuf","mutbuf"]);
 const discountArg=f.mul(f.fc(-0.5),f.fc(0.1));
 const discountEm=f.call("f_expm1",[discountArg],"f64");
 f.store(w,f.c("usize",720),f.add(f.fc(1),discountEm));
 f.store(w,f.c("usize",728),f.neg(discountEm));
 f.publish(out,w,736);
 f.block("b_bad",[]);f.code(10);
}
// The full old State is checked by the byte-identical original helper.
// The supplied cache k must equal a fresh computation of the fixed kappa word.
// Only k is recomputed; this is not a per-step rebuild of the 92-word cache.
{
 const f=new F("f_boundary_pairs",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const code=f.call("f_validate",[s,f.c("usize",32)],"u32");
 f.branch(f.eq(code,f.c("u32",0)),"b_kappa",[s,out,w],"b_return",[code]);
 [s,out,w]=f.block("b_kappa",["readbuf","mutbuf","mutbuf"]);
 const supplied=f.load(s,f.c("usize",3232)),expected=f.call("f_kappa",[],"f64");
 const same=f.eq(f.emit("f64.to_bits",[supplied],"u64"),f.emit("f64.to_bits",[expected],"u64"));
 f.branch(same,"b_start",[s,out,w,supplied],"b_bad",[]);
 let k,c;
 [s,out,w,k]=f.block("b_start",["readbuf","mutbuf","mutbuf","f64"]);
 f.jump("b_loop",[s,out,w,k,f.c("usize",0)]);
 [s,out,w,k,c]=f.block("b_loop",["readbuf","mutbuf","mutbuf","f64","usize"]);
 f.branch(f.ilt(c,f.c("usize",8)),"b_word",[s,out,w,k,c],"b_publish",[out,w]);
 [s,out,w,k,c]=f.block("b_word",["readbuf","mutbuf","mutbuf","f64","usize"]);
 const gap=f.sub(f.fc(0.2),f.at(s,32,c)),arg=f.mul(f.neg(k),gap);
 const em=f.call("f_expm1",[arg],"f64");
 f.put(w,0,c,arg);f.put(w,64,c,f.add(f.fc(1),em));f.put(w,128,c,em);
 f.jump("b_loop",[s,out,w,k,f.iadd(c,f.c("usize",1))]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,192);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
 f.block("b_bad",[]);f.code(10);
}
const modes=[
 {op:1,name:"phase_cache",fn:"f_phase_cache",input:32,output:736,scratch:736},
 {op:2,name:"boundary_pairs",fn:"f_boundary_pairs",input:3240,output:192,scratch:192}
];
{
 const f=new F("f0",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 f.branch(f.emit("compare.ge",[f.emit("buffer.len",[s],"usize"),f.c("usize",32)],"bool"),"b_header",[s,out,w],"b_bad_length",[]);
 [s,out,w]=f.block("b_header",["readbuf","mutbuf","mutbuf"]);
 let good=null;
 for(const[i,v]of[[0,magic("HCNP011\u0000")],[2,1],[3,0]]){
  const eq=f.eq(f.emit("buffer.load.u64.le",[s,f.c("usize",i*8)],"u64"),f.c("u64",v));
  good=good===null?eq:f.and(good,eq);
 }
 const op=f.emit("buffer.load.u64.le",[s,f.c("usize",8)],"u64");
 f.branch(good,"b_mode_1",[s,out,w,op],"b_bad_header",[]);
 let which;
 for(const m of modes){
  [s,out,w,which]=f.block("b_mode_"+m.op,["readbuf","mutbuf","mutbuf","u64"]);
  f.branch(f.eq(which,f.c("u64",m.op)),"b_extent_"+m.op,[s,out,w],m.op===2?"b_bad_header":"b_mode_2",m.op===2?[]:[s,out,w,which]);
  [s,out,w]=f.block("b_extent_"+m.op,["readbuf","mutbuf","mutbuf"]);
  const lengths=[s,out,w].map((b,i)=>f.eq(f.emit("buffer.len",[b],"usize"),f.c("usize",[m.input,m.output,m.scratch][i])));
  f.branch(f.and(f.and(lengths[0],lengths[1]),lengths[2]),"b_call_"+m.op,[s,out,w],"b_bad_length",[]);
  [s,out,w]=f.block("b_call_"+m.op,["readbuf","mutbuf","mutbuf"]);f.ret(f.call(m.fn,[s,out,w],"u32"));
 }
 f.block("b_bad_length",[]);f.code(1);f.block("b_bad_header",[]);f.code(2);
}
const ordered=[functions.find(f=>f.name==="f0"),...functions.filter(f=>f.name!=="f0")];
const typed=ps=>ps.map(p=>p.name+":"+p.type).join(",");
const lines=["hia-asm.v1 hepta.hia.program.v11 hcsn_phase_cache_boundary_v1"];
for(const f of ordered){
 lines.push("fn "+f.name+"("+typed(f.entryParams)+") -> ("+f.returns.join(",")+") effects("+f.effects.join(",")+") entry(b0)");
 for(const b of f.blocks){
  if(b.term===null)throw Error("unterminated source block");
  lines.push("block "+b.id+"("+typed(b.params)+")");
  for(const op of b.ops){
   const attrs=op.op==="const"?'{"value":'+String(op.attrs.value)+'}':JSON.stringify(op.attrs);
   lines.push("  "+(op.out.length?typed(op.out):"_")+" = "+op.op+"("+op.args.join(",")+")"+(Object.keys(op.attrs).length?" "+attrs:""));
  }
  const t=b.term;
  if(t.op==="ret")lines.push("  ret("+t.values.join(",")+")");
  else if(t.op==="jump")lines.push("  jump "+t.target+"("+t.args.join(",")+")");
  else if(t.op==="branch")lines.push("  branch "+t.cond+" "+t.then.target+"("+t.then.args.join(",")+") "+t.else.target+"("+t.else.args.join(",")+")");
  else throw Error("source terminator");
 }
 lines.push("end");
}

const reused=[];
function extract(source,name){
 const needle="fn "+name+"(",start=source.indexOf(needle);
 if(start<0||source.indexOf(needle,start+1)>=0)throw Error("unique fixed helper "+name);
 const end=source.indexOf("\nend\n",start);
 if(end<0)throw Error("whole helper "+name);
 return source.slice(start,end+5);
}
for(const name of ["f_le","f_validate"]){
 const raw=extract(originalLawStepSource,name);lines.push(raw.trimEnd());
 reused.push({source:"original State",name,bytes:U.bytes(raw).length,sha256:U.sha256(U.bytes(raw)),changes:[]});
}
for(const [oldName,newName]of[["f1","f_expm1"],["f2","f_expm1_clip"]]){
 const before=extract(originalExpm1Source,oldName);
 let after=before.replace("fn "+oldName+"(","fn "+newName+"(");
 after=after.replaceAll('{"function":"f2"}','{"function":"f_expm1_clip"}');
 lines.push(after.trimEnd());
 reused.push({source:"original expm1[-2,0]",old_name:oldName,new_name:newName,
  before_sha256:U.sha256(U.bytes(before)),after_sha256:U.sha256(U.bytes(after)),
  arithmetic_or_domain_change:false,only_function_identifier_renames:true});
}
return {source:lines.join("\n")+"\n",modes,numeric_constants:numericConstants,reused,
 source_generation_only:true,HIA_or_model_executed:false};
})
