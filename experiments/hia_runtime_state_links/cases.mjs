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
const MORE = 0xfffffff0, RESIZE = 0xffffffcd, VIEW = 0xffffffe0


// The portable interpreter keeps initially zero scratch in pages. Only runs
// containing data need be serialized. The Linux verifier compares every byte.
function spans(memory) {
  const parts = memory.pages ? [...memory.pages].sort(([a],[b])=>a-b) : [[0,memory]]
  const out = []
  for (const [page,data] of parts) {
    for (let pos=0; pos<data.length; ) {
      if (!data[pos]) { pos++; continue }
      const at = pos
      let last = pos++
      while (pos<data.length && pos-last<=8) {
        if (data[pos]) last=pos
        pos++
      }
      out.push([4096*page+at,hex(data.subarray(at,last+1))])
    }
  }
  return out
}

const leaseBytes = 16785920
const layout = {
  352:[1024,1053696], 354:[96,4096], 356:[96,4096],
  508:[64,leaseBytes], 509:[1024,4096], 516:[128,leaseBytes],
  521:[65600,131072], 545:[8192,131072], 550:[256,32768],
  552:[256,4096], 603:[1024,2048], 618:[512,65536], 619:[256,1054720],
  620:[512,131072], 621:[512,131072], 785:[265,16777216],
}

export function exercise(getSource, threeBufferProgram, sha) {
  const calls = [], tools = new Map(), live = new Map()
  const read = (i,pos,n) => live.get(i).state.subarray(pos,pos+n)
  const at = (i,pos) => u(read(i,pos,8))
  const request = (i,p,n,expected) => {
    const offset = at(i,p), count = at(i,n)
    need(count===expected.length && same(read(i,offset,count),expected),i+" request: "+hex(read(i,offset,count)))
    return [i,offset,count]
  }
  const start = (i) => live.delete(i)
  function call(i,title,packet,status,expect=null,write=[],role="control") {
    const label = String(calls.length+1).padStart(3,"0")+"-"+title
    const [cap,work] = layout[i]
    if (!tools.has(i)) tools.set(i,threeBufferProgram(getSource(i),"offline"))
    const last = live.get(i)
    let state = last ? last.state : work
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
    if (status===MORE || status===VIEW) role="handoff"
    else if (status>=0xffff0000) role="reject"
    calls.push({index:i,label,role,recipe:r,size:[packet.length,cap,work],packet:sha(packet),
                result:status,output:sha(out),data:spans(out),after:spans(result.scratch),
                steps:result.steps,entries:result.entries})
    live.set(i,{packet,out,state:result.scratch,status})
  }

  // Opaque labels are formatted, inserted and looked up in memory.
  for (const [name,book,slot] of [["paper","sample",7],["纸","笔",12]]) {
    for (const i of [352,354,356]) start(i)
    const a=bytes(name), b=bytes(book), key=bytes(book+":"+slot+name)
    const requestKey = bytes("HRLKKEY1",q(2,a.length,b.length,slot,0,0,0),a,b)
    const inserted = bytes("HRFLKR01",q(1,0,1,1,1,2,0))
    call(356,"open",bytes("HRFLOCK1",56),64,bytes("HRFLKR01",56))
    call(354,"begin",bytes("HRLKSRV1",q(1,0,2,a.length,b.length,slot,0),a,b),MORE)
    const resume = (i,n) => [[120,q(n,n,1)],[at(354,104),i,n]]
    call(352,"label",request(354,88,96,requestKey),32+key.length,
         bytes("HRLKY001",q(2,key.length,0),key),[],"positive")
    call(354,"lookup",null,MORE,null,resume(352,32+key.length))
    const acquire = bytes("HRFLOCK1",q(1,0,key.length,0,0,0,0),key)
    call(356,"insert",request(354,88,96,acquire),64,inserted,[],"positive")
    call(354,"linked",null,64,inserted,resume(356,64),"positive")
  }

  // A scope obtains a lease, adds two text items, reads the ordered
  // sequence, drops its reference, then releases the original lease.
  const d=leaseBytes-256
  const channel = (i,dest,body) => {
    need(at(i,d+16)===dest,"destination")
    return request(i,d+32,d+40,body)
  }
  function pass(i,j,n) {
    need(at(i,d+64)>=n && live.get(j).status===n,"lease capacity")
    return [[d+80,q(n,at(i,d+8),1,0)],[at(i,d+56),j,n]]
  }
  const lease = (op,slot,epoch,child=0) => bytes("HRCLQ001",q(op,slot,epoch,child,0,0,0))
  const lr = (ref,n,open) => bytes("HRCLR001",q(1,ref,n,open,0,0,0))
  const sr = bytes("HRSCR001",q(1,1,1,0,1,2,0))
  const scope = (op,b=zero(0)) => bytes("HRSCQ001",q(op,1,1,0,0,b.length,0),b)
  const ctx = (op,b=zero(0)) => bytes("HRCXQ001",q(op,b.length,0),b)
  function child(i,body,response) {
    call(i,"linked",channel(516,i===508?7:10,body),response.length,response,[],
         i===508?"positive":"dependency")
    return pass(516,i,response.length)
  }
  function cache(op) {
    call(603,"cache",channel(508,1,bytes("HVCACH01",q(op),32)),32,bytes("HVCAR001",24),[],"dependency")
    return pass(508,603,32)
  }
  call(508,"lease-begin",lease(1,0,0,1),VIEW)
  call(508,"lease-granted",null,64,lr(1,1,1),cache(0))
  call(516,"scope-begin",bytes("HRSCQ001",q(1,0,0,10,7,16,0,1,1)),VIEW)
  call(516,"hold",null,VIEW,null,child(508,lease(2,1,1),lr(2,2,1)))
  const ack=bytes("HRCXR001",24)
  call(516,"prepare",null,VIEW,null,child(509,ctx(1),ack))
  call(516,"attach",null,64,sr,child(509,ctx(2,q(2)),ack))
  for (const word of ["green","next"]) {
    call(516,"add",scope(3,bytes(word)),VIEW)
    call(516,"added",null,64,sr,child(509,ctx(4,bytes(word)),ack))
  }
  call(516,"get-items",scope(4),VIEW)
  const items=bytes("HRCXR001",q(1,2,25,5),"green",q(4),"next")
  call(516,"ordered",null,121,bytes("HRSCR001",q(1,1,1,4,1,2,57),items),
       child(509,ctx(5),items),"positive")
  call(516,"close",scope(7),VIEW)
  call(516,"release",null,VIEW,null,child(509,ctx(8),ack))
  call(516,"closed",null,64,bytes("HRSCR001",q(1,1),40),child(508,lease(3,1,2),lr(2,1,1)))
  call(508,"drop",lease(3,1,1),VIEW)
  call(508,"empty",null,64,lr(1,0,0),cache(10))

  // Serialize one text and an advisory as raw, quoted, or structured JSON.
  for (const [kind,word,detail] of [[0,"green","amber"],[1,"中文","line\n2"],[2,'a"b',"好了"]]) {
    start(521)
    const text = word+"\n\n⚠️ "+detail+"\n"
    const rendered = bytes([text,JSON.stringify(text),JSON.stringify({
      content:[{type:"text",text}],isError:false
    })][kind])
    for (let op=1; op<=11; op++) {
      const b=bytes(op===2 ? word : op===5 ? detail : "")
      const frame=bytes("HRPQ0001",q(op,op===1?0:1,op===10?1:0,op===1?kind:0,
                                    op===10?rendered.length:0,b.length,0),b)
      if (op===9) call(521,"render-"+kind,frame,64+rendered.length,
                       bytes("HRPR0001",q(0,1,3,1,0,0,2),rendered),[],"positive")
      else call(521,"step-"+op,frame,64)
    }
  }

  // No actual storage. The synthetic resolver and metadata replies below
  // describe two directory labels, and no path leaves this test.
  const query = (i,target,expected) => {
    need(at(i,272)===target,"unexpected child")
    return request(i,288,296,expected)
  }
  function resume(i,n,answer,status,reply=null,role="control") {
    const serial=at(i,264)
    const data = Array.isArray(answer) ? null : answer
    const count = data ? data.length : answer[1]
    const input = read(i,at(i,288),at(i,296))
    if (count>at(i,312)) {
      call(i,"grow",null,MORE,null,[[320,q(serial,RESIZE,0,0,count,0)]])
      need(at(i,264)===serial && at(i,280)===1 && same(input,read(i,at(i,288),at(i,296))),"retry")
    }
    need(count<=at(i,312),"capacity")
    const pos=at(i,304)
    call(i,"resume",null,status,reply,[[320,q(serial,n,0,0,count,0)],
        data ? [pos,data] : [pos,...answer]],role)
  }
  const sw = (op,path=zero(0)) => bytes("HRSWQ002",q(op,path.length,0),path)
  const blank = bytes("HRSWR002",24), fresh=bytes("HRSWR002",q(2,1,0))
  const readback = p => bytes("HRSWR002",q(1,0,p.length),p)
  const paper=bytes("paper"), session=bytes("HRSCPR02",24)
  const path="/paper", p=bytes(path)
  const json=bytes(JSON.stringify({session:{workdir:path}}))
  const named = (tag,op) => bytes(tag,q(op,p.length),p)
  call(552,"init",sw(1,paper),32,blank)
  call(550,"context",bytes("HRSCPQ02",q(1,json.length),json),MORE)
  call(552,"status",query(550,1,sw(5)),32,fresh)
  resume(550,32,[552,32],MORE)
  call(545,"validate",query(550,2,bytes("HJSVS002",q(1,json.length),json)),32,
       bytes("HJSVR002",q(0,json.length,0),json),[],"dependency")
  resume(550,32,[545,32+json.length],MORE)
  query(550,3,named("HRLPCQ02",1))
  resume(550,32,bytes("HLPCR002",24),MORE)
  query(550,4,named("HRCANQ02",3))
  resume(550,40,bytes("HRCANR02",q(2,0,1,0)),MORE)
  call(552,"set",query(550,1,sw(3,p)),32,blank,[],"positive")
  resume(550,32,[552,32],32,session,"positive")
  call(552,"changed",sw(2),32,readback(p))
  call(552,"restore",sw(4),32,blank)
  call(552,"restored",sw(2),32,readback(paper))

  for (const i of [550,552]) start(i)
  const input=bytes(JSON.stringify({path}))
  call(552,"initial",sw(1,paper),32,blank)
  call(618,"set",bytes("HWDGWQ02",q(input.length,0,0,0),input),MORE)
  call(620,"parse",query(618,0,bytes("HWDPRQ02",q(input.length,0),input)),32,
       bytes("HWDPRR02",q(0,32+p.length,0,1,0,p.length,0),p),[],"dependency")
  resume(618,32,[620,64+p.length],MORE)
  call(550,"context",query(618,1,bytes("HRSCPQ02",16)),MORE)
  call(552,"status",query(550,1,sw(5)),32,fresh)
  resume(550,32,[552,32],32,session)
  resume(618,32,[550,32],MORE)
  call(552,"old",query(618,2,sw(2)),32,readback(paper))
  resume(618,32,[552,32+paper.length],MORE)
  query(618,3,bytes("HRCFGQ01",q(7,0)))
  resume(618,40,config(q(1)),MORE)
  const resolve = () => {
    query(618,4,bytes("HRSOLQ02",q(2,p.length,paper.length,0,0,0),p,paper))
    resume(618,96,bytes("HRSOLR02",q(0,0,0,0,0,0,p.length),32,p),MORE)
  }
  resolve()
  query(618,5,named("HRLPCQ02",1))
  resume(618,32,bytes("HLPCR002",24),MORE)
  resolve()
  call(619,"metadata",query(618,6,bytes("HWDIOQ02",q(1,p.length,0,0,0,0,0),p)),MORE)
  need(at(619,528)===2,"metadata query")
  request(619,536,544,p)
  call(619,"synthetic-label",null,MORE,null,[[568,q(0,22,0,0,0,1,0)]])
  need(at(619,528)===14,"metadata format")
  request(619,536,544,p)
  call(619,"synthetic-directory",null,64,bytes("HWDIOR02",q(0,0,0,p.length,0,1,2),p),
       [[568,q(0,0,1,2,16384,1,0)]],"positive")
  resume(618,64,[619,64+p.length],MORE)
  call(619,"ack",query(618,6,bytes("HWDIOQ02",q(2,0,1,0,0,0,0))),64,
       bytes("HWDIOR02",q(3,0,0,0,0,1,2)))
  resume(618,64,[619,64],MORE)
  call(552,"change",query(618,2,sw(3,p)),32,blank)
  resume(618,32,[552,32],MORE)
  const rendered=bytes(JSON.stringify({action:"set",
      message:"Working directory changed from paper to "+path, previous_directory:"paper",
      success:true, working_directory:path}))
  const render=bytes("HWDJRQ02",q(2,paper.length,p.length,0,0,0,0),paper,p)
  call(621,"format",query(618,7,render),32,bytes("HWDJRR02",q(0,rendered.length,0),rendered),[],"dependency")
  resume(618,32,[621,32+rendered.length],32,config(rendered),"positive")
  call(552,"read-after-set",sw(2),32,readback(p))

  // Only a test-transport echo. No production message passes through it.
  for (const msg of ["lime","青柠"]) {
    start(785)
    const marker=16777216-256, body=bytes(msg)
    const raw=bytes("HRTESTE1",body)
    const frame=bytes(hex(raw))
    call(785,"disabled",frame,0,zero(0))
    call(785,"echo",frame,VIEW,null,[[marker+120,q(1)]])
    request(785,marker+32,marker+40,raw)
    const reply=bytes(body.length.toString(16).padStart(8,"0")+":"+hex(body))
    call(785,"test-only",null,reply.length,reply,
         [[marker+80,q(body.length,at(785,marker+8),1,0)],[at(785,marker+56),body]],"positive")
  }

  for (const i of [352,354,356,508,516,521,550,552,618,619,785]) {
    start(i)
    if (i===785) call(i,"inactive",bytes("bad"),0,zero(0))
    call(i,"bad-frame",bytes("bad"),i===521?0xfffffffe:0xffffffff,zero(0),
         i===785?[[16777216-136,q(1)]]:[])
  }
  return calls
}
