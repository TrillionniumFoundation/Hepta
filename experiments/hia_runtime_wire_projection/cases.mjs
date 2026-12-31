// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Synthetic, inert bytes only. Never interpret a returned field as an action.
const indices=[30,383,453,456,476,482,486]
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
const cell=s=>bytes(q(s.length),s,1)
const same=(a,b)=>a.length===b.length && a.every((x,i)=>x===b[i])
const need=(x,reason)=>{if (!x) throw Error(reason)}
const stamp=(h,seq,fields)=>bytes(h,q(...seq),fields)
function fixture(index,test) {
  const a=bytes(["a","海","tile","blue","é"][test])
  const b=bytes(["ox","叶","text","紫","ink"][test])
  const labels=[[],["A","青"],["circle"],["X","Y","星"],["z"]][test].map(s=>bytes(s))
  const list=bytes(...labels.map(cell))
  const n=[65535,65536,65537,131071,4294967296][test]
  const second=stamp("HSSBR001",[n,Math.floor(n/65536),n%65536,0,0,0,b.length],b)
  let first,tail,copy=null
  const kind=index===383?0:test?2:1
  if (index===383) {
    const body=bytes("HPNQ0001",q([0,17,4294967295,13,2][test], [1,2,128,7,64][test],0))
    first=stamp("HPCPQ001",[0,a.length,32,20000000000,0,0,0],bytes(a,body))
    tail=body
  } else if (index===482) {
    const names=[["red"],["lime","gray"],["b1","b.2","b-3"],["a_c"],["mint","sky"]][test].map(s=>bytes(s))
    const data=bytes(...names.map(x=>bytes(q(x.length),x)))
    const payload=bytes("SVCPR001",q(0,1,0,0,0,names.length,0,data.length),184,data)
    first=stamp("HRSSQ001",[kind,payload.length,0,a.length,0,0,0],bytes(payload,a))
    tail=bytes("SVCRQ001",q(names.length),data)
  } else {
    const label=bytes(["red","绿","blue","紫","sky"][test])
    const col=bytes(["月","leaf","圆","sky","élan"][test])
    const extra=bytes(["","k","雨","v",""][test])
    const origin=bytes("row")
    const limit=[0,0,65536,65537,0][test],offset=[0,2,5,9,0][test]
    const fields=[origin,col,zero(0),extra,zero(0),zero(0),zero(0),zero(0)]
    copy=bytes("HBPRR001",q(0,kind,0,extra.length?1552:0,0,offset,limit,0,0,0,
      ...fields.map(x=>x.length)),104,...fields)
    first=stamp("HRSSQ001",[kind,copy.length,label.length,a.length,0,0,0],bytes(copy,label,a))
    const data=bytes(label,col,extra)
    tail=bytes(test?"HBRDQ001":"HFRDQ001",q(1,0,1,label.length,col.length,extra.length,
      extra.length?1:0,offset,test===4?32768:test?Math.min(65536,Math.max(1,limit)):0,0,data.length),data)
  }
  const top=index===383?"HPWCQ001":"HRWRQ001"
  const packet=bytes(top,q(kind,first.length,second.length,list.length,labels.length,n,0),
                     first,second,list)
  const c=258+list.length+a.length+b.length
  const size=64+c+tail.length
  const prefix=bytes(index===383?"HPWCR001":"HRWRR001",q(0,c,tail.length,0,0,0,0),
                     "HSDCMD01",q(3,12,labels.length,7,c,0,0))
  const suffix=bytes(cell(a),cell(b),list,tail)
  return {packet,copy,prefix,suffix,size,secondAt:64+first.length}
}

const labels=["below","split","above","higher","default"]
const opaque="34869e46754dfb862eb8bd8a14df8fcec467a8711b7ac03ebb3548dd5311887b"
const hex=b=>Array.from(b,c=>c.toString(16).padStart(2,"0")).join("")
function exercise(source,program,sha) {
  const records=[],frames={},seen=new Map()
  let literal
  const guard="HIA-array-guard!"
  function transport(frame,output,state,status=0) {
    const header=bytes(q(status).slice(0,4),q(0x5aa5544a).slice(0,4),
                       q(frame.length,output.length,state.length))
    return sha(bytes(header,guard,frame,guard,output,guard,state,guard))
  }
  for (const index of indices) {
    const run=program(source(index),"offline")
    const tests=[...labels,"short","quotient","text","terminator","header","output"]
    if (index!==383 && index!==482) tests.push("scratch")
    for (const label of tests) {
      const positive=labels.includes(label)
      const {packet,copy,prefix,suffix,size,secondAt}=fixture(index,positive?labels.indexOf(label):1)
      const input=label==="short"?packet.slice(0,-1):packet
      if (label==="quotient") input[secondAt+16]^=1
      if (label==="text") input[index===383?128:index===482?392:387]=255
      if (label==="terminator") input[input.length-1]=7
      const code=label==="scratch"?1:label==="output"?2:0
      const room=label==="header"?63:label==="output"?size-1:size+(label==="split"?17:0)
      const work=copy?48+copy.length:64
      const memory=zero(work-(label==="scratch"?1:0))
      const dst=zero(room),key=sha(input)
      const initial=transport(input,dst,memory)
      frames[key]=hex(input)
      const r=run(input,dst,memory,3000000)
      const role=positive?"positive":code?"control":"reject"
      const result=positive?64:code?0xffffffd0:label==="header"?0xfffffffe:0xffffffff
      need(r.result===result && sha(input)===key,"status or input")
      const expected=zero(room),after=zero(memory.length)
      if (copy && !["short","header","scratch"].includes(label))
        after.set(input.slice(128,128+copy.length),48)
      if (positive) {
        const constant=r.output.slice(128,304)
        if (!literal) literal=Array.from(constant)
        need(same(literal,constant) && sha(constant)===opaque && constant[3]===0,"fixed bytes")
        const view=new DataView(constant.buffer)
        let p=4
        for (const n of [3,2,2,13,2,16,2,25,2,15]) {
          need(view.getBigUint64(p,true)===BigInt(n) && constant[p+8+n]===0,"cell")
          p+=9+n
        }
        need(p===176 && 304+suffix.length===size,"extent")
        expected.set(prefix)
        expected.set(constant,128)
        expected.set(suffix,304)
      } else if (code) {
        expected.set(bytes("HGRWS002",q(code,code===1?work:size,0)))
      }
      need(same(r.output,expected) && same(r.scratch,after),"full comparison "+index+" "+label)
      if (copy) {
        const identical=hex(bytes(input,r.output,r.scratch))
        if (seen.has(label)) need(seen.get(label)===identical,"shared projection")
        else seen.set(label,identical)
      }
      records.push({index,label,role,result,packet:key,output:sha(r.output),state:sha(r.scratch),
        scratch:sha(zero(memory.length)),steps:r.steps,entries:r.entries,
        size:[input.length,room,memory.length],initial,
        readback:transport(input,r.output,r.scratch,r.result)})
    }
  }
  need(records.length===82 && seen.size===12,"scope")
  return {literal,frames,records}
}
export {exercise}
