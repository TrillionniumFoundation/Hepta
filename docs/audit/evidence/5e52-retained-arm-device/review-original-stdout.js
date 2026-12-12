function reviewRetainedArmRaw(mode, raw, subjects, hashBytes) {
  const expected=[];
  for (const bits of [8,32,64]) {
    const mask=(1n<<BigInt(bits))-1n;
    const values=bits===8?Array.from({length:256},(_,i)=>BigInt(i)):
      [...new Set([0n,1n,2n,3n,127n,128n,255n,256n,mask/3n,mask/3n+1n,mask/2n,mask/2n+1n,mask-2n,mask-1n,mask])].sort((a,b)=>a<b?-1:a>b?1:0);
    for(let stage=0;stage<3;stage++)for(const v of values){
      const plus=(v+mask)&mask,mul=(plus*3n)&mask,minus=(mul-1n)&mask;
      expected.push([plus,mul,minus][stage]);
    }
  }
  const mask=(1n<<64n)-1n;
  const args=[Array(6).fill(0n),[1n,2n,3n,4n,5n,6n],Array(6).fill(mask),
    ...Array.from({length:6},(_,column)=>Array.from({length:6},(_,i)=>i===column?mask:0n))];
  for(const row of args){let value=row[0];for(const x of row.slice(1))value=(value*17n+x)&mask;expected.push(value);}
  expected.push(0xfedcba9876543210n);
  if(expected.length!==868||subjects.length!==11)throw Error("fixed workload");
  const lines=raw.trimEnd().split("\n").map(l=>l.split(" "));
  const cases=lines.filter(r=>r[0]==="case"),texts=lines.filter(r=>r[0]==="text"),maps=lines.filter(r=>r[0]==="mapping");
  if(cases.length!==868||texts.length!==22||maps.length!==(mode==="mac"?22:0)||lines.length!==cases.length+texts.length+maps.length)throw Error("complete original output");
  for(let i=0;i<cases.length;i++){
    const r=cases[i];if(r.length!==19||r[1]!==String(i)||r.slice(2).some(x=>!/^[0-9a-f]{16}$/.test(x)))throw Error("exact raw row "+i);
    const a=r.slice(2).map(x=>BigInt("0x"+x));
    if(a[0]!==expected[i]||a[1]!==expected[i]||a[2]!==a[3]||a[2]%16n!==0n||a[15]!==a[16])throw Error("arithmetic/return/SP/x18 "+i);
    for(let j=0;j<11;j++)if(a[4+j]!==(0x13579bdf24680000n|BigInt(19+j)))throw Error("callee register "+i);
  }
  const codes=[];
  for(let i=0;i<subjects.length;i++){
    for(const phase of ["before","after"]){
      const rs=texts.filter(r=>r[1]===String(i)&&r[2]===phase);
      if(rs.length!==1||rs[0].length!==4||!/^(?:[0-9a-f]{2})+$/.test(rs[0][3]))throw Error("loaded text row");
      const bytes=rs[0][3].match(/../g).map(x=>parseInt(x,16));
      if(bytes.length!==subjects[i].text_bytes||hashBytes(bytes)!==subjects[i].text_sha256)throw Error("whole original text mismatch");
      if(mode==="mac"){
        const ms=maps.filter(r=>r[1]===String(i)&&r[2]===phase);
        if(ms.length!==1||ms[0].length!==9)throw Error("mapping count");
        const [ptr,base,start,size,prot,max]=ms[0].slice(3).map(BigInt);
        if(!(base>0n&&start<=ptr&&ptr+BigInt(bytes.length)<=start+size&&prot===5n&&(max&prot)===prot))throw Error("original RX mapping");
      }
    }
    codes.push({program:subjects[i].program,bytes:subjects[i].text_bytes,sha256:subjects[i].text_sha256});
  }
  if(mode==="android"){
    const expectedOrder=[...Array.from({length:11},(_,i)=>["text",String(i),"before"]),
      ...Array.from({length:868},(_,i)=>["case",String(i)]),
      ...Array.from({length:11},(_,i)=>["text",String(i),"after"])];
    for(let i=0;i<lines.length;i++)if(expectedOrder[i].some((v,j)=>lines[i][j]!==v))throw Error("actual before/case/after ordering");
  }
  return {mode,source:"full original child stdout",cases:868,programs:11,arithmetic:"independently recomputed using JavaScript BigInt from fixed fixture definition",exact_integer_abi:true,whole_loaded_text_before_after:true,rx_mapping_observed:mode==="mac",whole_abi_proof:false,new_native_invocations:0,codes};
}