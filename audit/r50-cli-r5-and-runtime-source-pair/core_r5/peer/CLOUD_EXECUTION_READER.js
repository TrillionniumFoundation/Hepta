
const h=(function(){
function utf8(s){const a=[];for(let i=0;i<s.length;i++){let c=s.charCodeAt(i);if(c>=0xd800&&c<=0xdbff){const d=s.charCodeAt(++i);if(!(d>=0xdc00&&d<=0xdfff))throw Error("surrogate");c=0x10000+((c-0xd800)<<10)+(d-0xdc00);}else if(c>=0xdc00&&c<=0xdfff)throw Error("surrogate");if(c<128)a.push(c);else if(c<2048)a.push(192|(c>>6),128|(c&63));else if(c<65536)a.push(224|(c>>12),128|((c>>6)&63),128|(c&63));else a.push(240|(c>>18),128|((c>>12)&63),128|((c>>6)&63),128|(c&63));}return Uint8Array.from(a);}
function unbase64(s){s=s.replace(/\s/g,"");if(s.length%4||!/^[A-Za-z0-9+/]*={0,2}$/.test(s))throw Error("base64");const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";const out=[];let acc=0,bits=0;for(const c of s){if(c==="=")break;acc=(acc<<6)|alphabet.indexOf(c);bits+=6;if(bits>=8){bits-=8;out.push((acc>>bits)&255);}}return Uint8Array.from(out);}
function decode(b){let p="";for(const n of b)p+="%"+n.toString(16).padStart(2,"0");return decodeURIComponent(p);}
function pad(a){const l=a.length, b=new Uint8Array(Math.ceil((l+9)/64)*64);b.set(a);b[l]=128;const dv=new DataView(b.buffer);dv.setUint32(b.length-8,Math.floor(l/0x20000000));dv.setUint32(b.length-4,(l*8)>>>0);return b;}
function hx(words){return Array.from(words,x=>(x>>>0).toString(16).padStart(8,"0")).join("");}
function sha1(a){const b=pad(a),dv=new DataView(b.buffer),w=new Uint32Array(80);let h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476,0xc3d2e1f0];const rot=(x,n)=>(x<<n)|(x>>>(32-n));for(let o=0;o<b.length;o+=64){for(let i=0;i<16;i++)w[i]=dv.getUint32(o+i*4);for(let i=16;i<80;i++)w[i]=rot(w[i-3]^w[i-8]^w[i-14]^w[i-16],1);let [A,B,C,D,E]=h;for(let i=0;i<80;i++){const f=i<20?(B&C)|((~B)&D):i<40?B^C^D:i<60?(B&C)|(B&D)|(C&D):B^C^D;const k=i<20?0x5a827999:i<40?0x6ed9eba1:i<60?0x8f1bbcdc:0xca62c1d6;const t=(rot(A,5)+f+E+k+w[i])>>>0;E=D;D=C;C=rot(B,30);B=A;A=t;}h=h.map((x,i)=>(x+[A,B,C,D,E][i])>>>0);}return hx(h);}
function sha256(a){const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];const b=pad(a),dv=new DataView(b.buffer),w=new Uint32Array(64);let h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];const rr=(x,n)=>(x>>>n)|(x<<(32-n));for(let o=0;o<b.length;o+=64){for(let i=0;i<16;i++)w[i]=dv.getUint32(o+4*i);for(let i=16;i<64;i++){const x=w[i-15],y=w[i-2];w[i]=(w[i-16]+(rr(x,7)^rr(x,18)^(x>>>3))+w[i-7]+(rr(y,17)^rr(y,19)^(y>>>10)))>>>0;}let [A,B,C,D,E,F,G,H]=h;for(let i=0;i<64;i++){const t1=(H+(rr(E,6)^rr(E,11)^rr(E,25))+((E&F)^((~E)&G))+K[i]+w[i])>>>0;const t2=((rr(A,2)^rr(A,13)^rr(A,22))+((A&B)^(A&C)^(B&C)))>>>0;H=G;G=F;F=E;E=(D+t1)>>>0;D=C;C=B;B=A;A=(t1+t2)>>>0;}h=h.map((x,i)=>(x+[A,B,C,D,E,F,G,H][i])>>>0);}return hx(h);}
function pin(b){if(typeof b==="string")b=utf8(b);const head=utf8("blob "+b.length+"\0"),a=new Uint8Array(head.length+b.length);a.set(head);a.set(b,head.length);return {bytes:b.length,sha256:sha256(b),git_blob:sha1(a)};}
function exactJSON(s){let o="",i=0;while(i<s.length){const c=s[i];if(c==='"'){let j=i+1;for(;j<s.length;j++){if(s[j]==="\\"){j++;continue;}if(s[j]==='"'){j++;break;}}o+=s.slice(i,j);i=j;continue;}if(c==="-"||(c>="0"&&c<="9")){const m=s.slice(i).match(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/);if(!m)throw Error("JSON number");const v=m[0];o+=(/^-?\d+$/.test(v)&&!Number.isSafeInteger(Number(v)))?JSON.stringify({"exact_integer":v}):v;i+=v.length;continue;}o+=c;i++;}return JSON.parse(o);}
return {utf8,decode,unbase64,sha1,sha256,pin,exactJSON};
})();
const fail=(x,m)=>{if(!x)throw Error(m);};
const canonical=x=>x===null||typeof x!=="object"?JSON.stringify(x):Array.isArray(x)?"["+x.map(canonical).join(",")+"]":"{"+Object.keys(x).sort().map(k=>JSON.stringify(k)+":"+canonical(x[k])).join(",")+"}";
const eq=(a,b,m)=>fail(canonical(a)===canonical(b),m);
const manifest=h.exactJSON(manifestRaw),input=h.exactJSON(inputRaw),rows=Object.fromEntries(manifest.files.map(x=>[x.path,x]));
const doc=p=>h.exactJSON(originals[p]);
const originalRecords=Object.entries(originals).map(([path,raw])=>{const p=h.pin(raw);for(const k of ["bytes","sha256","git_blob"])eq(p[k],rows[path][k],"original pin: "+path);return {path,...p,encoded_blob:rows[path].parts[0].encoded.git_blob};});
const bound=(ref,path)=>{for(const k of ["bytes","sha256","git_blob"])eq(ref[k],rows[path][k],"stream pin: "+path);if(ref.native9)eq(ref.native9,rows[path].native9,"exact native9: "+path);};
const final=doc("FINAL.json"),prep=doc("prepare/REPORT.json"),maint=doc("maintenance/REPORT.json"),refresh=doc("maintenance/REFRESH_REPORT.json");
eq(manifest.source_seed,"84ef0b9de72b6d1833132f5c50cd4e5b3b3fbc56","seed");
eq(manifest.source_seed_tree,"c3d6a82810a972dcf6d3094415e5160978ce0038","seed tree");
eq(manifest.generated_source_tree,"54ff8596c8e6d1920bb710c76d644c3f48133bd4","generated tree");
eq(manifest.original_budgets,{cleanup:3,maintenance:1800,prepare:180,related:180,whole:2040},"original budgets");
for(const d of [final,prep,maint]){eq(d.status,"PASS","status");eq(d.closure_failures,[],"closure");for(const k of ["native_execution_qualified","formal_qualified","release_qualified","source_ref_moved"])eq(d[k],false,k);}
eq(final.github.sha,manifest.source_seed,"run head");eq(final.github.run_id,"53260553766","run ID");eq(final.github.run_attempt,"1","attempt");
eq(prep.head,manifest.source_seed,"normal head");eq(prep.tree,manifest.source_seed_tree,"normal tree");
eq(final.candidate_tree,manifest.generated_source_tree,"final tree");eq(maint.candidate_tree,manifest.generated_source_tree,"maintenance tree");
eq(final.whole_budget_seconds,2040,"whole budget");fail(final.elapsed_seconds<2040,"whole elapsed");eq(final.maintenance_seconds,1800,"maintenance budget");eq(final.prepare_seconds,180,"prepare budget");eq(final.cleanup_seconds,3,"cleanup");
const owners=[];
for(const [phase,budget,sha] of [["prepare",180,"415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea"],["maintenance",1800,"45d8226e159a328eeba8daa541b1e1135f282a27cdb9dca395fd9290dd7b256c"]]){
 const o=doc(phase+"/owner.json");
 eq(o.status,"OWNED_PROCESS_COMPLETED","owner status");eq(o.returncode,0,"owner rc");eq(o.timed_out,false,"owner timeout");eq(o.qualification_seconds,budget,"owner budget");eq(o.cleanup_seconds,3,"owner cleanup");eq(o.implementation_sha256,sha,"owner implementation");
 eq(o.request_sha256,h.pin(originals[phase+"/owner.json.request.json"]).sha256,"request SHA");eq(o.exit_observed_before_deadline,true,"exit deadline");eq(o.event_overflow,false,"overflow");eq(o.interrupted_signals,[],"interruptions");
 const c=o.cleanup;eq(c.complete,true,"cleanup complete");eq(c.observed_echild,true,"ECHILD");eq(c.leader_reaped,true,"reaped");eq(c.deadline_exceeded,false,"cleanup deadline");eq(c.errors,[],"cleanup errors");eq(c.remaining_direct_children,[],"remaining children");
 bound(final[phase],phase+"/REPORT.json");bound(final.owners[phase].receipt,phase+"/owner.json");
 owners.push({phase,qualification_seconds:budget,cleanup_seconds:3,returncode:0,timed_out:false,cleanup_complete:true,observed_echild:true,historical_descendant_inventory_complete:o.historical_descendant_inventory_complete,implementation_sha256:sha,request_sha256:o.request_sha256,receipt:h.pin(originals[phase+"/owner.json"])});
}
eq(refresh.status,"CURRENT","refresh status");eq(refresh.mode,"write","refresh mode");
eq(refresh.author_records.length,143,"authors");eq(maint.completed_stages,143,"completed stages");
eq(refresh.author_records.map(x=>[x.stage,x.arguments]),input.expected_commands,"ordered 143 original commands");
fail(refresh.author_records.every(x=>x.returncode===0),"all author rc");
bound(maint.refresh_report,"maintenance/REFRESH_REPORT.json");
const commands=maint.commands;
eq(commands.map(x=>x.label),["refresh","related-discovery","related-full","cli-source-discovery","cli-source-full","cli-module-discovery"],"six command domain");
fail(commands.every(x=>x.returncode===0&&x.elapsed_seconds<=x.budget_seconds),"command success/deadline");
fail(commands[0].budget_seconds>0&&commands[0].budget_seconds<=1800&&commands.slice(1).every(x=>x.budget_seconds>0&&x.budget_seconds<=180),"remaining command budgets");
for(const c of commands)for(const stream of ["stdout","stderr"])bound(c[stream],"maintenance/"+c.label+"."+stream);
const related=doc("maintenance/related-discovery.stdout"),source=doc("maintenance/cli-source-discovery.stdout"),module=doc("maintenance/cli-module-discovery.stdout");
eq(related.selectors,input.related_selectors,"four exact selectors");eq(related.count,144,"related count");eq(related.ids.length,144,"related IDs");
eq(source,{selectors:input.cli_source_selectors,count:28,ids:input.cli_expected_source_ids},"source exact 28");
eq(module,{selectors:input.cli_module_selectors,count:69,ids:input.cli_expected_module_ids},"module exact 69");
eq(module.ids.filter(x=>x.includes(".CliNativeTests.")),input.cli_expected_native_ids,"native exact IDs");eq(input.cli_expected_native_ids.length,41,"native count");
const seen=new Set(module.ids);eq(seen.size,69,"unique module");for(const id of [...source.ids,...input.cli_expected_native_ids])fail(seen.has(id),"module union");
const gates=[];
for(const [label,discovery] of [["related-full",related],["cli-source-full",source]]){
 const stderr=originals["maintenance/"+label+".stderr"],matches=[...stderr.matchAll(/^test_\S+ \((tests\.[^)]+)\)/gm)],ids=matches.map(x=>x[1]);
 eq(ids,discovery.ids,"natural started order "+label);
 for(let i=0;i<matches.length;i++){
  const block=stderr.slice(matches[i].index,i+1<matches.length?matches[i+1].index:stderr.length);
  fail(/(?:\.\.\.\s*)?\bok\s*$/m.test(block),"completed ok "+ids[i]);
  fail(!/\.\.\. (?:FAIL|ERROR|skipped|expected failure|unexpected success)/.test(block),"no anomaly "+ids[i]);
 }
 fail(new RegExp("Ran "+discovery.count+" tests in [0-9.]+s\\s+OK\\s*$").test(stderr),"final summary "+label);
 gates.push({label,count:ids.length,ids,all_started_completed_ok:true,no_skip:true,stderr:h.pin(stderr)});
}
for(const k of ["full_refresh_passed","related_controls_passed","cli_source_controls_passed","cli_module_discovery_complete"])eq(maint[k],true,k);
eq(final.cli_native_execution_qualified,false,"native not run");eq(maint.cli_native_execution_qualified,false,"native not run maintenance");
eq(final.historical_h4021_status,"UNKNOWN","H4021");eq(final.historical_job_replayed,false,"not replayed");eq(manifest.refs_updated,false,"no refs");
eq(final.source_files,7505,"source files");eq(final.source_bytes,303620946,"source bytes");eq(maint.source_files,7505,"maintenance source files");eq(maint.source_bytes,303620946,"maintenance bytes");
return {schema:"hia.cli-r5.actual-source-gates-cloud-original-review.v1",status:"PASS",run_id:53260553766,job_id:164938350688,attempt:1,seed:manifest.source_seed,seed_tree:manifest.source_seed_tree,generated_tree:manifest.generated_source_tree,source_commit:"43f93b153cf2342e11b0e041eac1078a9b9d2107",evidence_commit:"eeec6ab336c039b8461e2a4ada94183591fced5a",manifest:h.pin(manifestRaw),reviewed_input:h.pin(inputRaw),reviewed_originals:originalRecords,reviewed_original_bytes:originalRecords.reduce((n,x)=>n+x.bytes,0),author_commands:143,author_order_exact:true,author_returncodes_all_zero:true,related_gates:gates,cli_module_discovery:{count:69,source_count:28,native_count:41,ids:module.ids,native_execution:false},owners,whole_elapsed_seconds:final.elapsed_seconds,whole_budget_seconds:2040,commands:commands.map(x=>({label:x.label,argv:x.argv,elapsed_seconds:x.elapsed_seconds,budget_seconds:x.budget_seconds,returncode:x.returncode,stdout_pin:{bytes:x.stdout.bytes,sha256:x.stdout.sha256,git_blob:x.stdout.git_blob},stderr_pin:{bytes:x.stderr.bytes,sha256:x.stderr.sha256,git_blob:x.stderr.git_blob}})),changed_outputs:maint.changed_outputs,source_files:7505,source_bytes:303620946,closure_failures:[],historical_h4021_status:"UNKNOWN",product_reruns:0,metadata_reader_environment:"functions JavaScript; original full strings read from immutable Git encoded blobs; large integer fields preserved as exact decimal tokens",scope:"13 complete raw originals, 143 author sequence, 144 related tests, 28 CLI source tests, 69 module discovery and original owners. Root separately verifies all 95 originals, full 7505-source tree and publication. Local ZIP reader outcome remains unconfirmed because the executor is offline; this review does not assert a new ZIP CRC result.",formal_qualified:false,native_execution_qualified:false,release_qualified:false,source_ref_moved:false};
