// Source-text construction only; no HIA, VM, model or native evaluation.
(function constructHcsnSequence(parts,U){
"use strict";
if(!U||typeof parts!=="object"||parts===null)throw Error("complete pinned components required");
const required=[
 ["projection",65197,"c1e0184ab7e51f5e63603d082a929a7abab59ded","p_"],
 ["state",32966,"ee42879a78f388563caf5df5d3a9920c9e5ae70c","s_"],
 ["readout",30432,"7dde6ef54838451ab77c89d0c61f1af4ac816f8a","r_"],
 ["phase",23555,"d1cc0db43cdf5b79f49cbbd5bfc16e638741908f","ph_"],
 ["nonlinear",16994,"ccb3fc854eeb35b0c80dfa92ee65139cb8ae0bba","nl_"]
];
for(const [name,size,oid]of required){
 const raw=U.bytes(parts[name]);
 if(raw.length!==size||U.gitblob(raw)!==oid)throw Error("complete component pin: "+name);
}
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
 le(a,b){return this.call("p_f_le",[a,b],"bool");}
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
const L={
 STATE:0,CACHE:3200,GAINS:3936,CONTEXT:4064,PROJECTION:4184,BOUNDARY:4504,
 LAW_INPUT:4696,LAW_OUTPUT:7992,READOUT_INPUT:11256,LOGITS:12680,
 FINAL:12760,TARGET:16216,SCRATCH_FIXED:16384,TRACE_BYTES:3584,
 PARAMETER_INPUT:230,ROWS_INPUT:1558,OUTPUT_FIXED:3456
};
const statuses={OK:0,FRAME_EXTENT:1,FRAME_HEADER:2,CHECKPOINT_MAGIC:3,
 CHECKPOINT_VERSION:4,CHECKPOINT_SCALAR:5,CHECKPOINT_PARAMETER_COUNT:6,
 CHECKPOINT_TOPOLOGY:7,CHECKPOINT_SHAPE:8,CHECKPOINT_CONSTANTS:9,
 NONFINITE_PARAMETER:10,NONPOSITIVE_GAIN:11,INVALID_INPUT:12};
const stages=[
 {name:"cache",stage:1,fn:"q_cache",callee:"ph_f0",input:32,output:736,work:736,destination:L.CACHE},
 {name:"initial",stage:2,fn:"q_initial",callee:"p_f0",input:1424,output:3200,work:3584,destination:L.STATE},
 {name:"boundary",stage:3,fn:"q_boundary",callee:"ph_f0",input:3240,output:192,work:192,destination:L.BOUNDARY},
 {name:"projection",stage:4,fn:"q_projection",callee:"p_f0",input:5592,output:320,work:320,destination:L.PROJECTION},
 {name:"velocity",stage:5,fn:"q_velocity",callee:"p_f0",input:3360,output:3296,work:3296,destination:L.LAW_INPUT},
 {name:"law",stage:6,fn:"q_law",callee:"s_f0",input:3296,output:3264,work:3584,destination:L.LAW_OUTPUT},
 {name:"accumulate",stage:7,fn:"q_accumulate",callee:"p_f0",input:3416,output:120,work:120,destination:L.CONTEXT},
 {name:"features",stage:8,fn:"q_features",callee:"p_f0",input:4680,output:1424,work:1424,destination:L.READOUT_INPUT},
 {name:"readout",stage:9,fn:"q_readout",callee:"r_f0",input:1424,output:80,work:0,destination:L.LOGITS}
];
function cU(f,x){return typeof x==="number"?f.c("usize",x):x;}
function range(f,d,s,doff,soff,n){
 f.emit("buffer.copy_range",[d,s,cU(f,doff),cU(f,soff),cU(f,n)]);
}
function move(f,w,doff,soff,n){
 f.emit("buffer.move_within",[w,cU(f,doff),cU(f,soff),cU(f,n)]);
}
function rawStore(f,b,off,value){
 f.emit("buffer.store.u64.le",[b,f.c("usize",off),f.c("u64",value)]);
}
function header(f,b,tag,mode){
 rawStore(f,b,0,magic(tag));rawStore(f,b,8,mode);rawStore(f,b,16,1);rawStore(f,b,24,0);
}
function fromWorkspace(f,w,body){
 const ro=f.emit("borrow.read",[w],"readbuf");body(ro);f.emit("loan.end",[ro]);
}
function makeFrame(stage,fill){
 const f=new F(stage.fn,["u32"],["alloc","read","write","trap"]);
 const [s,w,index]=f.block("b0",["readbuf","mutbuf","usize"]);
 const owners=[stage.input,stage.output,stage.work].map(n=>f.emit("buffer.new",[f.c("usize",n)],"buffer"));
 const loans=owners.map(owner=>f.emit("borrow.mut",[owner],"mutbuf"));
 const [frame,out,work]=loans;
 fill(f,s,w,index,frame);
 const ro=f.emit("borrow.read",[frame],"readbuf");
 const status=f.call(stage.callee,[ro,out,work],"u32");
 f.emit("loan.end",[ro]);
 const result=f.emit("borrow.read",[out],"readbuf");
 range(f,w,result,stage.destination,0,stage.output);
 f.emit("loan.end",[result]);
 for(let i=loans.length-1;i>=0;i--)f.emit("loan.end",[loans[i]]);
 for(let i=owners.length-1;i>=0;i--)f.emit("owner.drop",[owners[i]]);
 f.ret(status);
}
makeFrame(stages[0],(f,s,w,i,frame)=>header(f,frame,"HCNP011\u0000",1));
makeFrame(stages[1],(f,s,w,i,frame)=>{
 header(f,frame,"HCQX011\u0000",5);
 range(f,frame,s,32,L.PARAMETER_INPUT,1328);
 for(let j=0;j<8;j++){
  const value=f.load(s,f.c("usize",L.PARAMETER_INPUT+(68+j)*8));
  f.store(frame,f.c("usize",1360+j*8),f.call("nl_f_sigmoid",[value],"f64"));
 }
});
makeFrame(stages[2],(f,s,w,i,frame)=>{
 header(f,frame,"HCNP011\u0000",2);
 fromWorkspace(f,w,ro=>{range(f,frame,ro,32,L.STATE,3200);range(f,frame,ro,3232,L.CACHE,8);});
});
makeFrame(stages[3],(f,s,w,i,frame)=>{
 header(f,frame,"HCQX011\u0000",1);
 range(f,frame,s,32,L.PARAMETER_INPUT,1328);
 range(f,frame,s,4560,f.iadd(f.c("usize",L.ROWS_INPUT),f.imul(i,f.c("usize",40))),40);
 fromWorkspace(f,w,ro=>{
  range(f,frame,ro,1360,L.STATE,3200);
  range(f,frame,ro,4600,L.CACHE,736);
  range(f,frame,ro,5336,L.GAINS,128);
  range(f,frame,ro,5464,L.BOUNDARY+64,64);
  range(f,frame,ro,5528,L.BOUNDARY+128,64);
 });
});
makeFrame(stages[4],(f,s,w,i,frame)=>{
 header(f,frame,"HCQX011\u0000",2);
 fromWorkspace(f,w,ro=>{range(f,frame,ro,32,L.STATE,3200);range(f,frame,ro,3232,L.PROJECTION+256,64);});
 for(let j=0;j<8;j++){
  const drive=f.load(frame,f.c("usize",3232+8*j));
  const sigmoid=f.call("nl_f_sigmoid",[drive],"f64");
  f.store(frame,f.c("usize",3296+8*j),sigmoid);
  // Duplicate checked target only populates trace; unchanged velocity
  // component computes the same expression for its own result.
  const span=f.sub(f.fc(-0.05),f.fc(-0.45));
  f.store(w,f.c("usize",L.TARGET+8*j),f.add(f.fc(-0.45),f.mul(span,sigmoid)));
 }
});
makeFrame(stages[5],(f,s,w,i,frame)=>{
 fromWorkspace(f,w,ro=>range(f,frame,ro,0,L.LAW_INPUT,3296));
});
makeFrame(stages[6],(f,s,w,i,frame)=>{
 header(f,frame,"HCQX011\u0000",3);
 fromWorkspace(f,w,ro=>{
  range(f,frame,ro,32,L.CONTEXT,120);
  range(f,frame,ro,152,L.LAW_OUTPUT,3264);
 });
});
makeFrame(stages[7],(f,s,w,i,frame)=>{
 header(f,frame,"HCQX011\u0000",4);
 range(f,frame,s,32,L.PARAMETER_INPUT,1328);
 fromWorkspace(f,w,ro=>{
  range(f,frame,ro,1360,L.CONTEXT,120);
  range(f,frame,ro,1480,L.STATE,3200);
 });
});
makeFrame(stages[8],(f,s,w,i,frame)=>{
 fromWorkspace(f,w,ro=>range(f,frame,ro,0,L.READOUT_INPUT,1424));
});

// Exact original HCSNQ001 prefix construction; no model is evaluated.
const prefix=new Uint8Array(198),pv=new DataView(prefix.buffer);let pp=0;
for(const c of "HCSNQ001")prefix[pp++]=c.charCodeAt(0);
for(const value of [1,1,7,166,1]){pv.setUint32(pp,value,false);pp+=4;}
for(const value of [8,4,5,10,40,8]){pv.setUint16(pp,value,false);pp+=2;}
for(const value of [-.5,.25,.5,1,.2,.1,-.45,-.05,1.5,2,.05]){pv.setFloat64(pp,value,true);pp+=8;}
for(const row of [[2,4,5,20],[1,8,1,8],[2,8,2,16],[1,24,1,24],[1,8,1,8],[2,8,10,80],[1,10,1,10]]){
 for(let j=0;j<3;j++){pv.setUint16(pp,row[j],false);pp+=2;}
 pv.setUint32(pp,row[3],false);pp+=4;
}
if(pp!==198)throw Error("fixed checkpoint prefix extent");
const prefixGroups=[
 {name:"magic",offset:0,size:8,code:3},{name:"version",offset:8,size:4,code:4},
 {name:"scalar",offset:12,size:4,code:5},{name:"counts",offset:16,size:8,code:6},
 {name:"topology",offset:24,size:4,code:7},{name:"dimensions",offset:28,size:12,code:8},
 {name:"constants",offset:40,size:88,code:9},{name:"shapes",offset:128,size:70,code:8}
];
{
 const f=new F("q_checkpoint",["u32"],["read","trap"]);
 let[s]=f.block("b0",["readbuf"]);f.jump("b_prefix_0",[s]);
 for(let g=0;g<prefixGroups.length;g++){
  [s]=f.block("b_prefix_"+g,["readbuf"]);const row=prefixGroups[g];let ok=null;
  for(let at=row.offset;at<row.offset+row.size;){
   let same;
   if(at+8<=row.offset+row.size){
    const literal=pv.getBigUint64(at,true).toString();
    same=f.eq(f.emit("buffer.load.u64.le",[s,f.c("usize",32+at)],"u64"),f.c("u64",literal));at+=8;
   }else{
    same=f.eq(f.emit("buffer.load",[s,f.c("usize",32+at)],"u8"),f.c("u8",prefix[at]));at++;
   }
   ok=ok===null?same:f.and(ok,same);
  }
  f.branch(ok,g+1===prefixGroups.length?"b_ok":"b_prefix_"+(g+1),
           g+1===prefixGroups.length?[]:[s],"b_reject_"+g,[]);
  f.block("b_reject_"+g,[]);f.code(row.code);
 }
 f.block("b_ok",[]);f.code(0);
}
{
 const f=new F("q_all_finite",["bool"],["read","trap"]);
 let[s,base,count]=f.block("b0",["readbuf","usize","usize"]);
 f.jump("b_loop",[s,base,count,f.c("usize",0)]);
 let j;[s,base,count,j]=f.block("b_loop",["readbuf","usize","usize","usize"]);
 f.branch(f.ilt(j,count),"b_word",[s,base,count,j],"b_yes",[]);
 [s,base,count,j]=f.block("b_word",["readbuf","usize","usize","usize"]);
 const bits=f.emit("buffer.load.u64.le",[s,f.off(base,j)],"u64");
 const exponent=f.emit("bit.and",[bits,f.c("u64","9218868437227405312")],"u64");
 const bad=f.eq(exponent,f.c("u64","9218868437227405312"));
 f.branch(bad,"b_no",[],"b_next",[s,base,count,j]);
 [s,base,count,j]=f.block("b_next",["readbuf","usize","usize","usize"]);
 f.jump("b_loop",[s,base,count,f.iadd(j,f.c("usize",1))]);
 f.block("b_yes",[]);f.ret(f.c("bool",true));
 f.block("b_no",[]);f.ret(f.c("bool",false));
}
{
 const f=new F("q_trace",[],["read","write","trap"]);
 const[w,index]=f.block("b0",["mutbuf","usize"]);
 const dest=f.iadd(f.c("usize",L.SCRATCH_FIXED),f.imul(index,f.c("usize",L.TRACE_BYTES)));
 for(const [d,s,n]of [[0,L.LAW_OUTPUT,3200],[3200,L.PROJECTION+128,128],
 [3328,L.PROJECTION+256,64],[3392,L.TARGET,64],[3456,L.LAW_INPUT+3232,64],
 [3520,L.LAW_OUTPUT+3200,64]]){
  move(f,w,f.iadd(dest,f.c("usize",d)),s,n);
 }
 f.ret();
}
{
 const f=new F("q_output",[],["read","write","trap"]);
 const[out,w,n,trace]=f.block("b0",["mutbuf","mutbuf","usize","usize"]);
 rawStore(f,w,L.FINAL,magic("HCSO011\u0000"));rawStore(f,w,L.FINAL+8,1);
 f.emit("buffer.store.u64.le",[w,f.c("usize",L.FINAL+16),f.emit("int.cast",[n],"u64",{mode:"checked"})]);
 f.emit("buffer.store.u64.le",[w,f.c("usize",L.FINAL+24),f.emit("int.cast",[trace],"u64",{mode:"checked"})]);
 for(const [d,s,z]of [[32,L.STATE,3200],[3232,L.READOUT_INPUT+1360,64],
 [3296,L.LOGITS,80],[3376,L.CONTEXT+40,64],[3440,L.CONTEXT+104,16]]){
  move(f,w,L.FINAL+d,s,z);
 }
 const ro=f.emit("borrow.read",[w],"readbuf");
 range(f,out,ro,0,L.FINAL,L.OUTPUT_FIXED);
 const traceBytes=f.imul(f.imul(n,trace),f.c("usize",L.TRACE_BYTES));
 range(f,out,ro,L.OUTPUT_FIXED,L.SCRATCH_FIXED,traceBytes);
 f.emit("loan.end",[ro]);f.ret();
}

{
 const f=new F("f0",["u32"],["alloc","read","write","trap"]);
 let[s,out,w]=f.block("b0",["readbuf","mutbuf","mutbuf"]);
 const longEnough=f.emit("compare.ge",[f.emit("buffer.len",[s],"usize"),f.c("usize",32)],"bool");
 f.branch(longEnough,"b_header",[s,out,w],"b_bad_length",[]);
 [s,out,w]=f.block("b_header",["readbuf","mutbuf","mutbuf"]);
 const tag=f.emit("buffer.load.u64.le",[s,f.c("usize",0)],"u64");
 const ver=f.emit("buffer.load.u64.le",[s,f.c("usize",8)],"u64");
 const count=f.emit("buffer.load.u64.le",[s,f.c("usize",16)],"u64");
 const flag=f.emit("buffer.load.u64.le",[s,f.c("usize",24)],"u64");
 let ok=f.and(f.eq(tag,f.c("u64",magic("HCSF011\u0000"))),f.eq(ver,f.c("u64",1)));
 ok=f.and(ok,f.emit("compare.le",[flag,f.c("u64",1)],"bool"));
 ok=f.and(ok,f.emit("compare.ge",[count,f.c("u64",1)],"bool"));
 ok=f.and(ok,f.emit("compare.le",[count,f.c("u64",16384)],"bool"));
 const n0=f.emit("int.cast",[count],"usize",{mode:"checked"}),tr0=f.emit("int.cast",[flag],"usize",{mode:"checked"});
 f.branch(ok,"b_extents",[s,out,w,n0,tr0],"b_bad_header",[]);
 let n,tr,i,j;
 [s,out,w,n,tr]=f.block("b_extents",["readbuf","mutbuf","mutbuf","usize","usize"]);
 const traceBytes=f.imul(f.imul(n,tr),f.c("usize",L.TRACE_BYTES));
 const expected=[f.iadd(f.c("usize",L.ROWS_INPUT),f.imul(n,f.c("usize",40))),
 f.iadd(f.c("usize",L.OUTPUT_FIXED),traceBytes),f.iadd(f.c("usize",L.SCRATCH_FIXED),traceBytes)];
 const ext=[s,out,w].map((b,j)=>f.eq(f.emit("buffer.len",[b],"usize"),expected[j]));
 f.branch(f.and(f.and(ext[0],ext[1]),ext[2]),"b_codec",[s,out,w,n,tr],"b_bad_length",[]);
 [s,out,w,n,tr]=f.block("b_codec",["readbuf","mutbuf","mutbuf","usize","usize"]);
 const codec=f.call("q_checkpoint",[s],"u32");
 f.branch(f.eq(codec,f.c("u32",0)),"b_finite",[s,out,w,n,tr],"b_return",[codec]);
 [s,out,w,n,tr]=f.block("b_finite",["readbuf","mutbuf","mutbuf","usize","usize"]);
 const finite=f.call("q_all_finite",[s,f.c("usize",L.PARAMETER_INPUT),f.c("usize",166)],"bool");
 f.branch(finite,"b_initialize",[s,out,w,n,tr],"b_nonfinite_parameter",[]);
 [s,out,w,n,tr]=f.block("b_initialize",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.clear(w);f.store(w,f.c("usize",L.CONTEXT+112),f.fc(1));
 f.jump("b_gains",[s,out,w,n,tr,f.c("usize",0)]);
 [s,out,w,n,tr,j]=f.block("b_gains",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 f.branch(f.ilt(j,f.c("usize",16)),"b_gain_word",[s,out,w,n,tr,j],"b_stage_cache",[s,out,w,n,tr]);
 [s,out,w,n,tr,j]=f.block("b_gain_word",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 const gain=f.call("nl_f_softplus",[f.at(s,L.PARAMETER_INPUT+28*8,j)],"f64");
 f.put(w,L.GAINS,j,gain);
 f.branch(f.lt(f.fc(0),gain),"b_gain_next",[s,out,w,n,tr,j],"b_nonpositive_gain",[]);
 [s,out,w,n,tr,j]=f.block("b_gain_next",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 f.jump("b_gains",[s,out,w,n,tr,f.iadd(j,f.c("usize",1))]);
 for(const stage of stages.slice(0,2)){
  [s,out,w,n,tr]=f.block("b_stage_"+stage.name,["readbuf","mutbuf","mutbuf","usize","usize"]);
  const code=f.call(stage.fn,[s,w,f.c("usize",0)],"u32");
  const mapped=f.iadd(f.c("u32",stage.stage*256),code,"u32");
  f.branch(f.eq(code,f.c("u32",0)),stage.stage===1?"b_stage_initial":"b_loop_start",
   [s,out,w,n,tr],"b_return",[mapped]);
 }
 [s,out,w,n,tr]=f.block("b_loop_start",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.jump("b_loop",[s,out,w,n,tr,f.c("usize",0)]);
 [s,out,w,n,tr,i]=f.block("b_loop",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 f.branch(f.ilt(i,n),"b_input",[s,out,w,n,tr,i],"b_stage_features",[s,out,w,n,tr]);
 [s,out,w,n,tr,i]=f.block("b_input",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 const row=f.iadd(f.c("usize",L.ROWS_INPUT),f.imul(i,f.c("usize",40)));
 const inputFinite=f.call("q_all_finite",[s,row,f.c("usize",5)],"bool");
 f.branch(inputFinite,"b_stage_boundary",[s,out,w,n,tr,i],"b_invalid_input",[]);
 const loopStages=stages.slice(2,7);
 for(let k=0;k<loopStages.length;k++){
  const stage=loopStages[k];
  [s,out,w,n,tr,i]=f.block("b_stage_"+stage.name,["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
  const code=f.call(stage.fn,[s,w,i],"u32");
  const mapped=f.iadd(f.c("u32",stage.stage*256),code,"u32");
  f.branch(f.eq(code,f.c("u32",0)),k+1===loopStages.length?"b_trace_mode":"b_stage_"+loopStages[k+1].name,
    [s,out,w,n,tr,i],"b_return",[mapped]);
 }
 [s,out,w,n,tr,i]=f.block("b_trace_mode",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 f.branch(f.eq(tr,f.c("usize",1)),"b_trace",[s,out,w,n,tr,i],"b_step_complete",[s,out,w,n,tr,i]);
 [s,out,w,n,tr,i]=f.block("b_trace",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 f.call("q_trace",[w,i]);f.jump("b_step_complete",[s,out,w,n,tr,i]);
 [s,out,w,n,tr,i]=f.block("b_step_complete",["readbuf","mutbuf","mutbuf","usize","usize","usize"]);
 move(f,w,L.STATE,L.LAW_OUTPUT,3200);
 f.jump("b_loop",[s,out,w,n,tr,f.iadd(i,f.c("usize",1))]);
 for(const stage of stages.slice(7)){
  [s,out,w,n,tr]=f.block("b_stage_"+stage.name,["readbuf","mutbuf","mutbuf","usize","usize"]);
  const code=f.call(stage.fn,[s,w,f.c("usize",0)],"u32");
  const mapped=f.iadd(f.c("u32",stage.stage*256),code,"u32");
  f.branch(f.eq(code,f.c("u32",0)),stage.stage===8?"b_stage_readout":"b_publish",[s,out,w,n,tr],"b_return",[mapped]);
 }
 [s,out,w,n,tr]=f.block("b_publish",["readbuf","mutbuf","mutbuf","usize","usize"]);
 f.call("q_output",[out,w,n,tr]);f.code(0);
 const[code]=f.block("b_return",["u32"]);f.ret(code);
 for(const [label,code]of [["bad_length",1],["bad_header",2],["nonfinite_parameter",10],["nonpositive_gain",11],["invalid_input",12]]){
  f.block("b_"+label,[]);f.code(code);
 }
}

const typed=ps=>ps.map(p=>p.name+":"+p.type).join(",");
const lines=["hia-asm.v1 hepta.hia.program.v11 hcsn_full166_sequence_v1"];
for(const f of [functions.find(f=>f.name==="f0"),...functions.filter(f=>f.name!=="f0")]){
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
for(const [component,,oid,prefix]of required){
 const text=parts[component],start=text.indexOf("\nfn ");
 if(start<0||!text.endsWith("\n"))throw Error("complete source function domain");
 const body=text.slice(start+1),names=Array.from(body.matchAll(/^fn ([A-Za-z0-9_]+)\(/gm),m=>m[1]);
 let renamed=body;
 for(const name of names){
  renamed=renamed.replace("fn "+name+"(","fn "+prefix+name+"(");
  renamed=renamed.replaceAll('{"function":"'+name+'"}','{"function":"'+prefix+name+'"}');
 }
 lines.push(renamed.trimEnd());
 reused.push({component,original_git_blob:oid,original_functions:names.length,prefix,
  original_body_sha256:U.sha256(U.bytes(body)),renamed_body_sha256:U.sha256(U.bytes(renamed)),
  only_function_identifiers_changed:true});
}
return {source:lines.join("\n")+"\n",layout:L,statuses,stages,prefix_hex:Array.from(prefix,b=>b.toString(16).padStart(2,"0")).join(""),
 prefix_groups:prefixGroups,numeric_constants:numericConstants,reused,
 source_construction_only:true,assembled:false,VM_or_native_or_model_executed:false};
})
