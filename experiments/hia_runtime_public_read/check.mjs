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
    sha(read(core))!=="6b82767236a547cd06d7e5b7bac05f86751fd58143d5beb43ab6f1710894b658")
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
const body = JSON.stringify(records)+"\n"
if (sha(body)!=="2edf2b2c55caef245b35db74e2ccec2cc74d56eeb06a72309ce516bbd82803fb" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({calls:records.length,sha256:sha(body)}))
