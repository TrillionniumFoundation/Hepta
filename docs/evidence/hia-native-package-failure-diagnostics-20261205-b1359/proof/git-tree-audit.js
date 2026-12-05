return function auditTree(document, expectedRoot, H) {
  if(document.truncated!==false||document.sha!==expectedRoot||!Array.isArray(document.tree))throw Error("incomplete tree response");
  const byParent=new Map(), paths=new Set(), dirs=new Map([["",expectedRoot]]);
  function bytesCompare(a,b){const x=H.utf8(a.path+(a.type==="tree"?"/":"")),y=H.utf8(b.path+(b.type==="tree"?"/":""));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;}
  for(const row of document.tree){if(!/^[0-9a-f]{40}$/.test(row.sha)||typeof row.path!=="string"||row.path.split("/").some(x=>!x||x==="."||x==="..")||paths.has(row.path))throw Error("invalid tree entry");
    paths.add(row.path);const at=row.path.lastIndexOf("/"),parent=at<0?"":row.path.slice(0,at),name=row.path.slice(at+1);
    if(!byParent.has(parent))byParent.set(parent,[]);byParent.get(parent).push({...row,path:name});
    if(row.type==="tree")dirs.set(row.path,row.sha);
  }
  const verified=[];
  for(const [dir,expected]of dirs){const rows=(byParent.get(dir)||[]).sort(bytesCompare),pieces=[];let length=0;
    for(const row of rows){const mode=row.mode==="040000"?"40000":row.mode,head=H.utf8(mode+" "+row.path+"\0"),id=new Uint8Array(20);for(let i=0;i<20;i++)id[i]=parseInt(row.sha.slice(i*2,i*2+2),16);pieces.push(head,id);length+=head.length+id.length;}
    const header=H.utf8("tree "+length+"\0"),raw=new Uint8Array(header.length+length);raw.set(header);let position=header.length;for(const piece of pieces){raw.set(piece,position);position+=piece.length;}
    const actual=H.sha1(raw);if(actual!==expected)throw Error("whole tree hash differs at "+dir+": "+actual+" != "+expected);
    verified.push({path:dir,git_tree:actual,children:rows.length,tree_bytes:length});
  }
  for(const parent of byParent.keys())if(!dirs.has(parent))throw Error("unlisted directory");
  return {root:expectedRoot,complete_recursive_metadata:true,tree_objects_verified:verified.length,entries:document.tree.length,verified};
};