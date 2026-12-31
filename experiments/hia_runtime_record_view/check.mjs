// Optional fixed-source V8 replay. Only import the byte-checked patch product.
import {readFileSync} from "node:fs"
import {createHash} from "node:crypto"
import {join} from "node:path"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"
const read = path => readFileSync(path, "utf8")
const sha = data => createHash("sha256").update(data).digest("hex")
const [runtime,core] = process.argv.slice(2)
if (sha(read(core))!=="ba461de9959441178a41f1dbee765ada2aa4f8ed520029129e84989082c24ec0")
  throw new Error("unexpected portable interpreter")
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const local = name => read(new URL(name,import.meta.url))
const observed = exercise(path=>read(join(runtime,path)),threeBufferProgram,local("records.json"),sha)
const data=JSON.stringify(observed,null,2)+"\n"
if(data!==local("portable.json")||sha(data)!=="eebe78558c1fe43b4d8501c8dd92a608ce1b9e9d7f3d9c0dccec872e3f7a82c5")
  throw new Error("portable replay differs")
console.log(JSON.stringify({calls:observed.calls.length,links:observed.links.length,sha256:sha(data)}))
