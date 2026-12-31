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
const MORE = 0xfffffff0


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
  179:[256,128], 180:[80,256], 181:[128,512], 188:[128,16384],
  197:[1280,4259840], 206:[128,512], 209:[128,16384], 213:[1280,4259840],
  214:[288,66048], 215:[320,448], 488:[320,448], 615:[384,66048], 672:[128,256]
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
    need(at(i,264)===seq && length<=at(i,312),"extent")
    return [[320,q(seq,code,0,0,length,0)]]
  }
  function reply(i,seq,frame,status=frame.length,child=null,end=null,finish=32) {
    const patches=fill(i,seq,status,frame.length)
    const pos=at(i,304)
    if (child!==null) {
      const r=live.get(child)
      need(r.status===status && same(r.out.slice(0,frame.length),frame),"child result")
      patches.push([pos,child,frame.length])
    } else patches.push([pos,frame])
    call(i,"return-"+seq,null,end?finish:MORE,end??zero(0),patches,end?"positive":"handoff")
  }


  // All text is synthetic. No I/O, no resource lookup and no command runner.
  for (const [flow,bind,outer,k,H,J,n] of [
    [197,181,188,2,"A","B",45],
    [213,206,209,4,"Oh","Bee",1024]
  ]) {
    const h=bytes(H), j=bytes(J), area=bytes("tile"), crumb=bytes("x")
    const raw=bytes(JSON.stringify({host:H,job_id:J})), info=bytes("{}")
    const parsed=bytes("PJOPR001",q(0,k,1,0,0,16384,h.length,j.length,0,0,0,0,k===4?10:0),144,h,j)
    const hdr=bytes("PJRCR001",q(0,1,32768),480)
    const parts=[]
    for (let t=0, off=512; t<17; ++t) {
      const data=({2:j,3:h,4:crumb,6:bytes(area,"/jobs/",j),12:info})[t]??zero(0)
      hdr.set(q(off,data.length),96+16*t)
      off+=data.length
      parts.push(data)
    }
    const table=bytes(hdr,...parts)
    table.set(q(table.length-512),56)
    const extra=bytes("PJBOP001",q(0,0,0,h.length,crumb.length,area.length,1),h,crumb,area)
    function combine(step,stage,tail) {
      const buf=bytes("PJBOQ001",q(parsed.length,stage>1?table.length:0,stage>2?extra.length:0),
                      parsed,stage>1?table:0,stage>2?extra:0)
      const want=bytes("PJBOR001",q(0,stage,tail.length,0,stage===5?10:0,0,0),tail)
      start(bind)
      call(bind,"part-"+stage,emitted(flow,step,2,buf),64,want,[],stage===5?"positive":"control")
      return want
    }
    const name=bytes(j,".json")
    const parent=bytes("PJOGQ001",q(k,0,raw.length,0),raw)
    call(flow,"begin",parent,MORE,zero(0))
    emitted(flow,1,0,bytes("HJSVS002",q(1,raw.length),raw))
    reply(flow,1,bytes("HJSVR002",q(0,raw.length,0),raw),32)
    start(214)
    call(214,"parse",emitted(flow,2,1,bytes("PJOPQ001",q(raw.length,k),raw)),256,parsed,[],"dependency")
    reply(flow,2,parsed,256,214)
    reply(flow,3,combine(3,1,name),64,bind)
    emitted(flow,4,3,bytes("HRCFGQ01",q(6,0)))
    reply(flow,4,config(bytes("/",area)))
    const label=bytes("/",area,"/jobs")
    emitted(flow,5,4,bytes("PJODQ001",q(1,label.length),40,label))
    reply(flow,5,config(zero(0)))
    const key=bytes(label,"/",name)
    emitted(flow,6,5,bytes("PJIOQ001",q(1,key.length),40,key))
    reply(flow,6,bytes("PJIOR001",q(0,0,0,info.length,0,0,0),info),64)
    emitted(flow,7,6,bytes("PJRCQ001",q(1,j.length,info.length),32,j,info))
    reply(flow,7,table,512)
    reply(flow,8,combine(8,2,h),64,bind)
    emitted(flow,9,3,bytes("HRCFGQ01",q(16,0)))
    const cfg=config(bytes("HRCFGI01",q(3,2),"[]"))
    reply(flow,9,cfg)
    emitted(flow,10,7,bytes("HPCFQ001",q(h.length,cfg.length,0),h,cfg))
    reply(flow,10,extra)
    const joined=combine(11,5,zero(0))
    const full=bytes("PJOGR001",q(0,k,64,parsed.length,table.length,extra.length,0),joined,parsed,table,extra)
    reply(flow,11,joined,64,bind,full,64)
    const next=bytes("PJOOQ001",q(k,0,full.length,0),full)
    call(outer,"outer",next,MORE,zero(0))
    emitted(outer,1,7,next)
    const data=bytes(JSON.stringify({n}))
    const wrapped=bytes("PJOOR001",q(0,0,data.length),data)
    reply(outer,1,wrapped,32,null,wrapped)
  }


  // Literal label concatenation and two state-table branches. The descriptor
  // fields are compared only as arrays. They are never sent to any service.
  for (const [name,n,value] of [["/A",45,0],["/Ab/",1024,2]]) {
    const note=bytes(JSON.stringify({n})+"\n"), a=bytes(name)
    const row=bytes("HPOAQ001",q(1,a.length,note.length),32,a,note)
    const label=bytes(name.replace(/\/$/,""),"/audit")
    const part=bytes("PJAUMQ01",q(1,0,label.length),32,label)
    const attr=bytes("PJAUMR01",q(value?1:0,value,0))
    start(179)
    call(179,"prefix",bytes("PJOAPQ01",q(0,row.length,0),32,row),32+part.length,
         bytes("PJOAPR01",q(0,part.length,0),part),[],"control")
    const written=bytes("HPOAQ002",q(1,a.length,note.length,value,1,0,0),a,note)
    start(179)
    call(179,"suffix",bytes("PJOAPQ01",q(1,row.length,32),32,row,attr),32+row.length,
         bytes("PJOAPR01",q(1,row.length,0),written),[],"positive")
    start(180)
    for (const step of [0,1,6]) {
      const req=bytes("PJOAWQ01",q(step,1,2,step===1?value:0,0,step?0:row.length,0),step?0:row)
      const ack=bytes("PJOAWR01",q(step?step===6&&value?6:0:1,0,0,0,
                      step&&!value?1:0,step===6?0:1,step?value?6:1:0,1,0))
      call(180,"note-"+step,req,80,ack,[],step===6&&!value?"positive":"control")
    }
  }


  // Two independently inventoried paths with identical original text.
  // Each operation is pure table arithmetic on a retained 448-byte array.
  const event=(tag,args)=>bytes(tag,q(...args),56-8*args.length)
  for (const [i,a,b] of [[215,100,104],[488,4294967311,4294967311]]) {
    const counters=zero(192)
    counters.set(bytes("HPTWS001"))
    const seq=[
      [[0,0,0,1],0,0,0,[[24,1],[120,192]]],
      [[1],0,1,1,[[8,1],[40,1],[120,320]]],
      [[1],0,2,1,[[8,2],[40,2],[120,448]]],
      [[2],0,1,2,[[32,1],[48,1]]],
      [[2],3,0,0,[]],
      [[3,1],0,1,3,[[56,1]]],
      [[4,1,a],0,1,4,[[64,1]]],
      [[5,1,b,5],0,1,5,[[32,0],[72,1]]],
      [[6,1],0,1,5,[[80,1]]],
      [[12],0,0,0,[]],
      [[11],0,0,0,[[16,1]]],
      [[1],1,0,0,[]]
    ]
    for (const [args,code,id,phase,changes] of seq) {
      const op=args[0]
      for (const [pos,count] of changes) counters.set(q(count),pos)
      const view=bytes("HPTWR001",q(320,code,op,id,phase,op===6?1:0,0,
                        phase>=4?a:0,phase===5?b:0,phase===5?5:0,0,
                        id?192+(id-1)*128:0,phase>=4?1:0,phase>=3?1:0,0),counters)
      call(i,"slot-"+op,event("HPTWQ001",args),320,view,[],code?"control":"positive")
    }
  }
  for (const startTime of [14n,18446744043709551615n,18446744043709551616n]) {
    start(672)
    const small=startTime===14n
    const last=18446744073709551615n
    for (const args of [[0],[1],[2,1],[3,1,startTime],[5,1,53,1],[6,1],[8,1],[9],[1],[10]]) {
      const op=args[0], stopped=op===1&&live.has(672)&&at(672,16)===1
      if (op===3 && startTime>last-30000000000n) {
        call(672,"deadline-range",event("HBPWRQ01",args),0xffffffff,zero(0))
        break
      }
      const t=stopped?9:op
      const phase=t>0&&t<=8?Math.min(4,t):0
      const result=bytes("HBPWRS01",q(128,stopped?2:0,op,phase?1:0,phase,
                          t===6||t===8?1:0,t>=1&&t<=3?1:0,
                          phase>=3?startTime:0,phase>=3?startTime+30000000000n:0,
                          phase===4?1:0,t===8?1:0,t>=1&&t<=3?1:0,
                          t>0&&t<8?1:0,t>=2?1:0,t>=5?1:0))
      call(672,"pool-"+op,event("HBPWRQ01",args),128,result,[],
           small&&!stopped||op===3?"positive":"control")
      if (op===3&&!small) break
    }
  }


  // A fieldless schema. The only successful text is the non-empty frame
  // containing the two canonical bytes "{}". Error text never earns credit.
  for (const data of ["{}",'{"n":45}']) {
    start(615)
    const phrase=data==="{}"?zero(0):bytes("unknown field `n`, there are no fields")
    call(615,"params",bytes("HWPPQ001",q(data.length,1),data),256,
         bytes("HWPPR001",q(phrase.length?1:0,1),48,q(phrase.length),176,phrase),
         [],phrase.length?"control":"positive")
  }
  for (const i of [179,180,181,188,197,206,209,213,215,488,615,672]) {
    start(i)
    call(i,"short",bytes("bad"),0xffffffff,zero(0))
  }
  return calls
}
export {exercise}
