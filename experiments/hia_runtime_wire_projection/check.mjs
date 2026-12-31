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
    sha(read(core))!=="7875c7efad7a693b28e61b6003025f3e6822dc10e9292a50c93d340c7feb7148")
  throw new Error("unexpected scope or interpreter")
const paths = entries.trimEnd().split("\n").map(row=>JSON.parse(row))
const getSource = i => {
  const entry = paths[i]
  const text = read(join(runtime,entry[0]))
  if (sha(text)!==entry[1]) throw new Error("source mismatch at "+i)
  return text
}
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const {frames,records,literal}=exercise(getSource,threeBufferProgram,sha)
const body=JSON.stringify({literal,frames,records})+"\n"
const again=JSON.stringify(exercise(getSource,threeBufferProgram,sha))+"\n"
if (body!==again || sha(body)!=="a941dcc3e2a9814a489379b8a89478d315fe0abe86df31588797a942ccd250dc" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({rounds:2,calls_per_round:records.length,sha256:sha(body),native:false}))
