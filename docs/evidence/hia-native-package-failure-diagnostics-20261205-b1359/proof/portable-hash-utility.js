/* Independent bounded hash helper for immutable evidence readback. */
function utf8(s){
 let n=0;for(let i=0;i<s.length;i++){let c=s.charCodeAt(i);if(c<128)n++;else if(c<2048)n+=2;else if(c>=0xd800&&c<=0xdbff&&i+1<s.length&&s.charCodeAt(i+1)>=0xdc00&&s.charCodeAt(i+1)<=0xdfff){n+=4;i++;}else n+=3;}
 const b=new Uint8Array(n);let p=0;
 for(let i=0;i<s.length;i++){let c=s.charCodeAt(i);if(c<128)b[p++]=c;else if(c<2048){b[p++]=192|(c>>>6);b[p++]=128|(c&63);}else{if(c>=0xd800&&c<=0xdbff&&i+1<s.length&&s.charCodeAt(i+1)>=0xdc00&&s.charCodeAt(i+1)<=0xdfff){c=0x10000+((c-0xd800)<<10)+(s.charCodeAt(++i)-0xdc00);b[p++]=240|(c>>>18);b[p++]=128|((c>>>12)&63);b[p++]=128|((c>>>6)&63);b[p++]=128|(c&63);}else{if(c>=0xd800&&c<=0xdfff)c=0xfffd;b[p++]=224|(c>>>12);b[p++]=128|((c>>>6)&63);b[p++]=128|(c&63);}}}
 return b;
}
function wordsHex(w){return Array.from(w,x=>(x>>>0).toString(16).padStart(8,"0")).join("");}
function padded(input){if(!(input instanceof Uint8Array)||input.length>0x1fffffff)throw Error("bounded byte hash");const n=input.length,L=Math.ceil((n+9)/64)*64,b=new Uint8Array(L);b.set(input);b[n]=128;const high=Math.floor(n/0x20000000),low=(n*8)>>>0;for(let i=0;i<4;i++){b[L-8+i]=(high>>>((3-i)*8))&255;b[L-4+i]=(low>>>((3-i)*8))&255;}return b;}
function sha256(input){
 const b=padded(input),h=new Uint32Array([0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19]),w=new Uint32Array(64);
 const k=new Uint32Array([0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2]);
 const rr=(x,n)=>(x>>>n)|(x<<(32-n));
 for(let p=0;p<b.length;p+=64){for(let i=0;i<16;i++){const j=p+4*i;w[i]=(b[j]<<24)|(b[j+1]<<16)|(b[j+2]<<8)|b[j+3];}for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];w[i]=(w[i-16]+(rr(x,7)^rr(x,18)^(x>>>3))+w[i-7]+(rr(y,17)^rr(y,19)^(y>>>10)))>>>0;}
 let [a,c,d,e,f,g,j,l]=h;
 for(let i=0;i<64;i++){const t1=(l+(rr(f,6)^rr(f,11)^rr(f,25))+((f&g)^(~f&j))+k[i]+w[i])>>>0,t2=((rr(a,2)^rr(a,13)^rr(a,22))+((a&c)^(a&d)^(c&d)))>>>0;l=j;j=g;g=f;f=(e+t1)>>>0;e=d;d=c;c=a;a=(t1+t2)>>>0;}
 const v=[a,c,d,e,f,g,j,l];for(let i=0;i<8;i++)h[i]=(h[i]+v[i])>>>0;
 }
 return wordsHex(h);
}
function sha1(input){const b=padded(input),h=new Uint32Array([0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0]),w=new Uint32Array(80),rol=(x,n)=>(x<<n)|(x>>>(32-n));
 for(let p=0;p<b.length;p+=64){for(let i=0;i<16;i++){const j=p+4*i;w[i]=(b[j]<<24)|(b[j+1]<<16)|(b[j+2]<<8)|b[j+3];}for(let i=16;i<80;i++)w[i]=rol(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);
 let [a,c,d,e,f]=h;for(let i=0;i<80;i++){let q,k;if(i<20){q=(c&d)|(~c&e);k=0x5a827999;}else if(i<40){q=c^d^e;k=0x6ed9eba1;}else if(i<60){q=(c&d)|(c&e)|(d&e);k=0x8f1bbcdc;}else{q=c^d^e;k=0xca62c1d6;}const t=(rol(a,5)+q+f+k+w[i])>>>0;f=e;e=d;d=rol(c,30);c=a;a=t;}const v=[a,c,d,e,f];for(let i=0;i<5;i++)h[i]=(h[i]+v[i])>>>0;
 }return wordsHex(h);}
function gitBlob(bytes){const header=utf8("blob "+bytes.length+"\0"),full=new Uint8Array(header.length+bytes.length);full.set(header);full.set(bytes,header.length);return sha1(full);}
function pin(s){const b=utf8(s);return {bytes:b.length,sha256:sha256(b),git_blob:gitBlob(b)};}
return {utf8,sha1,sha256,gitBlob,pin};
