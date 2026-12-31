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
const same = (x,y) => x.length===y.length && x.every((v,i)=>y[i]===v)
const hex = x => Array.from(x,b => b.toString(16).padStart(2,"0")).join("")
const need = (yes,why) => { if (!yes) throw new Error(why) }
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


const MORE=0xfffffff0, PENDING=0xfffffffd, BAD=0xffffffff
const sizes={
  178:[32,1024],183:[128,256],187:[128,8192],192:[128,256],205:[224,2048],
  546:[128,128],547:[1088,1024],548:[160,1024],549:[1024,1024]
}
const words=(...ns)=>{
  const out=zero(4*ns.length), view=new DataView(out.buffer)
  ns.forEach((n,i)=>view.setUint32(4*i,n,true))
  return out
}
function metadata(k){
  const inode=4294967296+k, size=1024*k+1, count=3*k, mode=33152
  const m=[0x1234,0x5678,0x89ab,0xbcde].map(x=>x+k)
  const dev=(a,b)=>BigInt(a>>>12)*2n**44n+BigInt(b>>>8)*2n**20n+BigInt((a%4096)*256+b%256)
  const time=(s,n)=>q(4000000000+s,n+k)
  const a=time(1,900), b=time(2,800), c=time(3,700), d=time(4,600)
  const record=bytes(words(4095,4096),8,words(count,22,33,mode),q(inode,size,8*k,0),
                     a,b,c,d,words(...m),112)
  const output=bytes("PJRSMR01",q(0,0,1,dev(m[2],m[3]),inode,count),words(mode,22,33,0),
                     q(dev(m[0],m[1]),size,4096,8*k),a,d,c,24,q(4095),b,24)
  return {record,output}
}

// These are byte literals from the reviewed f8 blocks in source 547.
// Keep them inert. There is no process launch, external lookup or service I/O.
const literals=[[115,121,115,116,101,109,99,116,108],[45,45,117,115,101,114],[115,104,111,119],[45,45,110,111,45,112,97,103,101,114],[45,45,112,114,111,112,101,114,116,121,61,76,111,97,100,83,116,97,116,101,44,65,99,116,105,118,101,83,116,97,116,101,44,83,117,98,83,116,97,116,101,44,85,110,105,116,70,105,108,101,83,116,97,116,101,44,82,101,115,117,108,116,44,77,97,105,110,80,73,68,44,69,120,101,99,77,97,105,110,83,116,97,116,117,115,44,68,101,115,99,114,105,112,116,105,111,110,44,73,110,118,111,99,97,116,105,111,110,73,68],[45,45]].map(row=>Uint8Array.from(row))

function layout(name) {
  const parts=[literals[0],...literals.slice(2),name]
  const tail=bytes(literals[0],1,...parts.flatMap(b=>[q(b.length),b,1]))
  const length=64+tail.length
  const packet=bytes("HSDCMD01",q(9,parts.length,0,6,length,0,0),tail)
  let off=74
  const starts=parts.map(part=>{
    const data=off+8
    off+=9+part.length
    return data
  })
  need(off===length,"static table length")
  const answer=bytes("HSCMLY01",q(64+starts.length*8,64,starts.length,0,6,length,0,...starts))
  return {packet,answer}
}

function exercise(getSource,threeBufferProgram,sha) {
  const tools=new Map(), calls=[], states=new Map()
  function call(i,title,packet,status,expect,role="positive",changes=null,watch=[]) {
    const label=String(calls.length+1).padStart(3,"0")+"-"+title
    if (!tools.has(i)) tools.set(i,threeBufferProgram(getSource(i),"offline"))
    const [cap,work]=sizes[i]
    const state=changes?states.get(i):zero(work)
    const recipe={reset:!changes,raw:hex(packet),write:[]}
    for (const [pos,data] of changes??[]) {
      need(pos>=0 && pos+data.length<=work,label+" patch")
      state.set(data,pos)
      recipe.write.push([pos,hex(data)])
    }
    const result=tools.get(i)(packet,zero(cap),state,3000000), out=result.output
    need(result.result===status,label+" result "+result.result)
    need(same(out,bytes(expect,cap-expect.length)),label+" output")
    for (const [pos,data] of watch)
      need(same(result.scratch.slice(pos,pos+data.length),data),label+" scratch")
    calls.push({index:i,label,role,recipe,size:[packet.length,cap,work],packet:sha(packet),
                result:status,output:sha(out),data:spans(out),after:spans(result.scratch),
                steps:result.steps,entries:result.entries})
    states.set(i,result.scratch)
  }
  const nil=zero(0)


  for (const [h,j,k] of [["A","B",1],["Oh","Bee",2]]) {
    // Two distinct machines, both driven by the same fixed byte fixtures.
    // Compare their records without dispatching the emitted requests.
    const key=bytes("/",h,"/jobs")
    const inner=mode=>bytes("PJAUMQ01",q(mode,0,key.length),32,key)
    const outer=bytes("PJODQ001",q(1,key.length),40,key)
    call(187,"outer-row",outer,MORE,nil,"handoff",null,
         [[264,q(1,0,0,4160,outer.length,4096,64)],[4160,inner(1)]])
    call(178,"inner-row",inner(1),PENDING,nil,"handoff",null,
         [[96,bytes("PJAUMFX1",q(1,1,513+key.length,key.length,511))],[512,key]])
    const ack=bytes("PJAUMR01",24)
    call(178,"inner-done",inner(2),32,ack,"positive",[[144,q(1)]])
    call(187,"outer-done",outer,32,bytes("HRCFGM01",24),"positive",
         [[320,q(1,32,0,0,32,0)],[4096,ack]])
    const body=bytes(JSON.stringify({host:h,job_id:j}))
    call(192,"pass",bytes("PJLOQ001",q(0,0,h.length,body.length,0,0),h,body),
         32+body.length,bytes("PJLOR001",q(0,body.length,0),body))
    const label=bytes(k===1?"tile":"cell-09")
    const packet=mode=>bytes("PJRSMQ01",q(mode,k,0,label.length),24,label)
    const {record,output}=metadata(k)
    const sig=(seq,op)=>bytes("PJRSMFX1",q(seq,op))
    call(205,"map-start",packet(1),PENDING,nil,"handoff",null,
         [[128,sig(1,5)],[1024,label]])
    call(205,"map-prepare",packet(2),PENDING,nil,"handoff",[[192,q(1,0,0)]],
         [[128,bytes(sig(2,1),q(0,1024,label.length,k===2?256:0,4095))]])
    call(205,"map-record",packet(2),PENDING,nil,"handoff",
         [[192,q(1,0,0,record.length)],[256,record]],[[128,sig(3,6)]])
    call(205,"map-done",packet(2),224,output,"positive",[[192,q(1,0,0,0)]])
  }
  for (const n of [13,26]) {
    call(183,"threshold",bytes("PJSCQ001",q(1,0,n,128,0),128),48,
         bytes("PJNRR001",q(0,1,0,8,n===26?1:0)))
  }
  const digits=bytes("0123456789abcdef".repeat(4))
  call(183,"field",bytes("PJSCQ001",q(2,1,26,128,1),digits,64),104,
       bytes("PJNRR001",q(0,2,1,64),digits))


  const names=["tile","tile-2"]
  for (const batch of [names,["q@1","s.2","X_3"]]) {
    const rows=batch.map(x=>bytes(q(x.length),x))
    const pairs=rows.flatMap((row,i)=>[24+rows.slice(0,i).reduce((s,b)=>s+b.length,0),row.length-8])
    const response=bytes("SVCRP001",q(rows.length,...pairs))
    call(548,"ranges",bytes("SVCRQ001",q(rows.length),...rows),response.length,response)
  }
  for (const elapsed of [0,12000000000,12000000001,14999999999,15000000000,15000000001]) {
    const remaining=Math.max(15000000000-elapsed,0)
    call(548,"window",bytes("SVCBG001",q(81,81+elapsed)),32,
         bytes("SVCBR001",q(remaining===0?1:0,Math.min(remaining,3000000000),remaining)),
         remaining?"positive":"control")
  }
  call(548,"backward",bytes("SVCBG001",q(12,11)),BAD,nil,"reject")
  for (const name of names) {
    const {packet,answer}=layout(bytes(name))
    call(546,"offsets",packet,answer.length,answer)
    const header=bytes("HRWRR001",q(0,packet.length),40)
    call(547,"fields",bytes("SVCMD001",q(name.length,0,3),48,name),64,bytes(header,packet))
  }
  // A second layout made entirely of synthetic, single-byte labels.
  const arbitrary=bytes("HSDCMD01",q(4,2,1,6,99,0,0),"tile",1,q(1),"p",1,q(1),"q",1,q(1),"r",1)
  call(546,"synthetic",arbitrary,88,bytes("HSCMLY01",q(88,64,2,1,6,99,0,77,87,97)))


  for (const [idx,name] of names.entries()) {
    const active={ActiveState:"active",LoadState:"loaded",MainPID:"42",SubState:"running"}
    const a=bytes("MainPID=42\nLoadState=loaded\nActiveState=active\nSubState=running\n")
    const b=bytes("LoadState=not-found\n")
    const detail=idx?'line "2"':"a\nbα"
    const err=bytes(detail)
    const raw=idx?bytes(q(0,0,b.length,0,0,0,a.length,err.length),name,b,a,err):
                  bytes(q(0,0,a.length,err.length,0,0,b.length,0),name,a,err,b)
    const scopes=["system","user"]
    const observations=scopes.map((scope,j)=>({
      exit_code:0,observation_complete:true,properties:j===idx?active:{LoadState:"not-found"},
      properties_truncated:[],scope,stderr:j===idx?detail:"",stderr_truncated:false
    }))
    const doc=bytes(JSON.stringify({exit_code:0,name,observations,properties:active,
                  properties_truncated:[],resolution:"unique",resolution_complete:true,
                  scope:scopes[idx],stderr:detail,stderr_truncated:false}))
    call(549,"render",bytes("SVCOBS01",q(name.length),raw),doc.length,doc)
  }
  for (const id of Object.keys(sizes).map(Number)) call(id,"short",bytes("bad"),BAD,nil,"reject")
  return calls
}
export {exercise}
