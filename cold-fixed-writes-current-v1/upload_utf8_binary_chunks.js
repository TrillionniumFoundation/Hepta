return async function upload(row) {
 const path=row.local_path, size=row.bytes, expectedSha=row.sha256, expectedGit=row.git_blob;
 if(typeof path!=="string"||!/^\/[A-Za-z0-9_./-]+$/.test(path)||path.includes("/../"))throw new Error("owned ASCII path required");
 if(!Number.isSafeInteger(size)||size<0||size>1500000||!/^[a-f0-9]{64}$/.test(expectedSha)||!/^[a-f0-9]{40}$/.test(expectedGit))throw new Error("invalid pin");
 const sha=new Function(load("sha-code"))(), bytes=new Uint8Array(size);
 function decode(s){
  if(!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(s))throw new Error("invalid base64 read");
  const alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const n=s.length/4*3-(s.endsWith("==")?2:s.endsWith("=")?1:0), out=new Uint8Array(n);
  let k=0;
  for(let i=0;i<s.length;i+=4){
   const v=(alphabet.indexOf(s[i])<<18)|(alphabet.indexOf(s[i+1])<<12)|((s[i+2]==="="?0:alphabet.indexOf(s[i+2]))<<6)|(s[i+3]==="="?0:alphabet.indexOf(s[i+3]));
   if(k<n)out[k++]=(v>>>16)&255;if(k<n)out[k++]=(v>>>8)&255;if(k<n)out[k++]=v&255;
  }
  return out;
 }
 for(let base=0;base<size;base+=4*65536){
  const offsets=[];for(let off=base;off<Math.min(base+4*65536,size);off+=65536)offsets.push(off);
  const reads=await Promise.allSettled(offsets.map(off=>tools.exec_command({
   cmd:"python - <<'PY'\nimport sys,base64\nwith open('"+path+"','rb') as f:\n f.seek("+off+");sys.stdout.write(base64.b64encode(f.read("+Math.min(65536,size-off)+")).decode('ascii'))\nPY",
   shell:"/bin/bash",workdir:"/tmp",login:false,max_output_tokens:70000
  })));
  for(let i=0;i<reads.length;i++){
   const r=reads[i];if(r.status!=="fulfilled"||r.value.exit_code!==0)throw new Error("read "+path);
   const part=decode(r.value.output);if(part.length!==Math.min(65536,size-offsets[i]))throw new Error("extent "+path);
   bytes.set(part,offsets[i]);
  }
 }
 if(sha(bytes)!==expectedSha)throw new Error("whole bytes SHA "+path);
 let latin="";for(let i=0;i<bytes.length;i+=16384)latin+=String.fromCharCode(...bytes.subarray(i,i+16384));
 const text=decodeURIComponent(escape(latin));
 const created=await tools.mcp__codex_apps__github_create_blob({repository_full_name:"TrillionniumFoundation/Hepta",encoding:"utf-8",content:text});
 if(created.structuredContent?.sha!==expectedGit)throw new Error("create Git blob "+path);
 const fresh=await tools.mcp__codex_apps__github_fetch_blob({repository_full_name:"TrillionniumFoundation/Hepta",blob_sha:expectedGit});
 if(fresh.structuredContent?.content!==text)throw new Error("full fresh Git bytes "+path);
 return {path:row.path,mode:"100644",type:"blob",sha:expectedGit,bytes:size,full_fresh_equal:true,sha256:expectedSha};
}
