// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// All labels are inert JSON fields. No actual process catalog is accessed.
export const sources = [
  [374,"hia/native/host_health_value.hepta","85334bf1984f546aa5f446b809782eca04666110d3a26f3ff26ca0125e7315e2"],
  [380,"hia/native/host_processes_result.hepta","a82f7613836e8df0752c03d69f7cfe0399919c8cfb9e27742cb6c8345ffeadc7"],
  [382,"hia/native/host_processes_result_pretty.hepta","665a2e012a86b9ea8765a7b08f4796af7cd9d37dc5d3c478902775bbaf376d36"],
  [462,"hia/native/public_process_list_rows_v1.hepta","f69d5be8721d5b7665c61062f6def469e56ba1563a585c2e579376f0098fabaa"],
  [468,"hia/native/public_process_record_v1.hepta","f0b36c318b3c553f0bd582372d079e7cf901ccd2234b5b43dbb50eaeb8e9dae2"],
  [542,"hia/native/serde_error.hepta","14eea1ebc4bd12cb10e961d61bea58dded9befb15a3c67191fe6301577bc00e9"],
  [544,"hia/native/serde_json.hepta","ef9dd3a567acf523257c4245c022b8cefa9b3ddb83075e826f129b1a1f341d18"]
]
export function exercise(source, threeBufferProgram, data, sha) {
  function need(value, why) {
    if (!value) throw new Error(why)
  }
  need(sha(data)==="552c2d1959d649ea65b1eba9652852bdd7a0cb5476a346bd1028a472b2e447f3","fixture")
  const fixture = JSON.parse(data)
  const tools = new Map(), calls = [], links = []
  for (const [index,path,hash] of sources) {
    const text = source(path)
    need(sha(text)===hash, "original "+index)
    tools.set(index,threeBufferProgram(text,"record-view"))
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
    // Only #380 handoffs need the next callback input in layout-only mode.
    if(i===380 && role==="handoff") {
      const offsets=[...r.scratch.keys()].filter(k=>r.scratch[k]!==0)
      const spans=[]
      for(const k of offsets) {
        const prev=spans.at(-1)
        if(prev && prev[1]+12>=k) prev[1]=k+1
        else spans.push([k,k+1])
      }
      record.spans=spans.map(([lo,hi])=>[lo,Array.from(r.scratch.slice(lo,hi),
          x=>x.toString(16).padStart(2,"0")).join("")])
    }
    calls.push(record)
    return r
  }
  const fields=["execution_mode","system_jobctl","id","host","ssh_target","unit","remote_job_dir",
      "executable","args","cwd","env_keys","created_unix_ms","idempotency_key","request_fingerprint",
      "request_digest","launch_state","launch_error"]
  const request=(id,raw)=>bytes("PJRCQ001",q(1,id.length,raw.length,0,0,0,0),id,raw)
  const status=(code,width,detail)=>bytes("PJRCR001",q(code,1,0,0,0,0,0,width,detail),432)
  function profile(row) {
    const mask=include=>fields.reduce((m,k,i)=>include(k)?m|(2<<i):m,0)
    const present=mask(k=>Object.hasOwn(row,k)),strings=mask(k=>typeof row[k]==="string")
    const full={execution_mode:"isolated",launch_state:"launched",...row}
    let off=512
    const spans=[], body=[]
    for (const k of fields) {
      const v=full[k]
      const b=bytes(typeof v==="string"||typeof v==="number"?String(v):"")
      spans.push(q(off,b.length)); body.push(b); off+=b.length
    }
    return bytes("PJRCR001",q(0,1,strings,present,+(full.execution_mode==="operator"),+!!full.system_jobctl,off-512),
                 32,...spans,144,...body)
  }
  const envelope=(body,code=0)=>bytes("HRCFGM01",q(code,0,body.length),body)
  const outer=body=>bytes("HPRRQ001",q(0,0,0,0,body.length,0,0),body)
  const part=(b,start,len)=>b.slice(start,start+len)
  function pretty(label,body,canonical,final,bad=false) {
    const packet=outer(body)
    let work=bytes(65536)
    const roles=[542,544,382], trace=[]
    for(let stage=0;stage<(bad?1:3);stage++) {
      const query=run(380,label+"-ask-"+stage,"handoff",packet,1024,work,0xfffffff0)
      work=query.scratch
      const seq=word(work,264), target=word(work,272), attempt=word(work,280)
      const lo=word(work,288), n=word(work,296), off=word(work,304), width=word(work,312)
      need(seq===stage+1 && target===stage && attempt===0 && off===4096 && width===256 &&
           lo>=off+width && lo+n<=work.length,"call descriptor")
      const request=part(work,lo,n)
      const payload=stage===2?canonical:body
      const marker=["HSJERQ01","HSJVAL01","HPRPQ001"][stage]
      need(same(request,bytes(marker,q(1,payload.length),payload)),"HIA request")
      const diag=bad?bytes("HSJERR01",q(1,2,1,1,final.length,0,0),final):bytes("HSJERR01",56)
      const ref=[diag,canonical,final][stage]
      const dep=run(roles[stage],label,"dependency",request,width,[1052672,65536,4096][stage],ref.length,ref)
      work.set(q(seq,dep.result),320)
      work.set(q(dep.result),352)
      const returned=dep.output.slice(0,dep.result)
      work.set(returned,off)
      trace.push([seq,target,sha(request),sha(returned)])
    }
    const ref=envelope(final,+bad)
    const terminal=run(380,label+"-end",bad?"control":"positive",packet,1024,work,ref.length,ref)
    if(!bad) links.push({label,body:sha(body),trace,pretty:sha(terminal.output.slice(32,terminal.result))})
  }
  for (const [i,text] of fixture.rows.entries()) {
    const row=JSON.parse(text),label="record-"+i,raw=bytes(text)
    const packet=request(bytes(row.id),raw),ref=profile(row)
    const {output}=run(468,label,"positive",packet,1024,73728,512,ref)
    const get=k=>part(output,word(output,96+16*(k-1)),word(output,104+16*(k-1)))
    const values=[12,3,4,16].map(get)
    const data=bytes(...values)
    const mode=word(output,40)
    const record=bytes(q(64+data.length,values[0].length,mode,...values.slice(1).map(b=>b.length),0,0),data)
    const list=bytes("PJLSQ001",q(1,1,0,0,record.length,0,0),record)
    const jobs=[{created_unix_ms:row.created_unix_ms,execution_mode:row.execution_mode??"isolated",
                 host:row.host,id:row.id,launch_state:row.launch_state??"launched"}]
    const expected={inventory_complete:true,jobs,status_authoritative:false,total:1}
    const canonical=json(expected)
    const res=run(462,label,"dependency",list,1024,4096,32,envelope(canonical))
    pretty(label,part(res.output,32,word(res.output,24)),canonical,bytes(JSON.stringify(expected,null,2)))
    if (i===0) {
      run(468,"header","reject",packet,511,73728,SMALL)
      run(468,"width","control",packet,512,73728,512,status(3,ref.length,0))
      const need=67584+raw.length
      run(468,"scratch","control",packet,1024,need-1,512,status(2,need,0))
      run(468,"exact","control",packet,ref.length,need,512,ref)
    }
  }
  for(const [label,raw,code] of [["truncated",'{"id":',1],["duplicate",'{"id":"x","id":"y"}',3],
                                ["missing",'{"id":"x"}',4]]) {
    run(468,label,"control",request(bytes("x"),bytes(raw)),1024,73728,512,status(1,0,code))
  }
  pretty("truncated",bytes("{"),null,bytes("EOF while parsing an object at line 1 column 1"),true)
  run(380,"length","reject",outer(bytes("{}")).slice(0,-1),1024,65536,BAD)
  const timer=(status,s,n,platform,name)=>{
    const tag=bytes(name)
    return bytes("HHVQ0001",q(status,s,n,tag.length,platform,0,0),tag)
  }
  for (const [i,item] of fixture.timing.entries()) {
    const [status,s,n,platform,host]=item,ok=status===0
    const elapsed=(s+n/1e9)*1e3
    const duration=Number.isInteger(elapsed)?elapsed.toFixed(1):
                  elapsed<1e-5?elapsed.toExponential():String(elapsed)
    const obj={authenticated:ok,diagnostics_redacted:true,host,
      measurement:"SSH invocation roundtrip including connection setup or reuse, authentication, remote shell startup and fixed response; not ICMP RTT.",
      platform:platform?"macos":"linux",reachable:ok,schema:"hepta-host-health-v1",
      ssh_roundtrip_ms:"ms",status:["healthy","timeout","ssh_failed","transport_error","invalid_response"][status],
      timeout_ms:10000,transport:"ssh"}
    const ref=envelope(bytes(JSON.stringify(obj,null,2).replace('"ms"',duration)))
    const pkt=timer(...item)
    run(374,"time-"+i,ok?"positive":"control",pkt,1024,8192,ref.length,ref)
    if(i===0) {
      run(374,"short","reject",pkt,ref.length-1,8192,SMALL)
      run(374,"scratch","reject",pkt,1024,8191,SMALL)
    }
  }
  run(374,"nanos","reject",timer(0,1,1e9,0,"ink"),1024,8192,BAD)
  run(374,"platform","reject",timer(0,0,0,2,"ink"),1024,8192,BAD)
  return {native:false,rows:fixture.rows.length,links,calls}
}
