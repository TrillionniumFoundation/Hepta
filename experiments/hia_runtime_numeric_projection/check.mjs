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
    sha(read(core))!=="f634a83a25e3790bf766217dbce962dee948bd7564b1bbf345f43c8a91cdd06d")
  throw new Error("unexpected scope or interpreter")
const paths = entries.trimEnd().split("\n").map(row=>JSON.parse(row))
const getSource = i => {
  const entry = paths[i]
  const text = read(join(runtime,entry[0]))
  if (sha(text)!==entry[1]) throw new Error("source mismatch at "+i)
  return text
}
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const {frames,records,seeds}=exercise(getSource,threeBufferProgram,sha)
const body=JSON.stringify({seeds,frames,records})+"\n"
const again=JSON.stringify(exercise(getSource,threeBufferProgram,sha))+"\n"
if (body!==again || sha(body)!=="73d9449c864dde4c769cd36ceb97a1438a6d51fd5521134197b0d0a754c7da6d" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({rounds:2,calls_per_round:records.length,sha256:sha(body),native:false}))
