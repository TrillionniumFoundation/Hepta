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
    sha(read(core))!=="66076443f4f8b973d32c2cc93a4fe6c98ed344f1cd012e527277fb5f83902401")
  throw new Error("unexpected scope or interpreter")
const paths = entries.trimEnd().split("\n").map(row=>JSON.parse(row))
const getSource = i => {
  const entry = paths[i]
  const text = read(join(runtime,entry[0]))
  if (sha(text)!==entry[1]) throw new Error("source mismatch at "+i)
  return text
}
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const {frames,records}=exercise(getSource,threeBufferProgram,sha)
const body=JSON.stringify({frames,records})+"\n"
const again=JSON.stringify(exercise(getSource,threeBufferProgram,sha))+"\n"
if (body!==again || sha(body)!=="c731a1d00adb02e90e8f559537cce41ee2059d8d2a9028ab111a9ab145bd8069" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({rounds:2,calls_per_round:records.length,sha256:sha(body),native:false}))
