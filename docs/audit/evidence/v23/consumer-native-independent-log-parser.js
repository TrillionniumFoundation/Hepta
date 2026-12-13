function parseOriginalNativeLog(raw){
 const lines=raw.split(/\r?\n/).map(s=>s.replace(/^\uFEFF/,"").replace(/^\d{4}-\d{2}-\d{2}T\S+\s/,"")),groups=[],pending=[];let multiline=0;
 for(let i=0;i<lines.length;i++){
  const m=lines[i].match(/^(test[A-Za-z0-9_]+) \(([^()\r\n]+)\)(.*)$/);
  if(m){const row={test:m[2],method:m[1],outcome:null,line:i+1};if(/\.\.\. ok$/.test(m[3]))row.outcome="ok";
   else if(/^\s*$/.test(m[3])||/\.\.\.\s*$/.test(m[3])){const next=lines[i+1]||"";if(/\.\.\. ok$/.test(next)){row.outcome="ok";row.description_line=i+2;row.description=next.replace(/\s*\.\.\. ok$/,"").trim();multiline++;}else if(next==="ok"){row.outcome="ok";multiline++;}}
   if(row.outcome!=="ok")throw Error("unverified native result at "+(i+1));pending.push(row);
  }
  const ran=lines[i].match(/^Ran (\d+) tests? in ([0-9.]+)s$/);if(ran){let k=i+1;while(k<lines.length&&!lines[k].trim())k++;if(lines[k]!=="OK"||pending.length!==Number(ran[1]))throw Error("native terminal/count at "+(i+1));groups.push({ran_line:i+1,tests_run:Number(ran[1]),seconds_text:ran[2],terminal:lines[k],tests:pending.splice(0)});}
 }
 if(pending.length)throw Error("unmatched native records");
 return{groups,multiline,result_records:groups.reduce((s,g)=>s+g.tests.length,0),distinct_ids:new Set(groups.flatMap(g=>g.tests.map(t=>t.test))).size};
}