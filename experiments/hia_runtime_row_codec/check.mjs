// Optional fixed-source V8 replay. Only import the byte-checked patch product.
import {readFileSync} from "node:fs"
import {createHash} from "node:crypto"
import {join} from "node:path"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"
const read = path => readFileSync(path, "utf8")
const sha = data => createHash("sha256").update(data).digest("hex")
const [runtime,core] = process.argv.slice(2)
if (sha(read(core))!=="f5c9c548611ccaebf6b3c9035a0f1462cb90b0d1e680adca14637dfdc1aa7941")
  throw new Error("unexpected portable interpreter")
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const local = name => read(new URL(name,import.meta.url))
const observed = exercise(path=>read(join(runtime,path)),threeBufferProgram,local("records.json"),sha)
const data=JSON.stringify(observed,null,2)+"\n"
if(data!==local("portable.json")||sha(data)!=="c935518cb68d201a9824adf5147ab14d240e0a80c4305fc81ebd33132acc821f")
  throw new Error("portable replay differs")
console.log(JSON.stringify({calls:observed.calls.length,links:observed.links.length,sha256:sha(data)}))
