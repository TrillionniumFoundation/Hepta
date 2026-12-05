
function b64decode(s){
 if(!/^[A-Za-z0-9+/]*={0,2}$/.test(s)||s.length%4)throw Error("base64");
 const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
 const out=[];let acc=0,bits=0;
 for(const c of s){if(c==="=")break;acc=(acc<<6)|alphabet.indexOf(c);bits+=6;if(bits>=8){bits-=8;out.push((acc>>>bits)&255);}}
 return new Uint8Array(out);
}
function crc32(b){let c=0xffffffff;for(const v of b){c^=v;for(let j=0;j<8;j++)c=(c>>>1)^((c&1)?0xedb88320:0);}return(c^0xffffffff)>>>0;}
function gunzip(b,limit){
 if(b.length<18||b[0]!==31||b[1]!==139||b[2]!==8||b[3]&224)throw Error("gzip header");
 const u32=p=>(b[p]|b[p+1]<<8|b[p+2]<<16|b[p+3]<<24)>>>0;
 const expected=u32(b.length-4);if(expected>limit)throw Error("gzip output bound");
 let p=10;const flags=b[3];
 if(flags&4){const n=b[p]|b[p+1]<<8;p+=2+n;}
 for(const flag of [8,16])if(flags&flag){while(p<b.length-8&&b[p++]!==0){}}
 if(flags&2)p+=2;
 if(p>=b.length-8)throw Error("gzip header length");
 let hold=0,bits=0,q=0;
 const out=new Uint8Array(expected);
 const read=n=>{while(bits<n){if(p>=b.length-8)throw Error("deflate eof");hold|=b[p++]<<bits;bits+=8;}const v=hold&((1<<n)-1);hold>>>=n;bits-=n;return v;};
 function table(lengths){
  const count=new Int32Array(16),next=new Int32Array(16),t=Array.from({length:16},()=>new Map());
  for(const n of lengths){if(n<0||n>15)throw Error("huffman length");count[n]++;}
  let code=0,left=1;for(let n=1;n<=15;n++){left=2*left-count[n];if(left<0)throw Error("oversubscribed");code=(code+(n===1?0:count[n-1]))<<1;next[n]=code;}
  for(let i=0;i<lengths.length;i++){const n=lengths[i];if(!n)continue;let c=next[n]++,r=0;for(let j=0;j<n;j++){r=(r<<1)|(c&1);c>>>=1;}t[n].set(r,i);}
  return t;
 }
 function symbol(t){let c=0;for(let n=1;n<=15;n++){c|=read(1)<<(n-1);const v=t[n].get(c);if(v!==undefined)return v;}throw Error("huffman code");}
 const lenBase=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
 const lenExtra=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
 const distBase=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577];
 const distExtra=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
 let final=0;while(!final){final=read(1);const kind=read(2);
  if(kind===0){hold=0;bits=0;const n=read(16),inv=read(16);if((n^inv)!==65535||q+n>out.length)throw Error("stored bounds");for(let i=0;i<n;i++)out[q++]=read(8);continue;}
  let lt,dt;if(kind===1){lt=table(Array.from({length:288},(_,i)=>i<144?8:i<256?9:i<280?7:8));dt=table(Array(32).fill(5));}
  else if(kind===2){const nl=read(5)+257,nd=read(5)+1,nc=read(4)+4;const order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];const cl=Array(19).fill(0);for(let i=0;i<nc;i++)cl[order[i]]=read(3);const ct=table(cl),ll=[];
   while(ll.length<nl+nd){const v=symbol(ct);if(v<16)ll.push(v);else{let n,x=0;if(v===16){if(!ll.length)throw Error("repeat no predecessor");n=read(2)+3;x=ll[ll.length-1];}else if(v===17)n=read(3)+3;else n=read(7)+11;if(ll.length+n>nl+nd)throw Error("repeat overflow");for(let j=0;j<n;j++)ll.push(x);}}
   if(ll[256]===0)throw Error("end marker absent");lt=table(ll.slice(0,nl));dt=table(ll.slice(nl));
  }else throw Error("reserved deflate block");
  while(true){const v=symbol(lt);if(v<256){if(q>=out.length)throw Error("literal overflow");out[q++]=v;continue;}if(v===256)break;if(v>285)throw Error("reserved length");const n=lenBase[v-257]+read(lenExtra[v-257]);const ds=symbol(dt);if(ds>29)throw Error("reserved distance");const d=distBase[ds]+read(distExtra[ds]);if(d>q||q+n>out.length)throw Error("distance bounds");for(let j=0;j<n;j++){out[q]=out[q-d];q++;}}
 }
 if(q!==expected||p!==b.length-8||crc32(out)!==u32(b.length-8))throw Error("gzip trailer mismatch");
 return out;
}
function ascii(b){let out="";for(let i=0;i<b.length;i+=16384)out+=String.fromCharCode(...b.slice(i,i+16384));return out;}
return {b64decode,crc32,gunzip,ascii};