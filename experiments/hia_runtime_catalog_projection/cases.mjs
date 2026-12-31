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



const sizes={
  200:[128,32768],296:[4096,65536],298:[4096,65536],
  376:[128,32768],377:[128,32768],448:[128,32768]
}
const examples=[
  {name:"A",target:"fixture.invalid",base:"/tile",os:"linux",enabled:true},
  {name:"cell-blue",target:"other.invalid",base:"/blue_dir",os:"macos",enabled:true},
  {name:"B",target:"dry.invalid",base:"/dry",os:"linux",enabled:false}
]
function source({name,target,base,os,enabled}) {
  const host={execution_mode:"operator",ssh_target:target,remote_state_dir:base,
              allow_execute:enabled,platform:os}
  const data=JSON.stringify({state_dir:"/tile",controller_workspace_roots:[],hosts:{[name]:host}})
  return bytes("HRCFGJ01",q(2,100,5,data.length),"/tile",data)
}

function arena({name,target,base,os,enabled},count) {
  const out=zero(4096)
  let cursor=128
  const reserve=n=>{const p=cursor;cursor+=8*Math.ceil(n/8);return p}
  const string=s=>{const p=reserve(s.length);out.set(bytes(s),p);return p}
  const record=(kind,next=0,child=0,n=0,pointer=0,len=0,key=0,keyLen=0)=>
      q(kind,next,child,n,pointer,len,key,keyLen)
  string("/tile")
  const root=reserve(64), fields=reserve(6*64), path=string("/tile")
  const key=string(name), host=reserve(64), cells=reserve(count*64)
  const dest=string(target), dir=string(base)
  out.set(bytes("HRCFGA01",q(cursor,root,100)),0)
  out.set(record(100,0,fields,6),root)
  const rootKinds=[6,206,300,302,303,0]
  rootKinds.forEach((type,j)=>{
    const extra=j===0?[0,0,path,5]:j===2?[host,1]:[]
    const pos=fields+j*64
    out.set(record(type,j===5?0:pos+64,...extra),pos)
  })
  out.set(record(101,0,cells,count,0,0,key,name.length),host)
  const kinds=[0,0,11,1,10,1,2,2,2,2,2,201,201,201,201,201,201,201,301,0]
  for(let j=0;j<count;j++){
    const pos=cells+j*64
    const value=j===2?1:j===4?Number(os==="macos"):j===6?Number(enabled):0
    const span=j===3?[dest,target.length]:j===5?[dir,base.length]:[]
    out.set(record(kinds[j],j+1<count?pos+64:0,0,value,...span),pos)
  }
  return out.slice(0,cursor)
}

function exercise(getSource,threeBufferProgram,sha) {
  const tools=new Map(), calls=[]
  function call(i,title,packet,status,expect,role="positive",child=null) {
    const label=String(calls.length+1).padStart(3,"0")+"-"+title
    if (!tools.has(i)) tools.set(i,threeBufferProgram(getSource(i),"offline"))
    const [cap,work]=sizes[i]
    const recipe={reset:true,raw:hex(packet),write:[]}
    if (child) {
      const [id,data]=child
      const offset=packet.length-data.length
      need(offset>0&&same(packet.slice(offset),data),"typed suffix")
      recipe.raw=hex(packet.slice(0,offset))
      recipe.child=id
    }
    const result=tools.get(i)(packet,zero(cap),zero(work),3000000), out=result.output
    need(result.result===status,label+" result "+result.result)
    need(same(out,bytes(expect,cap-expect.length)),label+" output")
    calls.push({index:i,label,role,recipe,size:[packet.length,cap,work],packet:sha(packet),
                result:status,output:sha(out),data:spans(out),after:spans(result.scratch),
                steps:result.steps,entries:result.entries})
    return [label,out.slice(0,expect.length)]
  }
  const nil=zero(0)

  const wrap=(data,code=0)=>bytes("HRCFGM01",q(code,0,data.length),data)
  const nested=(name,view)=>{
    const envelope=wrap(bytes("HRCFGI01",q(3,view.length),view))
    return bytes("HPCFQ001",q(name.length,envelope.length,0),name,envelope)
  }
  for (const item of examples) {
    const {name,target,base,os,enabled}=item
    const input=source(item)
    const catalogs=new Map()
    for (const [id,count] of [[296,19],[298,20]]) {
      const expected=arena(item,count)
      const actual=call(id,"build-"+count,input,expected.length,expected,"dependency")
      catalogs.set(count,actual)
    }
    for (const [i,count] of [[200,20],[376,19],[377,20],[448,20]]) {
      const child=catalogs.get(count), frame=nested(name,child[1])
      const summary=bytes("PJBOP001",q(1,0,0,name.length,target.length,base.length,1),name,target,base)
      const profile=wrap(bytes("HPCFI001",q(os==="macos"?1:0,target.length),target))
      const answer=i===200?summary:enabled?profile:wrap(bytes("operator process inspection is disabled"),1)
      call(i,"catalog-"+name,frame,answer.length,answer,enabled?"positive":"control",child)
      if (name==="A") {
        const alt=catalogs.get(count===19?20:19), other=nested(name,alt[1])
        call(i,"different-layout",other,0xffffffff,nil,"reject",alt)
      }
    }
  }
  return calls
}
export {exercise}
