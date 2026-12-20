// Exact input/output framing only. No HIA or HCSN evaluation.
(function sequenceFrames(){
"use strict";
const PREFIX_HEX="4843534e51303031000000010000000100000007000000a600000001000800040005000a00280008000000000000e0bf000000000000d03f000000000000e03f000000000000f03f9a9999999999c93f9a9999999999b93fcdccccccccccdcbf9a9999999999a9bf000000000000f83f00000000000000409a9999999999a93f000200040005000000140001000800010000000800020008000200000010000100180001000000180001000800010000000800020008000a000000500001000a00010000000a";

const layout=Object.freeze({
 input_header:32,checkpoint:1526,checkpoint_prefix:198,parameter_offset:230,
 row_offset:1558,row_bytes:40,output_fixed:3456,scratch_fixed:16384,
 trace_record:3584,maximum_steps:16384,native_maximum_extent:1048576
});
function fail(message){throw new Error(message);}
function word(x){
 if(typeof x!=="bigint"||x<0n||x>0xffffffffffffffffn)fail("explicit complete u64 word");
 return x;
}
function fromHex(text){
 if(typeof text!=="string"||text.length%2||!/^[0-9a-f]*$/.test(text))fail("canonical hex");
 const out=new Uint8Array(text.length/2);
 for(let i=0;i<out.length;i++)out[i]=parseInt(text.slice(2*i,2*i+2),16);
 return out;
}
function checkpoint(words){
 if(!Array.isArray(words)||words.length!==166)fail("original166 words required");
 const out=new Uint8Array(1526),view=new DataView(out.buffer);
 out.set(fromHex(PREFIX_HEX));
 for(let i=0;i<166;i++)view.setBigUint64(198+8*i,word(words[i]),true);
 return out;
}
function extents(steps,retain){
 if(!Number.isSafeInteger(steps)||steps<1||steps>16384||typeof retain!=="boolean")
  fail("fixed sequence and explicit trace choice");
 const trace=retain?3584*steps:0;
 return {input:1558+40*steps,output:3456+trace,scratch:16384+trace,
  native_1MiB_extent_eligible:Math.max(1558+40*steps,3456+trace,16384+trace)<=1048576};
}
function frame(model,rows,retain){
 if(!(model instanceof Uint8Array)||model.length!==1526)fail("complete raw checkpoint");
 if(!Array.isArray(rows))fail("complete explicit rows");
 const size=extents(rows.length,retain),out=new Uint8Array(size.input);
 const v=new DataView(out.buffer);
 out.set([72,67,83,70,48,49,49,0]);v.setBigUint64(8,1n,true);
 v.setBigUint64(16,BigInt(rows.length),true);v.setBigUint64(24,retain?1n:0n,true);
 out.set(model,32);
 for(let i=0;i<rows.length;i++){
  if(!Array.isArray(rows[i])||rows[i].length!==5)fail("exactly5 words per row");
  for(let j=0;j<5;j++)v.setBigUint64(1558+40*i+8*j,word(rows[i][j]),true);
 }
 return out;
}
function inspectOutput(raw,steps,retain){
 const size=extents(steps,retain);
 if(!(raw instanceof Uint8Array)||raw.length!==size.output)fail("complete output");
 const view=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
 const header=[72,67,83,79,48,49,49,0];
 if(header.some((v,i)=>raw[i]!==v)||view.getBigUint64(8,true)!==1n||
    view.getBigUint64(16,true)!==BigInt(steps)||view.getBigUint64(24,true)!==(retain?1n:0n))
  fail("closed output header");
 function slice(offset,count){
  const out=[];for(let i=0;i<count;i++)out.push(view.getBigUint64(offset+8*i,true).toString(16).padStart(16,"0"));
  return out;
 }
 const traces=[];
 if(retain)for(let i=0;i<steps;i++){
  const b=3456+i*3584;
  traces.push({state:slice(b,400),observations:slice(b+3200,16),
   drive:slice(b+3328,8),target:slice(b+3392,8),velocity:slice(b+3456,8),events:slice(b+3520,8)});
 }
 return {state:slice(32,400),features:slice(3232,8),logits:slice(3296,10),
  event_count:slice(3376,8),maximum_mass_error:slice(3440,1)[0],
  minimum_probability:slice(3448,1)[0],trace:traces,
  word_encoding:"16 lowercase hex digits representing each u64 word",
  original_golden_or_native_qualification:false};
}
return Object.freeze({layout,prefix_hex:PREFIX_HEX,checkpoint,extents,frame,inspectOutput});
})
