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
const solved = p => bytes("HRSOLR02",q(0,0,0,0,0,0,p.length),32,p)
const solve = (p,base) => bytes("HRSOLQ02",q(2,p.length,base.length,0,0,0),p,base)
const MORE = 0xfffffff0, RESIZE = 0xffffffcd, VIEW = 0xffffffe0

function shape(i,name,word) {
  const path = bytes(name), b = bytes(word), view = i===608
  let tag, raw, body
  if (i===264) {
    tag = "HBAWGQ02"
    raw = bytes(JSON.stringify({edits:[{old_str:"red",new_str:word}],path:name}))
    const inner = bytes("HBPRR002",q(0,path.length,raw.length,0,0,0,0),path,raw)
    body = bytes("HBAPRR01",q(0,1,path.length,1,inner.length),80,path,inner)
  } else if (i===346) {
    tag = "HEXWGQ02"
    raw = bytes(JSON.stringify({path:name,destination:"extract"}))
    const stub = bytes("HIAEP002",q(0,0,0))
    body = bytes("HEXPRR01",q(0,1,path.length,0,7,32,0,32),56,path,"extract",stub,stub)
  } else if (i===592) {
    tag = "HTEWGQ02"
    raw = bytes(JSON.stringify({command:"create",file_text:word,path:name}))
    body = bytes("HTEPRR02",q(0,1,path.length,1,b.length),80,path,b)
  } else if (i===598) {
    tag = "HTPWGQ02"
    raw = bytes(JSON.stringify({path:name,text:word,expected_sha256:"absent"}))
    body = bytes("HTPPRR01",q(0,1,path.length,b.length,6),80,path,b,"absent")
  } else if (view) {
    tag = "HVGWCQ02"
    raw = bytes(JSON.stringify({path:name}))
    body = bytes("HVPRR002",q(0,0,path.length),64,path)
  } else throw Error("route")
  const frame = bytes(tag,view?q(raw.length,0,0,0):q(1,raw.length,0,0,0),raw)
  return {path,b,frame,body,raw,view}
}

export function exercise(getSource, threeBufferProgram, sha) {
  const calls = [], tools = new Map()
  function start(index,prefix) {
    if (!tools.has(index)) tools.set(index,threeBufferProgram(getSource(index),"offline"))
    const run = tools.get(index)
    let state = zero(index===604 ? 2097152 : 32768), packet, out, request, serial = 0, role, pos, room, tick = 0
    const call = (name,input,recipe) => {
      packet = input
      const label = prefix+"-"+(++tick)+"-"+name
      const r = run(input,zero(1024),state,3000000)
      const n = r.result
      const kind = n===MORE || n===VIEW ? "handoff" : n>=0xffff0000 ? "reject" :
                   name==="result" ? "positive" : "control"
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
  function test(i,j,name,word) {
    const {frame,body,b,path,raw,view} = shape(i,name,word)
    const root = bytes("paper"), target = bytes(root,"/",path), dest = bytes(root,"/extract")
    const key = i+"-"+j+"-"+name
    const gate = start(i,key)
    need(gate.call("gate",frame,{raw:hex(frame)})===MORE,key)
    function request(who,tag,expected,answer,status,next=MORE,from=0) {
      const x = who.get()
      need(same(x.out,zero(1024)) && same(x.request,expected),
           key+" "+tag+" request "+hex(x.request)+" expected "+hex(expected))
      const got = who.reply(tag,answer,status,from)
      need(got===next,key+" "+tag+" status "+got)
    }
    const probe = (...args) => request(gate,...args)
    const next = (...args) => request(child,...args)
    const parser = ({264:"HBPRQ002",346:"HEXPRQ01",592:"HTEPRQ02",
                     598:"HTPPRQ01",608:"HVPRQ002"})[i]
    const lookup = p => bytes("HRLPCQ02",q(1,p.length),p)
    const cfg = bytes("HRCFGQ01",q(7,0)), found = bytes("HLPCR002",24)
    probe("parser",bytes(parser,q(raw.length,0),raw),body,view?96:128)
    if (!view) probe("begin",bytes("HFSFEQ02",q(1,0,0)),bytes("HFSFER02",q(0,71,0,23,0)),48)
    probe("scope",bytes("HRSCPQ02",16),bytes("HRSCPR02",24),32)
    probe("root",bytes("HRSWQ002",q(2,0,0)),bytes("HRSWR002",q(1,0,root.length),root),32)
    probe("config",cfg,config(q(1)),40)
    probe("source",solve(path,root),solved(target),96)
    probe("primary",lookup(target),found,32)
    if (i===346) {
      probe("destination",solve(bytes("extract"),root),solved(dest),96)
      probe("secondary",lookup(dest),found,32)
    }
    if (view) probe("source-again",solve(path,root),solved(target),96)
    const args = gate.get().request
    const callTag = ({264:"HBECQ001",346:"HEXCLQ01",592:"HTECQ002",598:"HTPCLQ01"})[i]
    const childFrame = view ? bytes("HVCLQ001",q(0,path.length,target.length,0,0,0,0),path,target) :
                              bytes(callTag,q(1,body.length,root.length,0,0),body,root)
    need(same(args,childFrame),key+" nested request")
    const child = start(j,key)
    const tag = ({264:"HBECLI01",346:"HEXCLI01",592:"HTECLI02",598:"HTPCLI01",608:"HVCLI002"})[i]
    const init = bytes(tag,view?q(0):q(5,7,0))
    const replyTag = view ? "HVCLINR1" : tag.replace("CLI","CLR")
    need(child.call("init",init,{raw:hex(init)})===32 &&
         same(child.get().out,bytes(replyTag,view?q(0,0,0):q(5,7,0),992)),"init")
    const n = child.call("child",args,{source:i})
    need(n===(view?VIEW:MORE),"nested request")
    const result = config(b), lock = bytes("HRLKKEY1",q(1,target.length),40,target)
    const locked = bytes("HRLKY001",q(1,target.length,0),target)
    if (view) {
      viewSteps(child,target,b,lock,locked)
    } else {
      next("lease",bytes("HRSCQ001",q(1,0,0,10,7,16,0,5,7)),
           bytes("HRSCR001",q(17,1,1,0,5,9,0)),64)
      if (i===598) next("config",cfg,config(q(1)),40)
      next("source",solve(path,root),solved(target),96)
      if (i===264 || i===592) {
        const input = i===264 ? body.slice(128+path.length) : b
        const data = bytes(i===264?"HBBSPQ01":"HLCSPQ01",q(1,1,target.length,input.length,3,0,0),
                           target,input)
        next("bytes",data,bytes(i===264?"HBBSPR01":"HLCSPR01",q(1,0,b.length),b))
      } else if (i===346) {
        next("destination",solve(bytes("extract"),root),solved(dest),96)
        const a = solved(target), z = solved(dest)
        next("extract",bytes("HEXBDQ01",q(1,1,a.length,z.length,body.length,17,1,0,0),a,z,body),
             result,32)
      } else {
        next("primary",lookup(target),found,32)
        const total = target.length+b.length+6
        next("text",bytes("HTPBQ001",q(1,0,1,target.length,b.length,6,total),target,b,"absent"),
             bytes("HTPBS001",q(0,0,0,0,0,0,b.length),b),64)
        next("key",lock,locked)
        const cache = bytes("HVCACH01",q(3,1,target.length,0,0),target)
        next("cache",bytes("HRSCQ001",q(9,17,1,0,0,cache.length,0),cache),
             bytes("HRSCR001",q(17,1,1,5,5,9,32),"HVCAR001",24),96)
      }
      next("collect",bytes("HRSCQ001",q(4,17,1,0,0,0,0)),
           bytes("HRSCR001",q(17,1,1,4,5,9,32),"HRCXR001",q(1,0,0)),96)
      next("result",bytes("HRSCQ001",q(7,17,1,0,0,0,0)),bytes("HRSCR001",q(17,1,0,0,0,0,0)),64,32)
    }
    const actual = child.get().out
    need(same(actual,bytes(result,1024-result.length)),key+" child result")
    probe(view?"result":"nested",childFrame,actual.slice(0,result.length),32,view?32:MORE,j)
    if (!view) probe("result",bytes("HFSFEQ02",q(2,71,0)),bytes("HFSFER02",q(1,0,0,0,0)),48,32)
    need(same(gate.get().out,actual),key+" gate propagation")
  }
  function viewSteps(child,target,b,lock,locked) {
    let seq = 0
    function perform(name,desc,answer,status,result=false) {
      const {state,packet,out} = child.get()
      const [kind,owner,off,len,cap,hint=0,mode=0] = desc
      const expected = bytes("HVCLFX01",q(++seq,1,kind,owner,off,len,cap),32,q(hint,mode,0,0))
      need(same(expected,state.slice(512,640)) && same(out,zero(1024)),"view descriptor "+name)
      const dst = kind===2 ? cap : 2048
      state.set(q(seq,1,status,answer.length),576)
      state.set(answer,dst)
      const n = child.call(name,packet,{view:hex(answer),status})
      need(n===(result?32:VIEW),name+" view status "+n)
    }
    function exchange(name,owner,expected,response,hint=0) {
      const {state} = child.get(), off = u(state,552)
      need(off>=8192 && same(state.slice(off,off+expected.length),expected),"view request "+name)
      perform(name,[1,owner,off,expected.length,1024,hint],response,response.length)
    }
    for (const [step,hint] of [1,2,1,3,4,5].entries()) {
      const mode = step===5 ? 2 : 1
      const data = bytes("HVRDQ001",q(mode,0,target.length,0,0,0,0),target)
      exchange("metadata-"+step,step===5?3:1,data,
               bytes("HVRDR001",q(3,mode,0,0,33188,b.length,0,mode===2?b.length:0,0)),hint)
    }
    const copy = (name,owner,off,value,hint=0,mode=0) => {
      const dst = u(child.get().state,568)
      need(dst>=8192 && dst+value.length<=child.get().state.length,"view copy")
      perform(name,[2,owner,off,value.length,dst,hint,mode],value,0)
    }
    copy("content",3,0,b,3,1)
    exchange("key",5,lock,locked)
    copy("key-body",5,32,locked.slice(32))
    const render = mode => bytes("HVIEW001",q(mode,0,0,0,0,b.length,0,0,b.length,0,0),b)
    exchange("layout",9,render(1),bytes("HVIEWR01",120))
    const answer = bytes("HVIEWR01",q(0,b.length),80,q(b.length),16,b)
    exchange("render",9,render(2),answer)
    copy("text",9,128,answer.slice(128))
    const {state} = child.get(), pos = u(state,560)
    need(pos>=8192 && same(state.slice(pos,pos+b.length),b),"pending view content")
    perform("result",[3,0,0,pos,b.length,6],zero(0),0,true)
  }
  for (const [i,j] of [[264,261],[346,344],[592,591],[598,217],[598,597],[608,604]]) {
    test(i,j,"story.txt","green")
    test(i,j,"page-02.md","青柠与墨")
    const tag = ({264:"HBECLI01",346:"HEXCLI01",592:"HTECLI02",598:"HTPCLI01",608:"HVCLI002"})[i]
    const init = bytes(tag,j===604?q(0):q(5,7,0))
    const {frame} = shape(i,"note.txt","gold")
    for (const [index,input] of [[i,frame],[j,init]]) {
      const z = start(index,"negative-"+j)
      const short = input.slice(0,-1)
      need(z.call("short",short,{raw:hex(short)})===0xffffffff && same(z.get().out,zero(1024)),
           "truncated frame")
    }
  }
  return calls
}
