// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// All labels are inert JSON fields. No actual process catalog is accessed.
export const sources = [
  [462,"hia/native/public_process_list_rows_v1.hepta","f69d5be8721d5b7665c61062f6def469e56ba1563a585c2e579376f0098fabaa"],
  [475,"hia/native/public_read_transport_result.hepta","32f122de6260800de48710d3e25951ce5f92a6b868a5e2723b6d89614ba9f69f"],
  [545,"hia/native/serde_json_span.hepta","eb7bf96e7944d8d69fa0ee441ecbf3fc2a79daaa233a3f9706f0fc324eb39f7d"]
]
export function exercise(source, threeBufferProgram, data, sha) {
  function need(value, why) {
    if (!value) throw new Error(why)
  }
  need(sha(data)==="f4516be1d684ec095d9a6ed56e550ad7b46c71fb3dac982a15cf25d5cc44203d","fixture")
  const fixture = JSON.parse(data)
  const tools = new Map(), calls = [], links = []
  for (const [index,path,hash] of sources) {
    const text = source(path)
    need(sha(text)===hash, "original "+index)
    tools.set(index,threeBufferProgram(text,"row-codec"))
  }
  const utf8 = new TextEncoder()
  const decode = new TextDecoder("utf-8", {fatal:true})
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
    const r=tools.get(i)(input,bytes(size),bytes(work),3000000)
    const padded=bytes(expected,size-expected.length)
    need(r.result===result && same(r.output,padded), i+" "+label+" result="+r.result+" mismatch="+r.output.findIndex((b,j)=>b!==padded[j]))
    calls.push({index:i,label,role,packet:sha(input),size:[input.length,size,work],
        result,output:sha(r.output),state:sha(r.scratch),steps:r.steps,entries:r.entries})
    return r.output
  }
  const GROW=0xffffffd0
  function list(rows,filter) {
    const f=bytes(filter??"")
    const records=bytes(...rows.map(([t,mode,id,host,state])=>{
      const fields=[t,id,host,state].map(s=>bytes(s))
      const body=bytes(...fields)
      return bytes(q(64+body.length,fields[0].length,mode,...fields.slice(1).map(b=>b.length),0,0),body)
    }))
    return bytes("PJLSQ001",q(1,rows.length,Number(filter!==null),f.length,records.length,0,0),f,records)
  }
  function projection(rows,filter) {
    const jobs=rows.filter(row=>filter===null||row[3]===filter).map(([t,m,id,host,launch_state])=>{
      const created_unix_ms=Number(t)
      need(Number.isSafeInteger(created_unix_ms),"fixture timestamp")
      return {created_unix_ms,execution_mode:m?"operator":"isolated",host,id,launch_state}
    }).sort((a,b)=>a.created_unix_ms-b.created_unix_ms)
    return json({inventory_complete:true,jobs,status_authoritative:false,total:jobs.length})
  }
  const inventory=(body,tag=0)=>bytes("HRCFGM01",q(tag,0,body.length),body)
  function request(mode,body,reply=bytes(0)) {
    const label=bytes("colors")
    const capture=bytes("HRSCAP01",q(0,0,0,0,body.length,0,0),64,body)
    return bytes("HRTRQ001",q(mode,label.length,capture.length,reply.length,0,0,0),label,capture,reply)
  }
  const answer=(tag,body)=>bytes("HRTRR001",q(tag,0,0,0,0,0,body.length),body)
  const convert=x=>Array.isArray(x)?x.map(convert):x===null||typeof x!=="object"?x:
    Object.fromEntries(Object.keys(x).sort().map(k=>[k,convert(x[k])]))
  function chain(label,body,malformed=false) {
    const query=bytes("HJSVS002",q(1,body.length),body)
    const msg=run(475,label+"-query","handoff",request(0,body),1024,4096,64,answer(2,query))
    const raw=msg.slice(64,64+word(msg,56))
    let canonical
    try {
      canonical=json(convert(JSON.parse(decode.decode(body))))
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error
    }
    need((canonical===undefined)===malformed,"syntax")
    const coded=canonical??bytes(0)
    const ref=bytes("HJSVR002",q(Number(malformed),coded.length,0),coded)
    const parsed=run(545,label,malformed?"control":"dependency",raw,1024,65536,32,ref)
    const reply=parsed.slice(0,32+word(parsed,16))
    const last=request(1,body,reply)
    if (malformed) {
      run(475,label+"-end","reject",last,1024,4096,BAD)
      return
    }
    const packet=answer(0,canonical)
    const out=run(475,label+"-end","positive",last,1024,4096,64,packet)
    const result=out.slice(64,64+word(out,56))
    need(same(canonical,result),"canonical JSON")
    links.push({label,input:sha(body),request:sha(raw),reply:sha(reply),output:sha(result)})
  }
  for (const {name,rows,filters} of fixture.tables) {
    for (const [i,filter] of filters.entries()) {
      const label=name+"-"+i
      const ref=inventory(projection(rows,filter))
      const actual=run(462,label,"positive",list(rows,filter),1024,4096,32,ref)
      chain(label,actual.slice(32,32+word(actual,24)))
    }
  }
  fixture.raw.forEach((s,i)=>chain("json-"+i,bytes(s)))
  chain("truncated",bytes('{"a":'),true)

  const rows=fixture.tables[0].rows, packet=list(rows,null), value=inventory(projection(rows,null))
  run(462,"exact","control",packet,value.length,128+16*rows.length,32,value)
  run(462,"workspace","reject",packet,1024,127+16*rows.length,GROW,bytes("HGRWM001",q(1,128+16*rows.length,0)))
  run(462,"width","reject",packet,value.length-1,4096,GROW,bytes("HGRWM001",q(2,value.length,0)))
  run(462,"header","reject",packet,31,4096,SMALL)
  run(462,"no-match","control",list(rows,"peach"),1024,4096,32,inventory(projection(rows,"peach")))
  for (const [label,t,m] of [["zero-prefix","01",0],["mode","1",2]]) {
    run(462,label,"reject",list([[t,m,"a","b","c"]],null),1024,4096,BAD)
  }
  run(462,"out-of-range","control",list([["18446744073709551616",0,"a","b","c"]],null),1024,4096,32,
      inventory(bytes("Durable job inventory worker unavailable"),1))
  const small=bytes("{}")
  run(475,"bad-mode","reject",request(2,small),1024,4096,BAD)
  run(475,"missing-reply","reject",request(1,small),1024,4096,BAD)
  run(475,"short","reject",request(0,small),63,4096,SMALL)
  run(475,"length","reject",request(0,small),89,4096,GROW,bytes("HGRWS002",q(2,90,0)))
  const req=bytes("HJSVS002",q(1,2),small)
  run(545,"workspace","control",req,1024,16511,32,bytes("HJSVR002",q(2,0,16512)))
  run(545,"short","reject",req,31,65536,SMALL)
  return {native:false,rows:fixture.tables.reduce((n,b)=>n+b.rows.length,0),links,calls}
}
