// Offline protocol fixtures for reviewed original sources only. All responses
// below are generated in memory. No callback is dispatched outside this module.
const zero = n => new Uint8Array(n)
const bytes = (...parts) => {
  const views = parts.map(x => typeof x === "string" ?
    Uint8Array.from(unescape(encodeURIComponent(x)), c => c.charCodeAt(0)) :
    typeof x === "number" ? zero(x) : x)
  const result = zero(views.reduce((n,x) => n+x.length, 0))
  let at = 0
  for (const x of views) { result.set(x,at); at += x.length }
  return result
}
const q = (...xs) => {
  const b = zero(8*xs.length), d = new DataView(b.buffer)
  xs.forEach((n,i) => d.setBigUint64(8*i,BigInt(n),true))
  return b
}
const u = (b,i=0) => Number(new DataView(b.buffer,b.byteOffset).getBigUint64(i,true))
const same = (x,y) => x.length===y.length && x.every((v,i)=>y[i]===v)
const hex = x => Array.from(x,b => b.toString(16).padStart(2,"0")).join("")
const need = (yes,why) => { if (!yes) throw new Error(why) }
const config = b => bytes("HRCFGM01",q(0,0,b.length),b)
const MORE = 0xfffffff0, RESIZE = 0xffffffcd


// Encode nonzero runs for compact fixtures. The Linux verifier restores and
// compares every byte including the gaps.
function spans(memory) {
  const out = []
  for (let pos=0; pos<memory.length; ) {
    if (!memory[pos]) { pos++; continue }
    const at = pos
    let last = pos++
    while (pos<memory.length && pos-last<=8) {
      if (memory[pos]) last=pos
      pos++
    }
    out.push([at,hex(memory.subarray(at,last+1))])
  }
  return out
}

const layout = {
  182:[512,16384], 184:[512,64], 189:[512,16384], 191:[512,16384],
  207:[512,16384], 208:[512,64], 210:[512,16384], 212:[512,16384],
  214:[288,66048], 463:[512,16384], 470:[512,16384]
}
function exercise(getSource, threeBufferProgram, sha) {
  const calls = [], tools = new Map(), live = new Map()
  const read = (i,pos,n) => live.get(i).state.slice(pos,pos+n)
  const at = (i,pos) => u(read(i,pos,8))
  const request = (i,p,n,expected) => {
    const offset = at(i,p), count = at(i,n)
    need(count===expected.length && same(read(i,offset,count),expected),"unexpected span "+i)
    return [i,offset,count]
  }
  const start = (i) => live.delete(i)
  function call(i,title,packet,status,expect=null,write=[],role="control") {
    const label = String(calls.length+1).padStart(3,"0")+"-"+title
    const [cap,work] = layout[i]
    if (!tools.has(i)) tools.set(i,threeBufferProgram(getSource(i),"offline"))
    const last = live.get(i)
    const state = last ? last.state : zero(work)
    const r = last ? {} : {reset:true}
    if (packet instanceof Uint8Array) r.raw=hex(packet)
    else if (packet) {
      r.source=packet
      packet=read(...packet)
    } else packet=last.packet
    if (write.length) {
      r.write=write.map(([pos,data,n])=>{
        const item = n ? live.get(data).out.subarray(0,n) : data
        need(pos>=0 && pos+item.length<=work && (!n || n===item.length),label+" patch")
        state.set(item,pos)
        return n ? [pos,data,n] : [pos,hex(data)]
      })
    }
    const result = tools.get(i)(packet,zero(cap),state,3000000)
    const out = result.output
    need(result.result===status,label+" result "+result.result+" output "+hex(out.slice(0,78)))
    if (expect) need(same(out,bytes(expect,cap-expect.length)),label+" output "+hex(out.slice(0,120)))
    if (status===MORE) role="handoff"
    else if (status>=0xffff0000) role="reject"
    calls.push({index:i,label,role,recipe:r,size:[packet.length,cap,work],packet:sha(packet),
                result:status,output:sha(out),data:spans(out),after:spans(result.scratch),
                steps:result.steps,entries:result.entries})
    live.set(i,{packet,out,state:result.scratch,status})
  }

  // Call order, arguments and indices are fixed here. Compare the intermediate
  // byte slices before passing them to any other reviewed arithmetic routine.
  function emitted(i,seq,kind,expected) {
    need(at(i,264)===seq && at(i,272)===kind && at(i,320)===0, "sequence")
    return request(i,288,296,expected)
  }
  function fill(i,seq,code,length) {
    need(at(i,264)===seq && (length<=at(i,312) || code===RESIZE),"extent")
    return [[320,q(seq,code,0,0,length,0)]]
  }
  function grow(i,seq,kind,expected,extent) {
    need(extent>at(i,312),"unnecessary growth")
    call(i,"grow",null,MORE,zero(0),fill(i,seq,RESIZE,extent))
    emitted(i,seq,kind,expected)
    need(at(i,312)>=extent && at(i,280)===1,"growth")
  }
  function reply(i,seq,frame,status=frame.length,child=null,end=null) {
    const patches=fill(i,seq,status,frame.length)
    const pos=at(i,304)
    if (child!==null) {
      const r=live.get(child)
      need(r.status===status && same(r.out.slice(0,frame.length),frame),"child result")
      patches.push([pos,child,frame.length])
    } else patches.push([pos,frame])
    call(i,"return-"+seq,null,end?32:MORE,end??zero(0),patches,end?"positive":"handoff")
  }
  // The 17 extents describe two labels in reverse order in the synthetic
  // table. No table element is used as an external identifier.
  function table(a,b) {
    const record=bytes("PJRCR001",q(0,1,0,0,0,0,a.length+b.length),448,b,a)
    let cursor=512
    for (let j=0;j<17;j++) {
      const n=j===2?b.length:j===3?a.length:0
      record.set(q(cursor,n),96+16*j)
      cursor+=n
    }
    need(cursor===record.length,"table")
    return record
  }
  const scenarios=[
    // outer, body, finish, render, mode, labels, seconds, nanoseconds, compact value
    [191,182,189,184,1,"A","B",10n,123456789n,{n:45}],
    [463,182,189,184,2,"ABC","QQ",18446744073709551n,615999999n,{n:77,t:"é"}],
    [212,207,210,208,4,"X","BBBB",1n,999999n,{n:3,t:"青"}],
    [470,207,210,208,1,"A","B",0n,1000000n,{n:1}]
  ]
  for (const [outer,body,finish,render,k,left,right,sec,ns,value] of scenarios) {
    for (const i of [outer,body,finish,render,214]) start(i)
    const a=bytes(left), b=bytes(right)
    const data=bytes(JSON.stringify({host:left,job_id:right}))
    const raw=bytes(({1:"PJRWGQ01",2:"PJSWGQ01",4:"PJWWGQ01"})[k],q(1,data.length,0,0,0),data)
    const part=bytes("PJOWQ001",q(k,data.length,0),data)
    const params=bytes("PJOPQ001",q(data.length,k),data)
    const query=bytes("PJOGQ001",q(k,0,data.length,0),data)
    const plan=bytes("PJOPR001",q(0,k,1,0,0,16384,a.length,b.length,0,0,0,0,k===4?10:0),144,a,b)
    const record=table(a,b)
    const first=bytes("PJOGR001",q(0,k,64,plan.length,record.length,64,0),64)
    const last=bytes(record,64)
    const prepared=bytes(first,plan,last)
    const obj=bytes(JSON.stringify(value))
    const inner=bytes("PJOFSQ01",q(k,prepared.length,obj.length),32,prepared,obj)
    call(outer,"start",raw,MORE,zero(0))
    call(body,"body",emitted(outer,1,0,part),MORE,zero(0))
    emitted(body,1,0,bytes("PJOPCQ01"))
    reply(body,1,bytes("PJOPC001",q(0,0)))
    emitted(body,2,1,query)
    grow(body,2,1,query,prepared.length)
    // A fixed parser contributes the central slice. Other response bytes
    // here are constants made solely for the in-memory fixture.
    call(214,"pair",params,256,plan,[],"dependency")
    const pos=at(body,304)
    call(body,"prepare",null,MORE,zero(0),[...fill(body,2,64,prepared.length),
      [pos,first],[pos+first.length,214,plan.length],[pos+first.length+plan.length,last]])
    emitted(body,3,2,bytes("PJOOQ001",q(k,0,prepared.length,0),prepared))
    reply(body,3,bytes("PJOOR001",q(0,0,obj.length),obj),32)
    call(finish,"finish",emitted(body,4,3,inner),MORE,zero(0))
    const name=bytes("/A")
    emitted(finish,1,0,bytes("HRCFGQ01",q(6,0)))
    reply(finish,1,config(name))
    emitted(finish,2,1,bytes("PJOFSC01"))
    reply(finish,2,bytes("PJOFST01",q(0,0,sec,ns)))
    const millis=1000n*sec+ns/1000000n
    need(millis<2n**64n,"unsigned millisecond range")
    const stamp=bytes("PJOCP001",q(1,a.length,b.length,k,millis),a,b)
    const label=({1:"process_read",2:"process_status",4:"process_wait"})[k]
    const note=bytes('{"action":"'+label+'","at_unix_ms":'+millis+',"host":"'+left+
      '","outcome":{"ok":true,"phase":"observation"},"subject":"'+right+'"}\n')
    const rendered=config(note)
    call(render,"timestamp",emitted(finish,3,2,stamp),rendered.length,rendered,[],"dependency")
    reply(finish,3,rendered,rendered.length,render)
    emitted(finish,4,3,bytes("HPOAQ001",q(1,name.length,note.length),32,name,note))
    reply(finish,4,bytes("PJOFSB01",q(0)))
    emitted(finish,5,4,bytes("PJOFSP01"))
    reply(finish,5,bytes("PJOFSR01",q(1)))
    const merge=bytes("PJOCP001",q(2,a.length,b.length,1,obj.length),a,b,obj)
    const result=bytes(JSON.stringify({audit_recorded:true,...value}))
    const expected=config(result)
    start(render)
    call(render,"merge",emitted(finish,6,2,merge),expected.length,expected,[],"dependency")
    reply(finish,6,expected,expected.length,render)
    emitted(finish,7,5,bytes("SVCPJ001",q(1,result.length),result))
    reply(finish,7,expected,32,null,expected)
    const middle=bytes("PJOWR001",q(0,0,result.length),result)
    reply(body,4,expected,32,finish,middle)
    if (middle.length>64) grow(outer,1,0,part,middle.length)
    reply(outer,1,middle,32,body,expected)
    if (outer===191 || outer===212) {
      for (const [s,n,status,label] of [
        [18446744073709551n,616000000,0xfffffff9,"range"],
        [0n,1000000000,0xffffffff,"fraction"]
      ]) {
        start(finish)
        call(finish,"control",inner,MORE,zero(0))
        emitted(finish,1,0,bytes("HRCFGQ01",q(6,0)))
        reply(finish,1,config(name))
        emitted(finish,2,1,bytes("PJOFSC01"))
        const invalid=bytes("PJOFST01",q(0,0,s,n))
        call(finish,label,null,status,zero(0),[...fill(finish,2,40,40),[at(finish,304),invalid]])
      }
    }
  }
  for (const i of [182,189,191,207,210,212,463,470]) {
    start(i)
    call(i,"short",bytes("bad"),0xffffffff,zero(0))
  }
  return calls
}
export {exercise}
