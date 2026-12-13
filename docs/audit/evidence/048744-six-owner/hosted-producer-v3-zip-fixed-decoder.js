/*
 * Bounded read-only ZIP audit: no filesystem extraction or member execution.
 * Canonical DEFLATE tree decoder adapted from foliojs/tiny-inflate,
 * commit f4999b9c77263a97eb3a6942be247ece85a3d457,
 * index.js blob 44d1151b21f9a2a70dbc261dc7df6f2d14bc06d5,
 * SHA256 203ccaa89e30ec4d6f9467a91758b0f55597424a817ea2107510bbadaab1b90d.
 * Full source read; bounds, tree validation, ZIP structure, policies and checks
 * are new. Complete upstream MIT license follows:
 * MIT License
 * 
 * Copyright (c) 2015-present Devon Govett
 * 
 * Permission is hereby granted, free of charge, to any person obtaining a copy
 * of this software and associated documentation files (the "Software"), to deal
 * in the Software without restriction, including without limitation the rights
 * to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
 * copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions:
 * 
 * The above copyright notice and this permission notice shall be included in all
 * copies or substantial portions of the Software.
 * 
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 * AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
 * SOFTWARE.
 * 
 */
function createBoundedZipAuditor() {
"use strict";
const hashes=(function(){
return function(){
const utf8=s=>{const a=[];const e=encodeURIComponent(s);for(let i=0;i<e.length;i++){if(e[i]==="%"){a.push(parseInt(e.slice(i+1,i+3),16));i+=2;}else a.push(e.charCodeAt(i));}return Uint8Array.from(a);};
const rotr=(x,n)=>(x>>>n)|(x<<(32-n)),rotl=(x,n)=>(x<<n)|(x>>>(32-n));
const padded=a=>{const b=new Uint8Array(Math.ceil((a.length+9)/64)*64);b.set(a);b[a.length]=128;const v=new DataView(b.buffer);v.setUint32(b.length-8,Math.floor(a.length/536870912),false);v.setUint32(b.length-4,(a.length*8)>>>0,false);return b;};
const hex=xs=>xs.map(x=>(x>>>0).toString(16).padStart(8,"0")).join("");
function sha256(a){
const k=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
let hs=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];const b=padded(a),dv=new DataView(b.buffer),w=new Uint32Array(64);
for(let off=0;off<b.length;off+=64){for(let i=0;i<16;i++)w[i]=dv.getUint32(off+4*i,false);for(let i=16;i<64;i++){const s0=rotr(w[i-15],7)^rotr(w[i-15],18)^(w[i-15]>>>3),s1=rotr(w[i-2],17)^rotr(w[i-2],19)^(w[i-2]>>>10);w[i]=(w[i-16]+s0+w[i-7]+s1)>>>0;}
let [a,b,c,d,e,f,g,h]=hs;for(let i=0;i<64;i++){const s1=rotr(e,6)^rotr(e,11)^rotr(e,25),ch=(e&f)^((~e)&g),t1=(h+s1+ch+k[i]+w[i])>>>0,s0=rotr(a,2)^rotr(a,13)^rotr(a,22),maj=(a&b)^(a&c)^(b&c),t2=(s0+maj)>>>0;h=g;g=f;f=e;e=(d+t1)>>>0;d=c;c=b;b=a;a=(t1+t2)>>>0;}hs=hs.map((x,i)=>(x+[a,b,c,d,e,f,g,h][i])>>>0);}return hex(hs);}
function sha1(a){let hs=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0];const b=padded(a),dv=new DataView(b.buffer),w=new Uint32Array(80);for(let off=0;off<b.length;off+=64){for(let i=0;i<16;i++)w[i]=dv.getUint32(off+4*i,false);for(let i=16;i<80;i++)w[i]=rotl(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);let [a,b,c,d,e]=hs;for(let i=0;i<80;i++){let f,k;if(i<20){f=(b&c)|((~b)&d);k=0x5a827999;}else if(i<40){f=b^c^d;k=0x6ed9eba1;}else if(i<60){f=(b&c)|(b&d)|(c&d);k=0x8f1bbcdc;}else{f=b^c^d;k=0xca62c1d6;}const t=(rotl(a,5)+f+e+k+w[i])>>>0;e=d;d=c;c=rotl(b,30);b=a;a=t;}hs=hs.map((x,i)=>(x+[a,b,c,d,e][i])>>>0);}return hex(hs);}
const concat=parts=>{const b=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let o=0;for(const p of parts){b.set(p,o);o+=p.length;}return b;};
const object=(type,b)=>sha1(concat([utf8(type+" "+b.length+"\0"),b]));
const blob=s=>object("blob",utf8(s));
const unhex=s=>Uint8Array.from(s.match(/../g).map(x=>parseInt(x,16)));
const tree=entries=>{const e=[...entries].sort((a,b)=>{const x=utf8(a.path+(a.type==="tree"?"/":"")),y=utf8(b.path+(b.type==="tree"?"/":""));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;});return object("tree",concat(e.map(x=>concat([utf8((x.mode==="040000"?"40000":x.mode)+" "+x.path+"\0"),unhex(x.sha)]))));};
return{utf8,sha1,sha256,blob,tree};};
})()();
const LIMITS=Object.freeze({archive_bytes:5242880,total_raw_bytes:33554432,member_raw_bytes:16777216,members:128});
const POLICIES=Object.freeze({
 "16652994319":Object.freeze({"repository":"TrillionniumFoundation/Hepta","run_id":"49056982464","job_id":"150899341103","members":128,"bytes":303063,"sha256":"f7077c851d055d99601a45f5c50f9815ae7ce8024f951fd28b59cda8d0b2725f"}),
 "16647477554":Object.freeze({repository:"TrillionniumFoundation/Hepta",run_id:"49045952501",job_id:"150863306461",members:128,bytes:287105,sha256:"c104ce901da10e376870441b336fd03062a8c6f9913347d069880883866bdc90"}),
 "16637220805":Object.freeze({repository:"TrillionniumFoundation/Hepta",run_id:"49019359107",job_id:"150777029871",members:128,bytes:1757498,sha256:"f83632ce899ae222607ff976557f1e6d7763586ce8b69f94554e17f2b864c4e7"}),
 "16637535955":Object.freeze({repository:"TrillionniumFoundation/hepta-runtime",run_id:"49019259308",job_id:"150776701356",members:131,bytes:3607955,sha256:"403cf62a02aed390b24514b010479ad3fd6030e66f092ea14c1071a571d40f94"}),
 "16637587499":Object.freeze({repository:"TrillionniumFoundation/Hepta",run_id:"49021420547",job_id:"150783710147",members:512,bytes:4539084,sha256:"a112d1f98c6eb6ebba1134e30b7c3a33180dbf92081e4c9c2b9c371b14ed209d"}),
 "16643979658":Object.freeze({repository:"TrillionniumFoundation/Hepta",run_id:"49033231157",job_id:"150821924805",members:149,bytes:3568565,sha256:"cf81594cb417b423c9c30958ea150dbf70b876f6b477e2b47f7ca6e2958fcabc"})
});
function fail(code,detail){const e=new Error(code+(detail===undefined?"":": "+String(detail)));e.code=code;throw e;}
function need(ok,code,detail){if(!ok)fail(code,detail);}
function eq(a,b){if(a.length!==b.length)return false;for(let i=0;i<a.length;i++)if(a[i]!==b[i])return false;return true;}
function inputBytes(input){
 need(input instanceof Uint8Array&&input.buffer instanceof ArrayBuffer,"INPUT_NOT_OWNED_ARRAYBUFFER_UINT8ARRAY");
 need(input.byteLength<=LIMITS.archive_bytes,"ARCHIVE_LIMIT");return new Uint8Array(input);
}
const CRC_TABLE=new Uint32Array(256);
for(let i=0;i<256;i++){let c=i;for(let j=0;j<8;j++)c=(c&1)?0xedb88320^(c>>>1):c>>>1;CRC_TABLE[i]=c>>>0;}
function crc32(a){let c=0xffffffff;for(let i=0;i<a.length;i++)c=CRC_TABLE[(c^a[i])&255]^(c>>>8);return(c^0xffffffff)>>>0;}
function utf8Strict(a){
 const out=[];for(let i=0;i<a.length;){const b=a[i++];if(b<128){out.push(String.fromCharCode(b));continue;}
 let n,cp,min;if(b>=194&&b<=223){n=1;cp=b&31;min=128;}else if(b>=224&&b<=239){n=2;cp=b&15;min=2048;}else if(b>=240&&b<=244){n=3;cp=b&7;min=65536;}else fail("NAME_INVALID_UTF8_LEAD");
 need(i+n<=a.length,"NAME_TRUNCATED_UTF8");for(let j=0;j<n;j++){const c=a[i++];need((c&192)===128,"NAME_INVALID_UTF8_CONTINUATION");cp=(cp<<6)|(c&63);}
 need(cp>=min&&cp<=0x10ffff&&!(cp>=0xd800&&cp<=0xdfff),"NAME_INVALID_UTF8_SCALAR");out.push(String.fromCodePoint(cp));}return out.join("");
}
function safeName(raw,flags){
 need(raw.length>0,"EMPTY_NAME");if(!(flags&0x800))for(const c of raw)need(c<128,"LEGACY_NON_ASCII_NAME_UNSUPPORTED");
 const name=utf8Strict(raw);need(!/[\u0000-\u001f\u007f-\u009f\\:]/.test(name),"UNSAFE_NAME_CHARACTER",name);
 need(!name.startsWith("/")&&!name.startsWith("\\"),"ABSOLUTE_NAME",name);
 const isDirectory=name.endsWith("/"),core=isDirectory?name.slice(0,-1):name;
 need(core.length>0,"ROOT_DIRECTORY_NAME");const parts=core.split("/");
 need(parts.every(x=>x.length>0&&x!=="."&&x!==".."),"UNSAFE_NAME_COMPONENT",name);
 // Exact Unicode strings only: no URI decoding, normalization or extraction.
 return{name,core,isDirectory,parts};
}
function makeTree(lengths,maximum,kind){
 const count=new Uint16Array(maximum+1);let nonzero=0,longest=0;
 for(const n of lengths){need(Number.isInteger(n)&&n>=0&&n<=maximum,"DEFLATE_CODE_LENGTH",kind);if(n){count[n]++;nonzero++;if(n>longest)longest=n;}}
 if(nonzero===0){need(kind==="distance","DEFLATE_EMPTY_TREE",kind);return{count,symbols:new Uint16Array(0),longest:0};}
 let left=1;for(let len=1;len<=maximum;len++){left=left*2-count[len];need(left>=0,"DEFLATE_OVERSUBSCRIBED_TREE",kind);}
 need(left===0||(kind!=="code-length"&&nonzero===1&&longest===1),"DEFLATE_INCOMPLETE_TREE",kind);
 const offsets=new Uint16Array(maximum+1);let sum=0;for(let len=1;len<=maximum;len++){offsets[len]=sum;sum+=count[len];}
 const symbols=new Uint16Array(nonzero);for(let s=0;s<lengths.length;s++)if(lengths[s])symbols[offsets[lengths[s]]++]=s;
 return{count,symbols,longest};
}
const fixedLitLengths=new Uint8Array(288);for(let i=0;i<288;i++)fixedLitLengths[i]=i<=143?8:i<=255?9:i<=279?7:8;
const fixedDistanceLengths=new Uint8Array(32);fixedDistanceLengths.fill(5);
const FIXED_LITERAL=makeTree(fixedLitLengths,15,"literal"),FIXED_DISTANCE=makeTree(fixedDistanceLengths,15,"distance");
const LENGTH_BASE=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
const LENGTH_EXTRA=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
const DIST_BASE=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
const DIST_EXTRA=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
const CODE_ORDER=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
function inflateRaw(source,expectedLength){
 need(source instanceof Uint8Array,"DEFLATE_INPUT_TYPE");need(Number.isInteger(expectedLength)&&expectedLength>=0&&expectedLength<=LIMITS.member_raw_bytes,"MEMBER_RAW_LIMIT");
 const output=new Uint8Array(expectedLength);let inputIndex=0,tag=0,bits=0,outputIndex=0,blockCount=0,symbolsRead=0;
 function read(n){
  need(n>=0&&n<=16,"DEFLATE_INTERNAL_BIT_COUNT");while(bits<n){need(inputIndex<source.length,"DEFLATE_TRUNCATED_INPUT");tag|=source[inputIndex++]<<bits;bits+=8;}
  const value=tag&((1<<n)-1);tag>>>=n;bits-=n;return value;
 }
 function symbol(tree){
  need(tree.longest!==0,"DEFLATE_EMPTY_DISTANCE_USED");let first=0,code=0,index=0;
  for(let len=1;len<=tree.longest;len++){code=(code<<1)|read(1);const count=tree.count[len];
   if(code<first+count){const at=index+code-first;need(at>=0&&at<tree.symbols.length,"DEFLATE_SYMBOL_RANGE");symbolsRead++;return tree.symbols[at];}
   index+=count;first=(first+count)<<1;
  }fail("DEFLATE_INVALID_HUFFMAN_CODE");
 }
 function dynamicTrees(){
  const literalCount=read(5)+257,distanceCount=read(5)+1,codeLengthCount=read(4)+4;
  need(literalCount<=286,"DEFLATE_HLIT_RESERVED");const cl=new Uint8Array(19);for(let i=0;i<codeLengthCount;i++)cl[CODE_ORDER[i]]=read(3);
  const ct=makeTree(cl,7,"code-length"),lengths=new Uint8Array(literalCount+distanceCount);let at=0;
  while(at<lengths.length){const value=symbol(ct);if(value<=15){lengths[at++]=value;continue;}
   let repeat,n;if(value===16){need(at>0,"DEFLATE_REPEAT_WITHOUT_PREVIOUS");repeat=read(2)+3;n=lengths[at-1];}
   else if(value===17){repeat=read(3)+3;n=0;}else if(value===18){repeat=read(7)+11;n=0;}else fail("DEFLATE_CODE_LENGTH_SYMBOL");
   need(at+repeat<=lengths.length,"DEFLATE_REPEAT_OVERFLOW");lengths.fill(n,at,at+repeat);at+=repeat;
  }
  need(lengths[256]!==0,"DEFLATE_MISSING_END_CODE");return[makeTree(lengths.subarray(0,literalCount),15,"literal"),makeTree(lengths.subarray(literalCount),15,"distance")];
 }
 let final=false;
 while(!final){
  blockCount++;need(blockCount<=Math.floor(source.length*8/3)+1,"DEFLATE_BLOCK_LIMIT");final=read(1)===1;const type=read(2);
  if(type===0){
   // No speculative whole-byte prefetch: only unused bits of the last byte remain.
   tag=0;bits=0;need(inputIndex+4<=source.length,"DEFLATE_STORED_HEADER_TRUNCATED");
   const n=source[inputIndex]|(source[inputIndex+1]<<8),inv=source[inputIndex+2]|(source[inputIndex+3]<<8);inputIndex+=4;
   need((n^inv)===65535,"DEFLATE_STORED_LENGTH_COMPLEMENT");need(inputIndex+n<=source.length,"DEFLATE_STORED_DATA_TRUNCATED");need(outputIndex+n<=output.length,"DEFLATE_OUTPUT_OVERFLOW");
   output.set(source.subarray(inputIndex,inputIndex+n),outputIndex);inputIndex+=n;outputIndex+=n;continue;
  }
  need(type!==3,"DEFLATE_RESERVED_BLOCK_TYPE");const trees=type===1?[FIXED_LITERAL,FIXED_DISTANCE]:dynamicTrees();
  for(;;){const value=symbol(trees[0]);if(value===256)break;
   if(value<256){need(outputIndex<output.length,"DEFLATE_OUTPUT_OVERFLOW");output[outputIndex++]=value;continue;}
   need(value>=257&&value<=285,"DEFLATE_RESERVED_LENGTH_SYMBOL");const li=value-257,n=LENGTH_BASE[li]+read(LENGTH_EXTRA[li]),ds=symbol(trees[1]);
   need(ds<=29,"DEFLATE_RESERVED_DISTANCE_SYMBOL");const distance=DIST_BASE[ds]+read(DIST_EXTRA[ds]);
   need(distance>=1&&distance<=32768&&distance<=outputIndex,"DEFLATE_INVALID_BACK_REFERENCE");need(outputIndex+n<=output.length,"DEFLATE_OUTPUT_OVERFLOW");
   for(let i=0;i<n;i++){output[outputIndex]=output[outputIndex-distance];outputIndex++;}
  }
 }
 need(inputIndex===source.length,"DEFLATE_TRAILING_WHOLE_BYTES");need(outputIndex===expectedLength,"DEFLATE_OUTPUT_LENGTH");
 return{bytes:output,blocks:blockCount,symbols:symbolsRead,unused_final_bits:bits};
}

function parseZip(bytes,wholeSha,memberLimit=LIMITS.members){
 need(memberLimit===128||memberLimit===512||(memberLimit===131&&bytes.length===POLICIES["16637535955"].bytes&&wholeSha===POLICIES["16637535955"].sha256)||(memberLimit===149&&bytes.length===POLICIES["16643979658"].bytes&&wholeSha===POLICIES["16643979658"].sha256),"MEMBER_POLICY_NOT_ALLOWED");
 const length=bytes.length,view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 function range(at,size,end,code){need(Number.isInteger(at)&&Number.isInteger(size)&&at>=0&&size>=0&&at+size<=end,code||"ZIP_RANGE");}
 function u16(at){range(at,2,length);return view.getUint16(at,true);}
 function u32(at){range(at,4,length);return view.getUint32(at,true);}
 need(length>=22,"EOCD_MISSING");const candidates=[];
 for(let at=length-22;at>=Math.max(0,length-22-65535);at--)if(u32(at)===0x06054b50&&at+22+u16(at+20)===length)candidates.push(at);
 need(candidates.length===1,"EOCD_MISSING_OR_AMBIGUOUS");const eocd=candidates[0];
 const disk=u16(eocd+4),centralDisk=u16(eocd+6),diskCount=u16(eocd+8),count=u16(eocd+10),centralSize=u32(eocd+12),centralStart=u32(eocd+16);
 need(disk!==65535&&centralDisk!==65535&&diskCount!==65535&&count!==65535&&centralSize!==0xffffffff&&centralStart!==0xffffffff,"ZIP64_UNSUPPORTED");
 need(disk===0&&centralDisk===0&&diskCount===count,"MULTIDISK_UNSUPPORTED");need(count<=memberLimit,"MEMBER_COUNT_LIMIT");
 need(centralStart+centralSize===eocd,"CENTRAL_DIRECTORY_RANGE_OR_EXTRA_RECORD");
 if(eocd>=20&&u32(eocd-20)===0x07064b50)fail("ZIP64_UNSUPPORTED");
 range(centralStart,centralSize,eocd,"CENTRAL_DIRECTORY_RANGE");
 function extra(at,size){
  range(at,size,length,"EXTRA_RANGE");const ids=[],seen=new Set(),end=at+size;
  while(at<end){range(at,4,end,"EXTRA_HEADER_TRUNCATED");const id=u16(at),n=u16(at+2);at+=4;range(at,n,end,"EXTRA_DATA_TRUNCATED");
   need(!seen.has(id),"DUPLICATE_EXTRA_FIELD",id);seen.add(id);ids.push(id);
   if(id===1)fail("ZIP64_UNSUPPORTED");if(id===0x7075)fail("ALTERNATE_UNICODE_PATH_EXTRA_UNSUPPORTED");
   if([0x0014,0x0015,0x0016,0x0017,0x0018,0x0019,0x9901].includes(id))fail("ENCRYPTION_EXTRA_UNSUPPORTED");
   at+=n;
  }return ids;
 }
 function flagsAndVersion(flags,method,needed){
  need((flags&(1|0x40|0x2000))===0,"ENCRYPTION_UNSUPPORTED");need((flags&~0x080e)===0,"ZIP_FLAGS_UNSUPPORTED",flags);
  need(method===0||method===8,"COMPRESSION_METHOD_UNSUPPORTED",method);
  if(needed>=45)fail("ZIP64_OR_LATER_VERSION_UNSUPPORTED",needed);
  need(needed>=10&&needed<=20,"ZIP_VERSION_UNSUPPORTED",needed);need(method!==8||needed>=20,"DEFLATE_VERSION_TOO_LOW");
  need(!(flags&8)||needed>=20,"DESCRIPTOR_VERSION_TOO_LOW");need(method!==0||!(flags&6),"STORED_COMPRESSION_OPTION_BITS");
 }
 let at=centralStart,totalRaw=0;const entries=[],names=new Set(),roots=new Map(),offsets=new Set();
 for(let ordinal=0;ordinal<count;ordinal++){
  range(at,46,eocd,"CENTRAL_HEADER_TRUNCATED");need(u32(at)===0x02014b50,"CENTRAL_SIGNATURE");
  const made=u16(at+4),needed=u16(at+6),flags=u16(at+8),method=u16(at+10),time=u16(at+12),date=u16(at+14),
   crc=u32(at+16),compressed=u32(at+20),raw=u32(at+24),nameLength=u16(at+28),extraLength=u16(at+30),commentLength=u16(at+32),
   startDisk=u16(at+34),internal=u16(at+36),external=u32(at+38),local=u32(at+42);
  if(compressed===0xffffffff||raw===0xffffffff||local===0xffffffff||startDisk===65535)fail("ZIP64_UNSUPPORTED");
  flagsAndVersion(flags,method,needed);need(startDisk===0,"MULTIDISK_UNSUPPORTED");
  range(at+46,nameLength+extraLength+commentLength,eocd,"CENTRAL_VARIABLE_FIELDS_TRUNCATED");
  const nameRaw=bytes.subarray(at+46,at+46+nameLength),decoded=safeName(nameRaw,flags);
  need(!names.has(decoded.name)&&!roots.has(decoded.core),"DUPLICATE_OR_FILE_DIRECTORY_NAME",decoded.name);
  names.add(decoded.name);roots.set(decoded.core,decoded.isDirectory);need(!offsets.has(local),"DUPLICATE_LOCAL_OFFSET");offsets.add(local);
  need(raw<=LIMITS.member_raw_bytes,"MEMBER_RAW_LIMIT",decoded.name);totalRaw+=raw;need(totalRaw<=LIMITS.total_raw_bytes,"TOTAL_RAW_LIMIT");
  need(compressed<=length,"COMPRESSED_MEMBER_RANGE");need(method!==0||compressed===raw,"STORED_SIZE_MISMATCH");
  const type=(external>>>16)&0xf000;
  if((made>>>8)===3||(made>>>8)===19){need(type===0||type===0x8000||type===0x4000,"NONREGULAR_UNIX_MEMBER",decoded.name);if(type)need((type===0x4000)===decoded.isDirectory,"DIRECTORY_MODE_NAME_MISMATCH");}
  need(!(external&0x10)||decoded.isDirectory,"DOS_DIRECTORY_NAME_MISMATCH");
  if(decoded.isDirectory)need(raw===0&&crc===0,"NONEMPTY_DIRECTORY");
  const extraIds=extra(at+46+nameLength,extraLength);
  entries.push({ordinal,central:at,made,needed,flags,method,time,date,crc,compressed,raw,local,nameRaw,...decoded,internal,external,extraIds});
  at+=46+nameLength+extraLength+commentLength;
 }
 need(at===eocd,"CENTRAL_COUNT_SIZE_MISMATCH");
 for(const e of entries)for(let n=1;n<e.parts.length;n++){const p=e.parts.slice(0,n).join("/");need(!roots.has(p)||roots.get(p)===true,"FILE_AS_DIRECTORY_PREFIX",e.name);}
 const sorted=[...entries].sort((a,b)=>a.local-b.local);
 if(sorted.length===0)need(centralStart===0,"EMPTY_ZIP_PREFIX");else need(sorted[0].local===0,"LOCAL_PREFIX_UNSUPPORTED");
 for(let i=0;i<sorted.length;i++){
  const e=sorted[i],boundary=i+1<sorted.length?sorted[i+1].local:centralStart;
  range(e.local,30,boundary,"LOCAL_HEADER_RANGE");need(u32(e.local)===0x04034b50,"LOCAL_SIGNATURE");
  need(u16(e.local+4)===e.needed&&u16(e.local+6)===e.flags&&u16(e.local+8)===e.method&&u16(e.local+10)===e.time&&u16(e.local+12)===e.date,"LOCAL_CENTRAL_FIXED_FIELDS_MISMATCH",e.name);
  const lc=u32(e.local+14),ls=u32(e.local+18),lr=u32(e.local+22);
  if(ls===0xffffffff||lr===0xffffffff)fail("ZIP64_UNSUPPORTED");
  const nl=u16(e.local+26),xl=u16(e.local+28);range(e.local+30,nl+xl,boundary,"LOCAL_VARIABLE_FIELDS_RANGE");
  need(eq(bytes.subarray(e.local+30,e.local+30+nl),e.nameRaw),"LOCAL_CENTRAL_NAME_MISMATCH",e.name);
  e.localExtraIds=extra(e.local+30+nl,xl);e.dataStart=e.local+30+nl+xl;range(e.dataStart,e.compressed,boundary,"LOCAL_COMPRESSED_DATA_RANGE");e.dataEnd=e.dataStart+e.compressed;
  if(!(e.flags&8)){
   need(lc===e.crc&&ls===e.compressed&&lr===e.raw,"LOCAL_CENTRAL_INTEGRITY_FIELDS_MISMATCH",e.name);
   need(e.dataEnd===boundary,"LOCAL_GAP_OR_UNDECLARED_DESCRIPTOR",e.name);e.descriptorBytes=0;
  }else{
   need((lc===0||lc===e.crc)&&(ls===0||ls===e.compressed)&&(lr===0||lr===e.raw),"LOCAL_DESCRIPTOR_PLACEHOLDER_MISMATCH",e.name);
   const ds=boundary-e.dataEnd;need(ds===12||ds===16,"DESCRIPTOR_SIZE_OR_LOCAL_GAP",e.name);let p=e.dataEnd;
   if(ds===16){need(u32(p)===0x08074b50,"DESCRIPTOR_SIGNATURE");p+=4;}
   need(u32(p)===e.crc&&u32(p+4)===e.compressed&&u32(p+8)===e.raw,"DESCRIPTOR_CENTRAL_MISMATCH",e.name);e.descriptorBytes=ds;
  }e.localEnd=boundary;
 }
 // Fully preflight all structures before decoding; expose nothing on any failure.
 const files=new Map(),members=[];
 for(const e of entries){
  const cb=bytes.subarray(e.dataStart,e.dataEnd),d=e.method===8?inflateRaw(cb,e.raw):{bytes:new Uint8Array(cb),blocks:0,symbols:0,unused_final_bits:0};
  need(d.bytes.length===e.raw,"RAW_SIZE_MISMATCH",e.name);const crc=crc32(d.bytes);need(crc===e.crc,"MEMBER_CRC_MISMATCH",e.name);
  files.set(e.name,d.bytes);members.push({name:e.name,directory:e.isDirectory,method:e.method,flags:e.flags,compressed_bytes:e.compressed,raw_bytes:e.raw,
   crc32:crc.toString(16).padStart(8,"0"),sha256:hashes.sha256(d.bytes),central_offset:e.central,local_offset:e.local,local_end:e.localEnd,data_offset:e.dataStart,
   descriptor_bytes:e.descriptorBytes,central_extra_ids:e.extraIds,local_extra_ids:e.localExtraIds,deflate_blocks:d.blocks,deflate_symbols:d.symbols,unused_final_bits:d.unused_final_bits});
 }
 return{files,audit:{status:"ZIP_BYTES_AND_MEMBERS_VERIFIED",archive_bytes:length,archive_sha256:wholeSha,member_count:files.size,total_raw_bytes:totalRaw,
  central_offset:centralStart,central_bytes:centralSize,eocd_offset:eocd,comment_bytes:u16(eocd+20),limits:{...LIMITS,members:memberLimit},members,
  scope:"Read-only byte decoding; no filesystem extraction or content execution; not product qualification."}};
}
function auditOriginalArtifact(id,input){
 need(typeof id==="string"&&Object.prototype.hasOwnProperty.call(POLICIES,id),"ARTIFACT_POLICY_NOT_ALLOWED");const p=POLICIES[id];
 need(input instanceof Uint8Array&&input.byteLength===p.bytes,"ARTIFACT_SIZE_MISMATCH");const bytes=inputBytes(input),sha=hashes.sha256(bytes);
 need(sha===p.sha256,"ARTIFACT_SHA256_MISMATCH");const result=parseZip(bytes,sha,p.members);result.audit.artifact_id=id;result.audit.original_identity=p;return result;
}
function decodeOriginalArtifact(id,input){return auditOriginalArtifact(id,input).files;}

function runSelfTests(){
 const results=[],vectors=[];
 function check(name,fn){fn();results.push({name,status:"PASS"});}
 function reject(name,fn,code){let caught=null;try{fn();}catch(e){caught=e;}need(caught&&caught.code===code,"SELF_TEST_WRONG_REJECTION",name+" expected "+code+" got "+(caught&&caught.code));results.push({name,status:"PASS",rejection:code});}
 const ascii=s=>Uint8Array.from(Array.from(s,c=>c.charCodeAt(0)));
 const unhex=s=>Uint8Array.from(s.match(/../g)||[],x=>parseInt(x,16));
 const hex=a=>Array.from(a,x=>x.toString(16).padStart(2,"0")).join("");
 function concat(parts){const out=new Uint8Array(parts.reduce((n,a)=>n+a.length,0));let at=0;for(const a of parts){out.set(a,at);at+=a.length;}return out;}
 function bitsWriter(){const a=[];let tag=0,n=0;return{
  bit(x){tag|=(x&1)<<n;if(++n===8){a.push(tag);tag=0;n=0;}},
  le(x,count){for(let i=0;i<count;i++)this.bit(x>>>i);},
  code(x,count){for(let i=count-1;i>=0;i--)this.bit(x>>>i);},
  end(){if(n)a.push(tag);return Uint8Array.from(a);}
 };}
 // Independent tiny alphabet encoder: A=0, B=10, EOB=11.
 // Code-length alphabet: 0=00,1=01,2=100,16=101,17=110,18=111.
 function dynamicPrefix(){
  const w=bitsWriter();w.le(1,1);w.le(2,2);w.le(0,5);w.le(0,5);w.le(14,4);
  const cl=[2,2,3,0,0,0,0,0,0,0,0,0,0,0,0,0,3,3,3];
  for(let i=0;i<18;i++)w.le(cl[CODE_ORDER[i]],3);return w;
 }
 function clCode(w,v){const c={0:[0,2],1:[1,2],2:[4,3],16:[5,3],17:[6,3],18:[7,3]};w.code(c[v][0],c[v][1]);}
 const dw=dynamicPrefix();
 clCode(dw,18);dw.le(54,7);clCode(dw,1);clCode(dw,2);clCode(dw,18);dw.le(127,7);clCode(dw,18);dw.le(40,7);clCode(dw,2);clCode(dw,1);
 dw.code(0,1);dw.code(2,2);dw.code(2,2);dw.code(0,1);dw.code(3,2);
 const dynamic=dw.end(),fixed=unhex("cb48cdc9c90700"),overlap=unhex("cb48cdc9c957c8409000");
 function fixedCode(w,v){if(v<=143)w.code(v+48,8);else if(v<=255)w.code(v-144+400,9);else if(v<=279)w.code(v-256,7);else w.code(v-280+192,8);}
 function fixedBad(ls,ds,literal){const w=bitsWriter();w.le(1,1);w.le(1,2);if(literal!==undefined)fixedCode(w,literal);fixedCode(w,ls);if(ds!==undefined)w.code(ds,5);fixedCode(w,256);return w.end();}
 function slowCrc(a){let c=0xffffffff;for(const b of a){c^=b;for(let j=0;j<8;j++)c=(c&1)?(c>>>1)^0xedb88320:c>>>1;}return(c^0xffffffff)>>>0;}
 function zip(items,options={}){
  const localParts=[],centralParts=[],locals=[],centrals=[];let offset=0;
  for(const x of items){
   const raw=x.raw||new Uint8Array(),data=x.compressed||raw,method=x.method||0,descriptor=x.descriptor||0,flags=x.flags===undefined?(0x800|(descriptor?8:0)):x.flags;
   const name=x.nameRaw||hashes.utf8(x.name),lx=x.localExtra||new Uint8Array(),cx=x.centralExtra||new Uint8Array(),comment=x.comment||new Uint8Array();
   const rawSize=x.rawSize===undefined?raw.length:x.rawSize,crc=x.crc===undefined?slowCrc(raw):x.crc,needed=x.needed||20;
   const local=new Uint8Array(30+name.length+lx.length),lv=new DataView(local.buffer);
   lv.setUint32(0,0x04034b50,true);lv.setUint16(4,needed,true);lv.setUint16(6,flags,true);lv.setUint16(8,method,true);
   if(!descriptor){lv.setUint32(14,crc,true);lv.setUint32(18,data.length,true);lv.setUint32(22,rawSize,true);}
   lv.setUint16(26,name.length,true);lv.setUint16(28,lx.length,true);local.set(name,30);local.set(lx,30+name.length);
   const dd=new Uint8Array(descriptor),dv=new DataView(dd.buffer);if(descriptor){let at=0;if(descriptor===16){dv.setUint32(0,0x08074b50,true);at=4;}dv.setUint32(at,crc,true);dv.setUint32(at+4,data.length,true);dv.setUint32(at+8,rawSize,true);}
   const central=new Uint8Array(46+name.length+cx.length+comment.length),cv=new DataView(central.buffer);
   cv.setUint32(0,0x02014b50,true);cv.setUint16(4,0x0314,true);cv.setUint16(6,needed,true);cv.setUint16(8,flags,true);cv.setUint16(10,method,true);
   cv.setUint32(16,crc,true);cv.setUint32(20,data.length,true);cv.setUint32(24,rawSize,true);cv.setUint16(28,name.length,true);cv.setUint16(30,cx.length,true);cv.setUint16(32,comment.length,true);
   const directory=x.name&&x.name.endsWith("/");cv.setUint32(38,x.external===undefined?(((directory?0x41c0:0x8180)<<16)|(directory?16:0))>>>0:x.external,true);
   cv.setUint32(42,offset,true);central.set(name,46);central.set(cx,46+name.length);central.set(comment,46+name.length+cx.length);
   locals.push({offset,data:offset+local.length,descriptor:offset+local.length+data.length});localParts.push(local,data,dd);centralParts.push(central);offset+=local.length+data.length+dd.length;
  }
  const centralStart=offset,ordered=options.reverseCentral?[...centralParts].reverse():centralParts;for(const c of ordered){centrals.push(offset);offset+=c.length;}
  const comment=options.comment||new Uint8Array(),end=new Uint8Array(22+comment.length),v=new DataView(end.buffer);
  v.setUint32(0,0x06054b50,true);v.setUint16(8,items.length,true);v.setUint16(10,items.length,true);v.setUint32(12,offset-centralStart,true);v.setUint32(16,centralStart,true);v.setUint16(20,comment.length,true);end.set(comment,22);
  return{bytes:concat([...localParts,...ordered,end]),locals,centrals,centralStart,eocd:offset};
 }
 const parse=f=>{const a=inputBytes(f.bytes);return parseZip(a,hashes.sha256(a));};
 function mutate(f,at,value,width=1){const b=new Uint8Array(f.bytes),v=new DataView(b.buffer);if(width===1)b[at]=value;else if(width===2)v.setUint16(at,value,true);else v.setUint32(at,value,true);return{...f,bytes:b};}

 check("sha256-independent-known-vectors",()=>{
  need(hashes.sha256(new Uint8Array())==="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","SELF_TEST_SHA");
  need(hashes.sha256(ascii("abc"))==="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SELF_TEST_SHA");
 });
 check("crc32-independent-known-vector",()=>need(crc32(ascii("123456789"))===0xcbf43926,"SELF_TEST_CRC"));
 for(const [name,compressed,expected] of [["empty-fixed",unhex("0300"),""],["fixed-literals",fixed,"hello"],
  ["fixed-overlapping-back-reference",overlap,"hello hello hello"],["dynamic-with-repeat18",dynamic,"ABBA"],
  ["stored-two-blocks",unhex("000200fdff6162010300fcff636465"),"abcde"]]){
  check(name,()=>need(eq(inflateRaw(compressed,expected.length).bytes,ascii(expected)),"SELF_TEST_RAW",name));
  vectors.push({name,compressed_hex:hex(compressed),expected_ascii:expected,expected_crc32:slowCrc(ascii(expected)).toString(16).padStart(8,"0")});
 }
 const ew=bitsWriter();ew.le(1,1);ew.le(2,2);ew.le(0,5);ew.le(0,5);ew.le(14,4);
 for(let i=0;i<18;i++)ew.le(CODE_ORDER[i]===0||CODE_ORDER[i]===1?1:0,3);
 for(let i=0;i<256;i++)ew.code(0,1);ew.code(1,1);ew.code(0,1);ew.code(0,1);
 const emptyDynamic=ew.end();
 check("dynamic-empty-distance-unused",()=>need(inflateRaw(emptyDynamic,0).bytes.length===0,"SELF_TEST_EMPTY_DYNAMIC"));
 vectors.push({name:"dynamic-empty-distance-unused",compressed_hex:hex(emptyDynamic),expected_ascii:"",expected_crc32:"00000000"});
 const mixed=zip([{name:"evidence/",raw:new Uint8Array()},{name:"evidence/plain.txt",raw:ascii("abc"),localExtra:unhex("5554010000")},
  {name:"evidence/fixed.txt",raw:ascii("hello"),compressed:fixed,method:8,descriptor:12},
  {name:"evidence/dynamic.txt",raw:ascii("ABBA"),compressed:dynamic,method:8,descriptor:16},{name:"证明.json",raw:ascii("{}")}],
  {reverseCentral:true,comment:ascii("bounded self-test")});
 check("mixed-stored-fixed-dynamic-both-descriptors-unicode-reversed-central",()=>{
  const r=parse(mixed);need(r.files.size===5&&r.audit.total_raw_bytes===14,"SELF_TEST_MIXED_COUNT");
  need(eq(r.files.get("evidence/plain.txt"),ascii("abc"))&&eq(r.files.get("evidence/fixed.txt"),ascii("hello"))&&eq(r.files.get("evidence/dynamic.txt"),ascii("ABBA")),"SELF_TEST_MIXED_BYTES");
 });
 check("empty-archive",()=>need(parse(zip([])).files.size===0,"SELF_TEST_EMPTY_ZIP"));
 const plain=zip([{name:"a",raw:ascii("abc")}]),deflated=zip([{name:"a",raw:ascii("hello"),compressed:fixed,method:8,descriptor:16}]);
 reject("whole-policy-unknown",()=>auditOriginalArtifact("other",plain.bytes),"ARTIFACT_POLICY_NOT_ALLOWED");
 reject("whole-policy-size",()=>auditOriginalArtifact("16637220805",plain.bytes),"ARTIFACT_SIZE_MISMATCH");
 reject("whole-policy-sha",()=>auditOriginalArtifact("16637220805",new Uint8Array(1757498)),"ARTIFACT_SHA256_MISMATCH");
 reject("member-data-crc",()=>parse(mutate(plain,plain.locals[0].data,120)),"MEMBER_CRC_MISMATCH");
 reject("local-central-method",()=>parse(mutate(plain,8,8,2)),"LOCAL_CENTRAL_FIXED_FIELDS_MISMATCH");
 reject("local-central-name",()=>parse(mutate(plain,30,98)),"LOCAL_CENTRAL_NAME_MISMATCH");
 reject("central-size",()=>parse(mutate(plain,plain.eocd+12,1,4)),"CENTRAL_DIRECTORY_RANGE_OR_EXTRA_RECORD");
 reject("encryption-flag",()=>parse(mutate(plain,plain.centrals[0]+8,0x801,2)),"ENCRYPTION_UNSUPPORTED");
 reject("multidisk",()=>parse(mutate(plain,plain.eocd+4,1,2)),"MULTIDISK_UNSUPPORTED");
 reject("zip64-sentinel",()=>parse(mutate(plain,plain.eocd+10,65535,2)),"ZIP64_UNSUPPORTED");
 reject("zip64-extra",()=>parse(zip([{name:"a",centralExtra:unhex("01000000")}])),"ZIP64_UNSUPPORTED");
 reject("unsupported-version",()=>parse(zip([{name:"a",needed:45}])),"ZIP64_OR_LATER_VERSION_UNSUPPORTED");
 reject("duplicate-name",()=>parse(zip([{name:"a"},{name:"a"}])),"DUPLICATE_OR_FILE_DIRECTORY_NAME");
 reject("file-parent-conflict",()=>parse(zip([{name:"a"},{name:"a/b"}])),"FILE_AS_DIRECTORY_PREFIX");
 reject("directory-file-conflict",()=>parse(zip([{name:"a/"},{name:"a"}])),"DUPLICATE_OR_FILE_DIRECTORY_NAME");
 reject("trailing-bytes",()=>parse({bytes:concat([plain.bytes,Uint8Array.of(0)])}),"EOCD_MISSING_OR_AMBIGUOUS");
 for(const name of ["../a","a/../b","a/./b","a//b"])reject("traversal-"+name,()=>parse(zip([{name}])),"UNSAFE_NAME_COMPONENT");
 reject("absolute-name",()=>parse(zip([{name:"/a"}])),"ABSOLUTE_NAME");
 for(const name of ["a\\b","C:a","a\0b"])reject("unsafe-name-"+JSON.stringify(name),()=>parse(zip([{name}])),"UNSAFE_NAME_CHARACTER");
 reject("invalid-utf8-name",()=>parse(zip([{name:"x",nameRaw:unhex("c0af")}])),"NAME_INVALID_UTF8_LEAD");
 reject("legacy-nonascii",()=>parse(zip([{name:"é",flags:0}])),"LEGACY_NON_ASCII_NAME_UNSUPPORTED");
 reject("symlink",()=>parse(zip([{name:"link",external:0xa1800000}])),"NONREGULAR_UNIX_MEMBER");
 reject("member-limit",()=>parse(zip([{name:"large",method:8,compressed:unhex("0300"),rawSize:16777217}])),"MEMBER_RAW_LIMIT");
 reject("total-raw-limit-before-inflate",()=>parse(zip([0,1,2].map(i=>({name:"large"+i,method:8,compressed:unhex("0300"),rawSize:12582912})))),"TOTAL_RAW_LIMIT");
 reject("member-count-limit",()=>parse(zip(Array.from({length:129},(_,i)=>({name:"f"+i})))),"MEMBER_COUNT_LIMIT");

 check("keyword-explicit-512-member-policy",()=>{
  const f=zip(Array.from({length:512},(_,i)=>({name:"member"+i}))),a=inputBytes(f.bytes);
  need(parseZip(a,hashes.sha256(a),512).files.size===512,"SELF_TEST_512");
 });
 reject("keyword-over-512-members",()=>{
  const f=zip(Array.from({length:513},(_,i)=>({name:"member"+i}))),a=inputBytes(f.bytes);
  parseZip(a,hashes.sha256(a),512);
 },"MEMBER_COUNT_LIMIT");
 reject("descriptor-crc",()=>parse(mutate(deflated,deflated.locals[0].descriptor+4,0,4)),"DESCRIPTOR_CENTRAL_MISMATCH");
 reject("duplicate-extra",()=>parse(zip([{name:"a",centralExtra:unhex("5554000055540000")}])),"DUPLICATE_EXTRA_FIELD");
 reject("alternate-path-extra",()=>parse(zip([{name:"a",centralExtra:unhex("75700000")}])),"ALTERNATE_UNICODE_PATH_EXTRA_UNSUPPORTED");
 reject("stored-size-mismatch",()=>parse(zip([{name:"a",raw:ascii("abc"),rawSize:4}])),"STORED_SIZE_MISMATCH");
 reject("raw-truncation",()=>inflateRaw(fixed.subarray(0,fixed.length-1),5),"DEFLATE_TRUNCATED_INPUT");
 reject("raw-trailing-byte",()=>inflateRaw(concat([fixed,Uint8Array.of(0)]),5),"DEFLATE_TRAILING_WHOLE_BYTES");
 reject("raw-output-overflow",()=>inflateRaw(fixed,4),"DEFLATE_OUTPUT_OVERFLOW");
 reject("raw-output-short",()=>inflateRaw(fixed,6),"DEFLATE_OUTPUT_LENGTH");
 reject("stored-complement",()=>inflateRaw(unhex("010100000061"),1),"DEFLATE_STORED_LENGTH_COMPLEMENT");
 reject("reserved-block",()=>inflateRaw(Uint8Array.of(7),0),"DEFLATE_RESERVED_BLOCK_TYPE");
 reject("invalid-back-reference",()=>inflateRaw(fixedBad(257,0),3),"DEFLATE_INVALID_BACK_REFERENCE");
 reject("reserved-length",()=>inflateRaw(fixedBad(286),0),"DEFLATE_RESERVED_LENGTH_SYMBOL");
 reject("reserved-distance",()=>inflateRaw(fixedBad(257,30,65),4),"DEFLATE_RESERVED_DISTANCE_SYMBOL");
 const rw=dynamicPrefix();clCode(rw,16);rw.le(0,2);
 reject("repeat-without-previous",()=>inflateRaw(rw.end(),0),"DEFLATE_REPEAT_WITHOUT_PREVIOUS");
 const ow=dynamicPrefix();clCode(ow,18);ow.le(127,7);clCode(ow,18);ow.le(127,7);
 reject("repeat-overflow",()=>inflateRaw(ow.end(),0),"DEFLATE_REPEAT_OVERFLOW");
 const tw=bitsWriter();tw.le(1,1);tw.le(2,2);tw.le(0,5);tw.le(0,5);tw.le(0,4);for(let i=0;i<4;i++)tw.le(1,3);
 reject("oversubscribed-code-tree",()=>inflateRaw(tw.end(),0),"DEFLATE_OVERSUBSCRIBED_TREE");
 reject("incomplete-code-tree",()=>makeTree(Uint8Array.of(2,2),7,"code-length"),"DEFLATE_INCOMPLETE_TREE");
 return{status:"SELF_TESTS_PASS",count:results.length,results,independent_valid_deflate_vectors:vectors,
  scope:"Actual pure V8 method checks; no pinned original artifact was supplied or decoded by these checks."};
}
return Object.freeze({auditOriginalArtifact,decodeOriginalArtifact,runSelfTests,policies:POLICIES,limits:LIMITS,
 implementation:"pure V8; no Node, network, filesystem, eval or member-content execution"});
}
