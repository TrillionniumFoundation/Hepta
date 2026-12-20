// Text construction only: no HIA evaluator, model, host nonlinear evaluation or native call.
(function constructHcsnProjectionSubset(originalLawStepSource,U){
"use strict";
if(typeof originalLawStepSource!=="string"||!U)throw Error("complete fixed State source and integrity helper required");
const lb=U.bytes(originalLawStepSource);
if(lb.length!==32966||U.sha256(lb)!=="fbb4b1b5dd50af107fee783090be09e6c415086203ae64978aed3b3211f690ca")throw Error("fixed original State source pin");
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
// A finite scan preserves every checked bitcast, including unused raw model factors.
{
 const f=new F("f_finite",[],["read","trap"]);
 let [s,base,n]=f.block("b0",["readbuf","usize","usize"]);f.jump("b_loop",[s,base,n,f.c("usize",0)]);
 let j;[s,base,n,j]=f.block("b_loop",["readbuf","usize","usize","usize"]);
 f.branch(f.ilt(j,n),"b_word",[s,base,n,j],"b_ok",[]);
 [s,base,n,j]=f.block("b_word",["readbuf","usize","usize","usize"]);
 f.at(s,base,j);f.jump("b_loop",[s,base,n,f.iadd(j,f.c("usize",1))]);
 f.block("b_ok",[]);f.ret();
}
{
 const f=new F("f_normalize",["f64"],["trap"]);
 const[b]=f.block("b0",["f64"]);
 const span=f.sub(f.fc(-0.05),f.fc(-0.45));
 f.ret(f.sub(f.div(f.mul(f.fc(2),f.sub(b,f.fc(-0.45))),span),f.fc(1)));
}
// Exact original active-sum, age-sum, then escape grouping.
{
 const f=new F("f_mass",["f64"],["read","trap"]);
 let[s,base,c]=f.block("b0",["readbuf","usize","usize"]);
 f.jump("b_active",[s,base,c,f.c("usize",0),f.fc(0)]);
 let j,sa,sq;[s,base,c,j,sa]=f.block("b_active",["readbuf","usize","usize","usize","f64"]);
 f.branch(f.ilt(j,f.c("usize",40)),"b_a_word",[s,base,c,j,sa],"b_age",[s,base,c,f.c("usize",0),sa,f.fc(0)]);
 [s,base,c,j,sa]=f.block("b_a_word",["readbuf","usize","usize","usize","f64"]);
 f.jump("b_active",[s,base,c,f.iadd(j,f.c("usize",1)),f.add(sa,f.at(s,base,f.idx(8,c,40,j)))]);
 [s,base,c,j,sa,sq]=f.block("b_age",["readbuf","usize","usize","usize","f64","f64"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_q_word",[s,base,c,j,sa,sq],"b_total",[s,base,c,sa,sq]);
 [s,base,c,j,sa,sq]=f.block("b_q_word",["readbuf","usize","usize","usize","f64","f64"]);
 f.jump("b_age",[s,base,c,f.iadd(j,f.c("usize",1)),sa,f.add(sq,f.at(s,base,f.idx(328,c,8,j)))]);
 [s,base,c,sa,sq]=f.block("b_total",["readbuf","usize","usize","f64","f64"]);
 f.ret(f.add(f.add(sa,sq),f.at(s,base,f.idx(392,c,1))));
}
// A context is count:u64, accumulated[4], events[8], maximum_error, minimum_probability.
// At count zero its fourteen F64 words must be the exact original +0/.../+1 initializer.
{
 const f=new F("f_context",["u32"],["read","trap"]);
 let[s,base,min,max]=f.block("b0",["readbuf","usize","u64","u64"]);
 const n=f.emit("buffer.load.u64.le",[s,base],"u64");
 const bounds=f.and(f.emit("compare.ge",[n,min],"bool"),f.emit("compare.le",[n,max],"bool"));
 f.branch(bounds,"b_finite",[s,base,n],"b_bad",[]);
 let count;[s,base,count]=f.block("b_finite",["readbuf","usize","u64"]);
 f.call("f_finite",[s,f.iadd(base,f.c("usize",8)),f.c("usize",14)]);
 f.branch(f.eq(count,f.c("u64",0)),"b_zero",[s,base,f.c("usize",1)],"b_ok",[]);
 let j;[s,base,j]=f.block("b_zero",["readbuf","usize","usize"]);
 f.branch(f.ilt(j,f.c("usize",15)),"b_zero_word",[s,base,j],"b_ok",[]);
 [s,base,j]=f.block("b_zero_word",["readbuf","usize","usize"]);
 const bits=f.emit("buffer.load.u64.le",[s,f.off(base,j)],"u64");
 const expected=f.emit("select",[f.eq(j,f.c("usize",14)),f.c("u64",word(1)),f.c("u64",0)],"u64");
 f.branch(f.eq(bits,expected),"b_zero",[s,base,f.iadd(j,f.c("usize",1))],"b_bad",[]);
 f.block("b_ok",[]);f.code(0);f.block("b_bad",[]);f.code(12);
}
// One phase observation. Host supplies typed PhaseFields and two original libm values.
// Three private results fit the original selfhost tuple ABI: call,risk,status.
{
 const f=new F("f_observe",["f64","f64","u32"],["read","trap"]);
 let[s,c]=f.block("b0",["readbuf","usize"]);
 const k=f.load(s,f.c("usize",4600)),scale=f.load(s,f.c("usize",4608));
 const b=f.at(s,1360,c),gap=f.sub(f.fc(0.2),b);
 const hit=f.at(s,5464,c),em1=f.at(s,5528,c);
 const psi=f.mul(hit,f.sub(f.fc(2),hit));
 const den=f.sub(f.fc(1),f.mul(f.load(s,f.c("usize",5320)),psi));
 f.branch(f.lt(f.fc(0),den),"b_constants",[s,c,k,scale,b,gap,psi,den,em1],"b_bad",[]);
 let kk,sc,bb,gg,ps,de,em;
 [s,c,kk,sc,bb,gg,ps,de,em]=f.block("b_constants",["readbuf","usize","f64","f64","f64","f64","f64","f64","f64"]);
 const amplitude=f.div(f.load(s,f.c("usize",5328)),de);
 const intervention=f.mul(f.div(f.fc(1),f.fc(0.5)),f.add(bb,f.div(f.mul(f.mul(f.fc(0.25),f.fc(0.25)),kk),f.mul(f.fc(2),f.fc(0.5)))));
 const resetValue=f.add(intervention,f.mul(f.div(f.fc(1),f.mul(f.fc(0.5),kk)),f.add(f.mul(kk,gg),em)));
 f.jump("b_active",[s,c,amplitude,ps,intervention,resetValue,sc,f.c("usize",0),f.fc(0),f.fc(0)]);
 let amp,pr,iv,rv,j,cs,rs;
 [s,c,amp,pr,iv,rv,sc,j,cs,rs]=f.block("b_active",["readbuf","usize","f64","f64","f64","f64","f64","usize","f64","f64"]);
 f.branch(f.ilt(j,f.c("usize",40)),"b_active_word",[s,c,amp,pr,iv,rv,sc,j,cs,rs],"b_start_age",[s,c,amp,pr,iv,rv,sc,cs,rs]);
 [s,c,amp,pr,iv,rv,sc,j,cs,rs]=f.block("b_active_word",["readbuf","usize","f64","f64","f64","f64","f64","usize","f64","f64"]);
 const mass=f.at(s,1360,f.idx(8,c,40,j));
 f.jump("b_active",[s,c,amp,pr,iv,rv,sc,f.iadd(j,f.c("usize",1)),f.add(cs,f.mul(mass,f.at(s,4616,j))),f.add(rs,f.mul(mass,f.at(s,4936,j)))]);
 [s,c,amp,pr,iv,rv,sc,cs,rs]=f.block("b_start_age",["readbuf","usize","f64","f64","f64","f64","f64","f64","f64"]);
 f.jump("b_age",[s,c,iv,rv,sc,amp,pr,f.c("usize",0),cs,f.mul(amp,rs)]);
 [s,c,iv,rv,sc,amp,pr,j,cs,rs]=f.block("b_age",["readbuf","usize","f64","f64","f64","f64","f64","usize","f64","f64"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_age_word",[s,c,iv,rv,sc,amp,pr,j,cs,rs],"b_done",[cs,rs]);
 [s,c,iv,rv,sc,amp,pr,j,cs,rs]=f.block("b_age_word",["readbuf","usize","f64","f64","f64","f64","f64","usize","f64","f64"]);
 const q=f.at(s,1360,f.idx(328,c,8,j)),wait=f.at(s,5256,j);
 const callTerm=f.div(f.mul(q,f.sub(f.mul(wait,rv),iv)),sc);
 const newCall=f.add(cs,callTerm);
 const riskTerm=f.mul(f.mul(q,wait),f.mul(amp,pr));
 const newRisk=f.add(rs,riskTerm);
 f.jump("b_age",[s,c,iv,rv,sc,amp,pr,f.iadd(j,f.c("usize",1)),newCall,newRisk]);
 [cs,rs]=f.block("b_done",["f64","f64"]);f.ret(cs,rs,f.c("u32",0));
 f.block("b_bad",[]);f.ret(f.fc(0),f.fc(0),f.c("u32",11));
}
// Bias-first input projection, signed phase feedback, old-boundary self and lower layer.
{
 const f=new F("f_drive_cell",["u32"],["read","write","trap"]);
 let[s,w,c]=f.block("b0",["readbuf","mutbuf","usize"]);
 const arg=f.mul(f.neg(f.load(s,f.c("usize",4600))),f.sub(f.fc(0.2),f.at(s,1360,c)));
 const[call,risk,code]=f.call("f_observe",[s,c],["f64","f64","u32"]);
 f.branch(f.eq(code,f.c("u32",0)),"b_observed",[s,w,c,call,risk,arg],"b_return",[code]);
 let co,ri,ar;
 [s,w,c,co,ri,ar]=f.block("b_observed",["readbuf","mutbuf","usize","f64","f64","f64"]);
 f.put(w,0,c,ar);
 f.put(w,128,f.imul(c,f.c("usize",2)),co);
 f.put(w,128,f.iadd(f.imul(c,f.c("usize",2)),f.c("usize",1)),ri);
 const bias=f.at(s,32,f.iadd(f.c("usize",20),c));
 f.branch(f.ilt(c,f.c("usize",4)),"b_input",[s,w,c,co,ri,f.c("usize",0),bias],"b_feedback",[s,w,c,co,ri,bias]);
 let j,value;
 [s,w,c,co,ri,j,value]=f.block("b_input",["readbuf","mutbuf","usize","f64","f64","usize","f64"]);
 f.branch(f.ilt(j,f.c("usize",5)),"b_input_word",[s,w,c,co,ri,j,value],"b_feedback",[s,w,c,co,ri,value]);
 [s,w,c,co,ri,j,value]=f.block("b_input_word",["readbuf","mutbuf","usize","f64","f64","usize","f64"]);
 const term=f.mul(f.at(s,4560,j),f.at(s,32,f.iadd(f.imul(c,f.c("usize",5)),j)));
 f.jump("b_input",[s,w,c,co,ri,f.iadd(j,f.c("usize",1)),f.add(value,term)]);
 [s,w,c,co,ri,value]=f.block("b_feedback",["readbuf","mutbuf","usize","f64","f64","f64"]);
 const g0=f.at(s,5336,f.imul(c,f.c("usize",2)));
 const g1=f.at(s,5336,f.iadd(f.imul(c,f.c("usize",2)),f.c("usize",1)));
 const feedback=f.add(f.mul(f.neg(g0),co),f.mul(g1,ri));
 const withFeedback=f.add(value,feedback);
 const withSelf=f.add(withFeedback,f.mul(f.at(s,32,f.iadd(f.c("usize",44),c)),f.at(w,64,c)));
 f.branch(f.ilt(c,f.c("usize",4)),"b_done",[w,c,withSelf],"b_lower",[s,w,c,f.c("usize",0),withSelf]);
 [s,w,c,j,value]=f.block("b_lower",["readbuf","mutbuf","usize","usize","f64"]);
 f.branch(f.ilt(j,f.c("usize",4)),"b_lower_word",[s,w,c,j,value],"b_done",[w,c,value]);
 [s,w,c,j,value]=f.block("b_lower_word",["readbuf","mutbuf","usize","usize","f64"]);
 const crossIndex=f.iadd(f.iadd(f.c("usize",52),f.imul(f.isub(c,f.c("usize",4)),f.c("usize",4))),j);
 const cross=f.mul(f.at(w,64,j),f.at(s,32,crossIndex));
 f.jump("b_lower",[s,w,c,f.iadd(j,f.c("usize",1)),f.add(value,cross)]);
 [w,c,value]=f.block("b_done",["mutbuf","usize","f64"]);f.put(w,256,c,value);f.code(0);
 const[status]=f.block("b_return",["u32"]);f.ret(status);
}
{
 const f=new F("f_project",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 f.finite(s,32,695);
 const status=f.call("f_validate",[s,f.c("usize",1360)],"u32");
 f.branch(f.eq(status,f.c("u32",0)),"b_constants",[s,out,w],"b_return",[status]);
 [s,out,w]=f.block("b_constants",["readbuf","mutbuf","mutbuf"]);
 const k=f.load(s,f.c("usize",4600)),scale=f.load(s,f.c("usize",4608));
 let ok=f.and(f.lt(f.fc(0),k),f.lt(f.fc(0),scale));
 ok=f.and(ok,f.unit(f.load(s,f.c("usize",5320))));
 ok=f.and(ok,f.unit(f.load(s,f.c("usize",5328))));
 f.branch(ok,"b_gains",[s,out,w,f.c("usize",0)],"b_bad",[]);
 let j;
 [s,out,w,j]=f.block("b_gains",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(j,f.c("usize",16)),"b_gain",[s,out,w,j],"b_units",[s,out,w,f.c("usize",0)]);
 [s,out,w,j]=f.block("b_gain",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.lt(f.fc(0),f.at(s,5336,j)),"b_gains",[s,out,w,f.iadd(j,f.c("usize",1))],"b_bad",[]);
 [s,out,w,j]=f.block("b_units",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_unit",[s,out,w,j],"b_clear",[s,out,w]);
 [s,out,w,j]=f.block("b_unit",["readbuf","mutbuf","mutbuf","usize"]);
 const em=f.at(s,5528,j);
 let good=f.and(f.unit(f.at(s,5256,j)),f.unit(f.at(s,5464,j)));
 good=f.and(good,f.and(f.le(f.fc(-1),em),f.le(em,f.fc(0))));
 f.branch(good,"b_units",[s,out,w,f.iadd(j,f.c("usize",1))],"b_bad",[]);
 [s,out,w]=f.block("b_clear",["readbuf","mutbuf","mutbuf"]);f.clear(w);
 f.jump("b_normalized",[s,out,w,f.c("usize",0)]);
 [s,out,w,j]=f.block("b_normalized",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_normalized_word",[s,out,w,j],"b_cells",[s,out,w,f.c("usize",0)]);
 [s,out,w,j]=f.block("b_normalized_word",["readbuf","mutbuf","mutbuf","usize"]);
 f.put(w,64,j,f.call("f_normalize",[f.at(s,1360,j)],"f64"));
 f.jump("b_normalized",[s,out,w,f.iadd(j,f.c("usize",1))]);
 [s,out,w,j]=f.block("b_cells",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(j,f.c("usize",8)),"b_cell",[s,out,w,j],"b_publish",[out,w]);
 [s,out,w,j]=f.block("b_cell",["readbuf","mutbuf","mutbuf","usize"]);
 const code=f.call("f_drive_cell",[s,w,j],"u32");
 f.branch(f.eq(code,f.c("u32",0)),"b_cells",[s,out,w,f.iadd(j,f.c("usize",1))],"b_return",[code]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,320);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
 f.block("b_bad",[]);f.code(10);
}
// Sigmoid output is explicitly host supplied. No exp is claimed here.
// Output is byte-for-byte the existing State kernel's 3296-byte input frame.
{
 const f=new F("f_velocity_frame",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 f.finite(s,32,416);
 const status=f.call("f_validate",[s,f.c("usize",32)],"u32");
 f.branch(f.eq(status,f.c("u32",0)),"b_prepare",[s,out,w],"b_return",[status]);
 [s,out,w]=f.block("b_prepare",["readbuf","mutbuf","mutbuf"]);
 f.clear(w);
 for(const[i,v]of[magic("HLQ011\u0000\u0000"),400,8,1].entries())f.emit("buffer.store.u64.le",[w,f.c("usize",8*i),f.c("u64",v)]);
 f.rangeCopy(w,s,32,32,3200);
 f.jump("b_loop",[s,out,w,f.c("usize",0)]);
 let c;
 [s,out,w,c]=f.block("b_loop",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(c,f.c("usize",8)),"b_word",[s,out,w,c],"b_publish",[out,w]);
 [s,out,w,c]=f.block("b_word",["readbuf","mutbuf","mutbuf","usize"]);
 const sig=f.at(s,3296,c);
 f.branch(f.unit(sig),"b_velocity",[s,out,w,c,sig],"b_bad",[]);
 let p;
 [s,out,w,c,p]=f.block("b_velocity",["readbuf","mutbuf","mutbuf","usize","f64"]);
 const span=f.sub(f.fc(-0.05),f.fc(-0.45)),target=f.add(f.fc(-0.45),f.mul(span,p));
 const velocity=f.mul(f.fc(1.5),f.sub(target,f.at(s,32,c)));
 f.put(w,3232,c,velocity);
 f.jump("b_loop",[s,out,w,f.iadd(c,f.c("usize",1))]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,3296);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
 f.block("b_bad",[]);f.code(10);
}
// Consume one successful State-kernel output, preserve the full original diagnostic ordering.
{
 const f=new F("f_accumulate",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const context=f.call("f_context",[s,f.c("usize",32),f.c("u64",0),f.c("u64",16383)],"u32");
 f.branch(f.eq(context,f.c("u32",0)),"b_state",[s,out,w],"b_return",[context]);
 [s,out,w]=f.block("b_state",["readbuf","mutbuf","mutbuf"]);
 f.finite(s,152,408);
 const state=f.call("f_validate",[s,f.c("usize",152)],"u32");
 f.branch(f.eq(state,f.c("u32",0)),"b_prepare",[s,out,w],"b_return",[state]);
 [s,out,w]=f.block("b_prepare",["readbuf","mutbuf","mutbuf"]);
 f.rangeCopy(w,s,0,32,120);
 const oldCount=f.emit("buffer.load.u64.le",[s,f.c("usize",32)],"u64");
 f.emit("buffer.store.u64.le",[w,f.c("usize",0),f.iadd(oldCount,f.c("u64",1),"u64")]);
 f.jump("b_cells",[s,out,w,f.c("usize",0)]);
 let c;
 [s,out,w,c]=f.block("b_cells",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(c,f.c("usize",8)),"b_event",[s,out,w,c],"b_accum",[s,out,w,f.c("usize",0)]);
 [s,out,w,c]=f.block("b_event",["readbuf","mutbuf","mutbuf","usize"]);
 const event=f.at(s,3352,c);
 f.put(w,40,c,f.add(f.at(w,40,c),event));
 const mass=f.call("f_mass",[s,f.c("usize",152),c],"f64");
 const err=f.abs(f.sub(mass,f.fc(1))),previous=f.load(w,f.c("usize",104));
 f.store(w,f.c("usize",104),f.choose(f.lt(previous,err),err,previous));
 f.jump("b_minimum",[s,out,w,c,f.c("usize",0)]);
 let j;
 [s,out,w,c,j]=f.block("b_minimum",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.branch(f.ilt(j,f.c("usize",48)),"b_min_choice",[s,out,w,c,j],"b_cells",[s,out,w,f.iadd(c,f.c("usize",1))]);
 [s,out,w,c,j]=f.block("b_min_choice",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.branch(f.ilt(j,f.c("usize",40)),"b_min_active",[s,out,w,c,j],"b_min_age",[s,out,w,c,j]);
 [s,out,w,c,j]=f.block("b_min_active",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.jump("b_min_apply",[s,out,w,c,j,f.at(s,152,f.idx(8,c,40,j))]);
 [s,out,w,c,j]=f.block("b_min_age",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.jump("b_min_apply",[s,out,w,c,j,f.at(s,152,f.idx(328,c,8,f.isub(j,f.c("usize",40))))]);
 let x;
 [s,out,w,c,j,x]=f.block("b_min_apply",["readbuf","mutbuf","mutbuf","usize","usize","f64"]);
 const oldMin=f.load(w,f.c("usize",112));
 f.store(w,f.c("usize",112),f.choose(f.lt(x,oldMin),x,oldMin));
 f.jump("b_minimum",[s,out,w,c,f.iadd(j,f.c("usize",1))]);
 [s,out,w,j]=f.block("b_accum",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(j,f.c("usize",4)),"b_accum_word",[s,out,w,j],"b_publish",[out,w]);
 [s,out,w,j]=f.block("b_accum_word",["readbuf","mutbuf","mutbuf","usize"]);
 const b=f.at(s,152,f.iadd(f.c("usize",4),j)),z=f.call("f_normalize",[b],"f64");
 f.put(w,8,j,f.add(f.at(w,8,j),z));
 f.jump("b_accum",[s,out,w,f.iadd(j,f.c("usize",1))]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,120);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
}
// Original mean/final features, published in the EXISTING HF10 readout ABI.
// The already-present 90-weight readout program remains byte-identical.
{
 const f=new F("f_readout_frame",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 f.finite(s,32,166);
 const context=f.call("f_context",[s,f.c("usize",1360),f.c("u64",1),f.c("u64",16384)],"u32");
 f.branch(f.eq(context,f.c("u32",0)),"b_state",[s,out,w],"b_return",[context]);
 [s,out,w]=f.block("b_state",["readbuf","mutbuf","mutbuf"]);
 const state=f.call("f_validate",[s,f.c("usize",1480)],"u32");
 f.branch(f.eq(state,f.c("u32",0)),"b_prepare",[s,out,w],"b_return",[state]);
 [s,out,w]=f.block("b_prepare",["readbuf","mutbuf","mutbuf"]);
 f.clear(w);
 for(const[i,v]of[808535624,166,8,10].entries())f.emit("buffer.store.u64.le",[w,f.c("usize",8*i),f.c("u64",v)]);
 f.rangeCopy(w,s,32,32,1328);
 const count=f.emit("buffer.load.u64.le",[s,f.c("usize",1360)],"u64");
 // For 1<=count<=16384, from_bits(bits(2^52)+count)-2^52 is exact.
 const encoded=f.iadd(f.c("u64",word(4503599627370496)),count,"u64");
 const n=f.sub(f.emit("f64.from_bits.checked",[encoded],"f64"),f.fc(4503599627370496));
 f.jump("b_features",[s,out,w,n,f.c("usize",0)]);
 let nf,j;
 [s,out,w,nf,j]=f.block("b_features",["readbuf","mutbuf","mutbuf","f64","usize"]);
 f.branch(f.ilt(j,f.c("usize",4)),"b_feature",[s,out,w,nf,j],"b_publish",[out,w]);
 [s,out,w,nf,j]=f.block("b_feature",["readbuf","mutbuf","mutbuf","f64","usize"]);
 f.put(w,1360,j,f.div(f.at(s,1368,j),nf));
 f.put(w,1360,f.iadd(j,f.c("usize",4)),f.call("f_normalize",[f.at(s,1480,f.iadd(j,f.c("usize",4)))],"f64"));
 f.jump("b_features",[s,out,w,nf,f.iadd(j,f.c("usize",1))]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,1424);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
}
// Learned initial sigmoids are supplied, while boundary formation/B3 deposition are HIA.
{
 const f=new F("f_initial",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 f.finite(s,32,174);f.clear(w);f.jump("b_cells",[s,out,w,f.c("usize",0)]);
 let c;
 [s,out,w,c]=f.block("b_cells",["readbuf","mutbuf","mutbuf","usize"]);
 f.branch(f.ilt(c,f.c("usize",8)),"b_sigmoid",[s,out,w,c],"b_validate",[out,w]);
 [s,out,w,c]=f.block("b_sigmoid",["readbuf","mutbuf","mutbuf","usize"]);
 const p=f.at(s,1360,c);
 f.branch(f.unit(p),"b_boundary",[s,out,w,c,p],"b_bad",[]);
 let sig;
 [s,out,w,c,sig]=f.block("b_boundary",["readbuf","mutbuf","mutbuf","usize","f64"]);
 const b=f.add(f.fc(-0.45),f.mul(f.sub(f.fc(-0.05),f.fc(-0.45)),sig));
 f.put(w,0,c,b);
 const code=f.call("f_deposit",[w,b],"u32");
 f.branch(f.eq(code,f.c("u32",0)),"b_copy",[s,out,w,c,f.c("usize",0)],"b_return",[code]);
 let j;
 [s,out,w,c,j]=f.block("b_copy",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.branch(f.ilt(j,f.c("usize",40)),"b_copy_word",[s,out,w,c,j],"b_cells",[s,out,w,f.iadd(c,f.c("usize",1))]);
 [s,out,w,c,j]=f.block("b_copy_word",["readbuf","mutbuf","mutbuf","usize","usize"]);
 const bits=f.emit("buffer.load.u64.le",[w,f.off(3264,j)],"u64");
 f.emit("buffer.store.u64.le",[w,f.off(0,f.idx(8,c,40,j)),bits]);
 f.jump("b_copy",[s,out,w,c,f.iadd(j,f.c("usize",1))]);
 [out,w]=f.block("b_validate",["mutbuf","mutbuf"]);
 const view=f.emit("borrow.read",[w],"readbuf");
 const status=f.call("f_validate",[view,f.c("usize",0)],"u32");f.emit("loan.end",[view]);
 f.branch(f.eq(status,f.c("u32",0)),"b_publish",[out,w],"b_return",[status]);
 [out,w]=f.block("b_publish",["mutbuf","mutbuf"]);f.publish(out,w,3200);
 const[rc]=f.block("b_return",["u32"]);f.ret(rc);
 f.block("b_bad",[]);f.code(10);
}
// No schema default is changed. One borrowed entry selects an exact typed frame.
const modes=[
 {op:1,name:"projection_drive",fn:"f_project",input:5592,output:320,scratch:320},
 {op:2,name:"target_to_law_frame",fn:"f_velocity_frame",input:3360,output:3296,scratch:3296},
 {op:3,name:"sequence_accumulate",fn:"f_accumulate",input:3416,output:120,scratch:120},
 {op:4,name:"features_to_original_readout",fn:"f_readout_frame",input:4680,output:1424,scratch:1424},
 {op:5,name:"initial_state",fn:"f_initial",input:1424,output:3200,scratch:3584}
];
{
 const f=new F("f0",["u32"],["read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const len=f.emit("buffer.len",[s],"usize");
 f.branch(f.emit("compare.ge",[len,f.c("usize",32)],"bool"),"b_header",[s,out,w],"b_bad_length",[]);
 [s,out,w]=f.block("b_header",["readbuf","mutbuf","mutbuf"]);
 let good=null;
 for(const[i,v]of[[0,magic("HCQX011\u0000")],[2,1],[3,0]]){
  const same=f.eq(f.emit("buffer.load.u64.le",[s,f.c("usize",8*i)],"u64"),f.c("u64",v));
  good=good===null?same:f.and(good,same);
 }
 const op=f.emit("buffer.load.u64.le",[s,f.c("usize",8)],"u64");
 f.branch(good,"b_mode_1",[s,out,w,op],"b_bad_header",[]);
 let which;
 for(const m of modes){
  [s,out,w,which]=f.block("b_mode_"+m.op,["readbuf","mutbuf","mutbuf","u64"]);
  f.branch(f.eq(which,f.c("u64",m.op)),"b_extent_"+m.op,[s,out,w],m.op===5?"b_bad_header":"b_mode_"+(m.op+1),m.op===5?[]:[s,out,w,which]);
  [s,out,w]=f.block("b_extent_"+m.op,["readbuf","mutbuf","mutbuf"]);
  const comparisons=[s,out,w].map((b,i)=>f.eq(f.emit("buffer.len",[b],"usize"),f.c("usize",[m.input,m.output,m.scratch][i])));
  f.branch(f.and(f.and(comparisons[0],comparisons[1]),comparisons[2]),"b_call_"+m.op,[s,out,w],"b_bad_length",[]);
  [s,out,w]=f.block("b_call_"+m.op,["readbuf","mutbuf","mutbuf"]);
  f.ret(f.call(m.fn,[s,out,w],"u32"));
 }
 f.block("b_bad_length",[]);f.code(1);
 f.block("b_bad_header",[]);f.code(2);
}
const ordered=[functions.find(f=>f.name==="f0"),...functions.filter(f=>f.name!=="f0")];
const typed=ps=>ps.map(p=>p.name+":"+p.type).join(",");
const lines=["hia-asm.v1 hepta.hia.program.v11 hcsn_projection_boundary_readout_v1"];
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
const helperPins={};
for(const name of ["f_le","f_validate","f_deposit"]){
 const start=originalLawStepSource.indexOf("fn "+name+"(");
 if(start<0||originalLawStepSource.indexOf("fn "+name+"(",start+1)>=0)throw Error("unique original helper "+name);
 const end=originalLawStepSource.indexOf("\nend\n",start);
 if(end<0)throw Error("complete original helper");
 const text=originalLawStepSource.slice(start,end+5);
 lines.push(text.trimEnd());
 const raw=U.bytes(text);helperPins[name]={bytes:raw.length,sha256:U.sha256(raw),git_blob:U.gitblob(raw),copied_without_text_change:true};
}
return {source:lines.join("\n")+"\n",modes,functions:ordered.map(f=>({name:f.name,params:f.entryParams,returns:f.returns,effects:f.effects,blocks:f.blocks,ssa_names:f.serial})),helper_pins:helperPins,numeric_constants:numericConstants,source_generation_only:true,HIA_or_model_executed:false};
})
