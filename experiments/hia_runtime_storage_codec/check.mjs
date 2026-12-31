// Optional fixed-source V8 replay. Only import the byte-checked patch product.
import {readFileSync} from "node:fs"
import {createHash} from "node:crypto"
import {join} from "node:path"
import {pathToFileURL} from "node:url"
import {exercise} from "./cases.mjs"
const read = path => readFileSync(path, "utf8")
const sha = data => createHash("sha256").update(data).digest("hex")
const [runtime,core] = process.argv.slice(2)
if (sha(read(core))!=="138faf9bd57742e56c1e9ddb46df253137043b6640c9926860cba14bdbfe23fb")
  throw new Error("unexpected portable interpreter")
const {threeBufferProgram}=await import(pathToFileURL(core).href)
const local = name => read(new URL(name,import.meta.url))
const observed = exercise(path=>read(join(runtime,path)),threeBufferProgram,local("records.json"),sha,
    input=>Buffer.from(input).toString("base64"))
const data=JSON.stringify(observed,null,2)+"\n"
if(data!==local("portable.json")||sha(data)!=="5d5ef883ffc49039e1cac9beff0812292f94420a2047cd19706f4f4f701e7a83")
  throw new Error("portable replay differs")
console.log(JSON.stringify({calls:observed.calls.length,links:observed.links.length,sha256:sha(data)}))
