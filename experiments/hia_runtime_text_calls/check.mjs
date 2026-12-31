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
const entries = local("../hia_runtime_input_scope/paths.jsonl")
if (sha(entries)!=="5d4788f510095baea27bca54e2992a3f0edb47356a05e0860043b381927d748b" ||
    sha(read(core))!=="c93b2ba9d00f496b515ecff105ab191ccb7d6a0b71ac5228b0dba69853f03224")
  throw new Error("unexpected scope or interpreter")
const paths = new Map(entries.trimEnd().split("\n").map(line=>{
  const item=JSON.parse(line)
  return [item.index,item]
}))
const getSource = i => {
  const entry = paths.get(i)
  const text = read(join(runtime,entry.path))
  if (sha(text)!==entry.source) throw new Error("source mismatch at "+i)
  return text
}
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const records = exercise(getSource,threeBufferProgram,sha)
const body = JSON.stringify(records)+"\n"
if (sha(body)!=="27ad3e7aaefe200d5f89b09bcdbdef76f1bc492914ecc58205dd9ac65fdc9017" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({calls:records.length,sha256:sha(body)}))
