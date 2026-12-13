/*
 * Read carrier-v2 original logs without extracting/executing ZIP members.
 * Python method SHA: ea08fbdd9397cf2571150873184d57f05cfe79c9dbd5278a8fa3cf479a5277f1.
 * Preserve JSON number token spellings when rebuilding the original Python
 * indent=2/sort_keys/ensure_ascii=False wire. Exact terminal SHA is mandatory.
 */
function createOriginalZipCarrierReader(){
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
const POLICIES=[{"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-a6095","run_attempt":1,"method_sha256":"ea08fbdd9397cf2571150873184d57f05cfe79c9dbd5278a8fa3cf479a5277f1","repository":"TrillionniumFoundation/Hepta","run_id":49019359107,"job_id":150777029871,"head_sha":"8dbf67c2cf57c87ea99b5c54a43480be36e561bd","head_tree":"95e1b6adeb924007473c271439c321eeef6c3cf2","expected_run_conclusion":"success","expected_job_conclusion":"success","artifact_id":16637220805,"artifact_name":"hia-original-readback-49019359107-1","zip_bytes":1757498,"zip_sha256":"f83632ce899ae222607ff976557f1e6d7763586ce8b69f94554e17f2b864c4e7","required_steps":[{"name":"Recover only fixed original artifact members","conclusion":"success"},{"name":"Preserve small originals and read-only provenance","conclusion":"success"}],"upload_step":"Preserve small originals and read-only provenance","input_bytes":1062,"input_sha256":"8a6161e45d0aca624836a318aa5993463a64558c76afc1f90e03bca736fae448","input_git_blob":"b5e303ca8ac3dfcce59884c8557b136fb5f61a00","carrier_parent":"8dbf67c2cf57c87ea99b5c54a43480be36e561bd","carrier_expected_tree":"b2e100dea22ab2c698cdf51fdcc0c72731e1787b","workflow_git_blob":"6cfac8fce83545a449b9882cd6a2cd744ae15dbe","workflow_sha256":"6eb2a5c19ccf1932c767bee97031f86601c4804b7c48f0c12ba5a48665b52723"},{"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-a6095","run_attempt":1,"method_sha256":"ea08fbdd9397cf2571150873184d57f05cfe79c9dbd5278a8fa3cf479a5277f1","repository":"TrillionniumFoundation/hepta-runtime","run_id":49019259308,"job_id":150776701356,"head_sha":"b498d8a55d6606508460f396bf56348674404731","head_tree":"999ffeaf81c405bc2a7686ea097565b9db470e7b","expected_run_conclusion":"failure","expected_job_conclusion":"failure","artifact_id":16637535955,"artifact_name":"hia-runtime-six-owner-metadata-49019259308-1","zip_bytes":3607955,"zip_sha256":"403cf62a02aed390b24514b010479ad3fd6030e66f092ea14c1071a571d40f94","required_steps":[{"name":"Bind source, ordinary capacity and actual metadata tool identities","conclusion":"success"},{"name":"Run Runtime metadata with original 180 second and 3 cleanup limits","conclusion":"failure"},{"name":"Preserve original outcome, raw evidence and thirteen actual source files inline","conclusion":"failure"},{"name":"Retain exact bounded metadata inputs, streams and source bytes","conclusion":"success"}],"upload_step":"Retain exact bounded metadata inputs, streams and source bytes","input_bytes":1394,"input_sha256":"6f0e43cd02a883cd97eef2ba2b5fed39a830e7b80b06c39606deae224ac897b4","input_git_blob":"10f3458589129b30b79b192271e285ebb59a0e53","carrier_parent":"b498d8a55d6606508460f396bf56348674404731","carrier_expected_tree":"350c652a6ecd011a9093c2ec152e9742443bde7d","workflow_git_blob":"a3c2222db0847c0e56482805ddd73b57b1637419","workflow_sha256":"20bccfada34df0b46243f9014e5d2b28d16b1cb7b5af623c22fc7ca14def755a"},{"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-keyword-a6095","run_attempt":1,"method_sha256":"ea08fbdd9397cf2571150873184d57f05cfe79c9dbd5278a8fa3cf479a5277f1","repository":"TrillionniumFoundation/Hepta","run_id":49021420547,"job_id":150783710147,"head_sha":"e5fead9255f958f20b297c7434cb6fdf21c8e96e","head_tree":"f1cbd36716bde084b098d5b2d96a6092d2f4d349","expected_run_conclusion":"success","expected_job_conclusion":"success","artifact_id":16637587499,"artifact_name":"hia-keyword-metadata-49021420547-1","zip_bytes":4539084,"zip_sha256":"a112d1f98c6eb6ebba1134e30b7c3a33180dbf92081e4c9c2b9c371b14ed209d","required_steps":[{"name":"Run original owned metadata boundaries, 180 seconds plus 3 cleanup","conclusion":"success"},{"name":"Preserve exact original metadata and all 20 publication files inline","conclusion":"success"},{"name":"Retain original evidence and exact scoped source bytes","conclusion":"success"}],"upload_step":"Retain original evidence and exact scoped source bytes","input_bytes":1230,"input_sha256":"e3238c3398ce0ed9ff63c5a550132961b7d7401f9b0307cc3af2aef011603d40","input_git_blob":"c4fa6cc580f5baec2865bba17399603a1ca31939","carrier_parent":"e5fead9255f958f20b297c7434cb6fdf21c8e96e","carrier_expected_tree":"99544053acbffbadddee3b6c9e15963054dee0b5","workflow_git_blob":"71174ff7926aa5da7e54cdd3cf5de40b166e7d8b","workflow_sha256":"d65f0bcf356d8f35546a0da721e45015d85e6b8eec3ff827efa606486ccd7ad9"}];
POLICIES.push(Object.freeze({"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-nested-a6095","run_attempt":1,"method_sha256":"759228a9369195e9d9b7b543ff17274a442091ddae486a17e45a79525a099393","repository":"TrillionniumFoundation/Hepta","run_id":49030112258,"job_id":150811842137,"head_sha":"f23c6608ce658182093bb7e808a1b845f85bc215","head_tree":"cdd95a297a564631fe1b5e6a72fe5595b28df480","expected_run_conclusion":"success","expected_job_conclusion":"success","artifact_id":16641603661,"artifact_name":"hia-048-original-nested-material-49030112258-1","zip_bytes":3374633,"zip_sha256":"5b507bbf57498da3643327b1bb11283022f1cd0374dbf89ae68920fe4973421d","required_steps":[{"name":"Retain one complete original nested report","conclusion":"success"},{"name":"Preserve complete nested original and read-only provenance","conclusion":"success"}],"upload_step":"Preserve complete nested original and read-only provenance","input_bytes":1096,"input_sha256":"34c2e1b1e4eea5deb26cdfc01b603438f66f9f56d1befdc93f7cd92f6087ab70","input_git_blob":"44b2952816916a68e2b83312cf1e610af3c0df19","carrier_parent":"cefd7ea7d57abad841dddbc0fb7d7e49d6a16c85","carrier_expected_tree":"71fae264abafb5a7ec4e6f9cff9921674c4abb12","workflow_git_blob":"5a395ec679c40876bc99bf44268dafb5c7bbdb3e","workflow_sha256":"ba89b9bc4ebfd9ea20190e8d6574d3dd7b540e80bf81dd0c94b4f744e658f183"}));
POLICIES.push(Object.freeze({"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-typed-a6095","run_attempt":1,"method_sha256":"ecd16ad22f3999e62e9dc3bf44ca1a97f739f1a288d3500814f33d94f2d42b0e","repository":"TrillionniumFoundation/Hepta","run_id":49033231157,"job_id":150821924805,"head_sha":"a57d439744de2051eddc4e6a6cb4c706312b7063","head_tree":"7c37eaef86d861eab6fa01c4ca3eea77236ce8da","expected_run_conclusion":"failure","expected_job_conclusion":"failure","artifact_id":16643979658,"artifact_name":"hia-typed-module-metadata-49033231157-1","zip_bytes":3568565,"zip_sha256":"cf81594cb417b423c9c30958ea150dbf70b876f6b477e2b47f7ca6e2958fcabc","required_steps":[{"name":"Prepare and bind the independent exact source metadata input","conclusion":"success"},{"name":"Run original owned metadata boundaries, 180 seconds plus 3 cleanup","conclusion":"failure"},{"name":"Preserve exact original metadata and all 16 publication files inline","conclusion":"failure"},{"name":"Retain original evidence and exact scoped source bytes","conclusion":"success"}],"upload_step":"Retain original evidence and exact scoped source bytes","input_bytes":1354,"input_sha256":"64d53d3e1c4d65690ddbf7ecdfcb8d910d43793731d81ad4e4c51afb68f19d30","input_git_blob":"1d9d152cef73935b84aed94bed08493788182d20","carrier_parent":"a57d439744de2051eddc4e6a6cb4c706312b7063","carrier_expected_tree":"472b1ef9b90fdc185d6af3318b6c3b7a19f2f30b","workflow_git_blob":"28e1d45e0728b98ddf5c721b05a0a782abcf7468","workflow_sha256":"ada6d321ae8efa9faf2d0c593e1df278321cf973080ac6ce2b245663d3b1d9b2"}));
POLICIES.push(Object.freeze({"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-host048-v2-a6095","run_attempt":1,"method_sha256":"ea2c448e3f18be8181511c783228a4d408095431512bb8f12cbe6671951df01c","repository":"TrillionniumFoundation/Hepta","run_id":49045952501,"job_id":150863306461,"head_sha":"f390d7730ea42a6e123eb172516ab182e73b1f05","head_tree":"2d64f7c6bb9119e59e309d979ce16c4f5101c5be","expected_run_conclusion":"failure","expected_job_conclusion":"failure","artifact_id":16647477554,"artifact_name":"hia-048-platform-subjects-49045952501-1","zip_bytes":287105,"zip_sha256":"c104ce901da10e376870441b336fd03062a8c6f9913347d069880883866bdc90","required_steps":[{"name":"Recover fixed original bytes and observe the current environment","conclusion":"success"},{"name":"Preserve exact current inputs and every original producer outcome","conclusion":"success"},{"name":"Require both original controller steps to succeed","conclusion":"failure"}],"upload_step":"Preserve exact current inputs and every original producer outcome","input_bytes":1238,"input_sha256":"7c22f47e556175a0f97aac051ab4c5ce918569be261cb4822d5bd51d35a0b0ad","input_git_blob":"64f1408150e2b4dc9b223196adf8a0f8e382716b","carrier_parent":"f390d7730ea42a6e123eb172516ab182e73b1f05","carrier_expected_tree":"12c5b9a9f973377418095b7289bfd61a7b1c2ea1","workflow_git_blob":"642e48d7f931cc005a0df49573929e1aa2b77fa0","workflow_sha256":"3133b45d4246b00ab2b602d50cdea9bd7d2e76dd46ba0df1183dc5b0ff421da1"}));
POLICIES.push(Object.freeze({"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-typed-eof-a6095","run_attempt":1,"method_sha256":"f64a78b07cdd8bdf4962bcb42f37d2e408747e80ccaa9c82d9a77c3c8b42473c","repository":"TrillionniumFoundation/Hepta","run_id":49046932070,"job_id":150866495205,"head_sha":"e06eb5fc631af625e7782fe59770a9bcfafda8f8","head_tree":"04f00a127ae5f37390a33305db4c06f2efdb35d5","expected_run_conclusion":"success","expected_job_conclusion":"success","artifact_id":16647163493,"artifact_name":"hia-typed-module-metadata-49046932070-1","zip_bytes":4565316,"zip_sha256":"a3a294120d424554df7691a8e269c6b01ca62e3d89fedba4987f29274df40e2a","required_steps":[{"name":"Prepare and bind the independent exact source metadata input","conclusion":"success"},{"name":"Run original owned metadata boundaries, 180 seconds plus 3 cleanup","conclusion":"success"},{"name":"Preserve exact original metadata and all 16 publication files inline","conclusion":"success"},{"name":"Retain original evidence and exact scoped source bytes","conclusion":"success"}],"upload_step":"Retain original evidence and exact scoped source bytes","input_bytes":1358,"input_sha256":"77b095d669375ed5da71984a3b577f1998b8aef337236e4e4c032793a2b4b3ac","input_git_blob":"7f7e8ad67f85b0f293a281d97db41fde22362e92","carrier_parent":"e06eb5fc631af625e7782fe59770a9bcfafda8f8","carrier_expected_tree":"f6f6994a023aabee852932e510c473c8aaef51b1","workflow_git_blob":"0e002c6940ecdb2b4370dd5f35389cf94ca79e05","workflow_sha256":"888e39228515163d5be0a63263e0f87492ba55ec2c3210d0e96951bda565cd62"}));
POLICIES.push(Object.freeze({"schema":"hepta.audit.small-original-zip-input.v1","binding_finalized":true,"controller_ref":"refs/heads/audit/small-original-zip-host048-v3-a6095","run_attempt":1,"method_sha256":"5e0b633b4c8ecc020c65f6be7ea6a40a615fdac36ef1e2e487ba3197a29a4758","repository":"TrillionniumFoundation/Hepta","run_id":49056982464,"job_id":150899341103,"head_sha":"647fb5848a9d0bc9b0f9d4841f8fafcd89d061f6","head_tree":"12ba1db973a27b61c964a6291ebb74d2277e8f79","expected_run_conclusion":"failure","expected_job_conclusion":"failure","artifact_id":16652994319,"artifact_name":"hia-048-platform-subjects-49056982464-1","zip_bytes":303063,"zip_sha256":"f7077c851d055d99601a45f5c50f9815ae7ce8024f951fd28b59cda8d0b2725f","required_steps":[{"name":"Recover fixed original bytes and observe the current environment","conclusion":"success"},{"name":"Preserve exact current inputs and every original producer outcome","conclusion":"success"},{"name":"Require both original controller steps to succeed","conclusion":"failure"}],"upload_step":"Preserve exact current inputs and every original producer outcome","input_bytes":1238,"input_sha256":"8fbd25b401298957bff4624e44b72311df8b7616e1b70c9c10023bc3fe3d8325","input_git_blob":"827ffc335fbad03cc2b20e08236cb9b23113934b","carrier_parent":"647fb5848a9d0bc9b0f9d4841f8fafcd89d061f6","carrier_expected_tree":"0aac4181ddbf53e78c97730d6ac378b1c735e884","workflow_git_blob":"2a48b2e45c3fcfe8be601547cc5ca18b810598e9","workflow_sha256":"1f30b466f45654013503a16124f85588a9bbe7e21fe8b21cd91af45790234893"}));
const METHOD_SHA="ea08fbdd9397cf2571150873184d57f05cfe79c9dbd5278a8fa3cf479a5277f1";
const MAX_LOG=16777216,MAX_API=1048576,MAX_MARKER=131072,CHUNK=3072;
function fail(code,detail){const e=new Error(code+(detail===undefined?"":": "+String(detail)));e.code=code;throw e;}
function need(ok,code,detail){if(!ok)fail(code,detail);}
function keys(x,list,code){need(x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).sort().join("\0")===[...list].sort().join("\0"),code);}
function safeString(s){
 need(typeof s==="string","STRING_REQUIRED");
 for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);if(c>=0xd800&&c<=0xdbff){const d=s.charCodeAt(++i);need(d>=0xdc00&&d<=0xdfff,"UNPAIRED_SURROGATE");}else need(c<0xdc00||c>0xdfff,"UNPAIRED_SURROGATE");}
 return s;
}
function byteIdentity(raw){const b=hashes.utf8(raw);return{bytes:b.length,sha256:hashes.sha256(b),git_blob:hashes.blob(raw)};}
function binaryBlob(a){const h=hashes.utf8("blob "+a.length+"\0"),b=new Uint8Array(h.length+a.length);b.set(h);b.set(a,h.length);return hashes.sha1(b);}
function unicodeCompare(a,b){const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;}
function quote(s,ascii){const q=JSON.stringify(safeString(s));return ascii?q.replace(/[\u007f-\uffff]/g,c=>"\\u"+c.charCodeAt(0).toString(16).padStart(4,"0")):q;}
function parseJSON(raw,canonicalCompact=false,maximum=MAX_MARKER){
 need(typeof raw==="string"&&raw.length<=maximum,"JSON_INPUT_LIMIT");let at=0,nodes=0;
 function ws(){while(at<raw.length&&/[ \t\r\n]/.test(raw[at]))at++;}
 function str(){
  const start=at++;let esc=false;
  for(;at<raw.length;at++){const c=raw[at];if(esc){esc=false;continue;}if(c==="\\"){esc=true;continue;}if(c==='"'){at++;return safeString(JSON.parse(raw.slice(start,at)));}need(c.charCodeAt(0)>=32,"JSON_RAW_CONTROL");}fail("JSON_UNTERMINATED_STRING");
 }
 function value(depth){
  need(depth<=32&&++nodes<=65536,"JSON_COMPLEXITY_LIMIT");ws();const c=raw[at];
  if(c==='"')return{type:"string",value:str()};
  if(c==="{"||c==="["){
   at++;ws();const object=c==="{",end=object?"}":"]",children=[],seen=new Set(),v=object?Object.create(null):[];
   if(raw[at]===end){at++;return{type:object?"object":"array",children,value:v};}
   for(;;){let key;if(object){need(raw[at]==='"',"JSON_OBJECT_KEY");key=str();need(!seen.has(key),"JSON_DUPLICATE_KEY",key);seen.add(key);ws();need(raw[at++]===":","JSON_COLON");}
    const child=value(depth+1);children.push(object?{key,node:child}:child);if(object)v[key]=child.value;else v.push(child.value);
    ws();if(raw[at]===end){at++;break;}need(raw[at++]===",","JSON_COMMA");ws();
   }return{type:object?"object":"array",children,value:v};
  }
  for(const [token,v] of [["true",true],["false",false],["null",null]])if(raw.startsWith(token,at)){at+=token.length;return{type:"literal",token,value:v};}
  const m=raw.slice(at).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);need(m,"JSON_TOKEN");at+=m[0].length;
  const n=Number(m[0]);need(Number.isFinite(n),"JSON_NONFINITE_NUMBER");if(!/[.eE]/.test(m[0]))need(Number.isSafeInteger(n),"JSON_UNSAFE_INTEGER");
  return{type:"number",token:m[0],value:n};
 }
 function render(node,pretty,depth=0){
  if(node.type==="string")return quote(node.value,!pretty);if(node.type==="number"||node.type==="literal")return node.token;
  const object=node.type==="object",children=object?[...node.children].sort((a,b)=>unicodeCompare(a.key,b.key)):node.children;
  const open=object?"{":"[",close=object?"}":"]";if(!children.length)return open+close;
  const body=children.map(c=>(object?quote(c.key,!pretty)+(pretty?": ":":"):"")+render(object?c.node:c,pretty,depth+1));
  return pretty?open+"\n"+body.map(x=>"  ".repeat(depth+1)+x).join(",\n")+"\n"+"  ".repeat(depth)+close:open+body.join(",")+close;
 }
 const node=value(0);ws();need(at===raw.length,"JSON_TRAILING_DATA");
 const compact=render(node,false),wire=render(node,true)+"\n";if(canonicalCompact)need(compact===raw,"NONCANONICAL_PYTHON_COMPACT_JSON");
 return{value:node.value,wire,compact};
}
const to64=b=>{const t="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let s="";for(let i=0;i<b.length;i+=3){const a=b[i],c=b[i+1],d=b[i+2],v=(a<<16)|((c??0)<<8)|(d??0);s+=t[(v>>>18)&63]+t[(v>>>12)&63]+(i+1<b.length?t[(v>>>6)&63]:"=")+(i+2<b.length?t[v&63]:"=");}return s;};
function from64(s,n){
 need(typeof s==="string"&&Number.isSafeInteger(n)&&n>0&&n<=CHUNK&&s.length===4*Math.ceil(n/3),"BASE64_LENGTH");
 need(/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s),"BASE64_ALPHABET_OR_PADDING");
 const table="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",out=new Uint8Array(n);let p=0;
 for(let i=0;i<s.length;i+=4){const a=table.indexOf(s[i]),b=table.indexOf(s[i+1]),c=s[i+2]==="="?0:table.indexOf(s[i+2]),d=s[i+3]==="="?0:table.indexOf(s[i+3]),v=(a<<18)|(b<<12)|(c<<6)|d;
  out[p++]=(v>>>16)&255;if(p<n)out[p++]=(v>>>8)&255;if(p<n)out[p++]=v&255;
 }
 need(p===n&&to64(out)===s,"BASE64_NONCANONICAL_UNUSED_BITS");return out;
}
function stable(v){if(v===null||typeof v!=="object")return JSON.stringify(v);if(Array.isArray(v))return"["+v.map(stable).join(",")+"]";return"{"+Object.keys(v).sort(unicodeCompare).map(k=>JSON.stringify(k)+":"+stable(v[k])).join(",")+"}";}
function id(v){need(Number.isSafeInteger(v)&&v>0,"API_ID_REQUIRED");return String(v);}
function boundId(v){need(typeof v==="string"&&/^[1-9]\d*$/.test(v)&&Number.isSafeInteger(Number(v)),"BINDING_ID_REQUIRED");return v;}
function isSha(v,n=40){return typeof v==="string"&&new RegExp("^[0-9a-f]{"+n+"}$").test(v);}

function selectCollectionMember(value,arrayKey,targetId){
 need(value&&typeof value==="object"&&!Array.isArray(value)&&Array.isArray(value[arrayKey]),"API_COLLECTION_SHAPE");
 const rows=value[arrayKey];
 need(Number.isSafeInteger(value.total_count)&&value.total_count>=0&&value.total_count===rows.length&&rows.length<=512
   &&value.truncated!==true&&value.incomplete_results!==true,"API_COLLECTION_INCOMPLETE");
 const ids=rows.map(row=>id(row?.id));need(new Set(ids).size===ids.length,"API_COLLECTION_DUPLICATE_ID");
 const matches=[];for(let i=0;i<ids.length;i++)if(ids[i]===targetId)matches.push(i);
 need(matches.length===1,"API_COLLECTION_TARGET_NOT_UNIQUE");
 return{member:rows[matches[0]],selection:{kind:"complete-run-collection",array_key:arrayKey,total_count:value.total_count,
  raw_array_length:rows.length,selected_id:targetId,selected_index:matches[0],complete_collection:true}};
}
function read(rawLog,binding,independentApis){
 need(binding&&binding.schema==="hepta.audit.small-original-zip-read-binding.v1"&&binding.finalized===true,"ACTUAL_BINDING_PENDING");
 keys(binding,["schema","finalized","artifact_id","carrier_commit","carrier_tree","carrier_parent","carrier_run_id","carrier_job_id","carrier_attempt","raw_log_identity"],"BINDING_KEYS");
 keys(binding.raw_log_identity,["bytes","sha256","git_blob"],"RAW_LOG_BINDING_KEYS");
 need(Number.isSafeInteger(binding.raw_log_identity.bytes)&&binding.raw_log_identity.bytes>0&&binding.raw_log_identity.bytes<=MAX_LOG&&isSha(binding.raw_log_identity.sha256,64)&&isSha(binding.raw_log_identity.git_blob),"RAW_LOG_BINDING_REQUIRED");
 const p=POLICIES.find(x=>String(x.artifact_id)===binding.artifact_id);need(p,"ARTIFACT_POLICY_NOT_ALLOWED");
 for(const k of ["carrier_commit","carrier_tree","carrier_parent"])need(isSha(binding[k]),"CARRIER_GIT_BINDING_REQUIRED",k);
 for(const k of ["carrier_run_id","carrier_job_id","carrier_attempt"])boundId(binding[k]);
 need(binding.carrier_tree===p.carrier_expected_tree&&binding.carrier_parent===p.carrier_parent,"CARRIER_FROZEN_TREE_OR_PARENT_MISMATCH");
 need(typeof rawLog==="string"&&rawLog.length<=MAX_LOG,"LOG_LIMIT");
 const logIdentity=byteIdentity(rawLog);need(logIdentity.bytes<=MAX_LOG,"LOG_LIMIT");
 need(stable(logIdentity)===stable(binding.raw_log_identity),"RAW_LOG_IDENTITY_MISMATCH");
 const apiIdentities={},prefix="https://api.github.com/repos/"+p.repository;
 keys(independentApis,["carrier_run","carrier_job","carrier_commit","original_run","original_job","original_artifact","original_commit"],"INDEPENDENT_API_SET");
 function api(name,paths){
  const record=independentApis[name];need(record&&typeof record.raw_utf8==="string"&&record.raw_utf8.length<=MAX_API&&paths.includes(record.url),"INDEPENDENT_API_SOURCE",name);
  const ident=byteIdentity(record.raw_utf8);need(ident.bytes<=MAX_API,"INDEPENDENT_API_LIMIT");
  apiIdentities[name]={url:record.url,...ident,origin:"independent root API bytes supplied to this read-only verifier"};
  return parseJSON(record.raw_utf8,false,MAX_API).value;
 }
 function apiMember(name,singlePath,collectionPath,arrayKey,targetId){
  const value=api(name,[prefix+singlePath,prefix+collectionPath]);
  if(independentApis[name].url===prefix+collectionPath){
   const selected=selectCollectionMember(value,arrayKey,targetId);
   apiIdentities[name].selection=selected.selection;return selected.member;
  }
  need(id(value?.id)===targetId,"SINGLE_API_TARGET_ID");
  apiIdentities[name].selection={kind:"single-object",selected_id:targetId};return value;
 }
 const cr=api("carrier_run",[prefix+"/actions/runs/"+binding.carrier_run_id,prefix+"/actions/runs/"+binding.carrier_run_id+"/attempts/"+binding.carrier_attempt]);
 const cj=apiMember("carrier_job","/actions/jobs/"+binding.carrier_job_id,"/actions/runs/"+binding.carrier_run_id+"/jobs","jobs",binding.carrier_job_id);
 const cc=api("carrier_commit",[prefix+"/git/commits/"+binding.carrier_commit]);
 const or=api("original_run",[prefix+"/actions/runs/"+p.run_id,prefix+"/actions/runs/"+p.run_id+"/attempts/"+p.run_attempt]);
 const oj=apiMember("original_job","/actions/jobs/"+p.job_id,"/actions/runs/"+p.run_id+"/jobs","jobs",String(p.job_id));
 const oa=apiMember("original_artifact","/actions/artifacts/"+p.artifact_id,"/actions/runs/"+p.run_id+"/artifacts","artifacts",String(p.artifact_id));
 const oc=api("original_commit",[prefix+"/git/commits/"+p.head_sha]);
 need(id(cr.id)===binding.carrier_run_id&&id(cr.run_attempt)===binding.carrier_attempt&&cr.head_sha===binding.carrier_commit&&cr.repository?.full_name===p.repository&&cr.event==="push"&&cr.head_branch===p.controller_ref.slice("refs/heads/".length)&&cr.status==="completed"&&cr.conclusion==="success","CARRIER_RUN_NOT_EXACT_SUCCESS");
 need(cr.path===".github/workflows/small-original-zip-a6095.yml","CARRIER_WORKFLOW_PATH");
 need(id(cj.id)===binding.carrier_job_id&&id(cj.run_id)===binding.carrier_run_id&&id(cj.run_attempt)===binding.carrier_attempt&&cj.head_sha===binding.carrier_commit&&cj.status==="completed"&&cj.conclusion==="success","CARRIER_JOB_NOT_EXACT_SUCCESS");
 need(cc.sha===binding.carrier_commit&&cc.tree?.sha===binding.carrier_tree&&Array.isArray(cc.parents)&&cc.parents.length===1&&cc.parents[0].sha===binding.carrier_parent,"CARRIER_COMMIT_TREE_PARENT");
 function namedStep(job,name,conclusion){
  need(Array.isArray(job.steps),"JOB_STEPS_REQUIRED");const matches=job.steps.filter(x=>x.name===name);
  need(matches.length===1&&matches[0].status==="completed"&&matches[0].conclusion===conclusion,"EXACT_STEP_CONCLUSION",name);return matches[0];
 }
 const carrierStepNames=[
  "Checkout only the isolated three-file carrier",
  "Select pinned parser runtime",
  "Transport the exact compressed original within sixty seconds",
  "Preserve bounded original bytes and transport provenance"
 ];
 const carrierSteps=carrierStepNames.map(n=>namedStep(cj,n,"success"));
 need(cj.steps.every(x=>x.status==="completed"&&x.conclusion==="success"),"CARRIER_OTHER_STEP_NOT_SUCCESS");
 need(id(or.id)===String(p.run_id)&&id(or.run_attempt)===String(p.run_attempt)&&or.head_sha===p.head_sha&&or.repository?.full_name===p.repository&&or.status==="completed"&&or.conclusion===p.expected_run_conclusion,"ORIGINAL_RUN_OUTCOME_OR_IDENTITY");
 need(id(oj.id)===String(p.job_id)&&id(oj.run_id)===String(p.run_id)&&id(oj.run_attempt)===String(p.run_attempt)&&oj.head_sha===p.head_sha&&oj.status==="completed"&&oj.conclusion===p.expected_job_conclusion,"ORIGINAL_JOB_OUTCOME_OR_IDENTITY");
 const originalSteps=p.required_steps.map(x=>namedStep(oj,x.name,x.conclusion));
 need(id(oa.id)===String(p.artifact_id)&&oa.name===p.artifact_name&&oa.size_in_bytes===p.zip_bytes&&oa.expired===false&&oa.digest==="sha256:"+p.zip_sha256&&id(oa.workflow_run?.id)===String(p.run_id)&&oa.workflow_run.head_sha===p.head_sha,"ORIGINAL_ARTIFACT_API");
 need(oc.sha===p.head_sha&&oc.tree?.sha===p.head_tree,"ORIGINAL_COMMIT_TREE");
 const zipBytes=new Uint8Array(p.zip_bytes);
 let state="EXPECT_BEGIN",offset=0,chunks=0,begin=null,end=null,result=null,terminal=null,resultWire=null,bomCount=0;
 const frameRows=[],labels=new Set(["HIA_ORIGINAL_BYTES_BEGIN","HIA_ORIGINAL_BYTES_CHUNK","HIA_ORIGINAL_BYTES_END","HIA_SMALL_ORIGINAL_ZIP_RESULT","HIA_SMALL_ORIGINAL_ZIP_TERMINAL"]);
 const headerKeys=["kind","reader_path","bytes","sha256","git_blob"];
 function header(x,withComplete){
  keys(x,withComplete?[...headerKeys,"complete"]:headerKeys,"ZIP_HEADER_KEYS");
  need(x.kind==="original-artifact-zip"&&x.reader_path==="original-artifact.zip"&&x.bytes===p.zip_bytes&&x.sha256===p.zip_sha256&&isSha(x.git_blob),"ZIP_HEADER_IDENTITY");
  if(withComplete)need(x.complete===true,"ZIP_END_INCOMPLETE");
 }
 const lines=rawLog.split("\n");
 for(let lineIndex=0;lineIndex<lines.length;lineIndex++){
  let line=lines[lineIndex];if(line.endsWith("\r"))line=line.slice(0,-1);
  if(line.startsWith("\ufeff")){line=line.slice(1);bomCount++;need(!line.startsWith("\ufeff"),"MULTIPLE_LINE_START_BOMS");}
  line=line.replace(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?Z /,"");
  if(line.includes("##[error]")||/Process completed with exit code (?!0(?:\.|$))\d/.test(line))fail("LOG_EXPLICIT_FAILURE",lineIndex+1);
  if(line.includes("HIA_SMALL_ORIGINAL_ZIP_PUBLICATION_ERROR"))fail("RESULT_PUBLICATION_ERROR",lineIndex+1);
  const match=line.match(/^(HIA_[A-Z_]+) (.*)$/);
  if(!match){need(!line.includes("HIA_ORIGINAL_BYTES_")&&!line.includes("HIA_SMALL_ORIGINAL_ZIP_"),"MALFORMED_OR_EMBEDDED_FRAME",lineIndex+1);continue;}
  const label=match[1];need(labels.has(label),"UNKNOWN_CARRIER_FRAME",label);
  const parsed=parseJSON(match[2],true),x=parsed.value;
  frameRows.push({line:lineIndex+1,label});
  if(label==="HIA_ORIGINAL_BYTES_BEGIN"){
   need(state==="EXPECT_BEGIN","DUPLICATE_OR_OUT_OF_ORDER_BEGIN");header(x,false);begin=x;state="CHUNKS";continue;
  }
  if(label==="HIA_ORIGINAL_BYTES_CHUNK"){
   need(state==="CHUNKS","OUT_OF_ORDER_CHUNK");keys(x,["reader_path","offset","bytes","base64"],"CHUNK_KEYS");
   const expected=Math.min(CHUNK,p.zip_bytes-offset);
   need(expected>0&&x.reader_path==="original-artifact.zip"&&x.offset===offset&&x.bytes===expected,"CHUNK_OFFSET_LENGTH");
   zipBytes.set(from64(x.base64,x.bytes),offset);offset+=x.bytes;chunks++;continue;
  }
  if(label==="HIA_ORIGINAL_BYTES_END"){
   need(state==="CHUNKS"&&offset===p.zip_bytes&&chunks===Math.ceil(p.zip_bytes/CHUNK),"MISSING_OR_OUT_OF_ORDER_END");header(x,true);
   for(const k of headerKeys)need(x[k]===begin[k],"END_HEADER_MISMATCH",k);end=x;state="EXPECT_RESULT";continue;
  }
  if(label==="HIA_SMALL_ORIGINAL_ZIP_RESULT"){
   need(state==="EXPECT_RESULT","DUPLICATE_OR_OUT_OF_ORDER_RESULT");result=x;resultWire=hashes.utf8(parsed.wire);state="EXPECT_TERMINAL";continue;
  }
  if(label==="HIA_SMALL_ORIGINAL_ZIP_TERMINAL"){
   need(state==="EXPECT_TERMINAL","DUPLICATE_OR_OUT_OF_ORDER_TERMINAL");terminal=x;state="COMPLETE";continue;
  }
 }
 need(state==="COMPLETE"&&begin&&end&&result&&terminal,"INCOMPLETE_CARRIER_FRAME_SEQUENCE");
 const actualSha=hashes.sha256(zipBytes),actualGit=binaryBlob(zipBytes);
 need(actualSha===p.zip_sha256&&actualGit===begin.git_blob,"COMPLETE_ZIP_SHA_OR_GIT_MISMATCH");
 const resultKeys=[
  "schema","status","scope","archive_decompressed","archive_members_opened","new_tests","new_native","new_cold","new_solver","new_producer","original_qualification_status_recomputed",
  "repository","original_run_id","original_run_attempt","original_job_id","original_run_conclusion","original_job_conclusion","original_steps","original_head_sha","original_head_tree","original_artifact_id","original_artifact_name","original_zip_bytes","original_zip_sha256",
  "carrier_run_id","carrier_run_attempt","carrier_commit","input_sha256","method_sha256",
  "whole_original_zip_identity_verified","framing","original_qualification_outcome_unchanged","original_API_bytes_retained_locally","artifact_upload_not_yet_observed",
  "seconds","cooperative_transport_seconds","http","elapsed_includes_all_original_byte_framing","transport_deadline_met","signed_download_location_retained","authorization_forwarded_to_storage"
 ];
 keys(result,resultKeys,"RESULT_COMPLETE_KEYS");
 need(result.schema==="hepta.audit.small-original-zip-result.v1"&&result.status==="COMPLETE"&&result.scope==="READ_ONLY_COMPRESSED_ORIGINAL_ZIP_TRANSPORT","RESULT_STATUS_SCOPE");
 const matching={
  repository:p.repository,original_run_id:p.run_id,original_run_attempt:p.run_attempt,original_job_id:p.job_id,original_run_conclusion:p.expected_run_conclusion,original_job_conclusion:p.expected_job_conclusion,
  original_head_sha:p.head_sha,original_head_tree:p.head_tree,original_artifact_id:p.artifact_id,original_artifact_name:p.artifact_name,original_zip_bytes:p.zip_bytes,original_zip_sha256:p.zip_sha256,
  carrier_run_id:binding.carrier_run_id,carrier_run_attempt:binding.carrier_attempt,carrier_commit:binding.carrier_commit,input_sha256:p.input_sha256,method_sha256:p.method_sha256,
  archive_decompressed:false,archive_members_opened:0,new_tests:0,new_native:0,new_cold:0,new_solver:0,new_producer:0,original_qualification_status_recomputed:false,
  whole_original_zip_identity_verified:true,original_qualification_outcome_unchanged:true,original_API_bytes_retained_locally:true,artifact_upload_not_yet_observed:true,
  cooperative_transport_seconds:60,elapsed_includes_all_original_byte_framing:true,transport_deadline_met:true,signed_download_location_retained:false,authorization_forwarded_to_storage:false
 };
 for(const [k,v] of Object.entries(matching))need(result[k]===v,"RESULT_BINDING_OR_SCOPE",k);
 need(stable(result.original_steps)===stable(originalSteps),"RESULT_ORIGINAL_STEPS_NOT_INDEPENDENT_API");
 keys(result.framing,[...headerKeys,"chunks","chunk_bytes"],"RESULT_FRAMING_KEYS");
 for(const k of headerKeys)need(result.framing[k]===begin[k],"RESULT_FRAMING_HEADER",k);
 need(result.framing.chunks===chunks&&result.framing.chunk_bytes===CHUNK,"RESULT_FRAMING_COUNTS");
 need(Number.isFinite(result.seconds)&&result.seconds>=0&&result.seconds<60,"RESULT_LATE_OR_INVALID_TIME");
 keys(terminal,["schema","status","seconds","cooperative_transport_seconds","result_bytes","result_sha256","original_qualification_status_recomputed"],"TERMINAL_KEYS");
 need(terminal.schema==="hepta.audit.small-original-zip-terminal.v1"&&terminal.status==="COMPLETE"&&terminal.cooperative_transport_seconds===60&&terminal.original_qualification_status_recomputed===false,"TERMINAL_STATUS_SCOPE");
 need(Number.isFinite(terminal.seconds)&&terminal.seconds>=result.seconds&&terminal.seconds<60,"TERMINAL_LATE_OR_INVALID_TIME");
 need(resultWire.length===terminal.result_bytes&&hashes.sha256(resultWire)===terminal.result_sha256,"EXACT_PYTHON_RESULT_WIRE_SHA_MISMATCH");
 need(Array.isArray(result.http)&&result.http.length===5,"HTTP_RECORD_COUNT");
 const originalPaths=[
  "/repos/"+p.repository+"/actions/runs/"+p.run_id+"/attempts/"+p.run_attempt,
  "/repos/"+p.repository+"/actions/jobs/"+p.job_id,
  "/repos/"+p.repository+"/actions/artifacts/"+p.artifact_id,
  "/repos/"+p.repository+"/git/commits/"+p.head_sha
 ];
 for(let i=0;i<4;i++){
  const x=result.http[i];keys(x,["operation","api_path","retry_count","http_status","bytes","sha256","complete"],"ORIGINAL_API_REFERENCE_KEYS");
  need(x.operation==="GET"&&x.api_path===originalPaths[i]&&x.retry_count===0&&x.http_status===200&&x.complete===true&&Number.isSafeInteger(x.bytes)&&x.bytes>0&&x.bytes<=MAX_API&&isSha(x.sha256,64),"ORIGINAL_API_REFERENCE");
 }
 const dl=result.http[4];
 keys(dl,["operation","api_path","retry_count","http_status","storage_host","signed_location_retained","authorization_forwarded","downloaded_bytes","downloaded_sha256","complete"],"DOWNLOAD_REFERENCE_KEYS");
 need(dl.operation==="GET"&&dl.api_path==="/repos/"+p.repository+"/actions/artifacts/"+p.artifact_id+"/zip"&&dl.retry_count===0&&dl.http_status===302&&dl.signed_location_retained===false&&dl.authorization_forwarded===false&&dl.downloaded_bytes===p.zip_bytes&&dl.downloaded_sha256===p.zip_sha256&&dl.complete===true,"DOWNLOAD_REFERENCE");
 need(typeof dl.storage_host==="string"&&/^[a-z0-9.-]+$/.test(dl.storage_host)&&[".blob.core.windows.net",".amazonaws.com"].some(s=>dl.storage_host.endsWith(s)&&dl.storage_host!==s.slice(1)),"DOWNLOAD_HOST");
 return{zipBytes,resultWireBytes:resultWire,audit:{
  schema:"hepta.audit.small-original-zip-carrier-readback.v1",status:"ORIGINAL_COMPRESSED_ZIP_RECOVERED",
  original_artifact_id:p.artifact_id,original_run_id:p.run_id,original_job_id:p.job_id,
  original_run_conclusion:p.expected_run_conclusion,original_job_conclusion:p.expected_job_conclusion,original_qualification_status_recomputed:false,
  carrier_binding:{...binding},carrier_steps:carrierSteps,independent_API_bytes:apiIdentities,raw_log:logIdentity,
  ZIP:{bytes:zipBytes.length,sha256:actualSha,git_blob:actualGit},chunks,frame_count:frameRows.length,frames:frameRows,
  physical_line_start_BOMs_removed_for_parsing_only:bomCount,
  reconstructed_result:{bytes:resultWire.length,sha256:hashes.sha256(resultWire),git_blob:binaryBlob(resultWire),numeric_tokens_preserved:true,exact_terminal_digest_match:true,original_file_downloaded:false},
  carrier_result:result,carrier_terminal:terminal,
  carrier_four_original_API_raw_files_fully_read:false,
  carrier_four_original_API_digest_references:result.http.slice(0,4),
  independent_root_APIs_bind_original_semantics:true,backup_upload_observed_in_actual_carrier_job:true,
  ZIP_members_opened:0,ZIP_decompressed:false,new_qualification_runs:0,
  boundary:"Carrier four API raw files are retained but unframed and were not read here. Their digest references are not claimed as full-byte readback. Original outcomes, including Runtime failure, are preserved."
 }};
}

function pendingBinding(artifactId){
 need(POLICIES.some(x=>String(x.artifact_id)===artifactId),"ARTIFACT_POLICY_NOT_ALLOWED");
 return{schema:"hepta.audit.small-original-zip-read-binding.v1",finalized:false,artifact_id:artifactId,
  carrier_commit:null,carrier_tree:null,carrier_parent:null,carrier_run_id:null,carrier_job_id:null,carrier_attempt:null,raw_log_identity:null};
}
function runSelfTests(){
 const checks=[];
 function pass(name,fn){fn();checks.push({name,status:"PASS"});}
 function reject(name,fn,code){let e=null;try{fn();}catch(x){e=x;}need(e&&e.code===code,"SELF_TEST_REJECTION",name+" got "+(e&&e.code));checks.push({name,status:"PASS",rejection:code});}
 pass("Python-float-token-and-Unicode-wire",()=>{
  const p=parseJSON('{"a":[1,1.0,1e-07,-0.0],"z":"\\u8bc1"}',true);
  const expected='{\n  "a": [\n    1,\n    1.0,\n    1e-07,\n    -0.0\n  ],\n  "z": "证"\n}\n';
  need(p.wire===expected,"SELF_TEST_EXACT_WIRE");
 });
 pass("Python-astral-and-DEL-quoting",()=>{
  const p=parseJSON('{"x":"\\u007f\\ud83d\\ude00"}',true);
  need(p.wire==='{\n  "x": "\u007f😀"\n}\n',"SELF_TEST_QUOTING");
 });
 pass("Python-codepoint-key-sort",()=>{
  const p=parseJSON('{"\\ue000":1,"\\ud800\\udc00":2}',true);
  need(p.wire==='{\n  "": 1,\n  "𐀀": 2\n}\n',"SELF_TEST_KEY_SORT");
 });
 reject("duplicate-JSON-fields",()=>parseJSON('{"a":1,"a":2}',true),"JSON_DUPLICATE_KEY");
 reject("noncanonical-marker-spacing",()=>parseJSON('{"a": 1}',true),"NONCANONICAL_PYTHON_COMPACT_JSON");
 reject("unsafe-integer-rejected",()=>parseJSON('{"a":9007199254740993}',true),"JSON_UNSAFE_INTEGER");
 reject("unpaired-surrogate-rejected",()=>parseJSON('{"a":"\\ud800"}',true),"UNPAIRED_SURROGATE");
 pass("base64-1-2-3-byte-vectors",()=>{
  need(Array.from(from64("AA==",1)).join(",")==="0","SELF_TEST_BASE64");
  need(Array.from(from64("/+4=",2)).join(",")==="255,238","SELF_TEST_BASE64");
  need(Array.from(from64("YWJj",3)).join(",")==="97,98,99","SELF_TEST_BASE64");
 });
 reject("base64-unused-bits",()=>from64("AB==",1),"BASE64_NONCANONICAL_UNUSED_BITS");
 reject("base64-missing-padding",()=>from64("AA",1),"BASE64_LENGTH");
 reject("base64-whitespace",()=>from64(" A==",1),"BASE64_ALPHABET_OR_PADDING");
 pass("binary-Git-empty-known-identity",()=>need(binaryBlob(new Uint8Array())==="e69de29bb2d1d6434b8b29ae775ad8c2e48c5391","SELF_TEST_GIT"));
 pass("complete-collection-selects-only-fixed-ID",()=>{
  const selected=selectCollectionMember({total_count:2,jobs:[{id:1},{id:2}]},"jobs","2");
  need(selected.member.id===2&&selected.selection.total_count===2&&selected.selection.selected_index===1&&selected.selection.complete_collection===true,"SELF_TEST_COLLECTION");
 });
 reject("collection-missing-target",()=>selectCollectionMember({total_count:1,jobs:[{id:1}]},"jobs","2"),"API_COLLECTION_TARGET_NOT_UNIQUE");
 reject("collection-duplicate-target",()=>selectCollectionMember({total_count:2,jobs:[{id:2},{id:2}]},"jobs","2"),"API_COLLECTION_DUPLICATE_ID");
 reject("collection-truncated-count",()=>selectCollectionMember({total_count:2,jobs:[{id:1}]},"jobs","1"),"API_COLLECTION_INCOMPLETE");
 reject("collection-explicit-truncated",()=>selectCollectionMember({total_count:1,jobs:[{id:1}],truncated:true},"jobs","1"),"API_COLLECTION_INCOMPLETE");
 reject("collection-wrong-array",()=>selectCollectionMember({total_count:1,artifacts:[{id:1}]},"jobs","1"),"API_COLLECTION_SHAPE");
 pass("three-fixed-policies",()=>{
  need(POLICIES.length===8&&POLICIES[7].artifact_id===16652994319&&POLICIES[7].zip_bytes===303063&&POLICIES[7].expected_run_conclusion==="failure"&&POLICIES[7].expected_job_conclusion==="failure"&&POLICIES[5].artifact_id===16647477554&&POLICIES[5].expected_run_conclusion==="failure"&&POLICIES[6].artifact_id===16647163493&&POLICIES[6].expected_run_conclusion==="success"&&POLICIES[3].artifact_id===16641603661&&POLICIES[4].artifact_id===16643979658&&POLICIES[4].expected_run_conclusion==="failure"&&POLICIES[4].expected_job_conclusion==="failure"&&POLICIES[1].expected_run_conclusion==="failure"&&POLICIES[1].expected_job_conclusion==="failure","SELF_TEST_ORIGINAL_FAILURE");
 });
 reject("actual-binding-pending",()=>read("",pendingBinding("16637220805"),{}),"ACTUAL_BINDING_PENDING");
 reject("unknown-fixed-policy",()=>pendingBinding("1"),"ARTIFACT_POLICY_NOT_ALLOWED");
 return{status:"SELF_TESTS_PASS",checks,unique_check_count:checks.length,
  original_carrier_logs_supplied:0,original_ZIPs_recovered:0,new_workflows_or_qualification:0,
  boundary:"These are lexical/framing-support method checks, not a fabricated successful carrier or original ZIP readback."};
}
return Object.freeze({read,decode:(log,binding,apis)=>read(log,binding,apis).zipBytes,pendingBinding,runSelfTests});
}
