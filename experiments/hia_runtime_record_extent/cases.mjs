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



function exercise(getSource,threeBufferProgram,sha) {
  const n=4194368, w=4198400, MORE=0xfffffff0
  const exec=threeBufferProgram(getSource(467),"offline")
  const calls=[], blank=zero(n), empty=sha(blank), none=zero(0)
  let state
  // A fixed data script. No callback, external descriptor or actual I/O.
  function call(title,raw,writes,result,expected,pending=null) {
    const label=String(calls.length+1).padStart(3,"0")+"-"+title
    if (!writes) state=zero(w)
    const recipe={reset:!writes,raw:hex(raw),write:[]}
    for (const [pos,data] of writes??[]) {
      need(0<=pos&&pos+data.length<=w,label+" patch")
      state.set(data,pos)
      recipe.write.push([pos,hex(data)])
    }
    const r=exec(raw,blank,state,3000000)
    state=r.scratch
    need(r.result===result && r.output.length===n && state.length===w,label+" shape")
    if (pending) {
      const request=bytes("PJIOA001",q(...pending))
      for (const pos of [256,384])
        need(same(state.slice(pos,pos+64),request),label+" record")
    }
    need(same(r.output.slice(0,expected.length),expected),label+" data")
    const data=spans(r.output)
    need(!data.length || data.at(-1)[0]+data.at(-1)[1].length/2<=expected.length,label+" padding")
    const role=result===MORE?"handoff":result===64?"positive":"reject"
    calls.push({index:467,label,role,recipe,size:[raw.length,n,w],packet:sha(raw),result,
                output:data.length?sha(r.output):empty,data,after:spans(state),steps:r.steps,entries:r.entries})
  }
  for (const [letter,text,k] of [["a",'{"n":45,"m":6}',7],["b",JSON.stringify({n:7,letters:"z".repeat(2100)}),1912]]) {
    const payload=bytes(text), length=payload.length
    const raw=bytes("PJIOQ001",q(1,64),40,letter.repeat(64))
    const meta=bytes(q(4,33,1,22n*2n**32n+33152n,7,0,length,4096,1,2,3,4,5,6,7,0,0,0,22,0))
    const offset=2184
    const data=(step,t)=>[step,4,0,offset+t,4194305-t,0,4194305-t]
    const patch=(seq,count,...extra)=>[[320,q(seq,count,0)],...extra]
    call("begin",raw,null,MORE,none,[1,1,0,512,64,2112,160])
    call("head",raw,patch(1,0,[512,meta]),MORE,none,[2,2,0,2112,64,657408,0])
    call("index",raw,patch(2,1),MORE,none,[3,3,0,672,160,0,160])
    call("shape",raw,patch(3,0,[672,meta]),MORE,none,data(4,0))
    call("part",raw,patch(4,k,[offset,payload.slice(0,k)]),MORE,none,data(5,k))
    call("last",raw,patch(5,length-k,[offset+k,payload.slice(k)]),MORE,none,data(6,length))
    call("end",raw,patch(6,0),MORE,none,[7,3,0,832,160,0,160])
    call("check",raw,patch(7,0,[832,meta]),MORE,none,[8,1,0,992,64,2112,160])
    call("match",raw,patch(8,0,[992,meta]),MORE,none,[9,5,0,0,0,0,0])
    call("done",raw,patch(9,0),64,bytes("PJIOR001",q(0,0,0,length,0,0,0),payload))
  }
  call("length",bytes("PJIOQ001",q(1,63),40,"c".repeat(64)),null,0xffffffff,none)
  return calls
}
export {exercise}
