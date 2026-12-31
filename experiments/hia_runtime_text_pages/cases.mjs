// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// All labels are inert JSON fields. No actual process catalog is accessed.
export const sources = [
  [349, "hia/native/fence_json.hepta", "48e5985c40e560a387e1607f40682671388317356af176daba4e9d2739e212d0"],
  [418, "hia/native/process_list_page_cursor_v1.hepta", "a61c991d171c0b37ac4f1b1a0f9bb48dc625111f89a073fa6edbe96bfd1ba452"],
  [419, "hia/native/process_list_page_render_v1.hepta", "3176d6e6afe8acfbbf4d9422fc35b6a7e3043f48f3d331f8051175e38820c2bc"]
]
export function exercise(source, threeBufferProgram, data, sha) {
  function need(value, why) {
    if (!value) throw new Error(why)
  }
  need(sha(data)==="02b4818da88f2efddcf37a90641807f45642e451ececa08cb41e43628c07299d","fixture")
  const batches = JSON.parse(data)
  const tools = new Map(), calls = [], links = []
  for (const [index,path,hash] of sources) {
    const text = source(path)
    need(sha(text)===hash, "original "+index)
    tools.set(index,threeBufferProgram(text,"text-pages"))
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
  const take=(b,offset)=>b.slice(word(b,offset),word(b,offset)+word(b,offset+8))
  const json=x=>bytes(JSON.stringify(x))
  const same=(a,b)=>a.length===b.length && a.every((x,i)=>b[i]===x)
  const BAD=0xffffffff, SMALL=0xfffffffe
  function run(i,label,role,input,size,work,result,expected) {
    const r=tools.get(i)(input,bytes(size),bytes(work),3000000)
    const padded=bytes(expected,size-expected.length)
    need(r.result===result && same(r.output,padded), label+" result="+r.result)
    calls.push({index:i,label,role,packet:sha(input),size:[input.length,size,work],
        result,output:sha(r.output),state:sha(r.scratch),steps:r.steps,entries:r.entries})
    return r.output
  }
  function fields(label,raw,id,title) {
    const a=bytes(id), b=bytes(title)
    const pkt=bytes("HFEJSON1",q(2,raw.length),raw)
    const expect=bytes("HFEJRS01",q(2,0,0,128,a.length,128+a.length,b.length),64,a,b)
    const out=run(349,label,"positive",pkt,512,4096,expect.length,expect)
    return [decode.decode(take(out,32)),decode.decode(take(out,48))]
  }
  const cursor=(limit,content)=>bytes("PJPCQ001",q(1,limit,Number(content!==null),content?.length??0,0),
                                      content??0)
  function page(b, rows, after) {
    let frame=bytes("PJPRQ001",q(b.limit,b.version,b.distinct,Number(after!==null),0,0,rows.length,
      0,0,0,0,rows.length,900,41,1,60,800,825,25,830,848,18,850,887,37,740,782,42,1,2,
      Number(b.lease!==undefined),0,0,0),rows.length*64)
    function part(at,value) {
      if (value===null) return
      const raw=bytes(value)
      frame.set(q(frame.length,raw.length),at)
      frame=bytes(frame,raw)
    }
    part(40,after)
    part(64,b.token)
    part(80,b.token)
    if (b.lease) part(256,json(b.lease))
    rows.forEach(([key,title],i)=>{
      const off=280+64*i
      frame.set(q(100+10*i,i%2),off)
      part(off+16,key)
      part(off+32,title)
      part(off+48,"tone-"+i)
    })
    return frame
  }

  for (const b of batches) {
    const rows=b.rows.map(([key,title],i)=>{
      const raw=json(i%2?[key,title,null,null]:{host:title,id:key})
      return fields(b.name+"-input-"+i,raw,key,title)
    })
    const seen=[]
    let after=null
    for (let start=0;start<rows.length;start+=b.limit) {
      const label=b.name+"-"+start
      const stop=Math.min(start+b.limit,rows.length)
      const more=stop<rows.length
      const prefix=b.version?"capture-v1:":""
      const next=more ? prefix+b.token+":"+rows[stop-1][0] : null
      const snap={completed_unix_ms:825,elapsed_ms:25,started_unix_ms:800}
      const jobs=rows.slice(start,stop).map(([id,host],j)=>{
        const idx=start+j
        return {created_unix_ms:100+10*idx,execution_mode:idx%2?"operator":"isolated",host,id,
                launch_state:"tone-"+idx}
      })
      const expected={
        additions_after_capture_excluded:Boolean(b.version),
        content_observation:{completed_unix_ms:848,elapsed_ms:18,started_unix_ms:830},
        cursor_protocol:b.version?"captured-membership-v1":"strict-namespace-v1",
        has_more:more,inventory_complete:!more,jobs,
        lease:b.lease??{anchor_unix_ms:900,
          policy:b.version?"idle_after_consumed_original_validation":"absolute_from_observation",
          remaining_ms:41,renewals:1,ttl_seconds:60},
        membership_capture:b.version?{completed_unix_ms:782,elapsed_ms:42,
          publication_gate_held_ms:2,publication_gate_wait_ms:1,started_unix_ms:740}:null,
        membership_mode:b.version?"captured_membership":"strict_namespace",
        next_cursor:next,observation_atomic:false,snapshot_observation:snap,
        snapshot_semantics:"registry_metadata_at_observation",snapshot_sha256:b.token,source_records:rows.length,
        source_validation:b.distinct?{completed_unix_ms:887,elapsed_ms:37,started_unix_ms:850}:snap,
        status_authoritative:false,total:rows.length,validation_pending:false
      }
      const body=json(expected)
      const escaped=77+json(JSON.stringify(expected)).length
      const reply=bytes("PJPRR001",q(0,start,jobs.length,Number(more),body.length,escaped,1),body)
      const msg=page(b,rows,after)
      const out=run(419,label,"positive",msg,2048,65608,reply.length,reply)
      const material=decode.decode(out.subarray(64,reply.length))
      const obj=JSON.parse(material)
      for (const job of obj.jobs) {
        const raw=JSON.stringify(job)
        const from=material.indexOf(raw)
        need(from>=0,"verbatim row")
        const row=fields(label+"-row-"+job.id,bytes(material.slice(from,from+raw.length)),job.id,job.host)
        seen.push(row)
      }
      if (obj.next_cursor!==null) {
        const req=cursor(b.limit,bytes(obj.next_cursor))
        const id=rows[stop-1][0]
        const pos=48+prefix.length
        const parsed=bytes("PJPCR001",q(0,1+b.version,pos,64,pos+65,id.length,0,b.limit,0))
        const result=run(418,label,"positive",req,80,4096,80,parsed)
        const at=word(result,40), width=word(result,48)
        need(decode.decode(req.subarray(word(result,24),word(result,24)+64))===b.token, "cursor source")
        after=req.slice(at,at+width)
        need(decode.decode(after)===id,"resume")
        links.push({label,record:sha(body),cursor:sha(req),resume:sha(after)})
      }
      if (!start && !b.version) {
        run(419,"exact","control",msg,reply.length,65608,reply.length,reply)
        run(419,"short","reject",msg,reply.length-1,65608,SMALL,bytes(0))
        run(419,"workspace","reject",msg,2048,65607,0xfffffffc,bytes(0))
        run(419,"order","reject",page(b,rows.slice().reverse(),null),2048,65608,BAD,bytes(0))
        run(419,"unknown","control",page(b,rows,"absent"),2048,65608,64,bytes("PJPRR001",q(1),48))
      }
    }
    need(JSON.stringify(seen)===JSON.stringify(b.rows), "row conservation")
  }
  for (const [key,seq] of [["leading","00073"],["limit","18446744073709551615"]]) {
    const pkt=cursor(4,bytes("pending:"+batches[0].token+":"+seq))
    run(418,key,"positive",pkt,80,4096,80,bytes("PJPCR001",q(0,3,56,64,0,0,seq,4,0)))
  }
  for (const [key,string,code] of [
    ["overflow","pending:"+batches[0].token+":18446744073709551616",3],["missing","abc",2]
  ]) run(418,key,"control",cursor(4,bytes(string)),80,4096,80,bytes("PJPCR001",q(1,0,0,0,0,0,0,4,code)))
  run(418,"short","reject",cursor(4,bytes("abc")),79,4096,SMALL,bytes(0))
  for(const [key,raw] of [["duplicate",'{"id":"A","id":"B","host":"c"}'],["missing",'{"id":"A"}']]) {
    run(349,key,"reject",bytes("HFEJSON1",q(2,raw.length),raw),512,4096,BAD,bytes(0))
  }
  const sample=json(["a","b",null,null])
  run(349,"short","reject",bytes("HFEJSON1",q(2,sample.length),sample),129,4096,SMALL,bytes(0))
  run(349,"workspace","reject",bytes("HFEJSON1",q(2,sample.length),sample),512,4095,SMALL,bytes(0))
  return {native:false,rows:batches.reduce((n,b)=>n+b.rows.length,0),links,calls}
}
