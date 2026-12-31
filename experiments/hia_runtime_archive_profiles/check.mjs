// Optional replay with a separately pinned interpreter. No native execution.
import {readFileSync} from "node:fs"
import {join} from "node:path"
import {createHash} from "node:crypto"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"

const read = file => readFileSync(file,"utf8")
const sha = value => createHash("sha256").update(value).digest("hex")
const [runtime,core] = process.argv.slice(2)
const local = path => read(new URL(path,import.meta.url))
const entries = local("../hia_runtime_corpus/sources.jsonl")
if (sha(entries)!=="d547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b" ||
    sha(read(core))!=="3eff87f6c2408c62288b70d1e5c6121c185b06406cfc9e7f81483042eeb59706")
  throw new Error("unexpected scope or interpreter")
const paths = entries.trimEnd().split("\n").map(row=>JSON.parse(row))
const getSource = i => {
  const entry = paths[i]
  const text = read(join(runtime,entry[0]))
  if (sha(text)!==entry[1]) throw new Error("source mismatch at "+i)
  return text
}
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const records = exercise(getSource,threeBufferProgram,sha)
function compact(calls) {
  const pool=[], table=new Map()
  const intern = text => {
    if (!table.has(text)) { table.set(text,pool.length); pool.push(text) }
    return table.get(text)
  }
  const records=calls.map(c=>{
    const row={...c}
    for (const field of ["after","data"]) row[field]=c[field].map(([pos,data])=>[pos,intern(data)])
    return row
  })
  return {pool,records}
}
const body = JSON.stringify(compact(records))+"\n"
if (sha(body)!=="476fbdc6772e4241dea64b18e2b69f9398e84e9c0a4e1b40bcc4c2448ef4e5d1" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({calls:records.length,sha256:sha(body)}))
