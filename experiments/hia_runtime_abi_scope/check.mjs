// Optional replay with a separately pinned interpreter. No native execution.
import {readFileSync} from "node:fs"
import {join} from "node:path"
import {createHash} from "node:crypto"
import {pathToFileURL} from "node:url"
import {exercise,wide} from "./cases.mjs"

const read = file => readFileSync(file,"utf8")
const sha = value => createHash("sha256").update(value).digest("hex")
const [runtime,core] = process.argv.slice(2)
const local = path => read(new URL(path,import.meta.url))
const entries = local("../hia_runtime_input_scope/paths.jsonl")
if (sha(entries)!=="5d4788f510095baea27bca54e2992a3f0edb47356a05e0860043b381927d748b" ||
    sha(read(core))!=="5b1192b74fc004669aea87564174e6f2ad9c50d46e1016027ea588ce9ae363fe")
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
const body = JSON.stringify({wide:wide(getSource(11)),records})+"\n"
if (sha(body)!=="f8971332592a2754d279c2675a798c4cc8468b7cd844ae4e8082f97dbfb17ac8" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({state:records.length,wide:6,sha256:sha(body)}))
