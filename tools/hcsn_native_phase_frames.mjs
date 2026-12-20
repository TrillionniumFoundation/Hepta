// Byte-only bridge into the byte-identical five-mode projection module.
// This does not evaluate exp, expm1, kappa, a State, a drive or a model.
// Successful call identity/source/output custody remains an outer producer duty.
(function createHcsnNativePhaseFrames(originalProjectionFrames){
"use strict";
const F=originalProjectionFrames;
function need(x,m){if(!x)throw Error(m);}
need(F&&F.schema==="hepta.hcsn.projection-byte-frames.v1"&&typeof F.projectionInput==="function","original five-mode byte-frame interface required");
const MAGIC=Uint8Array.from([72,67,78,80,48,49,49,0]); // HCNP011\0
const SIZES=Object.freeze({1:Object.freeze([32,736,736]),2:Object.freeze([3240,192,192])});
const dv=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
function raw(b,n,label){need(b instanceof Uint8Array&&b.byteLength===n,label+": exact byte extent");return b;}
function words(b,n,label){
 raw(b,n,label);const v=dv(b);
 for(let p=0;p<n;p+=8)need(((v.getBigUint64(p,true)>>52n)&2047n)!==2047n,label+": finite F64 word "+p/8);
 return b;
}
function equal(a,b,label){
 need(a.byteLength===b.byteLength,label+": size");
 for(let i=0;i<a.byteLength;i++)need(a[i]===b[i],label+": byte "+i);
}
function frame(operation){
 const b=new Uint8Array(SIZES[operation][0]);b.set(MAGIC);
 const v=dv(b);v.setBigUint64(8,BigInt(operation),true);v.setBigUint64(16,1n,true);return b;
}
function checked(b,operation){
 raw(b,SIZES[operation][0],"native-phase frame");
 equal(b.subarray(0,8),MAGIC,"native-phase magic");
 const v=dv(b);
 need(v.getBigUint64(8,true)===BigInt(operation)&&v.getBigUint64(16,true)===1n&&v.getBigUint64(24,true)===0n,"native-phase exact header");
 return b;
}
function phaseInput(){return frame(1);}
function cacheView(successfulCache){
 words(successfulCache,736,"successful native phase-cache output");
 const copy=(a,b)=>new Uint8Array(successfulCache.subarray(a,b));
 return Object.freeze({
  k:copy(0,8),call_scale:copy(8,16),call:copy(16,336),psi:copy(336,656),
  waiting:copy(656,720),delta:copy(720,728),missing:copy(728,736)
 });
}
function boundaryInput(successfulCache,state){
 const cache=cacheView(successfulCache),out=frame(2);
 out.set(words(state,3200,"current complete State400"),32);out.set(cache.k,3232);return out;
}
function boundaryView(successfulOutput){
 words(successfulOutput,192,"successful native boundary-pair output");
 return Object.freeze({
  argument:new Uint8Array(successfulOutput.subarray(0,64)),
  hit:new Uint8Array(successfulOutput.subarray(64,128)),
  expm1_value:new Uint8Array(successfulOutput.subarray(128,192))
 });
}
function projectionInput(model,input,hostGains,successfulCache,submittedBoundaryFrame,successfulBoundaryOutput){
 const cache=cacheView(successfulCache);
 checked(submittedBoundaryFrame,2);
 equal(submittedBoundaryFrame.subarray(3232,3240),cache.k,"same native cache k");
 const pairs=boundaryView(successfulBoundaryOutput);
 // State is taken only from the exact submitted boundary frame.
 const state=words(submittedBoundaryFrame.subarray(32,3232),3200,"bound old State");
 return F.projectionInput(model,state,input,{
  ...cache,gains:words(hostGains,128,"still-hosted softplus gains"),
  hit:pairs.hit,expm1_value:pairs.expm1_value
 });
}
function checkProjectionArguments(successfulProjectionOutput,successfulBoundaryOutput){
 const p=F.projectionView(successfulProjectionOutput),b=boundaryView(successfulBoundaryOutput);
 equal(p.exp_argument,b.argument,"same HIA boundary arguments");
 return Object.freeze({byte_arguments_equal:true,call_receipt_authentication:false});
}
return Object.freeze({
 schema:"hepta.hcsn.native-phase-byte-frames.v1",sizes:SIZES,
 phaseInput,cacheView,boundaryInput,boundaryView,projectionInput,checkProjectionArguments,
 computes_nonlinears:false,computes_model:false,authenticates_call_receipts:false,
 remaining_hosted:["softplus raw gains","sigmoid raw initial boundaries","sigmoid each finite drive"],
 condition:"Only outputs of successful source-bound original calls may be supplied; this adapter is not a durable receipt or allocation/authority implementation."
});
})
