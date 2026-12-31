// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Static JSON responses inside an interpreter. No tool calls.
export const sources = [
  [483,"hia/native/public_tool_dispatch.hepta","0c5d6aa6f14cee254bfe8a0ec01114153587b9789a05845a1cd0037e2cb9caf4"],
  [531,"hia/native/sdk_connection.hepta","8bb5612e877d2dc8ad2e184d1cfff17f280a334e06b0e9e5d5dbffaca3b55f61"],
  [536,"hia/native/sdk_message.hepta","d84d399a78e428a3505bd14258b0fb5a50cde46753551ff85703ac9094ba795d"],
  [537,"hia/native/sdk_message_target.hepta","3246ce5e5975851c71a4f487408f8ea5a69983f711614ea7d49d58c720be4961"]
]
export const assets = [
  ["hia/native/runtime_server_info.json","909f043f45f32824424a611d88c868f4ab8763e97f16a8719772cd65adb4a2a9"],
  ["hia/authoring/public_extract/catalog_assets/actual/ordinary.typed.json","86bf8f0fd1761edf830bb04cfe0a6be58384dcd6e349ad14683044e92a3a358c"]
]
export function exercise(source, threeBufferProgram, data, sha) {
  function need(value, why) {
    if (!value) throw new Error(why)
  }
  need(sha(data)==="ea52f293e45f35ca27034572878ff006cd75786681cc78d94d0882e162394886","fixture")
  const fixture=JSON.parse(data), workers=new Map(), calls=[], links=[]
  function load(path,hash) {
    const s=source(path)
    need(sha(s)===hash,path)
    return s
  }
  for (const [index,path,hash] of sources) {
    const profile=index===483?"static-reply":index===531?"connection":"message"
    workers.set(index,threeBufferProgram(load(path,hash),profile))
  }
  const [server,repository]=assets.map(([path,hash])=>JSON.parse(load(path,hash)))
  const names=["effective_config","execution_shadow_admit","host_list"]
  const tools=repository.tools.filter(x=>names.includes(x.name))
  need(repository.tools.length===113 && tools.map(t=>t.name).join()===names.join(),"declarations")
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
  const json=x=>bytes(JSON.stringify(x))
  const same=(a,b)=>a.length===b.length && a.every((x,i)=>b[i]===x)
  const BAD=0xffffffff, SMALL=0xfffffffe
  const extent=1<<28
  function check(index,label,role,packet,size,state,result,reply=bytes(0)) {
    const r=workers.get(index)(packet,bytes(size),state,3000000)
    need(r.result===result && same(r.output,bytes(reply,size-reply.length)),index+" "+label+" "+r.result)
    const wide=index===483
    const reference={index,label,role,packet:sha(packet),size:[packet.length,size,wide?state:state.length],
         result,output:sha(r.output),steps:r.steps,entries:r.entries}
    if(wide) {
      const pages=[...r.scratch.pages].filter(([,p])=>p.some(x=>x))
          .sort(([i],[j])=>i-j).map(([i,page])=>[i,sha(page)])
      reference.pages=pages.length
      reference.state=sha(json([state,pages]))
    } else {
      reference.initial=sha(state)
      reference.state=sha(r.scratch)
    }
    calls.push(reference)
    return r
  }
  function frame(tag,header,parts) {
    const head=bytes(256)
    head.set(bytes(tag,q(...header)))
    const payload=[]
    let pos=256
    for (const [i,value] of parts) {
      if(value===undefined)continue
      const part=bytes(value)
      head.set(q(pos,part.length),i)
      payload.push(part)
      pos+=part.length
    }
    return bytes(head,...payload)
  }
  for (const {index,version,key,control} of fixture) {
    const info={name:"ink",version:"1"}
    const params={protocolVersion:version,capabilities:{},clientInfo:info}
    const events=[{jsonrpc:"2.0",id:3,method:"initialize",params},
                  {jsonrpc:"2.0",method:"notifications/initialized"},
                  {jsonrpc:"2.0",id:key,method:"tools/list"},
                  {jsonrpc:"2.0",id:0,method:control}]
    let work=bytes(65536)
    for (const [j,event] of events.entries()) {
      const label=version+"-"+j,{id,method}=event,raw=json(event)
      const kind=[2,103,15,control==="ping"?1:8][j]
      const type=id===undefined?0:typeof id==="number"?1:2
      const extras=j===0?[[128,version],[144,"{}"],[160,json(info)],
                              [176,json({capabilities:{},clientInfo:info,protocolVersion:version})]]:
                   j===2||kind===8?[[176,"{}"]]:[]
      const expected=frame("HRCJR001",[j===1?2:1,kind,3,0,type,type===1?id:0],
                 [[64,method],[80,id===undefined?undefined:json(id)],[96,"{}"],...extras])
      const parsed=check(index,label,"dependency",bytes("HRCJQ001",q(1,raw.length),raw),
                         1024,bytes(65536),expected.length,expected)
      const message=parsed.output.slice(0,parsed.result)
      const init={protocolVersion:version,capabilities:server.initialize.capabilities,
                  serverInfo:server.initialize.serverInfo,instructions:server.initialize.instructions}
      const response=j===0?frame("HRCNS001",[1,0,0,0,0,0,3],
                              [[64,json({jsonrpc:"2.0",id,result:init})]]):
               frame("HRCNS001",[j===1?3:2,0,0,0,+(j>1),1,3],
                    [[80,message],[96,"{}"],[112,version],[128,json(info)],[144,version]])
      const placed=check(531,label,"dependency",bytes("HRCNQ001",q(1,message.length),message),
                         1024,work,response.length,response)
      work=placed.scratch
      if(j<2)continue
      const payload=placed.output.slice(0,placed.result)
      const result=j===2?{tools}:control==="ping"?{}:{resources:[]}
      const expectedJSON=json({jsonrpc:"2.0",id,result})
      const final=check(483,label,j===2?"positive":"control",payload,4096,extent,
                      expectedJSON.length,expectedJSON)
      links.push({label,method,input:sha(raw),message:sha(message),envelope:sha(payload),
                 response:sha(final.output.slice(0,final.result))})
      if(j===2&&index===536) {
        check(483,"workspace","reject",payload,4096,extent-1,SMALL)
        check(483,"width","reject",payload,expectedJSON.length-1,extent,SMALL)
        check(483,"truncated","reject",payload.slice(0,511),4096,extent,BAD)
      }
    }
  }
  return {native:false,names,links,calls}
}
