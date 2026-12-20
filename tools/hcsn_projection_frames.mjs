// Byte-only frame construction for the explicit HIA v11 subset.
// Does not compute a sigmoid, exponential, softplus, State step, feature or logit.
// Successful original call status/identity and host nonlinear provenance remain
// caller obligations; this module is not a receipt or authority implementation.
(function createHcsnProjectionFrames(){
"use strict";
const SIZES=Object.freeze({1:[5592,320,320],2:[3360,3296,3296],3:[3416,120,120],4:[4680,1424,1424],5:[1424,3200,3584]});
for(const shape of Object.values(SIZES))Object.freeze(shape);
const CONSTANTS=[-0.5,0.25,0.5,1,0.2,0.1,-0.45,-0.05,1.5,2,0.05];
const SHAPES=[[2,4,5,20],[1,8,1,8],[2,8,2,16],[1,24,1,24],[1,8,1,8],[2,8,10,80],[1,10,1,10]];
const MAGIC=Uint8Array.from([72,67,81,88,48,49,49,0]); // HCQX011\0
const view=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
function require(condition,message){if(!condition)throw Error(message);}
function raw(value,size,name){
 require(value instanceof Uint8Array&&value.byteLength===size,name+": exact Uint8Array extent");
 return value;
}
function finite(value,name){
 require(value.byteLength%8===0,name+": whole F64 words");
 const v=view(value);
 for(let p=0;p<value.byteLength;p+=8)require(((v.getBigUint64(p,true)>>52n)&2047n)!==2047n,name+": finite F64 word "+p/8);
 return value;
}
function words(value,size,name){return finite(raw(value,size,name),name);}
function bits(value){const b=new Uint8Array(8);view(b).setFloat64(0,value,true);return view(b).getBigUint64(0,true);}
function modelParameters(model){
 raw(model,1526,"HCSNQ001 model");const v=view(model);
 const magic=[72,67,83,78,81,48,48,49];
 for(let i=0;i<8;i++)require(model[i]===magic[i],"HCSNQ001 magic");
 let p=8;
 for(const expected of [1,1,7,166,1]){require(v.getUint32(p,false)===expected,"HCSNQ001 version/scalar/groups/count/topology");p+=4;}
 for(const expected of [8,4,5,10,40,8]){require(v.getUint16(p,false)===expected,"HCSNQ001 topology shape");p+=2;}
 for(const expected of CONSTANTS){require(v.getBigUint64(p,true)===bits(expected),"HCSNQ001 constant word");p+=8;}
 for(const [rank,d0,d1,count]of SHAPES){
  for(const expected of [rank,d0,d1]){require(v.getUint16(p,false)===expected,"HCSNQ001 tensor shape");p+=2;}
  require(v.getUint32(p,false)===count,"HCSNQ001 tensor count");p+=4;
 }
 require(p===198,"HCSNQ001 parameter offset");
 return words(model.subarray(198),1328,"HCSNQ001 parameter bytes");
}
function frame(operation){
 const shape=SIZES[operation];require(shape!==undefined,"operation1..5");
 const b=new Uint8Array(shape[0]);b.set(MAGIC,0);
 const v=view(b);v.setBigUint64(8,BigInt(operation),true);v.setBigUint64(16,1n,true);
 return b;
}
function checkedFrame(b,operation){
 raw(b,SIZES[operation][0],"subset frame");const v=view(b);
 for(let i=0;i<8;i++)require(b[i]===MAGIC[i],"subset magic");
 require(v.getBigUint64(8,true)===BigInt(operation)&&v.getBigUint64(16,true)===1n&&v.getBigUint64(24,true)===0n,"subset header");
 return b;
}
function parametersFromWire(model){
 // Structural/finite wire validation only. Original softplus-positive checks
 // require the host-produced gains and the corresponding HIA mode1 checks.
 return new Uint8Array(modelParameters(model));
}
function initialInput(model,sigmoidInitial){
 const out=frame(5);out.set(modelParameters(model),32);
 out.set(words(sigmoidInitial,64,"host sigmoid(initial)"),1360);return out;
}
function projectionInput(model,state,input,host){
 require(host!==null&&typeof host==="object","typed host fields object");
 const out=frame(1);out.set(modelParameters(model),32);
 out.set(words(state,3200,"old State400"),1360);
 out.set(words(input,40,"original external normalized input5"),4560);
 const specs=[
  ["k",4600,8],["call_scale",4608,8],["call",4616,320],
  ["psi",4936,320],["waiting",5256,64],["delta",5320,8],
  ["missing",5328,8],["gains",5336,128],["hit",5464,64],
  ["expm1_value",5528,64]
 ];
 for(const [name,offset,size]of specs)out.set(words(host[name],size,"host "+name),offset);
 return out;
}
function projectionView(output){
 words(output,320,"successful projection output");
 return Object.freeze({
  exp_argument:new Uint8Array(output.subarray(0,64)),
  normalized_old_boundary:new Uint8Array(output.subarray(64,128)),
  observations:new Uint8Array(output.subarray(128,256)),
  drive:new Uint8Array(output.subarray(256,320))
 });
}
function targetToLawInput(projectionFrame,projectionOutput,sigmoidDrive){
 // The old State bytes are copied from the exact submitted projection frame,
 // not accepted as a second independently supplied State argument.
 checkedFrame(projectionFrame,1);words(projectionOutput,320,"successful projection output");
 const out=frame(2);
 out.set(words(projectionFrame.subarray(1360,4560),3200,"projection old State"),32);
 out.set(projectionOutput.subarray(256,320),3232);
 out.set(words(sigmoidDrive,64,"host sigmoid(drive)"),3296);return out;
}
function originalLawInput(output){
 // This is the successful mode2 output, passed unchanged to the existing
 // hcsn_law_step_v1 program. No HIA execution occurs here.
 raw(output,3296,"successful target-to-law output");const v=view(output);
 const expected=[0x0000313130514c48n,400n,8n,1n];
 for(let i=0;i<4;i++)require(v.getBigUint64(8*i,true)===expected[i],"original law header");
 finite(output.subarray(32),"original law State/velocity");return new Uint8Array(output);
}
function lawView(output){
 words(output,3264,"successful original law output");
 return Object.freeze({state:new Uint8Array(output.subarray(0,3200)),events:new Uint8Array(output.subarray(3200))});
}
function contextInitial(){
 const out=new Uint8Array(120);view(out).setBigUint64(112,0x3ff0000000000000n,true);return out;
}
function context(value,minimum,maximum){
 raw(value,120,"Context120");const n=view(value).getBigUint64(0,true);
 require(n>=BigInt(minimum)&&n<=BigInt(maximum),"Context120 count");
 finite(value.subarray(8),"Context120 F64");
 if(n===0n){
  const v=view(value);
  for(let i=1;i<15;i++)require(v.getBigUint64(8*i,true)===(i===14?0x3ff0000000000000n:0n),"Context120 original zero initializer");
 }
 return value;
}
function accumulateInput(oldContext,successfulLawOutput){
 const out=frame(3);out.set(context(oldContext,0,16383),32);
 out.set(words(successfulLawOutput,3264,"successful original law State/events"),152);return out;
}
function readoutInput(model,finalContext,finalState){
 const out=frame(4);out.set(modelParameters(model),32);
 out.set(context(finalContext,1,16384),1360);
 out.set(words(finalState,3200,"final successful State400"),1480);return out;
}
function originalReadoutInput(output){
 raw(output,1424,"successful feature-to-readout output");const v=view(output);
 for(const [i,expected]of [808535624n,166n,8n,10n].entries())require(v.getBigUint64(8*i,true)===expected,"original HF10 header");
 finite(output.subarray(32),"HF10 model/features");return new Uint8Array(output);
}
function logits(output){return new Uint8Array(words(output,80,"successful original ten-logit output"));}
return Object.freeze({
 schema:"hepta.hcsn.projection-byte-frames.v1",
 sizes:SIZES,parametersFromWire,initialInput,projectionInput,projectionView,
 targetToLawInput,originalLawInput,lawView,contextInitial,accumulateInput,
 readoutInput,originalReadoutInput,logits,
 computes_model:false,authenticates_call_receipts:false,
 condition:"Use only successful original HIA outputs bound to the exact submitted frame; host nonlinear values retain their own provenance."
});
})
