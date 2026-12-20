// Deterministic HIA source-text construction only. No nonlinear/VM/native call.
(function constructHcsnFiniteNonlinear(originalExpm1Source,literalCertificateSource,U){
"use strict";
function requirePin(text,bytes,sha,label){
 if(typeof text!=="string"||!U)throw Error(label+": complete text required");
 const b=U.bytes(text);if(b.length!==bytes||U.sha256(b)!==sha)throw Error(label+": exact source pin");
}
requirePin(originalExpm1Source,5971,"21dda80454d5d5f2b8eed41361e2b10d0374fddf1f6b3cc5f0ed7cf987a16dda","original expm1");
requirePin(literalCertificateSource,12968,"fb3a7d4fb27a7d0e0d646163aad68defc6bb2e34d51d4c56d4e479f08a20477d","rational literal certificate");
const cert=JSON.parse(literalCertificateSource);
if(cert.schema!=="hepta.hcsn-finite-nonlinear-literals.v1"||cert.cutoff.above.hex!=="0x40874910d52d3052"||cert.coefficients.length!==20)throw Error("literal certificate schema");
const Z=0n,O=0x3ff0000000000000n,TWO=0x4000000000000000n,HALF=0x3fe0000000000000n;
const SIGN=0x8000000000000000n,ABS=SIGN-1n,TINY=0x3c90000000000000n,FORTY=0x4044000000000000n;
const CUTOFF=BigInt(cert.cutoff.above.u64),functions=[];
function magic(s){if(s.length!==8)throw Error("8-byte magic");let v=0n;for(let i=0;i<8;i++)v|=BigInt(s.charCodeAt(i))<<BigInt(i*8);return v;}
class F{
 constructor(name,returns,effects){Object.assign(this,{name,returns,effects,blocks:[],serial:0,entry:null});functions.push(this);}
 block(id,types){const ps=types.map(type=>({name:"v"+this.serial++,type}));this.b={id,params:ps,ops:[],term:null};this.blocks.push(this.b);if(this.entry===null)this.entry=ps;return ps.map(x=>x.name);}
 emit(op,args,type=null,attrs={}){const types=type===null?[]:Array.isArray(type)?type:[type],out=types.map(type=>({name:"v"+this.serial++,type}));this.b.ops.push({op,args,out,attrs});return Array.isArray(type)?out.map(x=>x.name):out.length?out[0].name:null;}
 c(type,value){return this.emit("const",[],type,{value:String(value)});}
 bits(x){return this.emit("f64.to_bits",[x],"u64");}
 fword(w){return this.emit("f64.from_bits.checked",[this.c("u64",w)],"f64");}
 frombits(w){return this.emit("f64.from_bits.checked",[w],"f64");}
 band(a,w){return this.emit("bit.and",[a,this.c("u64",w)],"u64");}
 absbits(x){return this.band(this.bits(x),ABS);}
 cmp(op,a,b){return this.emit("compare."+op,[a,b],"bool");}
 eq(a,b){return this.cmp("eq",a,b);}
 and(a,b){return this.emit("bool.and",[a,b],"bool");}
 or(a,b){return this.emit("bool.or",[a,b],"bool");}
 nonnegative(bits,mag){return this.or(this.eq(this.band(bits,SIGN),this.c("u64",0)),this.eq(mag,this.c("u64",0)));}
 call(name,args,returns="f64"){return this.emit("call",args,returns,{function:name});}
 add(a,b){return this.emit("f64.add.rne.checked",[a,b],"f64");}
 mul(a,b){return this.emit("f64.mul.rne.checked",[a,b],"f64");}
 div(a,b){return this.emit("f64.div.rne.checked",[a,b],"f64");}
 neg(x){return this.frombits(this.emit("bit.xor",[this.bits(x),this.c("u64",SIGN)],"u64"));}
 iadd(a,b){return this.emit("int.add.checked",[a,b],"u64");}
 isub(a,b){return this.emit("int.sub.checked",[a,b],"u64");}
 jump(target,args=[]){this.b.term={op:"jump",target,args};}
 branch(cond,yes,yargs,no,nargs=[]){this.b.term={op:"branch",cond,yes,yargs,no,nargs};}
 ret(...values){this.b.term={op:"ret",values};}
 trap(){this.b.term={op:"trap"};}
 code(n){this.ret(this.c("u32",n));}
}
{
 const f=new F("f_exp_neg_abs",["f64"],["trap"]);let[x]=f.block("b0",["f64"]);
 const mag=f.absbits(x);
 f.branch(f.cmp("ge",mag,f.c("u64",CUTOFF)),"b_zero",[],"b_reduce",[f.frombits(mag),f.c("u64",0)]);
 let k;
 [x,k]=f.block("b_reduce",["f64","u64"]);
 f.branch(f.cmp("gt",f.bits(x),f.c("u64",TWO)),"b_count",[x,k],"b_base",[x,k]);
 [x,k]=f.block("b_count",["f64","u64"]);
 f.branch(f.cmp("lt",k,f.c("u64",9)),"b_half",[x,k],"b_bad",[]);
 [x,k]=f.block("b_half",["f64","u64"]);
 f.jump("b_reduce",[f.mul(x,f.fword(HALF)),f.iadd(k,f.c("u64",1))]);
 [x,k]=f.block("b_base",["f64","u64"]);
 const em=f.call("f_expm1_legacy",[f.neg(x)]);
 f.jump("b_square",[f.add(f.fword(O),em),k]);
 [x,k]=f.block("b_square",["f64","u64"]);
 f.branch(f.eq(k,f.c("u64",0)),"b_positive",[x],"b_square_one",[x,k]);
 [x,k]=f.block("b_square_one",["f64","u64"]);
 f.jump("b_square",[f.mul(x,x),f.isub(k,f.c("u64",1))]);
 [x]=f.block("b_positive",["f64"]);
 const bits=f.bits(x),zero=f.eq(bits,f.c("u64",0));
 f.ret(f.frombits(f.emit("select",[zero,f.c("u64",1),bits],"u64")));
 f.block("b_zero",[]);f.ret(f.fword(Z));
 f.block("b_bad",[]);f.trap();
}
{
 const f=new F("f_log1p_unit",["f64"],["trap"]);let[x]=f.block("b0",["f64"]);
 const bits=f.bits(x),mag=f.band(bits,ABS),ok=f.and(f.nonnegative(bits,mag),f.cmp("le",mag,f.c("u64",O)));
 f.branch(ok,"b_tiny",[x,mag],"b_bad",[]);
 let m;[x,m]=f.block("b_tiny",["f64","u64"]);
 f.branch(f.cmp("le",m,f.c("u64",TINY)),"b_return",[x],"b_poly",[x]);
 [x]=f.block("b_poly",["f64"]);
 const w=f.div(x,f.add(f.fword(TWO),x)),v=f.mul(w,w);
 let p=f.fword(BigInt(cert.coefficients[19].word.u64));
 for(let j=18;j>=0;j--)p=f.add(f.fword(BigInt(cert.coefficients[j].word.u64)),f.mul(v,p));
 f.ret(f.mul(f.mul(f.fword(TWO),w),p));
 [x]=f.block("b_return",["f64"]);f.ret(x);
 f.block("b_bad",[]);f.trap();
}
for(const [name,isSoftplus]of[["f_softplus",true],["f_sigmoid",false]]){
 const f=new F(name,["f64"],["trap"]);let[x]=f.block("b0",["f64"]);
 const bits=f.bits(x),mag=f.band(bits,ABS),positive=f.nonnegative(bits,mag);
 f.branch(f.and(positive,f.cmp("ge",mag,f.c("u64",FORTY))),"b_high",[x],"b_work",[x,positive]);
 [x]=f.block("b_high",["f64"]);f.ret(isSoftplus?x:f.fword(O));
 let pos;[x,pos]=f.block("b_work",["f64","bool"]);
 const e=f.call("f_exp_neg_abs",[x]);
 if(isSoftplus){
  const l=f.call("f_log1p_unit",[e]);
  f.branch(pos,"b_plus",[x,l],"b_minus",[l]);
  let y;[x,y]=f.block("b_plus",["f64","f64"]);f.ret(f.add(x,y));
  [y]=f.block("b_minus",["f64"]);f.ret(y);
 }else{
  const den=f.add(f.fword(O),e),num=f.frombits(f.emit("select",[pos,f.c("u64",O),f.bits(e)],"u64"));
  f.ret(f.div(num,den));
 }
}
const modes=[{op:1,name:"exp_neg_abs",fn:"f_exp_neg_abs"},{op:2,name:"log1p_unit",fn:"f_log1p_unit"},{op:3,name:"softplus",fn:"f_softplus"},{op:4,name:"sigmoid",fn:"f_sigmoid"}];
{
 const f=new F("f0",["u32"],["read","write","trap"]);let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const dims=[s,out,w].map((b,i)=>f.eq(f.emit("buffer.len",[b],"usize"),f.c("usize",[40,8,8][i])));
 f.branch(f.and(f.and(dims[0],dims[1]),dims[2]),"b_header",[s,out,w],"b_bad_length",[]);
 [s,out,w]=f.block("b_header",["readbuf","mutbuf","mutbuf"]);let good=null;
 for(const[i,v]of[[0,magic("HCNL011\u0000")],[2,1n],[3,0n]]){
  const test=f.eq(f.emit("buffer.load.u64.le",[s,f.c("usize",8*i)],"u64"),f.c("u64",v));good=good===null?test:f.and(good,test);
 }
 const op=f.emit("buffer.load.u64.le",[s,f.c("usize",8)],"u64");
 f.branch(good,"b_mode_1",[s,out,w,op],"b_bad_header",[]);
 let which;
 for(const m of modes){
  [s,out,w,which]=f.block("b_mode_"+m.op,["readbuf","mutbuf","mutbuf","u64"]);
  f.branch(f.eq(which,f.c("u64",m.op)),"b_input_"+m.op,[s,out,w],m.op===4?"b_bad_header":"b_mode_"+(m.op+1),m.op===4?[]:[s,out,w,which]);
  [s,out,w]=f.block("b_input_"+m.op,["readbuf","mutbuf","mutbuf"]);
  const word=f.emit("buffer.load.u64.le",[s,f.c("usize",32)],"u64"),x=f.frombits(word);
  if(m.op===2){
   const mag=f.band(word,ABS),domain=f.and(f.nonnegative(word,mag),f.cmp("le",mag,f.c("u64",O)));
   f.branch(domain,"b_log_call",[out,w,x],"b_bad_domain",[]);
   let y;[out,w,y]=f.block("b_log_call",["mutbuf","mutbuf","f64"]);f.jump("b_publish",[out,w,f.call(m.fn,[y])]);
  }else f.jump("b_publish",[out,w,f.call(m.fn,[x])]);
 }
 let value;[out,w,value]=f.block("b_publish",["mutbuf","mutbuf","f64"]);
 f.emit("buffer.store.u64.le",[w,f.c("usize",0),f.bits(value)]);
 const read=f.emit("borrow.read",[w],"readbuf");
 f.emit("buffer.copy",[out,read,f.c("usize",8)]);f.emit("loan.end",[read]);f.code(0);
 f.block("b_bad_length",[]);f.code(1);f.block("b_bad_header",[]);f.code(2);f.block("b_bad_domain",[]);f.code(3);
}
const ordered=[functions.find(f=>f.name==="f0"),...functions.filter(f=>f.name!=="f0")],typed=ps=>ps.map(x=>x.name+":"+x.type).join(",");
const lines=["hia-asm.v1 hepta.hia.program.v11 hcsn_finite_nonlinear_v1"];
for(const f of ordered){
 lines.push("fn "+f.name+"("+typed(f.entry)+") -> ("+f.returns.join(",")+") effects("+f.effects.join(",")+") entry(b0)");
 for(const b of f.blocks){
  if(!b.term)throw Error("unterminated source block");lines.push("block "+b.id+"("+typed(b.params)+")");
  for(const i of b.ops){
   const attrs=i.op==="const"?'{"value":'+i.attrs.value+'}':JSON.stringify(i.attrs);
   lines.push("  "+(i.out.length?typed(i.out):"_")+" = "+i.op+"("+i.args.join(",")+")"+(Object.keys(i.attrs).length?" "+attrs:""));
  }
  const t=b.term;
  if(t.op==="ret")lines.push("  ret("+t.values.join(",")+")");
  else if(t.op==="jump")lines.push("  jump "+t.target+"("+t.args.join(",")+")");
  else if(t.op==="branch")lines.push("  branch "+t.cond+" "+t.yes+"("+t.yargs.join(",")+") "+t.no+"("+t.nargs.join(",")+")");
  else if(t.op==="trap")lines.push("  trap user");
  else throw Error("terminator");
 }
 lines.push("end");
}
function extract(source,name){const needle="fn "+name+"(",i=source.indexOf(needle);if(i<0||source.indexOf(needle,i+1)>=0)throw Error("unique helper");const e=source.indexOf("\nend\n",i);if(e<0)throw Error("complete helper");return source.slice(i,e+5);}
const reused=[];
for(const[a,b]of[["f1","f_expm1_legacy"],["f2","f_expm1_clip"]]){
 const before=extract(originalExpm1Source,a),after=before.replace("fn "+a+"(","fn "+b+"(").replaceAll('{"function":"f2"}','{"function":"f_expm1_clip"}');
 lines.push(after.trimEnd());reused.push({before:a,after:b,before_sha256:U.sha256(U.bytes(before)),after_sha256:U.sha256(U.bytes(after)),arithmetic_or_domain_changed:false,only_identifiers_changed:true});
}
return{source:lines.join("\n")+"\n",modes,input_bytes:40,output_bytes:8,scratch_bytes:8,reused,literal_certificate_sha256:U.sha256(U.bytes(literalCertificateSource)),source_generation_only:true,nonlinear_or_VM_or_native_or_model_executed:false};
})
