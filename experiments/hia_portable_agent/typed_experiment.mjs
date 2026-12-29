// Separate from the locked u8 replay and the MCP interface.
// All tools derive from fixed HIA sources. No machine code is executed.
import {compileLimited,sources,reports,read,sha} from "./replay_u8.mjs";

function refs(plan,width,abi){
  if (![8,32,64].includes(width)||!["a64","sysv","win"].includes(abi)) throw Error("abi");
  if (!/^a(?:[+-][b-f]){1,5}$/.test(plan)||plan.replace(/[+-]/g,"")!="abcdef".slice(0,(plan.length+1)/2))throw Error("plan");
  const n=(plan.length+1)>>1, b=[];
  if(abi=="a64") {
    const word=(v)=>b.push(v&255,(v>>>8)&255,(v>>>16)&255,v>>>24);
    for(let i=1;i<n;++i)word((width===32?0:0x80000000) | (plan[2*i-1]=="+"?0x0b000000:0x4b000000) | (i<<16));
    if(width===8) word(0x92401c00);
    word(0xd65f03c0);
  }else{
    const win=abi=="win";
    const r=win?[1,2,8,9]:[7,6,2,1,8,9];
    const bits=width===8?(win?32:64):width;
    for(let i=0;i<n;++i){
      const minus=plan[2*i-1]=="-";
      if(i<r.length){
        const rex=(bits===64?72:64)|(r[i]>=8?4:0);
        if(rex!==64)b.push(rex);
        b.push(i===0?137:minus?41:1,192+8*(r[i]&7))
      }else{
        if(bits===64)b.push(72);
        b.push((minus?42:2)+(width===8?0:1),68,36,8*(i+1))
      }
    }
    if(width===8)b.push(...(win?[15,182,192]:[72,129,224,255,0,0,0]));
    b.push(195);
  }
  return b;
}

function check(text,plan,width,abi,strict=true) {
  const need=(v,n)=>{if(!v)throw Error(n)};
  need([8,32,64].includes(width)&&["a64","sysv","win"].includes(abi),"profile");
  need(/^a(?:[+-][b-f]){1,5}$/.test(plan),"plan");
  const arity=(plan.length+1)/2;
  need(Number.isInteger(arity)&&arity>=2&&arity<=6&&plan.replace(/[+-]/g,"")==="abcdef".slice(0,arity),"arity");
  let pc=0,steps=0,retBits=0,compiled=Array(arity).fill(0),minWidth=64;
  const next=()=>{need(pc<text.length,"incomplete");return text[pc++]};
  const expect=(v)=>need(next()===v,"opcode");
  // Each add/sub with precision >= width preserves the affine form
  // modulo 2^width. Keep operands in position order and demand a full
  // normalized return. Strict mode also pins every instruction width.
  const add=(i,op,bits)=>{
    need(i===steps&&i<arity,"operand");
    if(strict)need(bits===(abi==="win"&&i>=4?width:width===8?abi==="win"?32:64:(abi==="a64"&&i===0)?64:width),"canonical arithmetic width");
    need(bits>=width,"narrow arithmetic");
    ++steps;
    minWidth=Math.min(minWidth,bits);
    compiled[i]+=op;
  }
  if(abi==="a64"){
    need(text.length%4===0,"alignment");
    let masked=false;
    add(0,1,64);
    let returned=false;
    while(pc<text.length){
      const v=next()+256*next()+65536*next()+16777216*next();
      if(v===0xd65f03c0) {
        need(masked===(width===8)&&pc===text.length,"ARM64 epilogue");returned=true;break
      }
      need(!masked,"ARM64 mask");
      if(v===0x92401c00){retBits=8;masked=true;continue}
      need(((v&0x3fe0ffff)>>>0)===0x0b000000,"ADD or SUB x0,x0,xN");
      retBits=(v>>>31)?64:32;
      add((v>>>16)&31,(v&0x40000000)?-1:1,retBits);
    }
    need(returned,"ret");
  }else{
    const reg=abi==="sysv"?[7,6,2,1,8,9]:[1,2,8,9];
    let returned=false;
    while(pc<text.length){
      let byte=next(),rex=0;
      if(byte===0xc3){need(pc===text.length,"x86-64 return");returned=true;break;}
      if(byte===0x0f){need(abi==="win"&&width===8&&steps===arity&&retBits!==8,"movzx");expect(182);expect(192);retBits=8;continue}
      if((byte&0xf0)===0x40){rex=byte;byte=next();need([0x44,0x48,0x4c].includes(rex),"no REX.B/X");}
      if(byte===0x81){need(abi==="sysv"&&rex===72&&width===8&&steps===arity&&retBits!==8,"and");[224,255,0,0,0].forEach(expect);retBits=8;continue}
      const bits=rex&8?64:32;
      const m=next();need((m&0x38)===0 || (m&0xc7)===0xc0,"modrm");
      if((m&0xc7)===0xc0){
        need(steps===0?byte===137:byte===1||byte===41,"mov/add/sub");
        const src=(m>>>3&7)+(rex&4?8:0);
        add(reg.indexOf(src),byte===41?-1:1,bits);
        retBits=bits;
      }else{
        need(abi==="win"&&steps>=4&&m===0x44&&!(rex&4),"stack read");
        expect(36);
        const disp=next();need(disp===40||disp===48,"arg-slot");
        need([2,3,42,43].includes(byte)&&(!(rex&8)||(byte&1)),"memory add/sub");
        const access=(byte&1)?bits:8;
        need(access===width,"stack read width");
        add(disp/8-1,byte>=42?-1:1,access);
        retBits=bits;
      }
    }
    need(returned,"ret");
  }
  need(steps===arity&&minWidth>=width&&retBits===width,"full return");
  need(compiled.every((v,i)=>v===(i===0||plan[2*i-1]==="+"?1:-1)),"semantic mismatch");
  return true;
}

function test(rows,ck,sha){
  let bad=0,mutants=0,equiv=0,cross=0;
  for(const {plan,w,abi,bytes} of rows){
    ck(bytes,plan,w,abi);
    for(let i=0;i<bytes.length;i++)for(let j=1;j<256;j*=2){
      const changed=[...bytes];
      changed[i]^=j;
      mutants++;
      try { ck(changed,plan,w,abi); bad++; } catch {}
      try { ck(changed,plan,w,abi,false); equiv++; } catch {}
    }
    for(const other of [8,32,64].filter(x=>x!==w)){
      cross++;
      try { ck(bytes,plan,other,abi); bad++; } catch {}
    }
  }
  return {bad,mutants,equiv,cross,rows:rows.length,sha:sha(JSON.stringify(rows))};
}

function compare(texts,ids,sha,refs,check,test){
 const tables=texts.map((text,index)=>{
   const [path,digest]=ids[index];
   if (sha(text)!==digest) throw Error(path+" changed");
   const rows=JSON.parse(text).rows.filter(row=>!row.mode||row.mode==="fold");
   if(rows.length!==62||new Set(rows.map(r=>r.plan)).size!==62)throw Error(path+" plans");
   return Object.fromEntries(rows.map(r=>[r.plan,r]));
 });
 let matches=0,rows=[],sizes={};
 for(const plan in tables[0]){
   const t=tables.map(set=>set[plan]);
   if(new Set(t.map(r=>r.core)).size!==1)throw Error("core");
   const known=[t[0].fold.live.rx,t[1].fold.text_sha256,t[2].fold.leaf,t[3].text,t[4].arm64.leaf,t[4].x64.leaf];
   for (const w of [8,32,64]) for (const abi of ["sysv","a64","win"]){
     const bytes=refs(plan,w,abi),hash=sha(Uint8Array.from(bytes));
     if(w===8){
       const anchors=abi==="sysv"?known.slice(0,1):abi==="a64"?known.slice(1,5):known.slice(5);
       if(!anchors.every(h=>h===hash))throw Error("u8 prior bytes "+abi+" "+plan);
       matches+=anchors.length;
     }
     const extents=sizes[abi]??={}, key=w+"/"+((plan.length+1)/2);
     const collision=extents[bytes.length]??=[];
     if(!collision.includes(key))collision.push(key);
     rows.push({plan,w,abi,hash,bytes});
   }
 }
 if(new Set(rows.map(row=>row.hash)).size!==558||matches!==372)throw Error("unexpected coverage");
 const result=test(rows,check,sha);
 if(result.bad||result.mutants!==85376||result.cross!==1116||result.equiv!==786)throw Error("unexpected rejections");
 return {scope:"Reference model, no HIA or native execution",matched_sha256:matches,sizes,...result};
}

function shape(text){
  // Independent structural check for these generated fragments only.
  // Production parsing, effect inference, resource admission and ownership
  // checking are deliberately left to the standard Hepta implementation.
  const parts=s=>s?s.split(","):[];
  const fields=s=>parts(s).map(p=>p.split(":"));
  const ints={u8:8,u32:32,u64:64,usize:64};
  const need=(v,err)=>{if(!v)throw Error("candidate types: "+err)};
  need(text.startsWith("hia-asm.v2 hepta.hia.program.v9 selfhost_exec\n"),"header");
  const functions=new Map();
  const counts={functions:0,blocks:0,assignments:0};
  let fn,b;
  for(let line of text.trimEnd().split("\n").slice(1)){
    line=line.trim();if(!line)continue;
    let m;
    if((m=/^fn (\w+)\(([\w,:]*)\) -> \((\w+)\) effects\(read,write,trap\) entry\((\w+)\)$/.exec(line))){
      need(!fn&&!functions.has(m[1]),line);
      fn={params:fields(m[2]),result:m[3],start:m[4],blocks:new Map()};
      functions.set(m[1],fn);counts.functions++;
    }else if((m=/^block (\w+)\(([\w,:*]*)\)$/.exec(line))){
      need(fn&&!fn.blocks.has(m[1]),line);
      b={params:m[2]==="*"?fn.params:fields(m[2]),lines:[]};
      fn.blocks.set(m[1],b);counts.blocks++;
    }else if(line==="end"){
      need(fn&&b,line);fn=b=null;
    }else {need(b,line);b.lines.push(line)}
  }
  need(!fn&&functions.size>0,"end");
  for(const f of functions.values()){
    need(f.blocks.get(f.start)?.params===f.params,"entry");
    for(const block of f.blocks.values()){
      const vars=new Map(block.params);
      need(vars.size===block.params.length,"param names");
      const type=v=>{need(vars.has(v),"undefined local "+v);return vars.get(v)};
      const match=(args,params)=>args.join()===params.map(p=>p[1]).join();
      for(const line of block.lines.slice(0,-1)){
        const m=/^(\w+)(?::(\w+))? = (.+)$/.exec(line);
        need(m,line);
        const [,name,t,rhs]=m;
        need(!vars.has(name),line);
        if(rhs.startsWith("const ")){
          const lit=rhs.slice(6);
          need(t==="bool"?/^(true|false)$/.test(lit):
            ints[t]&&/^\d+$/.test(lit)&&BigInt(lit)<(1n<<BigInt(ints[t])),line);
        }else{
          const r=/^(call )?([\w.]+)\(([\w,]*)\)(.*)$/.exec(rhs);
          need(r,line);
          const op=r[2],args=parts(r[3]).map(type),[a,d]=args;
          const same=(...xs)=>xs.join()===args.join();
          const readable=a==="readbuf"||a==="mutbuf";
          need(r[4]===(op==="int.cast"?' {"mode":"wrap"}':""),line);
          let ok=false;
          if(r[1]){
            const g=functions.get(op);ok=g&&g.result===t&&match(args,g.params);
          }else if(op==="buffer.len")ok=readable&&same(a)&&t==="usize";
          else if(op.startsWith("buffer.load"))ok=readable&&same(a,"usize")&&
            (op==="buffer.load"?t==="u8":op==="buffer.load.u64.le"&&t==="u64");
          else if(op==="buffer.store")ok=!t&&same("mutbuf","usize","u8");
          else if(op==="buffer.store.u64.le")ok=!t&&same("mutbuf","usize","u64");
          else if(op==="buffer.fill_range")ok=!t&&same("mutbuf","usize","usize","u8");
          else if(op==="buffer.copy_range")ok=!t&&same("mutbuf","readbuf","usize","usize","usize");
          else if(op==="int.cast")ok=same(a)&&ints[a]&&ints[t];
          else if(op==="select")ok=same("bool",t,t);
          else if(/^compare\.(eq|ne|le|lt|gt|ge)$/.test(op))ok=t==="bool"&&ints[a]&&same(a,a);
          else if(op==="bool.not")ok=t==="bool"&&same("bool");
          else if(op==="bool.and"||op==="bool.or")ok=t==="bool"&&same("bool","bool");
          else if(/^(int\.(add|sub|mul)\.wrap|int\.sh[lr]\.checked|bit\.(or|and))$/.test(op))
            ok=ints[t]&&same(t,t);
          need(ok,line+" "+args.join(","));
        }
        need((name==="_")===!t,line);
        if(name!=="_")vars.set(name,t);
        counts.assignments++;
      }
      const term=block.lines.at(-1);
      const dest=s=>{
        const edge=/^(\w+)\(([\w,]*)\)$/.exec(s);
        need(edge&&f.blocks.has(edge[1])&&match(parts(edge[2]).map(type),f.blocks.get(edge[1]).params),s);
      };
      const [op,a,x,y]=term.split(" ");
      if(op==="branch"){need(type(a)==="bool",term);dest(x);dest(y)}
      else if(op==="jump")dest(a);
      else need(/^ret\(\w+\)$/.test(term)&&type(term.slice(4,-1))===f.result,term);
    }
  }
  return counts;
}

function derive(code,width){
  if(![32,64].includes(width))throw Error("choose u32 or u64");
  const wide=width===64;
  const replace=(text,from,to)=>{
    const parts=text.split(from);
    if(parts.length!==2)throw Error("source anchor: "+from);
    return parts.join(to);
  };
  const edit=(text,changes)=>changes.reduce((s,[a,b])=>replace(s,a,b),text);
  // Keep every original packet and container format. Width is an explicit
  // generator choice for a separate tool, never inferred from object size.
  const [x,xlink,arm,,jni,apple,win]=code;
  function systemV(s){
    s=edit(s,[
      ["trailer:u64 = const 14051230841688850760","trailer:u8 = const 195"],
      ["buffer.store.u64.le(target,offset0,trailer)","buffer.store(target,offset0,trailer)"],
      ["eight:usize = const 8\n  bytes:usize = int.add.wrap(offset0,eight)",
       "trailerLength:usize = const 1\n  bytes:usize = int.add.wrap(offset0,trailerLength)"]
    ]);
    if(wide)return s;
    return edit(s,[
      ["  two:usize = const 66\n  pos:usize = const 67\n  rex:u8 = const 72",
       "  pos:usize = const 66"],
      ["  _ = buffer.store(o,zero,rex)\n  _ = buffer.store(o,atone,mov)\n  _ = buffer.store(o,two,from_rdi)",
       "  _ = buffer.store(o,zero,mov)\n  _ = buffer.store(o,atone,from_rdi)"],
      ["basic:u8 = const 72","basic:u8 = const 0"],
      ["extended:u8 = const 76","extended:u8 = const 68"],
      ["byte1:usize = int.add.wrap(startpos,unit)",
       "skip:usize = const 0\n  prefixBytes:usize = select(upper,unit,skip)\n  byte1:usize = int.add.wrap(startpos,prefixBytes)"]
    ]);
  }
  // X arithmetic for u64, W arithmetic for u32. Omit the byte mask.
  function a64(s){
    if(!wide)s=edit(s,[
      ["v18:u64 = const 2332033024","v18:u64 = const 184549376"],
      ["v19:u64 = const 3405774848","v19:u64 = const 1258291200"]
    ]);
    const suffix=s.match(/  v38:u64 = const 2453675008\n  v39:u64 = call (f\d+)\(v10,v37,v38,v35\)\n[\s\S]*?  ret\(v45\)/);
    if(!suffix)throw Error("mask/ret anchor");
    return replace(s,suffix[0],
      "  v38:u64 = const 3596551104\n  v39:u64 = call "+suffix[1]+"(v10,v37,v38,v35)\n"+
      "  v40:u64 = int.mul.wrap(v11,v35)\n  ret(v40)");
  }
  function readArm(s,darwin){
    // Recognize only the n-word fold. Require complete rebuilt ELF equality.
    const id=darwin?110:62, candidate=darwin?115:67;
    s=replace(a64(s)," = const 696\n"," = const 688\n");
    s=replace(s,"  v"+id+":u64 = const 1\n","  v"+id+":u64 = const 0\n");
    const start=s.indexOf("  v"+(candidate+1)+":u64 = const 56\n");
    const end=s.indexOf("  branch v"+(candidate+5)+" ",start);
    if(start<0||end<0)throw Error("n-word count");
    s=s.slice(0,start)+s.slice(end);
    s=replace(s,"  branch v"+(candidate+5)+" ","  branch v"+candidate+" ");
    if(wide&&!darwin)s=replace(s,"v10:u64 = const 704644064","v10:u64 = const 2852127712");
    return s;
  }
  function windows(s){
    s=edit(a64(s),[
      ["v102:u64 = const 3284186639\n  v103:u64 = const 4","v102:u64 = const 195\n  v103:u64 = const 1"],
      ["v105:u64 = const 67","v105:u64 = const 70"],
      ["v79:u64 = int.add.wrap(v40,v78)","v107:u64 = const 2\n  v79:u64 = int.add.wrap(v40,v107)"]
    ]);
    if(!wide)return s;
    // First four args use RCX,RDX,R8,R9. Slots 5 and 6 are full qwords.
    return edit(s,[
      ["v3:u64 = const 51337\n  v4:u64 = const 2","v3:u64 = const 13142344\n  v4:u64 = const 3"],
      ["v7:u64 = const 73\n  jump b1(v0,v1,v6,v7)","v7:u64 = const 74\n  jump b1(v0,v1,v6,v7)"],
      ["v42:bool = compare.gt(v33,v41)","v42:bool = compare.ge(v33,v41)"],
      ["v53:u64 = const 68\n  v54:usize",
       "v108:u64 = const 1\n  v109:bool = compare.eq(v45,v108)\n  v110:u64 = const 72\n"+
       "  v111:u64 = const 76\n  v53:u64 = select(v109,v110,v111)\n  v54:usize"],
      ["v80:usize = int.cast(v39)","v112:usize = int.cast(v39) {\"mode\":\"wrap\"}\n  v113:u8 = const 72\n"+
       "  _ = buffer.store(v36,v112,v113)\n  v114:u64 = int.add.wrap(v39,v78)\n  v80:usize = int.cast(v114)"],
      ...[["82","78"],["87","86"],["94","93"]].map(([a,b])=>[
         "v"+a+":u64 = int.add.wrap(v39,v"+b+")","v"+a+":u64 = int.add.wrap(v114,v"+b+")"])
    ]);
  }
  // No Linux AArch64 static caller here: the historical launcher is byte-only.
  return {x86:systemV(x),xlink,arm:a64(arm),jni:readArm(jni,false),apple:readArm(apple,true),win:windows(win)};
}

function inspect(samples,plan,w,refs,check){
  // The lexical plan contains positions only. No Core admission is claimed.
  const arm=refs(plan,w,"a64"),sys=refs(plan,w,"sysv"),windows=refs(plan,w,"win");
  const need=(ok,why)=>{if(!ok)throw Error(w+" "+plan+" "+why)};
  const span=(b,off,expected)=>{
    need(off>=0&&off+expected.length<=b.length&&expected.every((x,i)=>b[off+i]===x),"byte identity at "+off);
  };
  const field=(b,off,n=4)=>{
    const v=new DataView(b.buffer,b.byteOffset,b.byteLength);
    if(n===2)return v.getUint16(off,true);
    if(n===4)return v.getUint32(off,true);
    const num=Number(v.getBigUint64(off,true));
    need(Number.isSafeInteger(num),"field precision");
    return num;
  };
  const name=(b,off,s)=>span(b,off,Array.from(s,c=>c.charCodeAt(0)));
  const body=(b,off,bits,abi)=>{
    span(b,off,bits);
    check(b.slice(off,off+bits.length),plan,w,abi);
  };
  function elf(b,machine,kind,section,start,part,lead=0){
    name(b,0,"\x7fELF");
    need(b[4]===2&&b[5]===1&&field(b,16,2)===kind&&field(b,18,2)===machine,"ELF");
    const table=field(b,40,8),count=field(b,60,2),at=table+section*64;
    need(field(b,58,2)===64&&section<count&&table+64*count===b.length,"ELF extent");
    need(field(b,at+4)===1&&field(b,at+8,8)===6&&field(b,at+24,8)===start&&
      field(b,at+32,8)===part.length+lead,"ELF text");
    body(b,start+lead,part,machine===62?"sysv":"a64");
  }
  elf(samples.x86,62,1,1,64,sys);
  elf(samples.xlink,62,3,5,4096,sys);
  elf(samples.arm,183,1,1,64,arm);
  const j=samples.jni;
  elf(j,183,3,5,624,arm,32);
  name(j,561,"Java_org_hepta_hia_HiaCombine_combine\0");
  for(let i=0;i<6;++i)need(field(j,624+4*i)===(w===32?0x2a0003e0:0xaa0003e0)+(i+2)*65536+i,"JNI argument move");
  need(field(j,648)===0x14000002&&field(j,652)===0,"B combine");
  for(const [tag,label] of [[1,"macos"],[2,"ios"],[7,"simulator"]]){
    const o=samples[label],a=samples[label+"Lib"];
    need(field(o,0)===0xfeedfacf&&field(o,4)===0x100000c&&field(o,12)===1,"Darwin arm64");
    need(field(o,144,8)===arm.length&&field(o,152)===320&&field(o,192)===tag&&
         field(o,196)===(tag===1?13:16)*65536,"Mach-O target");
    name(o,104,"__text\0");
    name(o,o.length-9,"_combine\0");
    body(o,320,arm,"a64");
    name(a,0,"!<arch>\n");
    need(field(a,88)===112&&a.length===o.length+190,"ar extent");
    span(a,184,o);
  }
  for(const [tag,label,part] of [[0x8664,"winX64",windows],[0xaa64,"winArm",arm]]){
    const o=samples[label],a=samples[label+"Lib"];
    need(field(o,0,2)===tag&&field(o,2,2)===1&&field(o,36)===part.length&&
         field(o,40)===60&&o.length===part.length+82,"COFF extent");
    name(o,20,".text\0");
    name(o,60+part.length,"combine\0");
    body(o,60,part,tag===0x8664?"win":"a64");
    name(a,0,"!<arch>\n");
    need(field(a,148)===166&&a.length===o.length+226+(o.length&1),"LIB extent");
    span(a,226,o);
  }
}

function wider(code,plans,compileLimited,sha) {
  function run(input,fn){
    const {count,output}=fn(input);
    if(!output)throw Error("unexpected status "+count);
    return output;
  }
  function prefix(a,b,data){
    const r=new Uint8Array(data.length+16),v=new DataView(r.buffer);
    v.setBigUint64(0,BigInt(a),true);
    v.setBigUint64(8,BigInt(b),true);
    r.set(data,16);
    return r;
  }
  const tools={},hashes={},observations={},types={},records=[];
  for(const w of [32,64]){
    const variants=Object.entries(derive(code,w));
    types[w]=Object.fromEntries(variants.map(([k,v])=>[k,shape(v)]));
    hashes[w]=Object.fromEntries(variants.map(([k,v])=>[k,sha(v)]));
    tools[w]=Object.fromEntries(variants.map(([k,v])=>[k,compileLimited(v)]));
    observations[w]={};
  }
  let invalid=0,emitted=0;
  const refuse=(input,fn)=>{
    const {count,output}=fn(input);
    if(output||count!==4294967295)throw Error("expected INVALID");
    ++invalid;
  };
  for(const plan of plans)for(const w of [32,64]){
    const t=tools[w],other=tools[w===32?64:32];
    const p=Uint8Array.from(plan+":combine",c=>c.charCodeAt(0));
    const x86=run(p,t.x86),arm=run(p,t.arm);
    const sample={x86,xlink:run(x86,t.xlink),arm,jni:run(arm,t.jni)};
    for(const [tag,key] of [[1,"macos"],[2,"ios"],[7,"simulator"],[0x8664,"winX64"],[0xaa64,"winArm"]]){
      const darwin=tag<8,fn=darwin?t.apple:t.win;
      for(const mode of [0,1])sample[key+(mode?"Lib":"")]=run(prefix(tag,mode,darwin?arm:p),fn);
    }
    inspect(sample,plan,w,refs,check);
    const summaries={};
    for(const [key,b] of Object.entries(sample)){
      const range=observations[w][key]??=[b.length,b.length];
      range[0]=Math.min(range[0],b.length);
      range[1]=Math.max(range[1],b.length);
      summaries[key]=[b.length,sha(b)];
      ++emitted;
    }
    records.push([plan,w,summaries]);
    // The derived object readers reconstruct the whole ELF and must reject
    // a same-size object built for the other width, even with the same signs.
    refuse(arm,other.jni);
    refuse(prefix(2,1,arm),other.apple);
    const changed=arm.slice();
    changed[64]^=1;
    refuse(changed,t.jni);
    refuse(prefix(1,1,changed),t.apple);
    const bad=p.slice();
    bad[1]=42;
    refuse(bad,t.x86);
    refuse(bad,t.arm);
    refuse(prefix(0x8664,1,bad),t.win);
    refuse(prefix(0xaa64,1,bad),t.win);
  }
  if(emitted!==plans.length*28||invalid!==plans.length*16)throw Error("count");
  return {plans:plans.length,widths:[32,64],emitted,invalid,
          source_sha256:hashes,local_type_shape:types,output_size_ranges:observations,
          ordered_records_sha256:sha(JSON.stringify(records))};
}

function runTyped(read,sha,compileLimited,sources,reports,emit){
  const loadFile=([path,want])=>{
    const file=read(path);
    if(sha(file)!==want)throw Error("changed file "+path);
    return file;
  };
  const tools=sources.map(loadFile);
  if(emit){
    const [width,tool]=emit;
    if(emit.length!==2||!["32","64"].includes(width)||
        !["x86","xlink","arm","jni","apple","win"].includes(tool))
      throw Error("expected 32|64 and x86|xlink|arm|jni|apple|win");
    const result=derive(tools,Number(width))[tool];
    shape(result);
    return result;
  }
  const originals=reports.map(loadFile);
  const model=compare(originals,reports,sha,refs,check,test);
  const plans=JSON.parse(originals[0]).rows.map(row=>row.plan).sort();
  const example=derive(tools,32).arm;
  const faults=[["v24:u64 = const 4","v24:u8 = const 4"],
                ["ret(v40)","ret(v10)"],
                ["jump b1(v0,v1,v2)","jump b1(v0,v1)"]];
  for(const [before,after] of faults){
    if(!example.includes(before))throw Error("missing type-control anchor");
    let refused=false;
    try{shape(example.replace(before,after));}catch(error){
      if(!error.message.startsWith("candidate types:"))throw error;
      refused=true;
    }
    if(!refused)throw Error("accepted bad candidate type");
  }
  const typed=wider(tools,plans,compileLimited,sha);
  return JSON.stringify({
    schema:"hepta.hia.portable.typed-experiment.v1",
    origin:"c4d4b946680cc6fee497da9b033a3dab127ada8b",
    product_core_verified:false,producer_core_verified:false,
    generated_machine_code_executed:false,
    reference_model:model,local_type_controls:faults.length,interpreted_derived_emitters:typed,
  },null,2)+"\n";
}

const args=process.argv.slice(2);
if(args.length&&args[0]!=="--emit")throw Error("only --emit WIDTH TOOL is accepted");
process.stdout.write(runTyped(read,sha,compileLimited,sources,reports,args.length?args.slice(1):null));
