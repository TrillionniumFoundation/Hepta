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

const layout = {
  309:[4096,268435456], 472:[4096,65536], 487:[4096,65536],
  489:[4096,524288], 502:[8192,4194304], 504:[512,4194304],
  506:[512,4194304], 517:[8192,1048576], 518:[512,4194304],
  615:[8192,131072], 616:[4096,524288],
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

  // Encode a typed configuration object with one root and no host records.
  // The offsets follow hia_runtime_fields/samples.py.
  function typed(title,root) {
    const a=bytes(title), b=bytes(root)
    const align = n => Math.ceil(n/8)*8
    const offset=576+align(a.length), total=offset+64+align(b.length)
    const image=zero(total)
    image.set(bytes("HRCFGA01",q(total,128,100)))
    image.set(q(100,0,192,6),128)
    for (const [j,code] of [6,206,300,302,303].entries())
      image.set(q(code,256+64*j),192+64*j)
    image.set(q(576,a.length),224)
    image.set(q(offset,1),272)
    image.set(a,576)
    image.set(q(6,0,0,0,offset+64,b.length),offset)
    image.set(b,offset+64)
    return image
  }
  function profiles(j) {
    const profile=["green","蓝色"][j], host="label-"+j
    const a=bytes(profile), b=bytes(host)
    const fields=[4096+j,2,60,35+j,1,9]
    const listing=bytes("HWPFL001",q(1,0,0,112+a.length+b.length,a.length,b.length,
                                     0,0,0,0,...fields,0),a,b)
    const doc=bytes(JSON.stringify({authority:"isolated_experiment_only",profiles:[{
      client_transport:"native_rust",host,legacy_max_active_sessions:1,max_active_sessions:null,
      max_cpu_threads:2,max_lifetime_seconds:60,max_memory_bytes:4096+j,max_request_ms:35+j,
      max_requests_per_session:9,native_client_sha256:"",profile,providers:[],
      worker_package_sha256:"",worker_sha256:""
    }]}))
    return [listing,doc]
  }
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
  for (let j=0; j<2; j++) {
    const image=typed(j?"/蓝":"/green","/tiles")
    for (const i of [472,487]) {
      const helper=i===472?489:616
      for (const id of [i,helper,615]) start(id)
      const tag=i===472 ? "HRPGQ00" : "HWPGQ00"
      call(i,"profiles",bytes(tag+(2+j),q(1,2,0,0,0),"{}"),MORE)
      call(615,"empty-parameters",query(i,0,bytes("HWPPQ001",q(2,1),"{}")),256,
           bytes("HWPPR001",q(0,1),232),[],"dependency")
      resume(i,256,[615,256],MORE)
      query(i,1,bytes("HRCFGQ01",q(i===472?16:14,0)))
      const [data,doc]=i===472 ? [
        bytes("HRCFGI01",q(3,image.length),image),
        bytes(JSON.stringify({profiles:[],rea_full_parity:false}))
      ] : profiles(j)
      resume(i,32+data.length,config(data),MORE)
      const expected=config(doc)
      call(helper,"value",query(i,2,data),expected.length,expected,[],"dependency")
      resume(i,expected.length,[helper,expected.length],32,expected,"positive")
    }
  }

  // All descriptors below are in-memory message fields. No callback is
  // dispatched. The 64-byte label is opaque and supplied on both sides.
  const label="abcd".repeat(16)
  const more = (i,op,arg,table=null) => {
    need(live.get(i).status===MORE && at(i,272)===op && at(i,280)===arg,
         i+" operation "+op+" / "+arg)
    if (table) need(same(read(i,288,8*table.length),q(...table)),i+" geometry")
  }
  const answer = (i,n,status=MORE,data=null,patch=[],role="control") =>
    call(i,"return-"+at(i,272),null,status,data,[[320,q(at(i,264),n,0,0)],...patch],role)
  function link(i,j,n,status=MORE,data=null,role="control") {
    need(live.get(j).status===n && at(i,312)>=n,"child size")
    answer(i,n,status,data,[[at(i,304),j,n]],role)
  }
  const directory = n => bytes(q(11,n,1,16832),120)
  const store=(op,serial=0,body=zero(0)) => bytes("HRASQ001",q(op,0,serial,body.length,0),body)
  const sr = (...values) => bytes("HRASR001",q(0,0,...values),40-8*values.length)
  const root = bytes("request-results-v2")
  const archive = bytes("archive")
  const anchorTag=bytes("HRAMQ001",q(1,0))
  const refTag=bytes("HRAMQ001",q(2,0))
  const refQ=bytes("HRAPQ001",q(2,64),label)
  const refR=bytes("HRAPR001",q(0,0,2,0,0))
  function object(i,tag,arg,msg) {
    more(i,tag,arg)
    return request(i,288,296,msg)
  }
  function metadata(parent,op,raw,typed) {
    const anchor=op===1
    start(502)
    start(517)
    call(502,"metadata",object(parent,anchor?100:102,0,anchor?anchorTag:refTag),MORE)
    more(502,2,1)
    request(502,288,296,bytes(anchor?".request-results-v2-anchor.json":".request-results-v2.json"))
    answer(502,1)
    const info=bytes(q(1,2,1,33152,0,0,raw.length),96)
    const describe = () => {
      more(502,1,1,[8192,152,0,0])
      answer(502,0,MORE,null,[[8192,info]])
    }
    describe()
    if (anchor) describe()
    const cap=anchor?98305:1025
    more(502,3,1,[65536,cap,0,0])
    answer(502,raw.length,MORE,null,[[65536,raw]])
    more(502,3,1,[65536+raw.length,cap-raw.length,0,0])
    answer(502,0)
    if (anchor) {
      describe()
      object(502,101,0,bytes("HRCODEC1",q(2,0),raw))
      answer(502,64,MORE,null,[[at(502,304),bytes(label)]])
    }
    const parse=bytes("HRSTQ001",q(op+1,raw.length),raw)
    call(517,"parse",object(502,100,0,parse),typed.length,typed,[],"dependency")
    link(502,517,typed.length)
    more(502,9,1,[0,0,0,0])
    const response=bytes("HRAMR001",q(0,0,op,1,typed.length,anchor?64:0,anchor?1:0),
                         anchor?label:"",typed)
    answer(502,0,response.length,response,[],"positive")
    return response.length
  }

  const points=Array.from({length:260},(_,j)=>({device:11,inode:101+j}))
  const payload=bytes(JSON.stringify({schema:2,root:points[0],legacy:points[1],store:points[2],
                                     archive:points[3],shards:points.slice(4)}))
  const ref=bytes(JSON.stringify({schema:2,anchor_sha256:label}))
  const pairs=points.map(x=>q(x.device,x.inode))
  const table=bytes("HRSTJ001",q(2,0,2,0,0,0,256),...pairs.slice(0,4),128,...pairs.slice(4))
  const pointer=bytes("HRSTJ001",q(3,0,2,0,0,0,0,256,64),176,label)
  call(506,"enter-store",store(1),MORE)
  link(506,502,metadata(506,1,payload,table))
  object(506,2,2,root)
  answer(506,2)
  object(506,2,3,archive)
  answer(506,3)
  const inspect = (arg,n,status=MORE,data=null,role="control") => {
    more(506,3,arg,[8192,152,0,0])
    answer(506,0,status,data,[[8192,directory(n)]],role)
  }
  for (const j of [0,1,1,2,2,3,3]) inspect(j,101+j)
  call(504,"reference",object(506,101,1,refQ),MORE)
  link(504,502,metadata(504,2,ref,pointer),48,refR,"positive")
  link(506,504,48)
  more(506,6,2)
  answer(506,0,64,sr(1,1,0,11,104),[],"positive")
  // "ab" selects shard 0xab. Its ordinal follows four ordinary records.
  call(506,"item",store(2,1,bytes(label)),MORE)
  object(506,2,4,bytes("ab"))
  answer(506,4)
  inspect(4,276)
  inspect(4,276,64,sr(1,1,1,11,101+4+0xab),"positive")
  for (const [op,arg,out] of [[4,4,sr(1,1)],[5,3,sr()]]) {
    call(506,"release",store(op,1),MORE)
    more(506,6,arg)
    answer(506,0,64,out)
  }

  for (const [name,index] of [["paper",7],["水",13]]) {
    start(518)
    const p=bytes("/"+name)
    call(518,"begin",bytes("HRSDQ001",q(1,0,0,p.length,0),p),MORE)
    object(518,1,1,bytes("/"))
    answer(518,1)
    object(518,2,2,bytes(name))
    answer(518,2)
    more(518,6,1)
    answer(518,0)
    more(518,3,2,[8192,152,0,0])
    answer(518,0,MORE,null,[[8192,directory(index)]])
    more(518,7,2)
    answer(518,3,64,bytes("HRSDR001",q(0,0,1,11,index,0,0)),[],"positive")
    call(518,"close",bytes("HRSDQ001",q(4,0,1,0,0)),MORE)
    more(518,6,3)
    answer(518,0,64,bytes("HRSDR001",56))
  }
  for (const i of [472,487,502,504,506,518]) {
    start(i)
    call(i,"bad-frame",bytes("bad"),0xffffffff,zero(0))
  }
  // Project synthetic typed records. This operation only emits a JSON
  // summary. Labels and empty host maps are never used as configuration.
  const image=typed("/green","/tiles")
  const summary=bytes(JSON.stringify({hosts:[]},null,2))
  const diag=bytes("runtime config must declare at least one host")
  call(309,"summary",bytes("HRCFGV01",q(2,image.length),image),32+summary.length,
       bytes("HRCFGR01",q(0,0,summary.length),summary),[],"positive")
  call(309,"diagnostic",bytes("HRCFGV01",q(1,image.length),image),32+diag.length,
       bytes("HRCFGR01",q(1,2,diag.length),diag))
  call(309,"bad-frame",bytes("bad"),0xffffffff,zero(0))

  return calls
}
