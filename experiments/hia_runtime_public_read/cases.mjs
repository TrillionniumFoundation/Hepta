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

export function exercise(getSource, threeBufferProgram, sha) {
  const calls = [], tools = new Map()
  function start(index,prefix,output=1024,work=32768) {
    if (!tools.has(index)) tools.set(index,threeBufferProgram(getSource(index),"offline"))
    const run = tools.get(index)
    let state = zero(work), packet, out, request, serial = 0, role, pos, room, tick = 0
    const call = (name,input,recipe) => {
      packet = input
      const label = prefix+"-"+(++tick)+"-"+name
      const r = run(input,zero(output),state,3000000)
      const n = r.result
      const kind = n===MORE || n===VIEW ? "handoff" : n>=0xffff0000 ? "reject" :
                   name==="result" ? "positive" : recipe.source ? "dependency" : "control"
      out = r.output
      calls.push({index,label,role:kind,recipe,size:[input.length,out.length,state.length],
                  packet:sha(input),scratch:sha(state),result:n,
                  output:sha(out),state:sha(r.scratch),steps:r.steps,entries:r.entries})
      state = r.scratch
      if (n===MORE) {
        const s = u(state,264), r = u(state,272), retry = u(state,280)
        const base = u(state,288), len = u(state,296)
        const p = u(state,304), cap = u(state,312)
        need(base>=4096 && len>0 && base+len<=state.length && p>=4096 &&
             cap>0 && p+cap<=state.length && (p>=base+len || base>=p+cap),label+" layout")
        const msg = state.slice(base,base+len)
        if (recipe.grow) {
          need(s===serial && role===r && retry===1 && cap>room && same(msg,request),label+" retry")
        } else need(s===serial+1 && retry===0,label+" serial")
        request = msg; serial = s; role = r; room = cap; pos = p
      }
      return n
    }
    const reply = (name,data,status=data.length,link=0) => {
      if (data.length>room) {
        state.set(q(serial,RESIZE,0,0,data.length,0),320)
        need(call("grow-"+name,packet,{grow:data.length})===MORE && data.length<=room,"capacity")
      }
      state.set(q(serial,status,0,0,data.length,0),320)
      state.set(data,pos)
      return call(name,packet,link ? {from:link,status,length:data.length} : {data:hex(data),status})
    }
    return {call,reply,get:()=>({state,packet,out,request,serial,role,pos,room})}
  }
  function channel(index,label,frame) {
    const g = start(index,label)
    need(g.call("gateway",frame,{raw:hex(frame)})===MORE,"request")
    function reply(name,expected,response,status,helper=0,finish=false) {
      const x = g.get()
      const where = label+" "+name
      need(same(x.out,zero(1024)) && same(x.request,expected),
           where+" request "+hex(x.request)+" expected "+hex(expected))
      let body = response
      if (helper) {
        const h = start(helper,label+"-"+name,8192,131072)
        const n = h.call("reply",x.request,{source:index,length:response.length})
        body = h.get().out.slice(0,response.length)
        need(n===status && same(body,response),where+" helper "+helper+" "+n+" "+hex(body))
      }
      const got = g.reply(finish?"result":name,body,status,helper)
      need(got===(finish?32:MORE),where+" gateway "+got)
    }
    function result(expected) {
      need(same(g.get().out,bytes(expected,1024-expected.length)),label+" endpoint")
    }
    return {reply,result}
  }

  function read(index,variant) {
    const name = variant===1 ? "story.txt" : "chapter.txt"
    const host = variant===1 ? "book" : "notebook"
    const path = bytes(name), alias = bytes(host), root = bytes("paper"), memo = bytes("sample")
    const content = bytes("123green;amber!")
    const offset = variant===1 ? 3 : 9, limit = 5
    const raw = bytes(JSON.stringify({host,path:name,offset,limit}))
    const frame = bytes("HRDRQ002",q(1,raw.length,0,0,0),raw)
    const {reply,result} = channel(index,index+"-"+variant,frame)
    const params = bytes("HBPRR001",q(0,2,0,1536,0,offset,limit,0,0,0,alias.length,path.length),
                         152,alias,path)
    reply("params",bytes("HBPRQ001",q(raw.length,2),raw),params,256,279)
    const cfg = (code,tail) => bytes("HRCFGQ01",q(code,40+alias.length+tail.length,
                                          0,0,0,alias.length,tail.length),alias,tail)
    const first = cfg(9,path)
    const plan = (phase,answer) => bytes("HBPLQ001",q(phase,0,params.length,answer.length,0),params,answer)
    reply("plan",plan(0,zero(0)),bytes("HBPLR001",q(2,2,2,9,0,0,first.length),first),
          64+first.length,274)
    reply("root",first,config(root),32+root.length)
    const message = bytes(JSON.stringify({expected_version:null,limit,offset,op:"read",
                                           path:name,root:"paper"}))
    reply("bind",plan(2,config(root)),bytes("HBPLR001",q(3,2,0,2,0,0,message.length),message),
          64+message.length,274)
    reply("label",cfg(10,zero(0)),config(memo),32+memo.length)

    // The handoff remains in memory. Only a bounded slice of a fixed literal
    // is used to make the synthetic JSON payload. Never open any named object.
    const payload = bytes(JSON.stringify({text:String.fromCharCode(...content.slice(offset,offset+limit))}))
    const captured = bytes("HRSCAP01",q(0,0,0,0,payload.length,0),72,payload)
    reply("body",bytes("HRSSQ001",q(2,params.length,root.length,memo.length,message.length,0,0),
                        params,root,memo,message),captured,128)
    const projection = (phase,value) => bytes("HRTRQ001",q(phase,memo.length,captured.length,
                                               value.length,0,0,0),memo,captured,value)
    const envelope = (mode,data) => bytes("HRTRR001",q(mode,0,0,0,0,0,data.length),data)
    const span = bytes("HJSVS002",q(1,payload.length),payload)
    const normalized = bytes("HJSVR002",q(0,payload.length,0),payload)
    reply("project",projection(0,zero(0)),envelope(2,span),64,475)
    reply("json",span,normalized,32,545)
    reply("consume",projection(1,normalized),envelope(0,payload),64,475,true)
    result(config(payload))
  }
  function worker(index,ordinal,tool,args,replyValue) {
    const tag = "HHIQ"+String(ordinal).padStart(4,"0")
    const raw = bytes(JSON.stringify(args)), frame = bytes(tag,q(1,raw.length,0,0,0),raw)
    const {reply,result} = channel(index,index+"-"+ordinal,frame)
    const rpc = (method,values={}) => JSON.stringify({jsonrpc:"2.0",...values,method})
    const call = (id,method,params) => JSON.stringify({jsonrpc:"2.0",id,method,params})+"\n"
    const a = bytes(call(1,"initialize",{protocolVersion:"2025-11-25",capabilities:{},
                       clientInfo:{name:"hepta-runtime-hia-native",version:"1"}}),
                    rpc("notifications/initialized"),"\n")
    const b = bytes(call(2,"tools/call",{name:tool,arguments:args}))
    const c = bytes(JSON.stringify({jsonrpc:"2.0",method:"notifications/cancelled",
                       params:{requestId:2,reason:"Caller cancelled"}}),"\n")
    const request = bytes("HHIPQ002",q(1,a.length+b.length+c.length,a.length,a.length+b.length,
                          c.length,0,0),a,b,c)
    const init = {protocolVersion:"2025-11-25",capabilities:{},serverInfo:{name:"fixture",version:"1"}}
    const full = (id,result) => bytes(JSON.stringify({jsonrpc:"2.0",id,result}))
    const msg = {content:[{type:"text",text:replyValue}]}
    const first = full(1,init), second = full(2,msg), body = bytes(first,"\n",second,"\n")
    const synthetic = bytes("HHICP001",q(0,0,0,0,body.length,0,2),64,body)
    reply("envelope",request,synthetic,128)
    const suffix = obj => bytes(',"result":',JSON.stringify(obj),"}")
    const parsed = (id,s) => bytes("HHIRR001",q(id,s.length,0),s)
    reply("init",first,parsed(1,suffix(init)),32,447)
    reply("decode",second,parsed(2,suffix(msg)),32,447,true)
    const value = suffix(msg)
    result(bytes("HRCATR02",q(0,value.length,0),value))
  }

  // Identifiers here are purely synthetic. No resource is resolved or read.
  const catalog_sha256 = "1".repeat(64)
  for (const i of [433,446]) {
    worker(i,1,"hia_describe",{section:"manifest"},"manifest")
    worker(i,3,"hia_read",{catalog_sha256,artifact:{id:"sample",sha256:"2".repeat(64),
                             uri:"hia://example/sample"}},"说明")
  }
  worker(433,12,"hia_slot_status",{catalog_sha256,request_key:"demo/1",
                                  target_slot:"application/main"},"slot")
  for (const i of [455,474,485]) for (const v of [1,2]) read(i,v)
  for (const i of [433,446,455,474,485]) {
    const raw = bytes(i===446?"HHIQ0012":i===433?"HHIQ0013":"HRDRQ002",q(1,i===433 || i===446 ? 2 : 3,0,0,0),"{}")
    const gate = start(i,"negative-"+i)
    need(gate.call("bad",raw,{raw:hex(raw)})===0xffffffff &&
         same(gate.get().out,zero(1024)),"negative "+i)
  }
  return calls
}
