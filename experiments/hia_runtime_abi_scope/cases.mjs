// Fixed, offline examples. No callback or action is ever dispatched.
const requireThat = (test, note) => { if (!test) throw new Error(note) }
const q = (...words) => {
  const out = new Uint8Array(8*words.length)
  words.forEach((v,i) => new DataView(out.buffer).setBigUint64(i*8,BigInt(v),true))
  return out
}
const ascii = s => Uint8Array.from(s,c => c.charCodeAt(0))

export function exercise(getSource, threeBufferProgram, sha) {
  const records = []
  for (const i of [79,89,111,114,143,145,150,152,391,405,406,435,436,438,442]) {
    const run = threeBufferProgram(getSource(i), "state")
    const width = i===391 ? 32768 : [79,89,111,143,152,435].includes(i) ? 524288 : 131072
    let state, out
    function call(label, denied, resume, patches, want) {
      if (!resume) { state = new Uint8Array(width); out = new Uint8Array(128) }
      for (const [offset,data] of patches) state.set(data,offset)
      const response = run(new Uint8Array(),out,state,3000000)
      const {result,steps,entries,output,scratch} = response
      requireThat(result === want, [i,label,result,want])
      records.push({index:i,case:label,denied,capacity:[128,width],status:result,
        steps:steps+entries,initial:sha(state),initial_output:sha(out),state:sha(scratch),output:sha(output)})
      state = scratch
      out = output
    }
    if ([79,89,143,152].includes(i)) {
      call("config-captured",false,false,[[0,q(11)],[304,q(12)],[1112,q(768,0,20480)]],1)
      call("close-failure",true,true,[[8,q(-9)]],0)
    } else if ([111,435].includes(i)) {
      for (const k of [0,1]) {
        const extra = k ? [[33024,q(35000,64)],[35000,ascii("d".repeat(64))]] : []
        call("body"+k,false,false,[[0,q(12,0)],...extra],3)
        call("finalize"+k,false,true,[[8,q(0)]],3)
        call("wrong-length"+k,true,true,[[8,q(31)]],0)
      }
    } else if ([114,436].includes(i)) {
      call("await-status",false,false,[[2360,q(2)]],6)
      for (const k of [1,3]) call("missing-proof-"+k,true,false,[[1904,q(k)]],6)
    } else if ([145,438].includes(i)) {
      call("audit-confirmed",false,false,[[0,q(6)],[2016,q(0)]],6)
      for (const k of [4294967265,4294967266,0])
        call("admission-error-"+k,true,false,[[0,q(3,k)],[264,q(10)]],6)
      call("oversize",true,false,[[0,q(1,524289)],[264,q(10)]],6)
    } else if ([150,442].includes(i)) {
      const length = '{"id":1,"jsonrpc":"2.0","result":{}}\n'.length
      call("encoded",false,false,[[0,q(1,length)]],6)
      call("too-long",true,false,[[0,q(1,8389121)]],0)
    } else if ([405,406].includes(i)) {
      call("root",false,false,[[32976,q(50000,8)],[50000,ascii("/fixture")]],1)
      for (const [label,n] of [["segment",23],["missing",-2],["already-created",-17],
                               ["release-parent",24],["stat",0]]) call(label,false,true,[[8,q(n)]],1)
      call("wrong-type",true,true,[[8,q(0)],[9232,q(1,(1000n<<32n)+0o100600n)]],0)
    } else {
      requireThat(i===391,"namespace")
      const seed = [[0,ascii("HJAUW001")],[8,q(100,4)],[960,q(27)]]
      call("serial",true,false,[...seed,[320,q(3)]],0xfffffff9)
      call("begin",false,false,[...seed,[320,q(4)]],0xfffffff0)
      call("handle",false,true,[[320,q(5,87,0)]],0xfffffff0)
      call("retry",false,true,[[320,q(6,0,4)]],0xfffffff0)
      call("next",false,true,[[320,q(7,0,11)]],0xfffffff0)
    }
  }
  return records
}

// The two fixed wide exports are straight-line operations on u32/u64/bool.
// Only replay the archived zero, one and increasing synthetic vectors.
export function wide(source) {
  const results = []
  for (const fn of source.split("\nfn ").slice(1)) {
    const [head,entry,...lines] = fn.slice(0,fn.indexOf("\nend")).split("\n")
    const [,name,formals] = head.match(/^(\w+)\((.*)\) -> \(u32\) effects\(\) entry\(entry\)$/)
    requireThat(entry==="block entry("+formals+")",name)
    const names = formals.split(",").map(x=>x.match(/^(\w+):u32$/)[1])
    const values = []
    for (let j=0;j<3;j++) {
      const env = new Map(names.map((arg,k)=>[arg,BigInt(j===2 ? k : j)]))
      for (const line of lines.slice(0,-1)) {
        const [,dst,ty,op,actual,literal] = line.match(
          /^  (v\d+):(u32|u64|bool) = ([a-z.0-9]+)\(([^)]*)\)(?: \{"value":(\d+)\}| \{"mode":"wrap"\})?$/)
        const [x,y,z] = (actual ? actual.split(",") : []).map(a=>{
          requireThat(env.has(a),a)
          return env.get(a)
        })
        const answer = {
          "const":()=>BigInt(literal), "compare.eq":()=>x===y, "compare.ne":()=>x!==y,
          "compare.lt":()=>x<y, "compare.gt":()=>x>y, "compare.ge":()=>x>=y, "compare.le":()=>x<=y,
          "bit.and":()=>x&y, "bit.or":()=>x|y, "bool.not":()=>!x,
          "bool.and":()=>x&&y, "bool.or":()=>x||y, "select":()=>x?y:z,
          "int.cast":()=>x, "int.mul.wrap":()=>x*y, "int.add.wrap":()=>x+y
        }[op]()
        requireThat(!env.has(dst) && (ty==="bool" ? typeof answer==="boolean" : typeof answer==="bigint"),dst)
        env.set(dst,ty==="bool" ? answer : BigInt.asUintN(Number(ty.slice(1)),answer))
      }
      values.push(Number(env.get(lines.at(-1).match(/^  ret\((v\d+)\)$/)[1])))
    }
    results.push({name,arity:names.length,values})
  }
  return results
}
