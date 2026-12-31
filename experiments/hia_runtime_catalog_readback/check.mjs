// Optional fixed-source V8 replay. Only import the byte-checked patch product.
import {readFileSync} from "node:fs"
import {createHash} from "node:crypto"
import {join} from "node:path"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"
const read = path => readFileSync(path, "utf8")
const sha = data => createHash("sha256").update(data).digest("hex")
const [runtime,core] = process.argv.slice(2)
if (sha(read(core))!=="1cece5cff22e7a79db5ae0265c4f4a27066126f48d2c458cae8f194626cd1c8f")
  throw new Error("unexpected portable interpreter")
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const local = name => read(new URL(name,import.meta.url))
const observed = exercise(path=>read(join(runtime,path)),threeBufferProgram,local("records.json"),sha)
const data=JSON.stringify(observed,null,2)+"\n"
if(data!==local("portable.json")||sha(data)!=="89ef1142c6e4838ecdb363e2604e628a59d40468ff462d3c4066fecb61eb4f56")
  throw new Error("portable replay differs")
console.log(JSON.stringify({calls:observed.calls.length,links:observed.links.length,sha256:sha(data)}))
