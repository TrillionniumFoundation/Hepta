// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Offline source accounting only. No code from the inventory is executed.
import {uses} from "./uses.mjs"

const pins = {
  "hia_runtime_corpus/sources.jsonl": "d547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b",
  "hia_runtime_entries/paths.jsonl": "6c1ae05e952817c0d81b43931a9ff13400b64e560da94bf10cb63cba067f2983",
  "hia_runtime_memory_packing/remaining.jsonl": "9c16c664dbde5dea208dcde253f6c1a65985db65735f019389c7e68a57ac12c2"
}
function check(ok,why) { if (!ok) throw new Error(why) }

export function references(read,sha) {
  const [all,abi,remaining] = Object.entries(pins).map(([name,pin])=>{
    const data=read(name)
    check(sha(data)===pin,"snapshot "+name)
    return data.trimEnd().split("\n").map(line=>JSON.parse(line))
  })
  check(all.length===791 && abi.length===791 && remaining.length===336,"inventory sizes")
  const seen=new Set(), first=new Map()
  const items=remaining.map(({index,path,group})=>{
    const [name,source,route]=all[index], item=abi[index]
    check(name===path && item.index===index && item.path===path && !seen.has(index),"identifier")
    seen.add(index)
    if (!first.has(source)) first.set(source,index)
    if (item.form==="flat") {
      check(JSON.stringify(item.abi)===JSON.stringify({f0:["readbuf","mutbuf","mutbuf","u32"]}),"ABI")
    } else check((index===1 && item.form==="scalar") || (index===11 && item.form==="wide"),"special ABI")
    return {index,path,source,first:first.get(source),group,form:item.form,route}
  })
  check(all.every(([,hash],i)=>seen.has(i) || !first.has(hash)),"content also present outside gap")
  return items
}

// These are evidence requirements, not a claim about which system calls execute.
function nextEvidence(row) {
  const {index,path,usage}=row
  if (row.form==="scalar") return "nullary"
  if (row.form==="wide") return "wide-abi"
  if (index===615) return "empty-object"
  if (index===328 || index===623) return "empty-input"
  if (index===529 || index===535) return "memory-projection"
  if ([324,325,327,330,331,622].includes(index)) return "fixed-payload"
  if (path.startsWith("hia/tests/")) return "test-reference"
  if (usage==="none") return "state-contract"
  // Family names select work for later host-contract review. Some isolated
  // formatting helpers inside those families can still be tested as pure data.
  const family = /(?:^|[\/_-])(?:process|processes|host|network|ssh|shell|filesystem|directory|workdir|inode|upload|file|publication|execution|worker|service|gateway|io|caller|bootstrap|capture|master)(?:[\/_.-]|$)/
  return family.test(path) ? "host-family" : "unclassified"
}

function counts(rows,field) {
  const values=[...new Set(rows.map(r=>r[field]))].sort()
  return Object.fromEntries(values.map(k=>{
    const slice=rows.filter(r=>r[field]===k)
    return [k,{paths:slice.length,sources:new Set(slice.map(r=>r.source)).size}]
  }))
}

export function categorize(items,inspect) {
  const result=items.map(item=>{
    const details=item.form==="flat" ? inspect(item) : {usage:"non-buffer"}
    const row={...item,...details}
    row.evidence=nextEvidence(row)
    row.origin=row.path.startsWith("hia/tests/")?"tests":
      row.path.includes("/public_hia_service_upstream/")?"upstream":
      row.path.includes("/public_hia_service_current/")?"current":
      row.path.startsWith("experiments/")?"experiment":"other"
    return row
  })
  const distinct=new Set(result.map(r=>r.source))
  const copies=result.filter(r=>r.index!==r.first)
  const cross=Array.from(distinct).filter(s=>new Set(
    result.filter(r=>r.source===s).map(r=>r.evidence)
  ).size>1)
  const crossTab={}
  for (const group of Object.keys(counts(result,"group")))
    crossTab[group]=counts(result.filter(r=>r.group===group),"usage")
  const summary={
    schema:"hia.runtime.input-scope.v1",
    hepta:"bd83e57e522d5717e22e8b2bd2aded9208f0caaa",
    runtime:"27536d056f1e61517b6e3a02358461c034c149f6",
    pins,paths:result.length,sources:distinct.size,duplicates:copies.length,
    original:counts(result,"group"),readbuf:counts(result,"usage"),
    evidence:counts(result,"evidence"),origin:counts(result,"origin"),
    crossTab,sourcesInMultipleEvidenceClasses:cross.length,
    noBytePath:result.filter(r=>["none","length"].includes(r.usage)).length,
    nativePathCredit:0
  }
  return {result,summary}
}

export function scan(read,source,sha) {
  const items=references(read,sha), parsed=new Map()
  for (const {index,path,form,source:pin} of items) {
    const body=source(path)
    check(sha(body)===pin,"Runtime source "+index)
    if (form==="flat") parsed.set(index,uses(body))
  }
  return categorize(items,({index})=>parsed.get(index))
}
