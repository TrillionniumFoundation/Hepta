async function asciiPart(window,index,readCall,blobCall){
 const u=Function("return ("+load("vpr16:u")+");")(),h=Function("return ("+load("vpr16:hash-helper")+");")()();const expected=load("vpr19:expected-parts")[index],known=load("vpr18:transport-parts");if(known.some(p=>p.index===index))return known.find(p=>p.index===index);
 if(window.source_version!==load("vpr18:transport-info:payload.tar.xz").version||window.source_sha256!==load("vpr18:transport-info:payload.tar.xz").sha256)throw Error("window original source changed");
 const files=window.files.filter(x=>x.index===index).sort((a,b)=>a.raw_offset-b.raw_offset);if(!files.length)throw Error("window part absent");
 let missing=files.filter(f=>!load("vpr20:ascii-read:"+window.root+"/"+f.path)?.text),groups=[],group=[],bytes=0;
 for(const f of missing){if(group.length===16||bytes+f.bytes>245760){groups.push(group);group=[];bytes=0;}group.push(f);bytes+=f.bytes;}if(group.length)groups.push(group);
 const results=await Promise.allSettled(groups.map(async rows=>{
  let error;
  for(let attempt=0;attempt<4;attempt++){
   let r;try{r=u(await readCall({host:"ai395",paths:rows.map(f=>window.root+"/"+f.path),max_file_bytes:65536,max_response_bytes:262144}));}catch(e){error=String(e);continue;}
   if(!r.files){error=r;continue;}if(r.files.length!==rows.length)throw Error("ASCII result count differs");
   for(const f of r.files){const rel=f.path.slice(window.root.length+1),e=rows.find(x=>x.path===rel);if(!e||f.size!==e.bytes||f.sha256!==e.sha256||f.version!==e.version||h.utf8(f.text).length!==e.bytes||h.sha256(f.text)!==e.sha256)throw Error("ASCII exact file changed");store("vpr20:ascii-read:"+f.path,f);}
   return{files:rows.length};
  }throw Error("ASCII grouped read unavailable "+JSON.stringify(error));
 }));const failed=results.filter(r=>r.status==="rejected");if(failed.length)throw Error(failed.map(r=>String(r.reason)).join(";"));
 let raw=new Uint8Array();for(const f of files){if(f.raw_offset!==raw.length)throw Error("ASCII decoded offsets differ");raw=h.concat(raw,h.un64(load("vpr20:ascii-read:"+window.root+"/"+f.path).text));}
 if(raw.length!==expected.bytes||h.sha256bytes(raw)!==expected.sha256||h.gitbytes(raw)!==expected.git_blob)throw Error("whole ASCII-decoded original part differs");
 const r=u(await blobCall({repository_full_name:"TrillionniumFoundation/Hepta",encoding:"base64",content:h.b64(raw)}));if(r.sha!==expected.git_blob)throw Error("Git ASCII part differs");
 const retained=load("vpr18:transport-parts");if(!retained.some(p=>p.index===index))retained.push(expected);retained.sort((a,b)=>a.index-b.index);store("vpr18:transport-parts",retained);
 for(const f of files)store("vpr20:ascii-read:"+window.root+"/"+f.path,null);return expected;
}
