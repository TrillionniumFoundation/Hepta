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
    sha(read(core))!=="a6ba9bfef4a104b8615eaae718b2c7ec01f42f7a9c424d21071b9e4fef03597f")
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
if (sha(body)!=="0418040172faa118094f30eb05b02803271c73bcd0b3f96c0af8a5702554bf28" ||
    body!==local("./portable.json")) throw new Error("portable transcript mismatch")
console.log(JSON.stringify({calls:records.length,sha256:sha(body)}))
