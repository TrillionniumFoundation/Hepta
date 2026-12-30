// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Structural use of the first read-only parameter. No evaluation of programs.
const words = s => s === "" ? [] : s.split(",")
const args = s => words(s).map(pair => pair.split(":"))
const check = (ok,why) => { if (!ok) throw new Error(why) }

export function uses(source) {
  const lines = source.trimEnd().split("\n")
  const version = lines.shift().match(/^hia-asm\.v1 hepta\.hia\.program\.(v[0-9]+) [A-Za-z0-9_]+$/)?.[1]
  check(version,"dialect")
  const funcs = new Map()
  let fn=null, block=null, nblocks=0
  for (const line of lines) {
    if (line.startsWith("fn ")) {
      const m = line.match(/^fn (\w+)\(([^)]*)\) -> \(([^)]*)\) .*entry\((\w+)\)$/)
      check(m && !fn && !funcs.has(m[1]) && !m[3].includes("buf"),"signature")
      fn={name:m[1],params:args(m[2]),entry:m[4],blocks:new Map()}
      funcs.set(fn.name,fn)
    } else if (line.startsWith("block ")) {
      const m = line.match(/^block (\w+)\(([^)]*)\)$/)
      check(m && fn && !fn.blocks.has(m[1]),"block")
      block={params:args(m[2]),lines:[]}
      fn.blocks.set(m[1],block)
      nblocks++
    } else if (line==="end") {
      check(fn && block,"end")
      fn=block=null
    } else {
      check(block && line.startsWith("  "),"line")
      block.lines.push(line.trim())
    }
  }
  const f=funcs.get("f0")
  check(!fn && f && f.params.map(a=>a[1]).join()==="readbuf,mutbuf,mutbuf","f0")
  const graph=new Map(), operations=new Map()
  const node=(name,id,v)=>name+"/"+id+"/"+v
  // In these modules a readbuf can be forwarded by a branch or call, but
  // functions do not return buffers. Unknown operations cause a hard stop.
  for (const fn of funcs.values()) {
    check(JSON.stringify(fn.params)===JSON.stringify(fn.blocks.get(fn.entry)?.params),"entry signature")
    for (const [id,bb] of fn.blocks) {
      const buffers=new Set(bb.params.filter(([,t])=>t==="readbuf").map(([v])=>v))
      const from=v=>node(fn.name,id,v)
      const forward=(name,next,list)=>{
        const target=funcs.get(name)?.blocks.get(next)
        check(target && list.length===target.params.length,"edge arity")
        list.forEach((v,i)=>{
          if (!buffers.has(v)) return
          const [to,type]=target.params[i]
          check(type==="readbuf","read-only parameter")
          const key=from(v)
          if (!graph.has(key)) graph.set(key,new Set())
          graph.get(key).add(node(name,next,to))
        })
      }
      for (const line of bb.lines) {
        if (/^(branch |jump )/.test(line)) {
          const edges=[...line.matchAll(/(\w+)\(([^()]*)\)/g)]
          check(edges.length===(line.startsWith("branch ")?2:1),"edge count")
          for (const [,dest,list] of edges) forward(fn.name,dest,words(list))
          continue
        }
        if (line.startsWith("ret(")) continue
        const m=line.match(/^(\S+) = ([\w.]+)\(([^()]*)\)(?: (\{.*\}))?$/)
        check(m,"operation")
        const [,dst,op,actual,attr]=m
        const provided=words(actual)
        if (op==="call") {
          const callee=funcs.get(JSON.parse(attr).function)
          check(callee,"call target")
          forward(callee.name,callee.entry,provided)
        } else for (const [i,v] of provided.entries()) {
          if (!buffers.has(v)) continue
          const length=op==="buffer.len" && i===0
          const load=/^buffer\.load(?:\.u(?:16|32|64)\.le)?$/.test(op) && i===0
          const copy=op==="buffer.copy_range" && i===1
          if (op==="loan.end") continue
          check(length || load || copy,"readbuf uses "+op)
          const key=from(v)
          if (!operations.has(key)) operations.set(key,new Set())
          operations.get(key).add(op)
        }
        if (dst.endsWith(":readbuf")) {
          check(op==="borrow.read","derived view")
          buffers.add(dst.split(":")[0])
        }
      }
    }
  }
  const reachable=new Set([node("f0",f.entry,f.params[0][0])]), found=new Set()
  for (const key of reachable) {
    for (const dest of graph.get(key)??[]) reachable.add(dest)
    for (const op of operations.get(key)??[]) found.add(op)
  }
  const reads=[...found].sort()
  const usage=reads.some(s=>s!=="buffer.len")?"bytes":reads.length?"length":"none"
  return {version,functions:funcs.size,blocks:nblocks,usage,reads}
}
