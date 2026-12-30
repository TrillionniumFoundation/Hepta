// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
import {readFileSync} from "node:fs"
import {resolve} from "node:path"
import {createHash} from "node:crypto"
import {scan} from "./scope.mjs"
import {checks} from "./checks.mjs"

if (process.argv.length!==3) throw new Error("Usage: node check.mjs HISTORICAL_RUNTIME")
const local = name => readFileSync(new URL(name,import.meta.url),"utf8")
const source = path => readFileSync(resolve(process.argv[2],path),"utf8")
const sha = value => createHash("sha256").update(value).digest("hex")
const count = checks()
const {result,summary}=scan(name=>local("../"+name),source,sha)
const body=result.map(row=>JSON.stringify(row)).join("\n")+"\n"
if (body!==local("./paths.jsonl") || JSON.stringify(summary,null,2)+"\n"!==local("./summary.json"))
  throw new Error("observations differ")
console.log(JSON.stringify({tests:count,...summary},null,2))
