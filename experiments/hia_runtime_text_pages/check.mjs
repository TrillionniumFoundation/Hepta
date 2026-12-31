// Optional fixed-source V8 replay. Only import the byte-checked patch product.
import {readFileSync} from "node:fs"
import {createHash} from "node:crypto"
import {join} from "node:path"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"
const read = path => readFileSync(path, "utf8")
const sha = data => createHash("sha256").update(data).digest("hex")
const [runtime,core] = process.argv.slice(2)
if (sha(read(core))!=="915e50a2b69cada618a6013b40a908ba265ba606de98469f66a072d269b0130c")
  throw new Error("unexpected portable interpreter")
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const local = name => read(new URL(name,import.meta.url))
const observed = exercise(path=>read(join(runtime,path)),threeBufferProgram,local("records.json"),sha)
const data=JSON.stringify(observed,null,2)+"\n"
if(data!==local("portable.json")||sha(data)!=="57e0e80d462c232c5e420a9461efee812a3ba147677ce6ced42ddaf52f890aa3")
  throw new Error("portable replay differs")
console.log(JSON.stringify({calls:observed.calls.length,links:observed.links.length,sha256:sha(data)}))
