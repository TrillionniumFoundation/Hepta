// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Synthetic, inert bytes only. Never interpret a returned field as an action.
const indices=[168,173,184,201,204,208,214,381,615]
const zero=n=>new Uint8Array(n)
function bytes(...parts) {
  const views=parts.map(x=>typeof x==="number"?zero(x):typeof x==="string"?
    Uint8Array.from(unescape(encodeURIComponent(x)),c=>c.charCodeAt(0)):x)
  const out=zero(views.reduce((n,a)=>n+a.length,0))
  let offset=0
  for (const view of views) {out.set(view,offset);offset+=view.length}
  return out
}
function q(...ns) {
  const result=zero(ns.length*8),dv=new DataView(result.buffer)
  ns.forEach((n,i)=>dv.setBigUint64(8*i,BigInt(n),true))
  return result
}
const same=(a,b)=>a.length===b.length && a.every((x,i)=>x===b[i])
const need=(x,reason)=>{if (!x) throw Error(reason)}
const hex=b=>Array.from(b,c=>c.toString(16).padStart(2,"0")).join("")
const max64=2n**64n-1n
const bad=0xffffffff, short=0xfffffffe, resize=0xffffffd0

// Independent expectations for the reviewed f0 fixtures. Output is never invoked.
function cases(index,add) {
  const reject=(label,raw,room=64,work=64,result=bad,after)=>
    add(label,raw,zero(room),result,work,after)
  if (index===168) {
    const frame=s=>bytes("HCMDEQ01",q(1,s.length),s)
    const base=1048576
    const text=['{"n":1}','{"abc":true}','{\n  "token":5}','{\n\n\t\t"abcdefgh":0}']
    for (const [i,s] of text.entries()) {
      const field=s.split('"')[1],cursor=s.indexOf('":')+1,lines=s.slice(0,cursor).split("\n")
      const line=lines.length,column=lines.at(-1).length
      const message=bytes("unknown field \x60"+field+"\x60, expected \x60schema\x60 or "+
                          "\x60files\x60 at line "+line+" column "+column)
      const end=base+s.length,at=base+cursor
      const work=zero(base+2*s.length+8)
      work.set(q(at,base,end,0,0,0,310,at,base,3,end+field.length,end,field.length,0,1),16384)
      work.set(message,131072)
      work.set(bytes(s,field),base)
      add("position-"+i,frame(s),bytes("HCMDEP01",q(1,3,line,column,message.length,0,0),
        message,9),64+message.length,work.length,work)
    }
    reject("length",frame("{}").slice(0,-1))
    reject("header",frame("{}"),63,64,short)
    reject("memory",frame("{}"),128,base+11,short)
  }
  if (index===173 || index===381) {
    const first=index===173, offset=first?64:128, work=first?1024:4096
    const frame=n=>first?bytes("PHERQ001",q(1,n,0,0,0,0,0,0,0)):
      bytes("HPRRQ001",q(1,407,n,0,0,0,0))
    const descriptions={1:"Operation not permitted",2:"No such file or directory",
      7:"Argument list too long",13:"Permission denied",22:"Invalid argument",
      34:"Numerical result out of range"}
    for (const n of [1,2,7,13,22,34,255,256,4095]) {
      const message=bytes((descriptions[n]??"Unknown error "+n)+" (os error "+n+")")
      const state=zero(work)
      state.set(message,offset)
      const prefix=first?bytes("PHPRS001",q(1,n,0,0,0,message.length,0)):
        bytes("HRCFGM01",q(1,0,message.length))
      const size=prefix.length+message.length
      add("decimal-"+n,frame(n),bytes(prefix,message,5),size,work,state)
      if (n===7) {
        if (first) reject("short",frame(n),size-1,work,short,state)
        else add("short",frame(n),bytes("HGRWS002",q(2,size,0),size-33),resize,work,state)
      }
    }
    reject("width",frame(4096),128,work)
    reject("length",frame(7).slice(0,-1),128,work)
    reject("header",frame(7),31,work,short)
  }
  if (index===184 || index===208) {
    const frame=(op,a,b,k,n,extra="")=>bytes("PJOCP001",
      q(op,bytes(a).length,bytes(b).length,k,n),a,b,extra)
    function completed(label,raw,text) {
      const data=bytes(text)
      add(label,raw,bytes("HRCFGM01",q(0,0,data.length),data,7),32+data.length)
    }
    const rows=[["A","B",0],["é","叶",4294967296],['a\t"\n','x\\b',max64],["","",42]]
    for (const k of (index===184?[1,2]:[1,2,4])) {
      const action={1:"process_read",2:"process_status",4:"process_wait"}[k]
      for (const [i,[a,b,n]] of rows.entries()) {
        const body='{"action":"'+action+'","at_unix_ms":'+n+',"host":'+JSON.stringify(a)+
          ',"outcome":{"ok":true,"phase":"observation"},"subject":'+JSON.stringify(b)+'}\n'
        completed("render-"+k+"-"+i,frame(1,a,b,k,n),body)
      }
    }
    for (const [i,value] of [{},{x:1},{n:[1,2]},{tag:"é"}].entries()) {
      const s=JSON.stringify(value)
      completed("merge-"+i,frame(2,"A","B",1,bytes(s).length,s),
                JSON.stringify({audit_recorded:true,...value}))
    }
    const small=frame(1,"A","B",1,0)
    reject("length",small.slice(0,-1))
    reject("mode",frame(1,"A","B",3,0))
    reject("encoding",frame(1,"A",Uint8Array.of(255),1,0))
    reject("room",small,32,64,short)
    if (index===184) reject("extra",frame(1,"A","B",4,0))
  }
  if (index===201) {
    const frame=(k,m,n)=>bytes("PJSOQ001",q(0,k,m,n,0,0,0,0))
    const bits=[0,1,15,16,31,32,47,48,63]
    const counts=[0,1,2,28,29,30,31,65536,max64]
    for (const k of [3,4,5]) for (const [i,m] of bits.entries()) {
      const n=counts[i],a=(m&16)!==0,b=(m&32)!==0
      const flags=k===3?31+32*a+64*b:k===4?2:0
      const folded=k===3?23+8*a+32*b:0
      const clipped=k===5?Number(n<30?n:30):0
      add("fold-"+k+"-"+i,frame(k,m,n),bytes("PJSOR001",
        q(0,clipped,24,flags,0,k===4?20:10+clipped,folded,k===3?28:0),11),72)
    }
    reject("bits",frame(3,64,1),72)
    reject("kind",frame(6,0,1),72)
    reject("room",frame(5,0,1),71,64,short)
    reject("memory",frame(5,0,1),72,63,short)
  }
  if (index===204) {
    const frame=(k,payload,tag)=>bytes("PJTOQ001",
      q(0,k,bytes(tag).length,bytes(payload).length,0,0),tag,payload)
    const fields=[["","[]"],["a","{}"],["é","7"],["z".repeat(128),'{"id":2}'],
      ["tag",'["x"]'],["a","a"],["b",'{"s":"叶"}']]
    for (const [i,[tag,s]] of fields.entries()) {
      const k=i%4,n=bytes(tag).length,b=bytes(s)
      const work=bytes(q(56+n,56+n+b.length,n,k,0,0),80)
      add("slice-"+i,frame(k,s,tag),bytes("PJTOR001",q(0,b.length,0),b,3),
        32+b.length,128,work)
      if (i===1) reject("room",frame(k,s,tag),33,128,short,work)
    }
    reject("length",frame(0,"[]","a").slice(0,-1),64,128)
    reject("width",frame(0,"[]","z".repeat(129)),64,128)
    reject("flags",frame(4,"[]","a"),64,128)
    reject("memory",frame(0,"[]","a"),64,127,short)
  }
  if (index===214 || index===615) {
    const parse=index===214,tag=parse?"PJOPR001":"HWPPR001"
    const frame=(s,k)=>bytes(parse?"PJOPQ001":"HWPPQ001",q(s.length,k),s)
    const fit=66048,raw=frame(parse?'{"host":"A","job_id":"B"}':"{}",1)
    if (parse) {
      // These are plain ASCII labels. They never enter a resolver or a process API.
      const rows=[
        [1,"A","B"],[2,"ABC","QQ"],[4,"X","BBBB"],
        [1,"A","BB",0,1,0],[1,"ABC","QQ",7,99,100],
        [1,"K","M",65535,65536,16384],[1,"C","D",4294967296,8589934592,16385],
        [4,"ABC","QQ",2],[4,"A","B",5]
      ]
      for (const [i,[k,a,b,n,y,limit]] of rows.entries()) {
        const custom=n!==undefined,ranged=custom&&k===1,wait=custom&&k===4
        const extra=ranged?{stdout_offset:n,stderr_offset:y,limit}:wait?{timeout_seconds:n}:{}
        const s=JSON.stringify({host:a,job_id:b,...extra})
        const p=24+s.indexOf(':"'+a+'"')+1,t=24+s.lastIndexOf(':"'+b+'"')+1
        const end=t+2+b.length,last=custom?24+s.lastIndexOf(":")+1:t
        const state=zero(fit)
        state.set(q(end,ranged?limit:wait?n:0,custom?0:b.length),0)
        state.set(q(last,custom?17:5),88)
        state.set(q(ranged?62:wait?70:6,0,k),808)
        state.set(q(1282),32768)
        state.set(q(p,a.length,0,0,t,b.length),65568)
        if (ranged) state.set(q(n,0,0,0,y,0,0,0,limit),65648)
        if (wait) state.set(q(n),65744)
        const out=zero(288)
        out.set(bytes(tag,q(0,k,1,ranged?n:0,ranged?y:0,ranged?Math.min(limit,16384):16384,
          a.length,b.length,0,0,+ranged,ranged?limit:0,k===4?wait?n:10:0,+wait,wait?n:0)))
        out.set(bytes(a,b),256)
        add("bounds-"+i,frame(s,k),out,256,fit,state)
        if (i===0) add("payload",raw,bytes(tag,q(3,1),56,q(258),169),256,fit,state,"control")
      }
    } else {
      const state=zero(fit)
      state.set(q(2),32768)
      add("empty",raw,bytes(tag,q(0,1),240),256,fit,state,"control")
    }
    add("workspace",raw,bytes(tag,q(2,1),56,q(fit),168),256,fit-1,undefined,"control")
    reject("mode",frame("{}",3),256)
    reject("length",raw.slice(0,-1),256)
    reject("room",raw,255,fit,short)
  }
}

function exercise(source,program,sha) {
  const records=[],frames={},common=new Map()
  const guard="HIA-array-guard!"
  function transport(frame,output,state,status=0) {
    const header=bytes(q(status).slice(0,4),q(0x5aa5544a).slice(0,4),
                       q(frame.length,output.length,state.length))
    return sha(bytes(header,guard,frame,guard,output,guard,state,guard))
  }
  for (const index of indices) {
    const run=program(source(index),"offline")
    cases(index,(label,input,expected,result,work=64,next,kind)=>{
      const dst=zero(expected.length)
      const memory=typeof work==="number"?zero(work):work.slice()
      const after=next??memory.slice(),key=sha(input),scratch=sha(memory)
      const initial=transport(input,dst,memory)
      frames[key]=hex(input)
      const r=run(input,dst,memory,3000000)
      const role=kind??(result===resize?"control":result===short||result===bad?"reject":"positive")
      need(r.result===result && sha(input)===key,"status or input "+index+" "+label)
      need(same(r.output,expected),"output "+index+" "+label)
      need(same(r.scratch,after),"state "+index+" "+label)
      if ([184,208].includes(index) && !label.startsWith("render-4-") && label!=="extra") {
        const tuple=[key,result,sha(r.output),sha(r.scratch)].join(" ")
        if (index===184) common.set(label,tuple)
        else need(common.get(label)===tuple && common.delete(label),"same projection")
      }
      if (label.startsWith("decimal-")) {
        const content=r.output.slice(index===173?64:32,result)
        if (index===173) common.set(label,hex(content))
        else need(common.get(label)===hex(content) && common.delete(label),"same decimal")
      }
      records.push({index,label,role,result,packet:key,output:sha(r.output),state:sha(r.scratch),
        scratch,steps:r.steps,entries:r.entries,size:[input.length,dst.length,memory.length],
        initial,readback:transport(input,r.output,r.scratch,r.result)})
    })
  }
  need(common.size===0,"missing pair")
  return {frames,records}
}
export {exercise}
