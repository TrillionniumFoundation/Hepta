// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Only synthetic JSON fields. No path resolution or external tool calls.
export const sources = [
  [275,"hia/native/binary_codec.hepta","f58ab824ecb47545f19cd1d0daded9e41fca5457110693677d84e393e3098f23"],
  [512,"hia/native/request_record_validation.hepta","221a0582ea31df7c6ff3e067df61ce422c148242e75e81c300edfe3fea80d3df"],
  [517,"hia/native/request_storage_json.hepta","3dca192460879ca124649f17bfa753f8aabf76a734b0560e9096f1c723007128"]
]
export function exercise(source, threeBufferProgram, data, sha, base64) {
  function need(value, why) {
    if (!value) throw new Error(why)
  }
  need(sha(data)==="3ff900db6d5247596b78d678c565f0066e6456c74ebdff8c9789c473360337e0","fixture")
  const fixture = JSON.parse(data)
  const tools = new Map(), calls = [], links = []
  for (const [index,path,hash] of sources) {
    const text = source(path)
    need(sha(text)===hash, "original "+index)
    tools.set(index,threeBufferProgram(text,"records"))
  }
  const utf8 = new TextEncoder()
  function bytes(...parts) {
    const blocks = parts.map(x=>typeof x==="string"?utf8.encode(x):typeof x==="number"?new Uint8Array(x):x)
    const result = new Uint8Array(blocks.reduce((n,b)=>n+b.length,0))
    let off=0
    for (const block of blocks) {result.set(block,off);off+=block.length}
    return result
  }
  function q(...values) {
    const b=bytes(values.length*8)
    const d=new DataView(b.buffer)
    values.forEach((x,i)=>d.setBigUint64(i*8,BigInt(x),true))
    return b
  }
  const word=(b,i)=>Number(new DataView(b.buffer,b.byteOffset,b.length).getBigUint64(i,true))
  const json=x=>bytes(JSON.stringify(x))
  const same=(a,b)=>a.length===b.length && a.every((x,i)=>b[i]===x)
  const BAD=0xffffffff, SMALL=0xfffffffe
  function run(i,label,role,input,size,work,result,expected=bytes(0)) {
    const initial=bytes(work)
    const r=tools.get(i)(input,bytes(size),initial,3000000)
    const padded=bytes(expected,size-expected.length)
    need(r.result===result && same(r.output,padded), i+" "+label+" result="+r.result+" mismatch="+r.output.findIndex((b,j)=>b!==padded[j]))
    const record={index:i,label,role,packet:sha(input),size:[input.length,size,initial.length],
                  scratch:sha(initial),result,output:sha(r.output),state:sha(r.scratch),
                  steps:r.steps,entries:r.entries}
    calls.push(record)
    return r
  }
  const M=1<<20
  function storage(obj) {
    const head=bytes(256)
    const full=obj.state==="stored"
    head.set(bytes("HRSTJ001",q(1,full?7:0,obj.accepted_unix_ms,0,+full,obj.payload_bytes??0,0)))
    const parts=[obj.request_id,obj.owner,obj.tool_name,obj.policy_binding]
    if(full)parts.push(obj.payload_base64,obj.payload_sha256)
    let offset=256
    for(const [i,text] of parts.entries()) {
      const n=bytes(text).length
      head.set(q(offset,n),64+16*i)
      offset+=n
    }
    return bytes(head,...parts)
  }
  for(const [i,{tag,text}] of fixture.entries()) {
    const full=text!==null, data=bytes(text??"")
    const obj={request_id:sha("sample/"+tag),owner:sha("paper/"+tag),tool_name:"host_list",
      accepted_unix_ms:9001+i,policy_binding:sha("color/"+tag),state:full?"stored":"unknown"}
    if(full) {
      const encoded=bytes(base64(data))
      const raw=bytes("HRCODEC1",q(7,0),data)
      const seal=run(275,tag+"-encode","dependency",raw,512,4096,encoded.length,encoded)
      obj.payload_base64=String.fromCharCode(...seal.output.slice(0,seal.result))
      obj.payload_bytes=data.length
      obj.payload_sha256=sha(data)
    }
    const label=bytes(obj.request_id+".json"), doc=json(obj), body=storage(obj)
    const packet=bytes("HRRCQ001",q(label.length,doc.length),label,doc)
    const callbacks=[[517,bytes("HRSTQ001",q(1,doc.length),doc),M,body]]
    if(full) callbacks.push([275,bytes("HRCODEC1",q(10,0),obj.payload_base64),4096,data],
                           [275,bytes("HRCODEC1",q(2,0),data),4096,bytes(obj.payload_sha256)])
    let work=bytes(4*M)
    const trace=[]
    for(const [stage,[dep,expected,cap,reply]] of callbacks.entries()) {
      const action=run(512,tag+"-ask-"+stage,"handoff",packet,1024,work,0xfffffff0)
      work=action.scratch
      const header=bytes("HRVLA001",q(stage+1,stage===0?1:2,0,1114112,expected.length,2162688,M,0,0,0,0))
      need(same(work.slice(256,352),header),"handoff descriptor")
      const pos=word(work,288), n=word(work,296)
      const req=work.slice(pos,pos+n)
      need(same(req,expected),"dependency bytes")
      const res=run(dep,tag+"-reply-"+stage,"dependency",req,M,cap,reply.length,reply)
      const returned=res.output.slice(0,res.result)
      work.set(q(stage+1,res.result),320)
      work.set(returned,word(work,304))
      trace.push([dep,sha(req),sha(returned)])
    }
    const expected=bytes("HRRCV001",q(0,body.length,data.length),body,data)
    const end=run(512,tag+"-end",full?"positive":"control",packet,1024,work,expected.length,expected)
    const offset=32+word(end.output,16), payload=end.output.slice(offset,offset+word(end.output,24))
    need(same(payload,data),"returned data")
    if(full)links.push({tag,trace,packet:sha(packet),payload:sha(payload)})
    if(!i) {
      run(512,"short","reject",packet,31,4*M,SMALL)
      run(512,"workspace","reject",packet,1024,4*M-1,SMALL)
      run(512,"length","reject",packet.slice(0,-1),1024,4*M,BAD)
    }
  }
  return {native:false,links,calls}
}
