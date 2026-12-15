function(entry){
 const bytes=Uint8Array.from(entry.last256_hex.match(/../g).map(s=>parseInt(s,16)));
 const q=(b,o)=>{let v=0n;for(let i=7;i>=0;i--)v=(v<<8n)|BigInt(b[o+i]);return v;};
 const num=(b,o)=>{const x=q(b,o);if(x>BigInt(Number.MAX_SAFE_INTEGER))throw Error("u64 precision");return Number(x);};
 const cat=(arr)=>{const n=arr.reduce((a,x)=>a+x.length,0),out=new Uint8Array(n);let at=0;for(const x of arr){out.set(x,at);at+=x.length;}return out;};
 const magic="48494151415a3032",he=(b)=>Array.from(b,x=>x.toString(16).padStart(2,"0")).join("");
 const at=entry.last256_hex.indexOf(magic)/2;if(!Number.isInteger(at)||at<0)throw Error("no whole normal chunk");
 let off=at;const chunks=[],decoded=[];
 while(off<bytes.length){
  if(off+32>bytes.length||he(bytes.slice(off,off+8))!==magic)throw Error("tail framing");
  const size=num(bytes,off+8),payload=num(bytes,off+16),mode=num(bytes,off+24),end=off+32+payload;
  if(size<1||size>65504||end>bytes.length)throw Error("tail extent");
  let out=[];
  if(mode===0){if(payload!==size)throw Error("raw size");out=Array.from(bytes.slice(off+32,end));}
  else if(mode===2){let p=off+32;while(p<end){if(end-p<3)throw Error("LZ token");const t=bytes[p],n=bytes[p+1]+256*bytes[p+2];p+=3;if(!n||out.length+n>size)throw Error("LZ size");if(t===0){if(p+n>end)throw Error("LZ literal");out.push(...bytes.slice(p,p+n));p+=n;}else{if(t!==1||n<8||p+2>end)throw Error("LZ match");const dist=bytes[p]+256*bytes[p+1];p+=2;if(!dist||dist>out.length)throw Error("LZ distance");for(let i=0;i<n;i++)out.push(out[out.length-dist]);}}}
  else throw Error("unsupported observed mode");
  if(out.length!==size)throw Error("decode size");
  chunks.push({physical_offset:entry.bytes-256+off,encoded_bytes:32+payload,decoded_bytes:size,mode});
  decoded.push(Uint8Array.from(out));off=end;
 }
 const logical=cat(decoded),records=[];let p=0;
 while(p<logical.length){
  if(p+64>logical.length||he(logical.slice(p,p+8))!=="484941514a4c3031")throw Error("whole tail record");
  const words=Array.from({length:8},(_,i)=>q(logical,p+8*i).toString());
  const argc=num(logical,p+32),payload=num(logical,p+40),result=num(logical,p+48),end=p+64+argc*8+payload+result;
  if(argc>128||end>logical.length)throw Error("tail record extent");
  records.push({header_u64_decimal:words,index:Number(words[1]),operation:Number(words[2]),id:Number(words[3]),argument_count:argc,payload_bytes:payload,result_bytes:result,failure_u64:words[7],args_u64_decimal:Array.from({length:argc},(_,i)=>q(logical,p+64+i*8).toString())});p=end;
 }
 return {path:entry.path,journal_bytes:entry.bytes,tail_skipped_leading_bytes:at,chunks,complete_tail_records:records,exact_tail_physical_end:true,complete_prefix_not_decoded:true};
}
