// Byte framing only; no nonlinear arithmetic, HIA, model or native execution.
(function finiteNonlinearFrames(){
"use strict";
const MODE=Object.freeze({exp_neg_abs:1,log1p_unit:2,softplus:3,sigmoid:4});
function exactWord(value){
 if(typeof value==="string"&&/^0x[0-9a-fA-F]{1,16}$/.test(value))value=BigInt(value);
 if(typeof value!=="bigint"||value<0n||value>0xffffffffffffffffn)throw Error("exact u64 BigInt/hex word required");
 return value;
}
function pack(name,word){
 const operation=typeof name==="string"?MODE[name]:name;
 if(!Number.isInteger(operation)||operation<1||operation>4)throw Error("fixed operation1..4");
 word=exactWord(word);
 const out=new Uint8Array(40),view=new DataView(out.buffer);
 out.set([72,67,78,76,48,49,49,0],0);
 view.setBigUint64(8,BigInt(operation),true);view.setBigUint64(16,1n,true);
 view.setBigUint64(24,0n,true);view.setBigUint64(32,word,true);
 return out;
}
function unpack(output){
 if(!(output instanceof Uint8Array)||output.byteLength!==8)throw Error("complete8-byte output");
 const view=new DataView(output.buffer,output.byteOffset,8);
 return view.getBigUint64(0,true);
}
return Object.freeze({schema:"hepta.hcsn-finite-nonlinear-frame.v1",MODE,pack,unpack,
 input_bytes:40,output_bytes:8,scratch_bytes:8,
 raw_nonfinite_words_permitted_for_explicit_refusal_tests:true,
 hosted_nonlinear_computed:false,full166_producer:false});
})
