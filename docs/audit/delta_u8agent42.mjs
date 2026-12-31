// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Compare two pinned snapshots and verify the content of every changed blob.
import {execFileSync} from "node:child_process"
import {createHash} from "node:crypto"
import {readFileSync} from "node:fs"
const [h,r,...rest]=process.argv.slice(2)
if (!h || !r || rest.length) throw Error("node delta_u8agent42.mjs HEPTA RUNTIME")
const local=path=>readFileSync(new URL(path,import.meta.url),"utf8")
const previous=JSON.parse(local("delta_core37.json"))
const recorded=local("delta_u8agent42.json")
const revisions={"Hepta":"c3495a10569a161b2c7d37e79a94969a45b72bbe","hepta-runtime":"901e9cd72e20bf23f95d82478f2a378b84ed5dbe"}
const sha=data=>createHash("sha256").update(data).digest("hex")
const byPath=(a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0

function scan(root,name) {
  const git=(...args)=>execFileSync("git",["-C",root,...args],{maxBuffer:32*1024*1024})
  function files(tree) {
    const items=git("ls-tree","-r","-l","-z",tree).toString("utf8").split("\0")
    if (items.pop()!=="") throw Error("unterminated inventory")
    return items.map(line=>{
      const cut=line.indexOf("\t"), path=line.slice(cut+1)
      const [mode,kind,id,size]=line.slice(0,cut).trim().split(/\s+/)
      if (cut<1 || kind!=="blob" || !/^[0-9]+$/.test(size)) throw Error("unexpected entry")
      return [path,id,Number(size),mode]
    }).sort(byPath)
  }
  const base=previous[name], commit=revisions[name]
  const resolve=id=>git("rev-parse",id+"^{tree}").toString().trim()
  if (resolve(base.commit)!==base.tree) throw Error("base")
  const tree=resolve(commit),before=files(base.tree),after=files(tree)
  const bytes=rows=>rows.reduce((n,row)=>n+row[2],0)
  const prev=new Map(before.map(t=>[t[0],t]))
  const now=new Map(after.map(t=>[t[0],t]))
  if (before.length!==base.files || bytes(before)!==base.bytes ||
      before.some(([key])=>!now.has(key))) throw Error("unexpected base or removal")
  const delta=after.filter(t=>JSON.stringify(t)!==JSON.stringify(prev.get(t[0])))
  const changed=delta.map(t=>t[0]).filter(k=>prev.has(k))
  const extensions={}
  for (const ext of [".hepta",".hepta.inc",".py",".mjs",".rs",".lean"]) {
    const rows=after.filter(t=>t[0].endsWith(ext))
    extensions[ext]=[rows.length,new Set(rows.map(t=>t[1])).size,delta.filter(t=>t[0].endsWith(ext)).length]
  }
  let parsed=0
  const entries=delta.map(([path,id,n,mode])=>{
    const content=git("cat-file","blob",id)
    const blob=createHash("sha1").update("blob "+n+"\0").update(content).digest("hex")
    if (blob!==id || n!==content.length) throw Error("object mismatch "+path)
    const text=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(content)
    if (text.includes("\0")) throw Error("unexpected binary")
    if (path.endsWith(".json")) { JSON.parse(text); parsed++ }
    if (path.endsWith(".jsonl")) {
      for (const line of text.trimEnd().split("\n")) { JSON.parse(line); parsed++ }
    }
    return [path,mode,id,n,sha(content)]
  })
  return {base:base.commit,commit,tree,files:after.length,bytes:bytes(after),
    distinct_blobs:new Set(after.map(t=>t[1])).size,extensions,
    added:after.length-before.length,changed,read_paths:delta.length,read_bytes:bytes(delta),
    json_values:parsed,read_sha256:sha(JSON.stringify(entries)),tree_inventory_sha256:sha(JSON.stringify(after))}
}

const result=JSON.stringify({Hepta:scan(h,"Hepta"),"hepta-runtime":scan(r,"hepta-runtime")},null,2)+"\n"
if (result!==recorded) throw Error("delta differs")
process.stdout.write(result)
