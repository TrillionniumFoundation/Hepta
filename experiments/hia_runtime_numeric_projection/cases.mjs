// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Synthetic, inert bytes only. Never interpret a returned field as an action.
const indices=[163,164,165,170,175,202,373]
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

// The oracle is constructed before invoking f0. Inputs are synthetic byte arrays.
// No request, reply or label can select a file, process, host or callback.
function cases(index,add) {
  const reject=(label,input,room=64,code=bad,work=64)=>
    add(label,input,zero(room),code,work)
  const grow=(label,input,room,kind,n,work,after)=>
    add(label,input,bytes("HGRWS002",q(kind,n,0),room-32),resize,work,after)
  if (index===163) {
    const frame=(mode,s)=>bytes("NINTQ001",q(1,mode,bytes(s).length),s)
    const values=[" é\t","   ","\r\n叶\n白  ","\ta\\b\"c\t\n","blue"," x\t\ry "]
    for (const mode of [1,2,3]) for (const [i,s] of values.entries()) {
      const raw=frame(mode,s)
      const b=bytes(mode===1?s.trim():JSON.stringify(mode===2?s.trim():s))
      add("text-"+mode+"-"+i,raw,bytes("NINTR001",q(1,mode,b.length),b,7),32+b.length)
    }
    reject("mode",frame(4,"x"))
    reject("length",frame(1,"abc").slice(0,-1))
    reject("room",frame(1,"x"),31,short)
    grow("quote-space",frame(2," abc "),36,2,37,64)
  }
  if (index===164) {
    const frame=(s,n)=>bytes("NINJQ001",q(1,n,bytes(s).length),s)
    const charge=s=>77+bytes(JSON.stringify(s)).length
    const values=[{},[],[1,2],{a:1},{hi:[1,2]},["é"],{ok:false},[null,{},[]]]
    for (const [i,value] of values.entries()) {
      const original=JSON.stringify(value),pretty=JSON.stringify(value,null,2)
      const floor=charge(original),top=charge(pretty)
      for (const budget of new Set([floor,top-1,top])) {
        if (budget<floor) continue
        const selected=budget>=top?pretty:original, n=bytes(selected).length
        add("format-"+i+"-"+budget,frame(original,budget),
          bytes("HRCFGM01",q(0,0,n),selected,5),32,64,
          bytes(q(32+n,1,charge(selected),budget),32))
      }
    }
    reject("limit",frame("[]",1048577))
    reject("length",frame("[]",120).slice(0,-1))
    reject("room",frame("[]",120),31,short)
    grow("state",frame("[]",120),64,1,64,63)
    grow("body",frame("[]",120),33,2,34,64,bytes(q(34,0,81,120),32))
  }
  if (index===165) {
    const frame=(s,n=8,digits=0)=>bytes("NINPYQ01",q(1,digits,n,bytes(s).length),s)
    const cases=[
      ["null",[]],["-3.1",[]],["false",[]],['"叶"',[]],
      ["[]",[1]],["{}",[4]],["[1,2]",[3]],['{"a":1}',[8]],
      ["[[]]",[3,1]],['{"a":[]}',[8,1]],['[{"a":2}]',[3,8]]
    ]
    for (const [i,[s,stack]] of cases.entries()) {
      const n=bytes(s).length,d=stack.length
      add("class-"+i,frame(s,8,i%2?640:0),bytes("NINPYR01",q(1,0,n,d,0,0,0),s,1),
        64+n,128,bytes(q(40+n,0,d),40,q(...stack),64-8*d))
    }
    add("depth",frame("[[]]",1),bytes("NINPYR01",q(1,2,4,1,0,0,3),"[[]]"),
      68,72,q(41,1,1,0,0,3,0,0,3))
    add("unknown",frame("x"),bytes("NINPYR01",q(1,1,1,0,0,0,1),"x"),
      65,128,bytes(q(40),120))
    reject("digits",frame("[]",8,639))
    reject("limit",frame("[]",0))
    reject("room",frame("[]"),63,short)
    grow("stack",frame("[]"),64,1,128,127)
    grow("body",frame("[1]"),66,2,67,128,bytes(q(43,0,1),40,q(3),56))
  }
  if (index===170) {
    const frame=(op,n,b=zero(64))=>bytes("HCRLQ001",q(op,n,0,0,0),b,1648)
    for (const op of [1,2,3]) for (const slot of (op===1?[0]:[0,1,4,7])) {
      const tail=op===3?q(1,2,slot,255,65536,2n**32n,2n**63n,max64):zero(64)
      add("copy-"+op+"-"+slot,frame(op,slot,tail),
        bytes("HCRLR001",q(max64),"PJSCQ001",q(op,slot),88,tail,11),192)
    }
    reject("slot",frame(2,8),192)
    reject("mode",frame(1,1),192)
    reject("payload",frame(2,1,bytes(q(7),56)),192)
    reject("room",frame(3,0),191,short)
  }
  if (index===175) {
    const frame=(op,n=0,flag=0)=>bytes("PHGRQ001",q(op,n,flag,0))
    const work=(open,next,count,bit,a,b)=>bytes("PHGRW001",q(open,next,count,bit,0,0,0,a,b))
    let state=zero(80)
    const step=(label,input,code,id,open,next,count,bit,a,b)=>{
      const after=work(open,next,count,bit,a,b)
      add(label,input,bytes("PHGRR001",q(code,id,open,count,bit,next,0)),64,state,after)
      state=after
    }
    step("empty",frame(3),0,0,1,0,0,0,0,0)
    step("first",frame(0),0,1,1,1,1,0,1,0)
    step("second",frame(0),0,2,1,2,2,0,1,2)
    add("full",frame(0),bytes("PHGRG001",q(160),48),resize,state)
    step("free",frame(1,1,1),0,1,1,2,1,1,0,2)
    step("reuse",frame(0),0,3,1,3,2,1,3,2)
    step("sticky",frame(1,2),0,2,1,3,1,1,3,0)
    step("close",frame(2),0,0,0,3,1,1,3,0)
    step("closed",frame(0),1,0,0,3,1,1,3,0)
    reject("missing",frame(1,5),64,bad,state)
    state=work(1,max64-1n,0,0,0,0)
    step("last",frame(0),0,max64,1,max64,1,0,max64,0)
    step("overflow",frame(0),2,0,1,max64,1,0,max64,0)
    add("minimum",frame(0),bytes("PHGRG001",q(64),48),resize,63)
    reject("room",frame(0),63,short)
    reject("mode",frame(4))
  }
  if (index===202) {
    const frame=(op,k,mode=0,x=0,y=0,z=0)=>bytes("PJSFQ001",q(op,k,0,0,mode,x,y,z),1688)
    for (let k=0;k<5;k++) {
      const tag=k===0?1:k===3?3:2
      function status(label,op,mode,x,y,z,a,b,c,d,e,f) {
        add(label+"-"+k,frame(op,k,mode,x,y,z),
          bytes("PJSFR001",q(0,0,a,b,c,d,e,f,max64,0,k,op,0),9),112)
      }
      status("base",1,0,0,0,0,0,max64,0,0,0,0)
      status("kind",2,0,0,0,0,1,max64,0,0,k<4?2:0,tag)
      if (k===4) continue
      for (const x of [3,2147483647]) status("value-"+x,2,1,x,0,0,0,x,1,0,0,0)
      for (const y of [1,4095]) status("error-"+y,2,2,0,y,2,2,max64,0,y,0,tag)
    }
    reject("low",frame(2,1,1,2),112)
    reject("high",frame(2,1,1,2147483648),112)
    reject("kind",frame(2,5),112)
    reject("error",frame(2,0,2,0,4096,2),112)
    reject("room",frame(2,0),111,short)
  }
  if (index===373) {
    const frame=(flag,code,n,x,s)=>bytes("HHPSQ001",q(flag,code,n,x,s.length,0,0),s)
    const literal="hepta-host-health-v1\n"
    const checks=[
      [0,0,0,0,literal,0],[0,0,0,0,literal.slice(0,-1)+"!",4],
      [0,0,0,0,"",4],[0,0,0,1,literal,2],[0,0,0,4294967295,"",2],
      [1,403,4095,0,"a".repeat(257),1],[1,404,1,0,"",3],[1,403,0,1,"",1]
    ]
    for (const [i,[flag,code,n,x,s,v]] of checks.entries()) {
      add("bits-"+i,frame(flag,code,n,x,s),bytes("HHPSR001",q(v,0,0),13),32)
    }
    reject("width",frame(1,403,4096,0,""))
    reject("number",frame(0,0,0,4294967296,""))
    reject("limit",frame(1,403,0,0,"a".repeat(258)))
    reject("mixed",frame(0,1,0,0,""))
    reject("room",frame(0,0,0,0,""),31,short)
  }
}

function exercise(source,program,sha) {
  const records=[],frames={},seeds={}
  const guard="HIA-array-guard!"
  function transport(frame,output,state,status=0) {
    const header=bytes(q(status).slice(0,4),q(0x5aa5544a).slice(0,4),
                       q(frame.length,output.length,state.length))
    return sha(bytes(header,guard,frame,guard,output,guard,state,guard))
  }
  for (const index of indices) {
    const run=program(source(index),"offline")
    cases(index,(label,input,expected,result,work=64,next)=>{
      const dst=zero(expected.length)
      const memory=typeof work==="number"?zero(work):work.slice()
      const after=next??memory.slice(),key=sha(input),scratch=sha(memory)
      const initial=transport(input,dst,memory)
      frames[key]=hex(input)
      if (memory.some(x=>x!==0)) seeds[scratch]=hex(memory)
      const r=run(input,dst,memory,3000000)
      const role=result===resize?"control":result===short||result===bad?"reject":"positive"
      need(r.result===result && sha(input)===key,"status or input "+index+" "+label)
      need(same(r.output,expected),"output "+index+" "+label)
      need(same(r.scratch,after),"state "+index+" "+label)
      records.push({index,label,role,result,packet:key,output:sha(r.output),state:sha(r.scratch),
        scratch,steps:r.steps,entries:r.entries,size:[input.length,dst.length,memory.length],
        initial,readback:transport(input,r.output,r.scratch,r.result)})
    })
  }
  return {seeds,frames,records}
}
export {exercise}
